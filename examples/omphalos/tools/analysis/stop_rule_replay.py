"""
Stop rules scored exactly on recorded attempts, with no model call.

A stop rule decides, before each request, whether the search continues.
It can only end an attempt earlier, and the conversation up to that point
is the recorded one, so the attempt under any rule is a prefix of the
recorded attempt: its cost is the sum of the recorded request prices up
to the stop, and it succeeds only if the recorded proof arrived before
the stop. This is the same argument as `tools/analysis/budget_ablation.py`
(dollar and request caps) and `tools/reports/stall_report.py` (stall rules);
this module puts the rule families behind one interface, reads the audit's
own cells, and separates the problems used to choose a rule from the
problems used to judge it.

Purpose: decide whether a propose-measure-keep loop over stop rules is
worth proposing (thesis experiment E4). Scoring is deterministic, so such
a loop would have the low-noise metric that proof coverage on a small
panel lacks.

Protocol, fixed before running (2026-11-17):

- Attempts: the audit's paid runs of one arm at the original allowance
  (32 requests, $0.10), from `writing_brief_v2/cells.csv`.
- Check first: the dollar-allowance rule must reproduce the audit's
  controller replays (`budget_replay_cells.json`) at $0.05, $0.075 and
  $0.09. Mismatches are listed, never hidden.
- Families: dollar allowance, request cap, the four stall rules of
  `runtime/stall.py` on their registered k grid, and an input guard
  (stop once a request's input exceeds a token count). Added after
  reading failed attempts: a repeat guard (the same proof resubmitted),
  a give-up guard (`admit` submitted), a crash guard (the check killed
  the prover), and the combination of input, repeat and give-up guards.
- Selection uses trainX only: within a family, the cheapest rule that
  keeps at least 98% of the recorded proofs. validationX is read once,
  for the selected rules.

Limits. Two draws per problem: the selected rule is itself fitted to
noise, which is what the validation column exposes. A rule that changes
what the model sees (a warning, a different prompt) cannot be scored this
way. Prices are the recorded per-request prices, which is what the
controller saw.

Usage:
    python -m tools.analysis.stop_rule_replay --arm A0
    python -m tools.analysis.stop_rule_replay --arm A0 --markdown out.md
"""

from runtime.paths import OBSOLETE_ROOT

# pyright: strict

import argparse
import csv
import json
import re
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, cast

import yaml

import runtime.pytanque_utils as pt  # noqa: E402
import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.audit_cells as audit_cells  # noqa: E402
from runtime.stall import (  # noqa: E402
    K_GRID,
    RULES,
    Rule,
    VerdictView,
    stalled,
    view_of_feedback,
)

CELLS = (
    OBSOLETE_ROOT / "report/ace_independent_audit/writing_brief_v2/cells.csv"
)
REPLAYS = (
    OBSOLETE_ROOT / "report/ace_independent_audit/budget_replay_cells.json"
)
PAID = "paid model run"
ALLOWANCE = "0.1"
TUNE = "train"
CHECK = "validation"
KEEP = 0.98
"""Share of the recorded proofs a selected rule must keep on trainX."""
REPLAY_CAPS = (0.05, 0.075, 0.09)
TOLERANCE = 1e-9
CHECK_PREFIXES = ("fun: checked", "fun: check_assisted", "fun: check\n")

DOLLAR_GRID = (0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.075)
REQUEST_GRID = (4, 6, 8, 12, 16, 24)
INPUT_GRID = (25_000, 50_000, 100_000, 150_000, 200_000)
REPEAT_GRID = (2, 3, 4, 6)
GIVE_UP_GRID = (1, 2, 3)
CRASH_GRID = (1, 2, 3)
"""Grids of the trace-derived families (2026-11-17). They come from reading
failed baseline attempts: identical proofs resubmitted, `admit` submitted
after the model says it cannot finish, and the same prover-crashing command
repeated."""

CRASH_PREFIX = "Rocq transport failure"
"""How the verifier reports a check the prover server did not survive."""
_BLOCK = re.compile(r"```[a-zA-Z]*[ \t]*\n(.*?)```", re.DOTALL)
_GIVE_UP = re.compile(r"\b(admit|Admitted|give_up)\b")


@dataclass(frozen=True)
class Step:
    """One billed request and what the verifier said about it."""

    price: float
    input_tokens: int
    output_tokens: int
    verdict: str
    """`none` (a tool round), `rejected` or `accepted`."""
    view: VerdictView | None
    """The rejection as a stall rule sees it; `None` otherwise."""
    proposal: str = ""
    """The submitted proof, whitespace-normalized; empty for a tool round."""
    tool_calls: int = 0
    crashed: bool = False
    """The prover server did not survive this check (no verdict)."""
    closers: tuple[str, ...] = ()
    """Routine tactics with which the checker itself finished an accepted
    proof (automatic completion); empty when the model's script sufficed."""
    hinted: bool = False
    """A rejection whose feedback named a routine tactic that closes at
    least one remaining goal."""

    @property
    def gives_up(self) -> bool:
        return bool(_GIVE_UP.search(self.proposal))


@dataclass(frozen=True)
class Attempt:
    cell: str
    stage: str
    arm: str
    theorem: str
    seed: int
    steps: tuple[Step, ...]
    solved: bool

    @property
    def cost(self) -> float:
        return sum(s.price for s in self.steps)


@dataclass(frozen=True)
class StopRule:
    """`stop(steps so far)` is asked before each request is issued."""

    family: str
    name: str
    stop: Callable[[Sequence[Step]], bool]


@dataclass(frozen=True)
class Outcome:
    cost: float
    solved: bool
    requests: int


def replay(attempt: Attempt, rule: StopRule) -> Outcome:
    issued = 0
    for i in range(len(attempt.steps)):
        if rule.stop(attempt.steps[:i]):
            break
        issued += 1
    return Outcome(
        cost=sum(s.price for s in attempt.steps[:issued]),
        solved=attempt.solved and issued == len(attempt.steps),
        requests=issued,
    )


#####
##### Rule families
#####


def never() -> StopRule:
    return StopRule("recorded", "32 requests, $0.10", lambda _: False)


def allowance(cap: float) -> StopRule:
    """Delphyne's dollar limit: the request that crosses it still runs."""
    return StopRule(
        "allowance",
        f"${cap:g}",
        lambda steps: sum(s.price for s in steps) >= cap,
    )


def request_cap(limit: int) -> StopRule:
    return StopRule(
        "requests", f"{limit} requests", lambda steps: len(steps) >= limit
    )


def stall(rule: Rule, k: int) -> StopRule:
    return StopRule(
        "stall",
        f"{rule} k={k}",
        lambda steps: stalled(
            [s.view for s in steps if s.view is not None], rule, k
        ),
    )


def input_guard(tokens: int) -> StopRule:
    return StopRule(
        "input",
        f"input > {tokens // 1000}k tokens",
        lambda steps: bool(steps) and steps[-1].input_tokens > tokens,
    )


def _trailing(steps: Sequence[Step], test: Callable[[Step], bool]) -> int:
    """Length of the run of proposals at the end that satisfy `test`
    (tool rounds in between are skipped)."""
    run = 0
    for step in reversed(steps):
        if not step.proposal:
            continue
        if not test(step):
            break
        run += 1
    return run


def repeat_guard(k: int) -> StopRule:
    """Stop once the same proof has been submitted `k` times in a row."""

    def stop(steps: Sequence[Step]) -> bool:
        proposals = [s.proposal for s in steps if s.proposal]
        return len(proposals) >= k and len(set(proposals[-k:])) == 1

    return StopRule("repeat", f"same proof {k} times", stop)


def give_up_guard(k: int) -> StopRule:
    """Stop after `k` consecutive proposals that contain `admit`."""
    return StopRule(
        "give-up",
        f"admit {k} times",
        lambda steps: _trailing(steps, lambda s: s.gives_up) >= k,
    )


def crash_guard(k: int) -> StopRule:
    """Stop after `k` consecutive checks that crashed the prover."""
    return StopRule(
        "crash",
        f"prover crash {k} times",
        lambda steps: _trailing(steps, lambda s: s.crashed) >= k,
    )


def any_of(*rules: StopRule) -> StopRule:
    return StopRule(
        "combined",
        " or ".join(r.name for r in rules),
        lambda steps: any(r.stop(steps) for r in rules),
    )


def families() -> dict[str, list[StopRule]]:
    return {
        "allowance": [allowance(c) for c in DOLLAR_GRID],
        "requests": [request_cap(n) for n in REQUEST_GRID],
        "stall": [stall(r, k) for r in RULES for k in K_GRID],
        "input": [input_guard(t) for t in INPUT_GRID],
        "repeat": [repeat_guard(k) for k in REPEAT_GRID],
        "give-up": [give_up_guard(k) for k in GIVE_UP_GRID],
        "crash": [crash_guard(k) for k in CRASH_GRID],
        "combined": [
            any_of(input_guard(t), repeat_guard(k), give_up_guard(g))
            for t in INPUT_GRID
            for k in REPEAT_GRID
            for g in GIVE_UP_GRID
        ],
    }


def proposal_of(content: str) -> str:
    """The last fenced block of a reply, whitespace-normalized."""
    blocks = _BLOCK.findall(content)
    return " ".join(blocks[-1].split()) if blocks else ""


#####
##### Loading recorded attempts
#####


_NUMBERED = re.compile(r"\d+: (.*)", re.DOTALL)


def closers_of(feedback: pt.Feedback) -> tuple[str, ...]:
    """The tactics the checker appended to finish a proof, in goal order.

    The checker appends one sentence when one goal was left and `i: tac`
    sentences, last goal first, when several were (`_apply_closers`)."""
    if not feedback.auto_finished or not feedback.proof_so_far:
        return ()
    numbered: list[str] = []
    for sentence in reversed(feedback.proof_so_far):
        match = _NUMBERED.fullmatch(sentence)
        if match is None or match.group(1) not in pt.AUTOMATION_BATTERY:
            break
        numbered.append(match.group(1))
    return tuple(numbered) or (feedback.proof_so_far[-1],)


def entries_of_cache(cache: Path) -> Sequence[Mapping[str, Any]]:
    """The entries of a request cache, in the order they were written."""
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    with cache.open() as f:
        raw: Any = yaml.load(f, Loader=loader)  # type: ignore[reportUnknownMemberType]
    return cast(Sequence[Mapping[str, Any]], raw or ())


def steps_of_cache(cache: Path) -> tuple[Step, ...]:
    """Billed requests in issue order, each with its verifier verdict."""
    return steps_of_entries(entries_of_cache(cache))


def steps_of_entries(raw: Sequence[Mapping[str, Any]]) -> tuple[Step, ...]:
    """Billed requests in issue order, each with its verifier verdict.

    Cache entries are chronological. A billed request carries
    `output.budget.values`; the verifier call that follows a proposal is
    an unbilled entry whose prompt starts with a check function name."""
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    steps: list[Step] = []
    for entry in raw:
        output = cast(Mapping[str, Any] | None, entry.get("output"))
        if output is None:
            continue
        budget = cast(Mapping[str, Any] | None, output.get("budget"))
        if budget is not None:
            values = cast(Mapping[str, Any], budget.get("values") or {})
            if "price" in values:
                replies = cast(
                    Sequence[Mapping[str, Any]], output.get("outputs") or ()
                )
                reply: Mapping[str, Any] = replies[0] if replies else {}
                steps.append(
                    Step(
                        price=float(values["price"]),
                        input_tokens=int(values.get("input_tokens", 0)),
                        output_tokens=int(values.get("output_tokens", 0)),
                        verdict="none",
                        view=None,
                        proposal=proposal_of(str(reply.get("content") or "")),
                        tool_calls=len(
                            cast(Sequence[Any], reply.get("tool_calls") or ())
                        ),
                    )
                )
            continue
        request = cast(
            Mapping[str, Any],
            cast(Mapping[str, Any], entry.get("input") or {}).get("request")
            or {},
        )
        chat = cast(Sequence[Mapping[str, Any]], request.get("chat") or ())
        if not chat or not steps:
            continue
        if not str(chat[-1].get("content") or "").startswith(CHECK_PREFIXES):
            continue
        outputs = cast(
            Sequence[Mapping[str, Any]], output.get("outputs") or ()
        )
        if not outputs:
            continue
        parsed: Any = yaml.load(  # type: ignore[reportUnknownMemberType]
            str(outputs[0].get("content") or ""), Loader=loader
        )
        if not isinstance(parsed, dict):
            continue
        feedback = pt.Feedback(**cast(dict[str, Any], parsed))
        view = view_of_feedback(feedback)
        steps[-1] = replace(
            steps[-1],
            verdict="accepted" if view is None else "rejected",
            view=view,
            crashed=str(feedback.error_message or "").startswith(CRASH_PREFIX),
            closers=closers_of(feedback),
            hinted=view is not None and any(feedback.probe or ()),
        )
    return tuple(steps)


def _load(row: Mapping[str, str]) -> Attempt:
    cache = OBSOLETE_ROOT / row["raw_directory"] / "cache.yaml"
    return Attempt(
        cell=row["cell"],
        stage=row["stage"],
        arm=row["arm"],
        theorem=row["theorem"],
        seed=int(row["replicate"]),
        steps=steps_of_cache(cache),
        solved=row["solved"] == "True",
    )


def load_attempts(
    arm: str, cells: Path = CELLS, workers: int = 8
) -> list[Attempt]:
    if cells == CELLS:
        source: Sequence[Mapping[str, str]] = audit_cells.paid_rows()
    else:
        with cells.open() as f:
            source = list(csv.DictReader(f))
    rows = [
        row
        for row in source
        if row["arm"] == arm
        and row["evidence"] == PAID
        and row["allowance"] == ALLOWANCE
    ]
    assert rows, f"no paid {arm} cells in {cells}"
    with ProcessPoolExecutor(max_workers=workers) as pool:
        attempts = list(pool.map(_load, rows, chunksize=4))
    for attempt, row in zip(attempts, rows):
        recorded = float(row["cost"])
        if row.get("cost_exact", "True") != "True":
            # No final bill: the audit records an upper liability, which
            # the recorded requests cannot add up to.
            continue
        assert abs(attempt.cost - recorded) < 1e-6, (
            f"{attempt.cell}: request prices sum to {attempt.cost}, "
            f"the audit records {recorded}"
        )
    return attempts


#####
##### Scoring
#####


@dataclass(frozen=True)
class Score:
    family: str
    name: str
    attempts: int
    proofs: int
    cost: float
    stopped: int
    lost: int

    def as_dict(self) -> dict[str, Any]:
        return dict(
            family=self.family,
            rule=self.name,
            attempts=self.attempts,
            proofs=self.proofs,
            cost=round(self.cost, 6),
            cost_per_proof=round(self.cost / self.proofs, 6)
            if self.proofs
            else None,
            stopped_early=self.stopped,
            proofs_lost=self.lost,
        )


def score(attempts: Sequence[Attempt], rule: StopRule) -> Score:
    proofs = stopped = lost = 0
    cost = 0.0
    for attempt in attempts:
        outcome = replay(attempt, rule)
        proofs += outcome.solved
        cost += outcome.cost
        stopped += outcome.requests < len(attempt.steps)
        lost += attempt.solved and not outcome.solved
    return Score(
        rule.family, rule.name, len(attempts), proofs, cost, stopped, lost
    )


def select(
    attempts: Sequence[Attempt], rules: Sequence[StopRule]
) -> StopRule | None:
    """The cheapest rule keeping `KEEP` of the recorded proofs, or `None`
    when no rule in the family both qualifies and saves money."""
    base = score(attempts, never())
    floor = KEEP * base.proofs
    best: tuple[float, int, StopRule] | None = None
    for rule in rules:
        s = score(attempts, rule)
        if s.proofs < floor or s.cost >= base.cost:
            continue
        if best is None or (s.cost, s.lost) < (best[0], best[1]):
            best = (s.cost, s.lost, rule)
    return None if best is None else best[2]


def check_replays(
    attempts: Sequence[Attempt], replays: Path = REPLAYS
) -> dict[str, Any]:
    """Compare the allowance rule with the audit's controller replays."""
    by_cell = {a.cell: a for a in attempts}
    rows: Any = json.loads(replays.read_text())
    compared = 0
    mismatches: list[dict[str, Any]] = []
    for row in cast(Sequence[Mapping[str, Any]], rows):
        attempt = by_cell.get(str(row["cell"]))
        if attempt is None or float(row["cap"]) not in REPLAY_CAPS:
            continue
        compared += 1
        mine = replay(attempt, allowance(float(row["cap"])))
        spent = cast(Mapping[str, Any], row["spent_budget"])
        if (
            mine.solved != bool(row["solved"])
            or abs(mine.cost - float(spent["price"])) > TOLERANCE
        ):
            mismatches.append(
                dict(
                    cell=row["cell"],
                    cap=row["cap"],
                    prefix=dict(
                        solved=mine.solved,
                        cost=round(mine.cost, 8),
                        requests=mine.requests,
                    ),
                    controller=dict(
                        solved=row["solved"],
                        cost=round(float(spent["price"]), 8),
                        requests=spent["num_requests"],
                    ),
                )
            )
    return dict(
        compared=compared,
        identical=compared - len(mismatches),
        mismatches=mismatches,
    )


def analyse(attempts: Sequence[Attempt]) -> dict[str, Any]:
    tune = [a for a in attempts if a.stage == TUNE]
    check = [a for a in attempts if a.stage == CHECK]
    assert tune and check, "need both trainX and validationX attempts"
    verdicts = sum(
        a.solved == (bool(a.steps) and a.steps[-1].verdict == "accepted")
        for a in attempts
    )
    result: dict[str, Any] = dict(
        arm=attempts[0].arm,
        attempts=dict(train=len(tune), validation=len(check)),
        last_verdict_matches_outcome=f"{verdicts}/{len(attempts)}",
        replay_check=check_replays(attempts),
        recorded=dict(
            train=score(tune, never()).as_dict(),
            validation=score(check, never()).as_dict(),
        ),
        frontier=[
            dict(
                rule=rule.name,
                train=score(tune, rule).as_dict(),
                validation=score(check, rule).as_dict(),
            )
            for rule in [*families()["allowance"], *families()["requests"]]
        ],
        selected=[],
    )
    base_tune = score(tune, never())
    base_check = score(check, never())
    for family, rules in families().items():
        rule = select(tune, rules)
        if rule is None:
            result["selected"].append(dict(family=family, rule=None))
            continue
        t, c = score(tune, rule), score(check, rule)
        result["selected"].append(
            dict(
                family=family,
                rule=rule.name,
                train=t.as_dict(),
                train_saving=round(1 - t.cost / base_tune.cost, 4),
                validation=c.as_dict(),
                validation_saving=round(1 - c.cost / base_check.cost, 4),
            )
        )
    return result


def table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("|" + "---|" * len(header))
    lines.extend("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    return "\n".join(lines)


def _cell(s: Mapping[str, Any]) -> str:
    return f"{s['proofs']}/{s['attempts']} at ${s['cost']:.3f}"


def render(result: Mapping[str, Any]) -> str:
    check = result["replay_check"]
    recorded = result["recorded"]
    selected: list[list[object]] = []
    for row in result["selected"]:
        if row["rule"] is None:
            selected.append([row["family"], "none qualifies", "", "", "", ""])
            continue
        selected.append(
            [
                row["family"],
                row["rule"],
                _cell(row["train"]),
                f"{100 * row['train_saving']:.1f}%",
                _cell(row["validation"]),
                f"{100 * row['validation_saving']:.1f}%",
            ]
        )
    parts = [
        f"# Stop rules replayed on recorded attempts of the "
        f"{arm_names.name(result['arm'])} ({result['arm']})",
        "",
        f"Attempts: {result['attempts']['train']} trainX, "
        f"{result['attempts']['validation']} validationX. Recorded: "
        f"{_cell(recorded['train'])} on trainX, "
        f"{_cell(recorded['validation'])} on validationX.",
        "",
        f"Check against the audit's controller replays: "
        f"{check['identical']} of {check['compared']} identical.",
        "",
        "## Proofs against budget",
        "",
        table(
            ("Rule", "trainX", "validationX"),
            [
                (r["rule"], _cell(r["train"]), _cell(r["validation"]))
                for r in result["frontier"]
            ],
        ),
        "",
        "## Rule selected on trainX, then read on validationX",
        "",
        f"Selection: cheapest rule of the family keeping at least "
        f"{100 * KEEP:.0f}% of the recorded trainX proofs.",
        "",
        table(
            (
                "Family",
                "Selected rule",
                "trainX",
                "Saved",
                "validationX",
                "Saved",
            ),
            selected,
        ),
        "",
    ]
    if check["mismatches"]:
        parts += [
            "## Replays that differ from the prefix rule",
            "",
            table(
                ("Cell", "Allowance", "Prefix rule", "Controller replay"),
                [
                    (
                        m["cell"],
                        m["cap"],
                        json.dumps(m["prefix"]),
                        json.dumps(m["controller"]),
                    )
                    for m in check["mismatches"]
                ],
            ),
            "",
        ]
    return "\n".join(parts)


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Stop rules scored on recorded attempts."
    )
    parser.add_argument("--arm", default="A0")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    result = analyse(load_attempts(args.arm, workers=args.workers))
    text = json.dumps(result, indent=2) + "\n"
    if args.json:
        args.json.write_text(text)
    if args.markdown:
        args.markdown.write_text(render(result))
    if not args.json and not args.markdown:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
