"""
The matrix of the ensembling experiment: one row per configuration,
problem and draw.

Why this exists: the experiment plan (`docs/experiment_plan.md`, E1) runs
several models on the same problems and asks which sequence of models is
cheapest (E2, `tools/analysis/cascade.py`). Both questions need the same
record of every attempt: was the problem solved, and what did each
request cost. A row here keeps the price of every billed request in
issue order, because a sequence cuts an attempt after some requests and
the cost up to the cut has to be exact.

Words: a *configuration* is a program, a model and its settings; a
*draw* is one attempt of a configuration on a problem (draws differ
because the provider samples afresh); a *cell* is one configuration,
problem and draw.

What a cell counts as: it is a proof only if the run reported one, no
platform failure was recorded and the independent re-check did not
reject it (`Cell.proved`). A platform failure stays in the matrix as an
unsolved cell with whatever it cost.

Sources: the audit's recorded attempts (`from_attempts`, used to try the
tools on existing data at no cost) and a CSV written by this module
(`read_csv`). No model call, no prover call.

Usage:
    python -m tools.analysis.matrix --audit B0 A0 --csv out.csv
    python -m tools.analysis.matrix --read out.csv --markdown out.md
"""

# pyright: strict

import argparse
import csv
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import tools.analysis.stop_rule_replay as sr
from tools.analysis.noise_floor import table

Key = tuple[str, str, int]
"""`(configuration, problem, draw)`."""

FIELDS: tuple[str, ...] = (
    "configuration",
    "model",
    "problem",
    "draw",
    "solved",
    "verified",
    "platform_failed",
    "requests",
    "input_tokens",
    "output_tokens",
    "cost",
    "tariff_cost",
    "wall_seconds",
    "prices",
)
"""Columns of the CSV. `prices` holds the per-request prices joined by
`;`, with `repr` precision so that a file read back is the same matrix."""


@dataclass(frozen=True)
class Cut:
    """An attempt stopped after at most some number of requests."""

    solved: bool
    cost: float
    requests: int


@dataclass(frozen=True)
class Cell:
    configuration: str
    problem: str
    draw: int
    solved: bool
    """The run reported a proof."""
    prices: tuple[float, ...]
    """Recorded price of each billed request, in issue order."""
    platform_failed: bool = False
    verified: bool | None = None
    """Verdict of the independent re-check; `None` when it was not run."""
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    tariff_cost: float | None = None
    """Cost under the reporting tariff (cache writes, long context), when
    it was computed. `cost` is what the run itself recorded."""
    wall_seconds: float | None = None

    @property
    def key(self) -> Key:
        return (self.configuration, self.problem, self.draw)

    @property
    def requests(self) -> int:
        return len(self.prices)

    @property
    def cost(self) -> float:
        return sum(self.prices)

    @property
    def proved(self) -> bool:
        return (
            self.solved
            and not self.platform_failed
            and self.verified is not False
        )

    @property
    def certified(self) -> bool:
        """A proof that the independent re-check passed. `proved` also
        accepts a proof without a re-check, for the recorded attempts,
        which have none; a fresh run is read with this one."""
        return self.proved and self.verified is True

    def cut(self, requests: int) -> Cut:
        """The attempt as it would have ended under a limit of `requests`.

        The conversation up to the limit is the recorded one, so the cost
        is the sum of the recorded prices up to it. The proof arrives with
        the last recorded request, so the cut attempt is a proof only if
        the limit did not remove that request.
        """
        if requests < 0:
            raise ValueError("negative request limit")
        issued = min(requests, len(self.prices))
        return Cut(
            solved=self.proved and issued == len(self.prices),
            cost=sum(self.prices[:issued]),
            requests=issued,
        )


@dataclass(frozen=True)
class Matrix:
    cells: Mapping[Key, Cell]

    @staticmethod
    def of(cells: Iterable[Cell]) -> "Matrix":
        indexed: dict[Key, Cell] = {}
        for cell in cells:
            if cell.key in indexed:
                raise ValueError(f"duplicate cell {cell.key}")
            indexed[cell.key] = cell
        return Matrix(indexed)

    def configurations(self) -> list[str]:
        return sorted({k[0] for k in self.cells})

    def problems(self) -> list[str]:
        return sorted({k[1] for k in self.cells})

    def draws(self, configuration: str, problem: str) -> list[Cell]:
        """The cells of one configuration on one problem, by draw."""
        return sorted(
            (
                c
                for k, c in self.cells.items()
                if k[0] == configuration and k[1] == problem
            ),
            key=lambda c: c.draw,
        )

    def restrict(self, problems: Iterable[str]) -> "Matrix":
        keep = set(problems)
        return Matrix({k: c for k, c in self.cells.items() if k[1] in keep})

    def missing(
        self, problems: Sequence[str], draws: Mapping[str, int]
    ) -> list[Key]:
        """Cells a complete matrix would hold and this one lacks, for the
        registered number of draws per configuration. A verdict is refused
        on an incomplete matrix; this is the list to show instead."""
        return [
            (configuration, problem, draw)
            for configuration, count in sorted(draws.items())
            for problem in problems
            for draw in range(count)
            if (configuration, problem, draw) not in self.cells
        ]


#####
##### Sources
#####


def from_attempts(
    attempts: Iterable[sr.Attempt], configuration: str | None = None
) -> list[Cell]:
    """Cells of recorded audit attempts. The configuration is the
    attempt's arm unless one is given."""
    return [
        Cell(
            configuration=configuration or a.arm,
            problem=a.theorem,
            draw=a.seed,
            solved=a.solved,
            prices=tuple(s.price for s in a.steps),
            input_tokens=sum(s.input_tokens for s in a.steps),
            output_tokens=sum(s.output_tokens for s in a.steps),
        )
        for a in attempts
    ]


def from_audit(arms: Sequence[str], stages: Sequence[str]) -> Matrix:
    """The audit's paid attempts of `arms` on `stages` (`train`,
    `validation`), one configuration per arm."""
    cells: list[Cell] = []
    for arm in arms:
        cells += from_attempts(
            a for a in sr.load_attempts(arm) if a.stage in stages
        )
    return Matrix.of(cells)


def _flag(text: str) -> bool:
    if text not in ("True", "False"):
        raise ValueError(f"not a boolean: {text!r}")
    return text == "True"


def _optional_float(text: str) -> float | None:
    return None if text == "" else float(text)


def write_csv(matrix: Matrix, path: Path) -> None:
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        for key in sorted(matrix.cells):
            c = matrix.cells[key]
            writer.writerow(
                dict(
                    configuration=c.configuration,
                    model=c.model,
                    problem=c.problem,
                    draw=c.draw,
                    solved=c.solved,
                    verified="" if c.verified is None else c.verified,
                    platform_failed=c.platform_failed,
                    requests=c.requests,
                    input_tokens=c.input_tokens,
                    output_tokens=c.output_tokens,
                    cost=repr(c.cost),
                    tariff_cost=""
                    if c.tariff_cost is None
                    else repr(c.tariff_cost),
                    wall_seconds=""
                    if c.wall_seconds is None
                    else repr(c.wall_seconds),
                    prices=";".join(repr(p) for p in c.prices),
                )
            )


def read_csv(path: Path) -> Matrix:
    cells: list[Cell] = []
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            prices = tuple(
                float(p) for p in row["prices"].split(";") if p != ""
            )
            if len(prices) != int(row["requests"]):
                raise ValueError(
                    f"{row['configuration']}/{row['problem']}/{row['draw']}: "
                    f"{len(prices)} prices for {row['requests']} requests"
                )
            verified = row["verified"]
            cells.append(
                Cell(
                    configuration=row["configuration"],
                    problem=row["problem"],
                    draw=int(row["draw"]),
                    solved=_flag(row["solved"]),
                    prices=prices,
                    platform_failed=_flag(row["platform_failed"]),
                    verified=None if verified == "" else _flag(verified),
                    model=row["model"],
                    input_tokens=int(row["input_tokens"]),
                    output_tokens=int(row["output_tokens"]),
                    tariff_cost=_optional_float(row["tariff_cost"]),
                    wall_seconds=_optional_float(row["wall_seconds"]),
                )
            )
    return Matrix.of(cells)


#####
##### Reading a matrix
#####


def summary(matrix: Matrix) -> list[dict[str, Any]]:
    """Per configuration: attempts, proofs, cost of the whole panel, the
    share of that cost spent on attempts without a proof, requests and
    platform failures."""
    rows: list[dict[str, Any]] = []
    for configuration in matrix.configurations():
        cells = [c for k, c in matrix.cells.items() if k[0] == configuration]
        cost = sum(c.cost for c in cells)
        failures = sum(c.cost for c in cells if not c.proved)
        rows.append(
            dict(
                configuration=configuration,
                problems=len({c.problem for c in cells}),
                attempts=len(cells),
                proofs=sum(c.proved for c in cells),
                cost=round(cost, 4),
                cost_on_failures=round(failures / cost, 3) if cost else None,
                requests=sum(c.requests for c in cells),
                platform_failures=sum(c.platform_failed for c in cells),
                rejected_by_recheck=sum(
                    c.solved and c.verified is False for c in cells
                ),
            )
        )
    return rows


def solve_pattern(matrix: Matrix) -> dict[str, list[str]]:
    """Problems by which configurations ever prove them: `all` (every
    configuration, in every draw), `none` (no configuration, in no draw)
    and `some` (the rest, where configurations or draws differ)."""
    pattern: dict[str, list[str]] = dict(all=[], none=[], some=[])
    for problem in matrix.problems():
        cells = [c for k, c in matrix.cells.items() if k[1] == problem]
        proved = sum(c.proved for c in cells)
        name = (
            "all" if proved == len(cells) else "none" if not proved else "some"
        )
        pattern[name].append(problem)
    return pattern


def render(matrix: Matrix) -> str:
    rows = summary(matrix)
    pattern = solve_pattern(matrix)
    lines = [
        "# Matrix of configurations by problems",
        "",
        table(
            [
                "Configuration",
                "Problems",
                "Attempts",
                "Proofs",
                "Cost ($)",
                "Spent on failures",
                "Requests",
                "Platform failures",
            ],
            [
                [
                    r["configuration"],
                    r["problems"],
                    r["attempts"],
                    r["proofs"],
                    r["cost"],
                    ""
                    if r["cost_on_failures"] is None
                    else f"{r['cost_on_failures']:.0%}",
                    r["requests"],
                    r["platform_failures"],
                ]
                for r in rows
            ],
        ),
        "",
        f"Problems proved in every attempt: {len(pattern['all'])}. "
        f"In none: {len(pattern['none'])}. "
        f"In some: {len(pattern['some'])}.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--audit",
        nargs="+",
        metavar="ARM",
        help="build the matrix from the audit's recorded attempts",
    )
    source.add_argument("--read", type=Path, help="read a matrix CSV")
    parser.add_argument("--stages", nargs="+", default=["train", "validation"])
    parser.add_argument("--csv", type=Path, help="write the matrix here")
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    matrix = (
        read_csv(args.read)
        if args.read
        else from_audit(args.audit, args.stages)
    )
    if args.csv:
        write_csv(matrix, args.csv)
    text = render(matrix)
    if args.markdown:
        args.markdown.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
