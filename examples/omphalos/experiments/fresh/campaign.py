"""
Cells, ledger and launcher of a fresh campaign.

A *campaign* is one authorized piece of the experiment plan (the
qualification step, the matrix, ...). It owns a folder under
`experiments/campaigns/<name>/` with its ledger, its frozen playbooks,
its run outputs and the snapshots of every settled response.

A *configuration* is a program, a model and its settings: one row of the
matrix. A *cell* is one configuration on one problem, once (`Job`).

What this module fixes for every campaign:

- **One program.** Every cell runs `fresh_solver` under
  `fresh_solver_policy` (`experiments/fresh/solver.py`), the baseline,
  unless it names a program variant (`Job.program`,
  `experiments/fresh/programs.py`). A variant takes the same arguments,
  so its cell differs from the baseline cell in that one field.
- **One limit.** 32 requests per attempt unless the configuration says
  otherwise. A dollar allowance is optional and, when the experiment
  compares models of different price, should not bind (`docs/
  experiment_plan.md`, E1).
- **A ledger.** `activate` points every model at the campaign's ledger;
  the ledger must have been created with the ceiling Guille authorized
  (`open_ledger`). Nothing here creates money.
- **Known problems only.** A cell names a panel of
  `experiments/fresh/panels.py`; testX cannot be named.
- **A frozen playbook.** A configuration with a playbook names a file in
  the campaign folder and its hash; a changed file refuses to run.
- **A daily quota** for the rate-limited models hosted at KIT: a cell
  does not start if the model's requests of the day, plus the cell's
  worst case, would pass the quota. It raises before any request, so no
  attempt is cut in the middle. Such a cell is *deferred*, not failed:
  it is not a row of the matrix, and `<batch> retry-deferred` queues it
  again the next day without touching the cells that really failed.

No experiment is defined here. A script that launches one registers its
question, draws and decision rule in its own docstring first
(`AGENTS.md`, *Measurement discipline*), and ends in `run_cli`, which
gives every campaign script the same command line.
"""

import hashlib
import json
import os
import sys
import traceback
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import delphyne as dp

from experiments.common import omphalos_launch as ol
from experiments.fresh import panels, programs, refusal
from experiments.fresh.solver import NUM_REQUESTS, OUTPUT_TOKENS, PROMPT_DIRS
from runtime.campaign_budget import Ledger
from runtime.model_registry import (
    KIT_GATEWAY_PRICING,
    KIT_GATEWAY_SURCHARGES,
    kit_gateway_model_id,
)
from runtime.paths import OMPHALOS_ROOT as ROOT

CAMPAIGNS = ROOT / "experiments/campaigns"
STAGE = "solver"
"""Ledger stage of the solver's requests."""


class DailyQuotaReached(RuntimeError):
    """A rate-limited model has no room left today for another cell."""


def campaign_dir(campaign: str) -> Path:
    if not campaign or "/" in campaign or campaign.startswith("."):
        raise ValueError(f"Invalid campaign name {campaign!r}")
    return CAMPAIGNS / campaign


def context(variants: Iterable[str] = ()) -> dp.ExecutionContext:
    """Where Delphyne finds the strategies: the baseline's modules and
    the module of each program variant in `variants`."""
    return dp.ExecutionContext(
        workspace_root=ROOT,
        strategy_dirs=[ROOT],
        modules=[
            "prove_standard",
            "prove_agentic",
            "prove_ace",
            "experiments.fresh.solver",
            "experiments.fresh.refusal",
            *(programs.module_of(v) for v in sorted(set(variants))),
        ],
        demo_files=[ROOT / "demos/agentic.demo.yaml"],
        prompt_dirs=[ROOT / d for d in PROMPT_DIRS],
    )


def open_ledger(campaign: str, ceiling: float) -> Ledger:
    """Create the campaign's ledger with the authorized ceiling, or
    reopen it. Reopening with a different ceiling raises: a ceiling is
    changed by a recorded authorization, not by a new launch."""
    ledger = Ledger(campaign_dir(campaign) / "ledger.sqlite3")
    ledger.create(ceiling, {STAGE: ceiling})
    return ledger


def activate(campaign: str) -> None:
    """Point this process, and the workers it starts, at the campaign's
    ledger and event log. Raises if the ledger does not exist."""
    directory = campaign_dir(campaign)
    ledger = directory / "ledger.sqlite3"
    if not ledger.exists():
        raise ValueError(
            f"{campaign}: no ledger. Create it with open_ledger and the "
            "ceiling Guille authorized."
        )
    os.environ.update(
        OMPHALOS_CAMPAIGN_LEDGER=str(ledger),
        OMPHALOS_ESTIMATE_DOLLARS="0",
        OMPHALOS_ADMISSION_EVENTS=str(directory / "events.jsonl"),
    )


def requests_today(ledger: Path, model: str) -> int:
    """Requests of `model` recorded since midnight UTC, whatever their
    outcome: a rejected request still counted against the provider's
    quota."""
    midnight = (
        datetime.now(timezone.utc)
        .replace(hour=0, minute=0, second=0, microsecond=0)
        .timestamp()
    )
    with Ledger(ledger).connect() as db:
        row = db.execute(
            "SELECT COUNT(*) FROM receipts WHERE model=? AND created>=?",
            (model, midnight),
        ).fetchone()
    return int(row[0])


@dataclass(frozen=True)
class Job:
    """One cell: a configuration on a problem, once."""

    campaign: str
    panel: str
    configuration: str
    """Name of the configuration: the row of the matrix."""
    problem: str
    draw: int
    model_name: str
    reasoning_effort: str | None = "medium"
    assisted: bool = False
    book_file: str = ""
    """Frozen playbook (JSON with a `text` field), relative to the
    campaign folder; empty for no playbook."""
    book_sha: str = ""
    num_requests: int = NUM_REQUESTS
    announced_requests: int | None = None
    """Number of turns the prompt announces, when it is not
    `num_requests`. An attempt stopped at 16 requests under a prompt
    that announces 32 is the first half of a 32-request attempt, so it
    can be compared with a recorded attempt cut at 16."""
    dollar_allowance: float | None = None
    output_tokens: int = OUTPUT_TOKENS
    request_timeout: float = 600
    parallel_tool_calls: bool | None = None
    max_tool_calls: int | None = None
    daily_requests: int | None = None
    """Daily request quota of the model at the provider, if it has one."""
    busy_retries: int = 0
    """Times a request refused as busy is repeated (`fresh_prompting`);
    for the free models hosted at KIT."""
    program: str = ""
    """Program variant the cell runs (`experiments/fresh/programs.py`);
    empty for the baseline."""

    def playbook(self) -> str:
        if not self.book_file:
            return ""
        path = campaign_dir(self.campaign) / self.book_file
        if hashlib.sha256(path.read_bytes()).hexdigest() != self.book_sha:
            raise ValueError(f"{name(self, None)}: frozen playbook changed")
        return str(json.loads(path.read_text())["text"])

    def check_quota(self) -> None:
        if self.daily_requests is None:
            return
        ledger = os.environ.get("OMPHALOS_CAMPAIGN_LEDGER")
        if not ledger:
            raise ValueError("A daily quota needs the campaign ledger")
        model = kit_gateway_model_id(self.model_name) or self.model_name
        used = requests_today(Path(ledger), model)
        if used + self.num_requests > self.daily_requests:
            raise DailyQuotaReached(
                f"{model}: {used} requests today; a cell may need "
                f"{self.num_requests} and the quota is {self.daily_requests}"
            )

    def instantiate(self, context: object) -> dp.RunStrategyArgs:
        """The run arguments, as the launcher asks for them in a worker.
        Never raises: when `arguments` does, the cell is refused inside
        the run, where the launcher records the error
        (`experiments/fresh/refusal.py`). An exception here would leave
        the launch waiting for ever."""
        try:
            return self.arguments()
        except Exception:
            return refusal.arguments(traceback.format_exc())

    def arguments(self) -> dp.RunStrategyArgs:
        """The run arguments. Raises when the cell cannot run: an
        unknown problem, a frozen playbook that changed, a daily quota
        that is reached."""
        problem = panels.panel(self.panel).get(self.problem)
        if problem is None:
            raise ValueError(f"{self.problem} is not in panel {self.panel}")
        if self.draw < 0:
            raise ValueError("Negative draw")
        cell = name(self, None)
        playbook = self.playbook()
        self.check_quota()
        os.environ.update(
            OMPHALOS_CAMPAIGN_CELL=cell, OMPHALOS_CAMPAIGN_STAGE=STAGE
        )
        budget: dict[str, float] = {dp.NUM_REQUESTS: float(self.num_requests)}
        if self.dollar_allowance is not None:
            budget[dp.DOLLAR_PRICE] = self.dollar_allowance
        policy_args: dict[str, Any] = dict(
            model_name=self.model_name,
            reasoning_effort=self.reasoning_effort,
            snapshots=str(campaign_dir(self.campaign) / "transport" / cell),
            num_requests=self.num_requests,
            dollar_allowance=self.dollar_allowance,
            output_tokens=self.output_tokens,
            request_timeout=self.request_timeout,
            parallel_tool_calls=self.parallel_tool_calls,
            max_tool_calls=self.max_tool_calls,
            busy_retries=self.busy_retries,
        )
        strategy, policy = "fresh_solver", "fresh_solver_policy"
        if self.program:
            variant = programs.resolve(self.program)
            strategy, policy = variant.strategy, variant.policy
        return dp.RunStrategyArgs(
            strategy=strategy,
            args=dict(
                problem_file=problem.file,
                theorem_name=problem.name,
                assisted=self.assisted,
                playbook=playbook,
                turn_budget=self.announced_requests or self.num_requests,
            ),
            policy=policy,
            policy_args=policy_args,
            budget=budget,
        )


def name(job: Job, _: object) -> str:
    """`<panel>__<configuration>__<problem>__draw<n>`. The parts are
    separated by two underscores, so none of them may contain two."""
    for part in (job.panel, job.configuration, job.problem):
        if "__" in part or not part:
            raise ValueError(f"Invalid cell name part {part!r}")
    return f"{job.panel}__{job.configuration}__{job.problem}__draw{job.draw}"


def jobs(template: Job, draws: int) -> list[Job]:
    """The cells of one configuration on its whole panel: `template`
    repeated for every problem and for draws 0 to `draws - 1`. The
    template's own problem and draw are ignored."""
    return [
        replace(template, problem=problem, draw=draw)
        for draw in range(draws)
        for problem in panels.panel(template.panel)
    ]


def experiment(
    campaign: str, batch: str, cells: list[Job]
) -> ol.OmphalosExperiment[Job]:
    """The launcher for `cells`, writing under the campaign's `runs/
    <batch>/`. Activates the ledger; call its `run_cli()`."""
    if len({name(c, None) for c in cells}) != len(cells):
        raise ValueError("Duplicate cells")
    if any(c.campaign != campaign for c in cells):
        raise ValueError("A cell belongs to another campaign")
    activate(campaign)
    output = campaign_dir(campaign) / "runs" / batch
    return ol.OmphalosExperiment(
        config_class=Job,
        configs=cells,
        context=context(c.program for c in cells if c.program),
        output_dir=str(output.relative_to(ROOT)),
        config_naming=name,
        attempts=1,
        wait_for_slots=True,
    )


def deferred(run: Path) -> set[str]:
    """The cells of `run` that stopped on the daily quota before their
    first request. They made no attempt: they are neither rows of the
    matrix nor platform failures."""
    names: set[str] = set()
    configs = run / "configs"
    if not configs.is_dir():
        return names
    for directory in configs.iterdir():
        trace = directory / ol.EXCEPTION_FILE
        if (
            ol.ground_truth(directory) == "failed"
            and DailyQuotaReached.__name__ in trace.read_text()
        ):
            names.add(directory.name)
    return names


#####
##### Command line of a campaign script
#####


def unpriced(model_names: Iterable[str]) -> list[str]:
    """The models without a hand-checked price and surcharge entry
    (`runtime/model_registry.py`)."""
    missing: list[str] = []
    for model in sorted(set(model_names)):
        gateway_id = kit_gateway_model_id(model)
        if (
            gateway_id is None
            or gateway_id not in KIT_GATEWAY_PRICING
            or gateway_id not in KIT_GATEWAY_SURCHARGES
        ):
            missing.append(model)
    return missing


def require_prices(cells: Iterable[Job]) -> None:
    """Raise unless every model of `cells` has a registered price."""
    missing = unpriced(c.model_name for c in cells)
    if missing:
        raise ValueError(
            "No hand-checked price for "
            + ", ".join(missing)
            + ". Check each on KIT's page and add it to "
            "KIT_GATEWAY_PRICING and KIT_GATEWAY_SURCHARGES "
            "(runtime/model_registry.py) before launching."
        )


USAGE = """\
usage: python -m <script> cells
       python -m <script> open <ceiling in dollars>
       python -m <script> <batch> retry-deferred
       python -m <script> <batch> run --wait | status | rebuild

cells   prints the cells of every batch; needs no ledger.
open    creates the campaign's ledger with the ceiling Guille authorized.
<batch> retry-deferred queues again the cells that stopped on a daily
        quota, and only those; `run --wait` then runs them.
<batch> otherwise hands the rest of the line to the launcher."""


def describe(batches: Mapping[str, Callable[[], list[Job]]]) -> list[str]:
    """One line per batch and configuration, with its number of cells,
    then the models that cannot be launched yet."""
    lines: list[str] = []
    models: set[str] = set()
    for batch, build in batches.items():
        cells = build()
        models.update(c.model_name for c in cells)
        lines.append(f"{batch}: {len(cells)} cells")
        counts = Counter(c.configuration for c in cells)
        lines += [f"  {name}: {n}" for name, n in counts.items()]
    missing = unpriced(models)
    if missing:
        lines.append(
            "Not launchable yet, no hand-checked price: " + ", ".join(missing)
        )
    return lines


def run_cli(
    campaign: str, batches: Mapping[str, Callable[[], list[Job]]]
) -> None:
    """The command line of a campaign script (`USAGE`). A batch is a
    named list of cells with its own folder under the campaign's `runs/`.
    """
    if len(sys.argv) < 2:
        raise SystemExit(USAGE)
    action = sys.argv.pop(1)
    if action == "cells":
        print("\n".join(describe(batches)))
    elif action == "open":
        if len(sys.argv) != 2:
            raise SystemExit(USAGE)
        ceiling = float(sys.argv.pop(1))
        open_ledger(campaign, ceiling)
        print(f"{campaign}: ledger open, ceiling ${ceiling:.2f}")
    elif action in batches:
        cells = batches[action]()
        require_prices(cells)
        launcher = experiment(campaign, action, cells)
        if sys.argv[1:] == ["retry-deferred"]:
            waiting = deferred(campaign_dir(campaign) / "runs" / action)
            queued = launcher.retry_failed(waiting) if waiting else 0
            print(f"{action}: {queued} deferred cell(s) queued again")
            return
        launcher.run_cli()
    else:
        raise SystemExit(
            f"Unknown batch {action!r}. Batches: {', '.join(batches)}.\n"
            + USAGE
        )
