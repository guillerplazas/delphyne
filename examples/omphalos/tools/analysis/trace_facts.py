"""
Countable facts about recorded attempts, read from the conversations.

Why this exists: the project judged its configurations by proofs and cost
per panel, and those totals moved less than the run-to-run noise. Reading
the conversations showed behaviour that the totals hide: proofs resubmitted
unchanged, tactics that do not exist in this Rocq, proofs sent together
with a tool call and therefore never checked, and a playbook that makes
found proofs arrive sooner without adding proofs. This module turns those
observations into counts that anyone can rebuild, so that a claim about
behaviour rests on a file and not on one reading of the traces.

Every count is over the audit's paid runs at the original allowance
(32 requests, $0.10), per configuration and stage. Definitions:

- a *request* is one billed model call; a *proposal* is a request whose
  reply ends in a fenced proof; a *tool round* has tool calls and no proof;
- a proposal is *repeated* when it equals the previous proposal of the same
  attempt after whitespace normalization;
- a proof is *unchecked* when it was sent in the same reply as a tool call:
  the harness runs the tools and the verifier never sees the proof;
- *missing tactics* are Lean or retired names that this Rocq rejects;
- a *crash* is a check the prover server did not survive;
- a proof is *finished by the checker* when the accepted script ends in
  routine tactics the checker appended (automatic completion), and
  *written after a hint* when the model wrote all of it after a rejection
  whose feedback named a routine tactic that closes a remaining goal.

Configurations are named by `tools/analysis/arm_names.py`: the baseline
(B0), the agent with automatic completion (A0), and playbooks added to
either. A modification is always compared with its parent.

The reset table prepares the history-reset experiment: it asks, for a
trigger "request number at least `RESET_FROM` and at least T input tokens",
in how many recorded attempts it would fire and how much of the spend lies
after it. It describes recorded attempts; it does not simulate a reset.

No model call, no prover call. trainX and validationX only.

Usage:
    python -m tools.analysis.trace_facts
    python -m tools.analysis.trace_facts --markdown out.md --json out.json
"""

from runtime.paths import OBSOLETE_ROOT, OMPHALOS_ROOT

# pyright: strict

import argparse
import json
import re
import statistics
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.stop_rule_replay as sr  # noqa: E402
from tools.analysis.noise_floor import table  # noqa: E402

ARMS = ("B0", "A0", "B1", "B2", "O1")
STAGES = ("validation", "train")
REQUEST_MARKS = (2, 4, 8, 16, 32)
GROWTH_MARKS = (1, 2, 4, 8, 16, 24, 32)
LARGE_INPUT = 50_000
RESET_FROM = 8
"""First request at which a reset may fire: the September resets required
eight exchanges before dropping history."""
RESET_TOKENS = (10_000, 15_000, 20_000, 30_000)
MISSING_TACTICS = (
    "norm_num",
    "omega",
    "linarith",
    "nlinarith",
    "positivity",
    "interval_cases",
    "native_decide",
    "by_contra",
    "ring_nf",
    "norm_cast",
    "field_simp",
    "simp",
    "aesop",
)
"""Tactic names the recorded verifier rejected as not found: Lean and
Mathlib names, and `omega`, which this Rocq no longer provides."""
_MISSING = re.compile(r"\b(" + "|".join(MISSING_TACTICS) + r")\b")

_ROOT = OMPHALOS_ROOT


def _mean(values: Sequence[float]) -> float | None:
    return round(sum(values) / len(values), 2) if values else None


def _share(part: float, whole: float) -> float | None:
    return round(part / whole, 3) if whole else None


def facts(attempts: Sequence[sr.Attempt]) -> dict[str, Any]:
    """Counts for one configuration on one stage."""
    solved = [a for a in attempts if a.solved]
    failed = [a for a in attempts if not a.solved]
    requests = tool_rounds = proposals = repeated = unchecked = crashes = 0
    failed_proposals = failed_repeated = 0
    give_up = missing = missing_first = accepted_first = large = 0
    by_checker = after_hint = 0
    closers: dict[str, int] = {}
    for attempt in attempts:
        previous = ""
        first = True
        any_missing = any_give_up = False
        for step in attempt.steps:
            requests += 1
            crashes += step.crashed
            if not step.proposal:
                tool_rounds += step.tool_calls > 0
                continue
            proposals += 1
            same = step.proposal == previous
            repeated += same
            if not attempt.solved:
                failed_proposals += 1
                failed_repeated += same
            previous = step.proposal
            unchecked += step.tool_calls > 0 and step.verdict == "none"
            lean = bool(_MISSING.search(step.proposal))
            any_missing |= lean
            any_give_up |= step.gives_up
            if first:
                missing_first += lean
                accepted_first += step.verdict == "accepted"
                first = False
        missing += any_missing
        give_up += any_give_up
        large += any(s.input_tokens > LARGE_INPUT for s in attempt.steps)
        if attempt.solved and attempt.steps:
            last = attempt.steps[-1]
            if last.closers:
                by_checker += 1
                for tactic in set(last.closers):
                    closers[tactic] = closers.get(tactic, 0) + 1
            elif any(s.hinted for s in attempt.steps):
                after_hint += 1
    seeds = sorted({a.seed for a in attempts})
    return dict(
        attempts=len(attempts),
        solved=len(solved),
        requests_per_solved=_mean([len(a.steps) for a in solved]),
        requests_per_failed=_mean([len(a.steps) for a in failed]),
        cost_per_solved=_mean([1000 * a.cost for a in solved]),
        cost_per_failed=_mean([1000 * a.cost for a in failed]),
        requests=requests,
        tool_round_share=_share(tool_rounds, requests),
        proposals=proposals,
        repeated_share=_share(repeated, proposals),
        repeated_share_in_failed=_share(failed_repeated, failed_proposals),
        unchecked_proofs=unchecked,
        crashed_checks=crashes,
        attempts_giving_up=give_up,
        attempts_with_missing_tactics=missing,
        first_proposals_with_missing_tactics=missing_first,
        first_proposals_accepted=accepted_first,
        attempts_with_large_input=large,
        proofs_finished_by_checker=by_checker,
        proofs_written_after_hint=after_hint,
        closing_tactics=dict(
            sorted(closers.items(), key=lambda kv: (-kv[1], kv[0]))
        ),
        solved_within=[
            dict(
                draw=seed,
                **{
                    str(n): sum(
                        a.solved and len(a.steps) <= n
                        for a in attempts
                        if a.seed == seed
                    )
                    for n in REQUEST_MARKS
                },
            )
            for seed in seeds
        ],
        input_by_request=[
            dict(
                request=n,
                attempts=len(reaching),
                median_input_tokens=round(statistics.median(reaching)),
            )
            for n in GROWTH_MARKS
            if (
                reaching := [
                    a.steps[n - 1].input_tokens
                    for a in attempts
                    if len(a.steps) >= n
                ]
            )
        ],
        reset_trigger=[reset_trigger(attempts, t) for t in RESET_TOKENS],
    )


def reset_trigger(
    attempts: Sequence[sr.Attempt], tokens: int
) -> dict[str, Any]:
    """Where a reset "from request `RESET_FROM`, at `tokens` input tokens"
    would first fire in recorded attempts, and what lies after it."""
    fired: dict[bool, list[int]] = {True: [], False: []}
    after = total = 0.0
    for attempt in attempts:
        total += attempt.cost
        at = next(
            (
                i
                for i, step in enumerate(attempt.steps)
                if i + 1 >= RESET_FROM and step.input_tokens >= tokens
            ),
            None,
        )
        if at is None:
            continue
        fired[attempt.solved].append(at + 1)
        after += sum(step.price for step in attempt.steps[at:])
    both = fired[True] + fired[False]
    return dict(
        input_tokens=tokens,
        failed_attempts=len(fired[False]),
        solved_attempts=len(fired[True]),
        median_request=round(statistics.median(both)) if both else None,
        spend_after_share=_share(after, total),
    )


def joint(
    modified: Sequence[sr.Attempt], parent: Sequence[sr.Attempt]
) -> dict[str, Any]:
    """Requests on the problems both configurations solve in every draw."""
    by_theorem: dict[str, list[list[sr.Attempt]]] = {}
    for index, attempts in enumerate((modified, parent)):
        for attempt in attempts:
            by_theorem.setdefault(attempt.theorem, [[], []])[index].append(
                attempt
            )
    fewer = more = same = 0
    total = [0, 0]
    for pair in by_theorem.values():
        if not all(pair) or not all(a.solved for side in pair for a in side):
            continue
        counts = [sum(len(a.steps) for a in side) for side in pair]
        total[0] += counts[0]
        total[1] += counts[1]
        fewer += counts[0] < counts[1]
        more += counts[0] > counts[1]
        same += counts[0] == counts[1]
    return dict(
        problems=fewer + more + same,
        fewer_requests=fewer,
        more_requests=more,
        equal=same,
        requests=total[0],
        requests_parent=total[1],
    )


def analyse(
    attempts: Mapping[str, Sequence[sr.Attempt]],
) -> dict[str, Any]:
    result: dict[str, Any] = dict(
        source=str(sr.CELLS.relative_to(OBSOLETE_ROOT)),
        missing_tactics=list(MISSING_TACTICS),
        configurations={},
        against_parent=[],
    )
    staged = {
        arm: {stage: [a for a in rows if a.stage == stage] for stage in STAGES}
        for arm, rows in attempts.items()
    }
    for arm, by_stage in staged.items():
        result["configurations"][arm] = {
            stage: facts(rows) for stage, rows in by_stage.items() if rows
        }
    for arm, by_stage in staged.items():
        parent = arm_names.parent(arm)
        if parent is None or parent not in staged:
            continue
        for stage, rows in by_stage.items():
            if rows and staged[parent][stage]:
                result["against_parent"].append(
                    dict(
                        configuration=arm,
                        parent=parent,
                        stage=stage,
                        **joint(rows, staged[parent][stage]),
                    )
                )
    return result


ROWS: tuple[tuple[str, str], ...] = (
    ("Proofs", "solved"),
    ("Proofs finished by the checker", "proofs_finished_by_checker"),
    ("Proofs the model wrote after a hint", "proofs_written_after_hint"),
    ("Requests per solved attempt", "requests_per_solved"),
    ("Requests per failed attempt", "requests_per_failed"),
    ("Cost per solved attempt (thousandths of $)", "cost_per_solved"),
    ("Cost per failed attempt (thousandths of $)", "cost_per_failed"),
    ("Share of requests that are tool rounds", "tool_round_share"),
    ("Share of proposals repeating the previous one", "repeated_share"),
    ("Same share, failed attempts only", "repeated_share_in_failed"),
    ("Proofs sent with a tool call, never checked", "unchecked_proofs"),
    ("Checks that crashed the prover", "crashed_checks"),
    ("Attempts that submit `admit`", "attempts_giving_up"),
    ("Attempts using a missing tactic", "attempts_with_missing_tactics"),
    (
        "First proposals using a missing tactic",
        "first_proposals_with_missing_tactics",
    ),
    ("First proposals accepted", "first_proposals_accepted"),
    (
        "Attempts with a request above 50k input tokens",
        "attempts_with_large_input",
    ),
)


def render(result: Mapping[str, Any]) -> str:
    configurations = result["configurations"]
    parts = [
        "# Facts read from the recorded conversations",
        "",
        f"Source: `{result['source']}`, paid runs at the original allowance; "
        "80 attempts per configuration and stage (40 problems, two draws). "
        + arm_names.legend(configurations),
        "",
        "Missing tactics counted: "
        + ", ".join(f"`{t}`" for t in result["missing_tactics"])
        + ".",
        "",
    ]
    for stage in STAGES:
        arms = [a for a in configurations if stage in configurations[a]]
        cells = {a: configurations[a][stage] for a in arms}
        closing = sorted(
            {t for a in arms for t in cells[a]["closing_tactics"]},
            key=lambda t: (
                -sum(cells[a]["closing_tactics"].get(t, 0) for a in arms),
                t,
            ),
        )
        parts += [
            f"## {stage}X",
            "",
            table(
                ("Quantity", *arms),
                [
                    (label, *(cells[a][key] for a in arms))
                    for label, key in ROWS
                ],
            ),
            "",
            "Proofs found within a number of requests, per draw of 40:",
            "",
            table(
                ("Configuration", "Draw", *(str(n) for n in REQUEST_MARKS)),
                [
                    (arm, row["draw"], *(row[str(n)] for n in REQUEST_MARKS))
                    for arm in arms
                    for row in cells[arm]["solved_within"]
                ],
            ),
            "",
            "Tactics with which the checker finished proofs (proofs in "
            "which it used the tactic on at least one goal):",
            "",
            table(
                ("Tactic", *arms),
                [
                    (
                        f"`{t}`",
                        *(cells[a]["closing_tactics"].get(t, 0) for a in arms),
                    )
                    for t in closing
                ],
            ),
            "",
            "Median input tokens of the n-th request (attempts that reach "
            "it in parentheses):",
            "",
            table(
                ("Configuration", *(str(n) for n in GROWTH_MARKS)),
                [
                    (
                        arm,
                        *(
                            f"{g['median_input_tokens']} ({g['attempts']})"
                            for g in cells[arm]["input_by_request"]
                        ),
                    )
                    for arm in arms
                ],
            ),
            "",
            f"Where a reset would fire (from request {RESET_FROM}, at a "
            "given size of the request):",
            "",
            table(
                (
                    "Configuration",
                    "Input tokens",
                    "Failed attempts",
                    "Solved attempts",
                    "Median request",
                    "Share of spend after it",
                ),
                [
                    (
                        arm,
                        r["input_tokens"],
                        r["failed_attempts"],
                        r["solved_attempts"],
                        r["median_request"],
                        r["spend_after_share"],
                    )
                    for arm in arms
                    for r in cells[arm]["reset_trigger"]
                ],
            ),
            "",
        ]
    if result["against_parent"]:
        parts += [
            "## Requests on problems that a configuration and its parent "
            "both solve in every draw",
            "",
            table(
                (
                    "Configuration",
                    "Parent",
                    "Stage",
                    "Problems",
                    "Fewer requests",
                    "More",
                    "Equal",
                    "Requests",
                    "Requests of the parent",
                ),
                [
                    (
                        j["configuration"],
                        j["parent"],
                        j["stage"] + "X",
                        j["problems"],
                        j["fewer_requests"],
                        j["more_requests"],
                        j["equal"],
                        j["requests"],
                        j["requests_parent"],
                    )
                    for j in result["against_parent"]
                ],
            ),
            "",
        ]
    return "\n".join(parts)


def load(workers: int = 8) -> dict[str, list[sr.Attempt]]:
    return {arm: sr.load_attempts(arm, workers=workers) for arm in ARMS}


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Countable facts about recorded attempts."
    )
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    result = analyse(load(args.workers))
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
