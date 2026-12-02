"""
The log of Ladon v3, and the step curve read from it.

`ladon/v3/log.tsv` has one line per reading the judge gave: every gate,
every look, every outcome, in the order they happened. The judge's
command writes the lines (`python -m ladon.v3 verdict`, `gate`); nobody
edits them. A null, a harmful change and a candidate whose mechanism
never acted are lines like any other: what was tried and showed nothing
is part of the result.

It plays the part of `results.tsv` in Karpathy's autoresearch, with two
differences that follow from our noise: a line carries an interval and
an outcome word instead of one number, and no line moves the baseline.

`curve` is the step curve the advisors asked for: the candidates in the
order they were first judged, each with its latest figure at the
furthest step it reached, and the best saving so far among the
candidates that left Ladon.
"""

# pyright: strict

import csv
from collections.abc import Sequence
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone

from ladon.v3 import verdict as vd
from runtime.paths import OMPHALOS_ROOT

LOG = OMPHALOS_ROOT / "ladon/v3/log.tsv"

ORDER = ("G0", "G1", "I1", "I2", "I3")
"""Steps, from the first an idea passes to the last."""


@dataclass(frozen=True)
class Line:
    when: str
    candidate: str
    step: str
    model: str
    comparison: str
    """Name of the registration."""
    look: int
    """Look number, from 1; 0 for a gate without looks."""
    draws: int
    problems: int
    relative: str
    """Cost of the treatment over the control's, minus one."""
    low: str
    high: str
    p_cost: str
    proofs_control: int
    proofs_treatment: int
    outcome: str
    follows: str
    note: str = ""


COLUMNS = tuple(f.name for f in fields(Line))


def line(
    candidate: str,
    step: str,
    model: str,
    registration: vd.Registration,
    reading: vd.Reading,
    note: str = "",
) -> Line:
    return Line(
        when=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        candidate=candidate,
        step=step,
        model=model,
        comparison=registration.name,
        look=registration.looks.index(reading.draws) + 1
        if reading.draws in registration.looks
        else 0,
        draws=reading.draws,
        problems=reading.problems,
        relative=f"{reading.relative:+.4f}",
        low=f"{reading.interval[0]:+.4f}",
        high=f"{reading.interval[1]:+.4f}",
        p_cost=f"{reading.p_cost:.4f}",
        proofs_control=reading.proofs_control,
        proofs_treatment=reading.proofs_treatment,
        outcome=reading.outcome,
        follows=reading.follows,
        note=note,
    )


def gate_line(candidate: str, model: str, passed: bool, note: str) -> Line:
    """The line of gate G0 when it gives no reading: a candidate it
    stopped, or one that changes the conversation and passed."""
    return Line(
        when=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        candidate=candidate,
        step="G0",
        model=model,
        comparison="",
        look=0,
        draws=0,
        problems=0,
        relative="",
        low="",
        high="",
        p_cost="",
        proofs_control=0,
        proofs_treatment=0,
        outcome="passed G0" if passed else "stopped at G0",
        follows="screen (G1)" if passed else "closed",
        note=note,
    )


def append(entry: Line) -> None:
    """Add a line. The same reading logged twice is kept once."""
    known = read()
    same = [
        e
        for e in known
        if (e.comparison, e.look, e.candidate, e.step, e.outcome)
        == (
            entry.comparison,
            entry.look,
            entry.candidate,
            entry.step,
            entry.outcome,
        )
        and (e.relative, e.low, e.high)
        == (entry.relative, entry.low, entry.high)
    ]
    if same:
        return
    new = not LOG.exists()
    with LOG.open("a", newline="") as stream:
        writer = csv.DictWriter(stream, COLUMNS, delimiter="\t")
        if new:
            writer.writeheader()
        writer.writerow(asdict(entry))


def read() -> list[Line]:
    if not LOG.exists():
        return []
    with LOG.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    return [
        Line(
            when=row["when"],
            candidate=row["candidate"],
            step=row["step"],
            model=row["model"],
            comparison=row["comparison"],
            look=int(row["look"]),
            draws=int(row["draws"]),
            problems=int(row["problems"]),
            relative=row["relative"],
            low=row["low"],
            high=row["high"],
            p_cost=row["p_cost"],
            proofs_control=int(row["proofs_control"]),
            proofs_treatment=int(row["proofs_treatment"]),
            outcome=row["outcome"],
            follows=row["follows"],
            note=row["note"],
        )
        for row in rows
    ]


LEFT = ("leaves Ladon", "leaves Ladon as promising")


def latest(lines: Sequence[Line], candidate: str) -> Line:
    """The latest line of a candidate at the furthest step it reached."""
    own = [e for e in lines if e.candidate == candidate]
    if not own:
        raise ValueError(f"No line for {candidate}")
    furthest = max(ORDER.index(e.step) for e in own)
    return [e for e in own if ORDER.index(e.step) == furthest][-1]


def curve(lines: Sequence[Line]) -> str:
    """The step curve as a table: one row per candidate, in the order
    they were first judged."""
    order: list[str] = []
    for entry in lines:
        if entry.candidate not in order:
            order.append(entry.candidate)
    rows = [
        "| # | Candidate | Furthest step | Cost against the baseline | "
        "Interval | Outcome | Best saving so far |",
        "|---|---|---|---|---|---|---|",
    ]
    best: float | None = None
    for number, candidate in enumerate(order, 1):
        last = latest(lines, candidate)
        screened = [
            e
            for e in lines
            if e.candidate == candidate
            and e.step == "G1"
            and e.follows in LEFT
        ]
        if screened and screened[-1].relative:
            saving = float(screened[-1].relative)
            best = saving if best is None else min(best, saving)
        rows.append(
            "| "
            + " | ".join(
                [
                    str(number),
                    candidate,
                    f"{last.step}, {last.model}",
                    _share(last.relative),
                    f"{_share(last.low)} to {_share(last.high)}"
                    if last.low
                    else "-",
                    last.outcome,
                    _share(f"{best:+.4f}") if best is not None else "-",
                ]
            )
            + " |"
        )
    if len(rows) == 2:
        return "No candidate has been judged yet."
    return "\n".join(rows) + (
        "\n\nBest saving so far: the largest saving, on the screen, among "
        "the candidates that left Ladon up to that row. A screen figure is "
        "not a result; the independent test (I1) follows."
    )


def _share(text: str) -> str:
    return f"{float(text):+.1%}" if text else "-"
