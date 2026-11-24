"""
Sequences of configurations, scored exactly on a recorded matrix.

Why this exists: the advisor's ensembling experiment (E2 of
`docs/experiment_plan.md`) asks which sequence of models is cheapest at
the baseline's coverage. A *sequence* is a list of *stages*, each a
configuration and a limit in requests. A problem goes to the first stage;
if that stage has no proof within its limit, its work is discarded and
the next stage starts afresh. The question can be answered from a matrix
of recorded attempts (`tools/analysis/matrix.py`) with no model call.

Why the score is exact and not a model of the run:

- A stage with a limit of r requests is a recorded attempt cut after r
  requests (`Cell.cut`): the conversation up to the cut is the recorded
  one. This holds only if the stage's prompt announces the same number of
  turns as the recorded attempt did, so a real run of a sequence must keep
  that number in every stage.
- Stages start afresh, so given the problem their outcomes are
  independent draws. The expected cost and proof rate of a sequence on a
  problem are therefore averages over every way of giving its stages
  recorded draws, with two stages of the same configuration never sharing
  a draw (`expected`). That is why a configuration can appear in a
  sequence at most as often as it has draws.

Why the choice is cross-fitted: the candidates number in the thousands,
and the best of thousands on a set of problems looks better on that set
than it is. The problems are split in two halves by category; a sequence
is chosen on one half and scored on the other, then the halves swap, and
only scores from the half that did not choose are reported (`cross_fit`).

The choice rule is fixed here, before any run: the cheapest candidate
whose proof rate on the choosing half is at most `MARGIN` below the
reference configuration alone at the full limit.

Limits. Two draws per cell make the per-problem figures coarse. The
score says nothing about a sequence that passes information from one
stage to the next. Stage limits are counts of requests; a stage ended by
a stop rule needs the recorded steps, which the matrix does not hold.

No model call, no prover call.

Usage:
    python -m tools.analysis.cascade --matrix matrix.csv \\
        --reference luna --order nano luna terra --panel benchmarks/trainX.txt
"""

# pyright: strict

import argparse
import itertools
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.analysis.matrix import Matrix, read_csv
from tools.analysis.noise_floor import table
from tools.analysis.paired_evaluation import sign_flip_p

CUTOFFS = (8, 16, 32)
"""Stage limits tried, in requests."""
MAX_STAGES = 3
MARGIN = 0.025
"""Proof rate a chosen sequence may lose against the reference on the
choosing half: 2.5 points, one proof in 40."""


@dataclass(frozen=True)
class Stage:
    configuration: str
    cutoff: int

    def __str__(self) -> str:
        return f"{self.configuration}@{self.cutoff}"


Plan = tuple[Stage, ...]
"""A sequence of stages. Named `Plan` because `Sequence` is taken."""


def name(plan: Plan) -> str:
    return " > ".join(str(s) for s in plan)


@dataclass(frozen=True)
class Expected:
    """Averages for one sequence on one problem."""

    cost: float
    proved: float
    requests: float


def expected(matrix: Matrix, plan: Plan, problem: str) -> Expected:
    """Exact expectation over the assignments of recorded draws to stages.

    Raises if a configuration has fewer draws on the problem than the
    sequence has stages of it: a missing cell earns no score.
    """
    cuts = [
        [
            cell.cut(stage.cutoff)
            for cell in matrix.draws(stage.configuration, problem)
        ]
        for stage in plan
    ]
    uses: dict[str, int] = defaultdict(int)
    for stage in plan:
        uses[stage.configuration] += 1
    for stage, options in zip(plan, cuts):
        if len(options) < uses[stage.configuration]:
            raise ValueError(
                f"{problem}: {len(options)} draws of {stage.configuration} "
                f"for {uses[stage.configuration]} stages"
            )
    cost = proved = requests = 0.0
    count = 0
    for draws in itertools.product(*(range(len(c)) for c in cuts)):
        taken: set[tuple[str, int]] = set()
        distinct = True
        for stage, draw in zip(plan, draws):
            if (stage.configuration, draw) in taken:
                distinct = False
                break
            taken.add((stage.configuration, draw))
        if not distinct:
            continue
        count += 1
        for options, draw in zip(cuts, draws):
            cut = options[draw]
            cost += cut.cost
            requests += cut.requests
            if cut.solved:
                proved += 1
                break
    return Expected(cost / count, proved / count, requests / count)


@dataclass(frozen=True)
class Score:
    """A sequence on a list of problems: means per problem."""

    plan: Plan
    problems: int
    cost: float
    proved: float
    requests: float

    def as_dict(self) -> dict[str, Any]:
        return dict(
            sequence=name(self.plan),
            problems=self.problems,
            cost_per_problem=round(self.cost, 6),
            proof_rate=round(self.proved, 4),
            requests_per_problem=round(self.requests, 2),
        )


def score(matrix: Matrix, plan: Plan, problems: Sequence[str]) -> Score:
    if not problems:
        raise ValueError("no problems")
    rows = [expected(matrix, plan, p) for p in problems]
    n = len(rows)
    return Score(
        plan,
        n,
        sum(r.cost for r in rows) / n,
        sum(r.proved for r in rows) / n,
        sum(r.requests for r in rows) / n,
    )


def candidates(
    prices: Mapping[str, float],
    draws: Mapping[str, int],
    cutoffs: Sequence[int] = CUTOFFS,
    max_stages: int = MAX_STAGES,
) -> list[Plan]:
    """Every sequence of at most `max_stages` stages in non-decreasing
    price, each stage with one of `cutoffs`.

    `prices` gives each configuration's list price (any one figure, such
    as dollars per million input tokens): cheaper stages come first, and
    configurations of equal price may come in either order. `draws` is the
    number of draws each configuration has on every problem; it bounds how
    often a configuration may repeat.
    """
    plans: list[Plan] = []
    for length in range(1, max_stages + 1):
        for configurations in itertools.product(sorted(prices), repeat=length):
            if any(
                prices[a] > prices[b]
                for a, b in zip(configurations, configurations[1:])
            ):
                continue
            if any(
                configurations.count(c) > draws[c] for c in set(configurations)
            ):
                continue
            for limits in itertools.product(cutoffs, repeat=length):
                plans.append(
                    tuple(Stage(c, r) for c, r in zip(configurations, limits))
                )
    return plans


def choose(
    matrix: Matrix,
    plans: Sequence[Plan],
    problems: Sequence[str],
    reference: Plan,
    margin: float = MARGIN,
) -> Score:
    """The cheapest candidate that keeps the reference's proof rate within
    `margin` on `problems`. Ties go to fewer stages, then to the name, so
    the choice does not depend on the order of the candidates."""
    floor = score(matrix, reference, problems).proved - margin
    kept = [
        s
        for s in (score(matrix, plan, problems) for plan in plans)
        if s.proved >= floor - 1e-12
    ]
    if not kept:
        raise ValueError("no candidate keeps the reference's proof rate")
    return min(kept, key=lambda s: (s.cost, len(s.plan), name(s.plan)))


def halves(
    problems: Sequence[str], category: Mapping[str, str]
) -> tuple[list[str], list[str]]:
    """Two halves with the same mix of categories. Deterministic: within a
    category problems alternate in name order, and the category that would
    unbalance the halves starts on the smaller one."""
    first: list[str] = []
    second: list[str] = []
    groups: dict[str, list[str]] = defaultdict(list)
    for problem in sorted(problems):
        groups[category[problem]].append(problem)
    for group in sorted(groups):
        a, b = (
            (first, second) if len(first) <= len(second) else (second, first)
        )
        for i, problem in enumerate(groups[group]):
            (a if i % 2 == 0 else b).append(problem)
    return sorted(first), sorted(second)


def best_single(
    matrix: Matrix,
    configurations: Sequence[str],
    problems: Sequence[str],
    cutoff: int,
) -> Score:
    """The single configuration at the full limit with the most proofs,
    the cheaper one on a tie."""
    scores = [
        score(matrix, (Stage(c, cutoff),), problems) for c in configurations
    ]
    return min(scores, key=lambda s: (-s.proved, s.cost, name(s.plan)))


def oracle(
    matrix: Matrix,
    configurations: Sequence[str],
    problems: Sequence[str],
    cutoff: int,
) -> dict[str, float]:
    """For each problem, the single configuration most likely to prove
    it, the cheaper one on a tie. No rule that sees only the problem's
    name can do this; it bounds what choosing one configuration per
    problem could reach."""
    cost = proved = 0.0
    for problem in problems:
        best = min(
            (
                expected(matrix, (Stage(c, cutoff),), problem)
                for c in configurations
            ),
            key=lambda e: (-e.proved, e.cost),
        )
        cost += best.cost
        proved += best.proved
    n = len(problems)
    return dict(cost_per_problem=cost / n, proof_rate=proved / n)


def cross_fit(
    matrix: Matrix,
    plans: Sequence[Plan],
    reference: Plan,
    category: Mapping[str, str],
    margin: float = MARGIN,
) -> dict[str, Any]:
    """Choose on each half, score on the other, and compare the chosen
    sequences with the reference on the problems that did not choose them.

    The paired differences are per problem (expected cost and expected
    proof rate of the chosen sequence minus the reference's); the test is
    a two-sided sign-flip over problems.
    """
    problems = matrix.problems()
    first, second = halves(problems, category)
    folds: list[dict[str, Any]] = []
    cost_differences: list[float] = []
    proof_differences: list[float] = []
    held_cost = held_proved = reference_cost = reference_proved = 0.0
    for fit, held in ((first, second), (second, first)):
        chosen = choose(matrix, plans, fit, reference, margin)
        on_held = score(matrix, chosen.plan, held)
        folds.append(
            dict(
                chosen=name(chosen.plan),
                fit=chosen.as_dict(),
                held_out=on_held.as_dict(),
                reference_fit=score(matrix, reference, fit).as_dict(),
                reference_held_out=score(matrix, reference, held).as_dict(),
            )
        )
        for problem in held:
            new = expected(matrix, chosen.plan, problem)
            old = expected(matrix, reference, problem)
            cost_differences.append(new.cost - old.cost)
            proof_differences.append(new.proved - old.proved)
            held_cost += new.cost
            held_proved += new.proved
            reference_cost += old.cost
            reference_proved += old.proved
    n = len(problems)
    return dict(
        problems=n,
        candidates=len(plans),
        reference=name(reference),
        margin=margin,
        folds=folds,
        held_out=dict(
            cost_per_problem=held_cost / n,
            proof_rate=held_proved / n,
            reference_cost_per_problem=reference_cost / n,
            reference_proof_rate=reference_proved / n,
            cost_change=(held_cost - reference_cost) / reference_cost
            if reference_cost
            else None,
            proof_rate_change=(held_proved - reference_proved) / n,
            cost_p=sign_flip_p(cost_differences),
            proof_p=sign_flip_p(proof_differences),
        ),
    )


def report(
    matrix: Matrix,
    prices: Mapping[str, float],
    reference: str,
    category: Mapping[str, str],
    cutoffs: Sequence[int] = CUTOFFS,
    max_stages: int = MAX_STAGES,
    margin: float = MARGIN,
) -> dict[str, Any]:
    """Everything E2 reads offline: the cross-fitted choice and the three
    references (best single configuration, plain restart of the reference,
    best choice per problem)."""
    problems = matrix.problems()
    configurations = sorted(prices)
    unknown = set(configurations) - set(matrix.configurations())
    if unknown:
        raise ValueError(
            f"configurations not in the matrix: {sorted(unknown)}"
        )
    draws = {
        c: min(len(matrix.draws(c, p)) for p in problems)
        for c in configurations
    }
    if min(draws.values()) < 1:
        raise ValueError("a configuration has a problem without any draw")
    full = max(cutoffs)
    alone: Plan = (Stage(reference, full),)
    plans = candidates(prices, draws, cutoffs, max_stages)
    result = cross_fit(matrix, plans, alone, category, margin)
    result["draws"] = draws
    result["singles"] = [
        score(matrix, (Stage(c, full),), problems).as_dict()
        for c in configurations
    ]
    result["best_single"] = best_single(
        matrix, configurations, problems, full
    ).as_dict()
    result["restart"] = (
        score(
            matrix, (Stage(reference, full), Stage(reference, full)), problems
        ).as_dict()
        if draws[reference] >= 2
        else None
    )
    result["oracle"] = oracle(matrix, configurations, problems, full)
    return result


def render(result: Mapping[str, Any]) -> str:
    held = result["held_out"]

    def money(x: float) -> str:
        return f"{x:.4f}"

    def rate(x: float) -> str:
        return f"{x:.1%}"

    lines = [
        "# Sequences of configurations, scored on the recorded matrix",
        "",
        f"{result['problems']} problems, {result['candidates']} candidate "
        f"sequences. Reference: `{result['reference']}`. A candidate may "
        f"lose at most {result['margin']:.1%} of proof rate on the half "
        "that chooses it.",
        "",
        "## Chosen on one half, scored on the other",
        "",
        table(
            [
                "Chosen sequence",
                "Cost per problem, choosing half ($)",
                "Proof rate, choosing half",
                "Cost per problem, other half ($)",
                "Proof rate, other half",
                "Reference on the other half ($, rate)",
            ],
            [
                [
                    f"`{fold['chosen']}`",
                    money(fold["fit"]["cost_per_problem"]),
                    rate(fold["fit"]["proof_rate"]),
                    money(fold["held_out"]["cost_per_problem"]),
                    rate(fold["held_out"]["proof_rate"]),
                    f"{money(fold['reference_held_out']['cost_per_problem'])}, "
                    f"{rate(fold['reference_held_out']['proof_rate'])}",
                ]
                for fold in result["folds"]
            ],
        ),
        "",
        "Both halves together, each problem scored by the sequence it did "
        "not help choose:",
        "",
        table(
            ["", "Cost per problem ($)", "Proof rate"],
            [
                [
                    "Chosen sequences",
                    money(held["cost_per_problem"]),
                    rate(held["proof_rate"]),
                ],
                [
                    "Reference",
                    money(held["reference_cost_per_problem"]),
                    rate(held["reference_proof_rate"]),
                ],
                [
                    "Change",
                    ""
                    if held["cost_change"] is None
                    else f"{held['cost_change']:+.1%} (p = {held['cost_p']:.2f})",
                    f"{held['proof_rate_change']:+.1%} (p = {held['proof_p']:.2f})",
                ],
            ],
        ),
        "",
        "## References, all problems",
        "",
        table(
            ["", "Cost per problem ($)", "Proof rate"],
            [
                *(
                    [
                        f"`{s['sequence']}` alone",
                        money(s["cost_per_problem"]),
                        rate(s["proof_rate"]),
                    ]
                    for s in result["singles"]
                ),
                *(
                    [
                        [
                            f"Restart: `{result['restart']['sequence']}`",
                            money(result["restart"]["cost_per_problem"]),
                            rate(result["restart"]["proof_rate"]),
                        ]
                    ]
                    if result["restart"]
                    else []
                ),
                [
                    "Best single configuration per problem (bound)",
                    money(result["oracle"]["cost_per_problem"]),
                    rate(result["oracle"]["proof_rate"]),
                ],
            ],
        ),
        "",
    ]
    return "\n".join(lines)


def read_categories(lists: Sequence[Path]) -> dict[str, str]:
    """Problem name to category, from partition lists of statement paths
    (`miniF2F/<split>/<category...>/<name>.v`)."""
    category: dict[str, str] = {}
    for path in lists:
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = Path(line).parts
            category[Path(line).stem] = "/".join(parts[2:-1])
    return category


def _price(text: str) -> tuple[str, float]:
    configuration, _, price = text.rpartition("=")
    if not configuration:
        raise argparse.ArgumentTypeError("expected CONFIGURATION=PRICE")
    return configuration, float(price)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, required=True)
    parser.add_argument("--reference", required=True)
    parser.add_argument(
        "--price",
        type=_price,
        nargs="+",
        required=True,
        metavar="CONFIGURATION=PRICE",
        help="list price of each configuration to include; sets the order",
    )
    parser.add_argument(
        "--panel",
        type=Path,
        nargs="+",
        required=True,
        help="partition lists, for the categories of the problems",
    )
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    matrix = read_csv(args.matrix)
    category = read_categories(args.panel)
    result = report(
        matrix.restrict(category), dict(args.price), args.reference, category
    )
    text = render(result)
    if args.markdown:
        args.markdown.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
