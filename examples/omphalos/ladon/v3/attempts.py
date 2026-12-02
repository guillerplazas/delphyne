"""
The attempts of a fresh run, as the gates and the judge read them.

One `Attempt` per finished cell of a campaign batch
(`experiments/campaigns/<campaign>/runs/<batch>/configs/<cell>/`): its
requests in order, with the verifier's verdict on each
(`tools/analysis/stop_rule_replay.py`) and what each costs at the
reference tariff (`ladon/v3/tariff.py`).

What counts as a proof: the run reported one **and** the independent
re-check passed (`experiments/fresh/recheck.py`). A reported proof
without a re-check makes the whole batch unreadable (`Batch.unchecked`):
the judge gives no verdict on it.

A cell that ended on a platform error is an attempt without a proof, at
the cost of the requests it made, and is counted (`platform_failed`). A
cell that has not run, or that stopped on a daily quota before its first
request, is not an attempt: it is `pending`, and a batch with pending
cells is incomplete.

`trace` is the planner's way to an attempt. It refuses every panel the
planner may not read (`ladon/v3/panels.py`).

No model call, no prover call.
"""

# pyright: strict

import json
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import tools.analysis.stop_rule_replay as sr
from experiments.common import omphalos_launch as ol
from experiments.fresh import records
from experiments.fresh.campaign import campaign_dir, deferred
from experiments.fresh.recheck import CERTIFICATE
from ladon.v3 import panels, tariff as tf


@dataclass(frozen=True)
class Attempt:
    cell: str
    panel: str
    configuration: str
    problem: str
    draw: int
    steps: tuple[sr.Step, ...]
    """The requests with the verifier's verdicts, for firing counts and
    stop rules."""
    requests: tuple[tf.Request, ...]
    """The same requests as the tariff prices them."""
    solved: bool
    """The run reported a proof."""
    verified: bool | None
    """The independent re-check's verdict; `None` when it was not run."""
    platform_failed: bool = False

    @property
    def proof(self) -> bool:
        return (
            self.solved and not self.platform_failed and self.verified is True
        )

    def cost(
        self, tariff: tf.Tariff = tf.REFERENCE, cache: tf.Cache = "simulated"
    ) -> float:
        return tf.price(self.requests, tariff, cache)

    def cut(self, issued: int) -> "Attempt":
        """The attempt stopped after `issued` requests. The conversation
        up to there is the recorded one, and the proof arrives with the
        last request, so a cut attempt has a proof only if nothing was
        cut."""
        if issued >= len(self.steps):
            return self
        return Attempt(
            cell=self.cell,
            panel=self.panel,
            configuration=self.configuration,
            problem=self.problem,
            draw=self.draw,
            steps=self.steps[:issued],
            requests=self.requests[:issued],
            solved=False,
            verified=None,
            platform_failed=self.platform_failed,
        )


@dataclass(frozen=True)
class Batch:
    attempts: list[Attempt]
    pending: list[str]
    """Cells that have not run or wait for a daily quota."""

    @property
    def unchecked(self) -> list[str]:
        """Cells with a reported proof that was not re-checked."""
        return [
            a.cell
            for a in self.attempts
            if a.solved and not a.platform_failed and a.verified is None
        ]

    @property
    def readable(self) -> bool:
        return not self.pending and not self.unchecked

    def of(self, configuration: str) -> list[Attempt]:
        return [a for a in self.attempts if a.configuration == configuration]


def read_cell(directory: Path) -> Attempt:
    """The attempt of one finished cell folder."""
    panel, configuration, problem, draw = records.cell_name(directory.name)
    truth = ol.ground_truth(directory)
    if truth == "todo":
        raise ValueError(f"{directory.name} has not finished")
    cache = directory / "cache.yaml"
    raw = sr.entries_of_cache(cache) if cache.exists() else ()
    certificate = directory / CERTIFICATE
    return Attempt(
        cell=directory.name,
        panel=panel,
        configuration=configuration,
        problem=problem,
        draw=draw,
        steps=sr.steps_of_entries(raw),
        requests=tf.requests_of_entries(raw),
        solved=truth == "done"
        and records.succeeded(directory / "result.yaml"),
        verified=bool(json.loads(certificate.read_text())["passed"])
        if certificate.exists()
        else None,
        platform_failed=truth == "failed",
    )


def read_run(run: Path, workers: int = 8) -> Batch:
    """Every cell of a run folder."""
    waiting = deferred(run)
    finished: list[Path] = []
    pending: list[str] = []
    for directory in sorted((run / "configs").iterdir()):
        if ol.ground_truth(directory) == "todo" or directory.name in waiting:
            pending.append(directory.name)
        else:
            finished.append(directory)
    if workers > 1 and len(finished) > 8:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            attempts = list(pool.map(read_cell, finished, chunksize=4))
    else:
        attempts = [read_cell(d) for d in finished]
    return Batch(attempts, pending)


def read(campaign: str, batch: str, workers: int = 8) -> Batch:
    return read_run(campaign_dir(campaign) / "runs" / batch, workers)


def merged(batches: Sequence[Batch]) -> Batch:
    """Several batches of one campaign read as one."""
    return Batch(
        [a for b in batches for a in b.attempts],
        [c for b in batches for c in b.pending],
    )


def trace(campaign: str, batch: str, cell: str) -> Attempt:
    """One attempt, for the planner to read. Raises for a panel the
    planner may not read."""
    panel = records.cell_name(cell)[0]
    if not panels.may_read(panel):
        raise PermissionError(
            f"{cell}: the planner reads attempts of "
            f"{', '.join(panels.OPEN)} only. Panel {panel!r} gives totals "
            "and verdicts (python -m ladon.v3 verdict)."
        )
    return read_cell(
        campaign_dir(campaign) / "runs" / batch / "configs" / cell
    )
