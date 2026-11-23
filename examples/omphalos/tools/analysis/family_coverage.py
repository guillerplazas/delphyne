"""
Does the training set contain what the validation failures need?

A playbook can only pass on what its training attempts exhibited. Reading
the failed baseline attempts showed that many of them stall on the library
of one mathematical family (finite sets, floors, complex numbers, primes,
casts between reals and naturals) while the proof idea is known. This
module asks, per family, how many training problems use that library and
how many of those the agent solves: a family with no solved training
problem is one where no learner had a working proof to learn from. Counts
are given for the baseline and for the agent with automatic completion;
the playbooks studied here were learned on top of the latter.

Families are read off the formal statement by the library names it
mentions (comments removed). A problem can belong to several. This is a
proxy chosen by the coding assistant (2026-11-17): it says which library a
statement touches, not what its proof needs.

Reads statements of trainX, validationX and the adaptation pool only
(`benchmarks/{trainX,validationX,adapt_pool}.txt`); outcomes are the
audit's panels of the two agents without a playbook (B0, A0). No model
call, no prover call.

Usage:
    python -m tools.analysis.family_coverage
    python -m tools.analysis.family_coverage --markdown out.md --json out.json
"""

from runtime.paths import OMPHALOS_ROOT

# pyright: strict

import argparse
import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.noise_floor as noise_floor  # noqa: E402

LISTS = {
    "train": OMPHALOS_ROOT / "benchmarks/trainX.txt",
    "validation": OMPHALOS_ROOT / "benchmarks/validationX.txt",
    "pool": OMPHALOS_ROOT / "benchmarks/adapt_pool.txt",
}
AGENTS = (arm_names.BASELINE, arm_names.COMPLETION)
SUBJECT = arm_names.COMPLETION
"""The agent whose validation failures are listed: the one the playbooks
were added to."""

FAMILIES: dict[str, str] = {
    "finite sets": r"\b(Ensemble|Same_set|cardinal|Finite|Singleton)\b",
    "floor": r"\b(Int_part|frac_part|up)\b",
    "complex numbers": r"\b(C|Cmod|RtoC|Ci|Cplx)\b",
    "lists": r"\b(NoDup|list|fold_left|fold_right|In|map)\b",
    "primes": r"\bprime\b",
    "divisibility and mod": r"\b(mod|gcd|lcm|divide)\b|\(\s*\w+\s*\|\s*\w+\s*\)",
    "real powers and logs": r"\b(Rpower|ln|exp|Rlog)\b",
    "square roots": r"\bsqrt\b",
    "trigonometry": r"\b(sin|cos|tan|PI)\b",
    "finite sums": r"\b(sum_f_R0|sum_f|sum_n|big_sum|prod_f_R0)\b",
    "factorial": r"\bfact\b",
    "real-integer casts": r"\b(INR|IZR|Int_part)\b|Z\.of_nat|Z\.to_nat",
}
_PATTERNS = {name: re.compile(p) for name, p in FAMILIES.items()}
_COMMENT = re.compile(r"\(\*.*?\*\)", re.DOTALL)


def families_of(statement: str) -> list[str]:
    body = _COMMENT.sub(" ", statement)
    body = "\n".join(
        line for line in body.splitlines() if not line.startswith("Require")
    )
    return [name for name, p in _PATTERNS.items() if p.search(body)]


def read_list(path: Path) -> dict[str, Path]:
    """Theorem name -> statement file, for one partition list."""
    out: dict[str, Path] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out[Path(line).stem] = OMPHALOS_ROOT / line
    return out


def analyse(
    statements: Mapping[str, Mapping[str, str]],
    solved: Mapping[str, Mapping[str, Mapping[str, int]]],
) -> dict[str, Any]:
    """`statements[partition][theorem]` is the statement text;
    `solved[agent][stage][theorem]` that agent's solved draws out of two."""
    member = {
        part: {t: families_of(text) for t, text in items.items()}
        for part, items in statements.items()
    }
    rows: list[dict[str, Any]] = []
    for family in FAMILIES:
        row: dict[str, Any] = dict(family=family)
        for stage in ("train", "validation"):
            names = [t for t, fs in member[stage].items() if family in fs]
            row[stage] = len(names)
            row[stage + "_solved"] = {
                agent: sum(solved[agent][stage][t] > 0 for t in names)
                for agent in solved
            }
        row["pool"] = sum(family in fs for fs in member["pool"].values())
        rows.append(row)
    by_family = {r["family"]: r for r in rows}
    failures: list[dict[str, Any]] = []
    subject = SUBJECT if SUBJECT in solved else next(iter(solved))
    for theorem, count in sorted(solved[subject]["validation"].items()):
        if count == 2:
            continue
        fams = member["validation"][theorem]
        failures.append(
            dict(
                theorem=theorem,
                solved_of_2={
                    agent: solved[agent]["validation"][theorem]
                    for agent in solved
                },
                families=fams,
                solved_training_siblings={
                    f: by_family[f]["train_solved"][subject] for f in fams
                },
                pool_siblings={f: by_family[f]["pool"] for f in fams},
            )
        )
    return dict(
        agents=list(solved),
        subject=subject,
        partitions={part: len(items) for part, items in statements.items()},
        families=rows,
        validation_failures=failures,
    )


def load() -> tuple[
    dict[str, dict[str, str]], dict[str, dict[str, dict[str, int]]]
]:
    statements = {
        part: {t: f.read_text() for t, f in read_list(path).items()}
        for part, path in LISTS.items()
    }
    panels = noise_floor.load_panels()
    solved = {
        agent: {
            stage: {
                t: int(a.solved) + int(b.solved)
                for t, (a, b) in panels[(stage, agent)].items()
            }
            for stage in ("train", "validation")
        }
        for agent in AGENTS
    }
    for agent, stages in solved.items():
        for stage, counts in stages.items():
            assert set(counts) == set(statements[stage]), (
                f"{agent} {stage}: partition list and audit panel differ"
            )
    return statements, solved


def render(result: Mapping[str, Any]) -> str:
    parts = result["partitions"]
    agents: list[str] = result["agents"]
    subject: str = result["subject"]

    def solved(counts: Mapping[str, int]) -> str:
        return " / ".join(str(counts[a]) for a in agents)

    order = " / ".join(agents)
    return "\n".join(
        [
            "# Library families in training and validation problems",
            "",
            f"Problems: {parts['train']} trainX, {parts['validation']} "
            f"validationX, {parts['pool']} in the adaptation pool. A family "
            "is assigned when the formal statement names its library; a "
            "problem can have several. Solved means proved in at least one "
            "of two draws. " + arm_names.legend(agents),
            "",
            noise_floor.table(
                (
                    "Family",
                    "trainX problems",
                    f"solved by {order}",
                    "validationX problems",
                    f"solved by {order}",
                    "Adaptation pool",
                ),
                [
                    (
                        r["family"],
                        r["train"],
                        solved(r["train_solved"]),
                        r["validation"],
                        solved(r["validation_solved"]),
                        r["pool"],
                    )
                    for r in result["families"]
                ],
            ),
            "",
            f"## validationX problems the {arm_names.name(subject)} "
            "does not solve twice",
            "",
            f"Siblings are trainX problems of the same family that the "
            f"{arm_names.name(subject)} ({subject}) solves.",
            "",
            noise_floor.table(
                (
                    "Problem",
                    f"Solved of 2 by {order}",
                    "Families (solved trainX siblings; pool siblings)",
                ),
                [
                    (
                        f"`{f['theorem']}`",
                        solved(f["solved_of_2"]),
                        "; ".join(
                            f"{name} ({f['solved_training_siblings'][name]}; "
                            f"{f['pool_siblings'][name]})"
                            for name in f["families"]
                        )
                        or "none of the listed families",
                    )
                    for f in result["validation_failures"]
                ],
            ),
            "",
        ]
    )


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Library families in training and validation problems."
    )
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    result = analyse(*load())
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
