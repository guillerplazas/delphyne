"""
`ladon/KEPT.md`: the ideas that left Ladon, written from the log.

Why the page exists. After September nobody could say in one place which
changes Ladon had produced, where their code was and what each had
shown; the answer was spread over eighteen campaign folders. An
assistant that needs one of these changes opens `ladon/KEPT.md` and
finds, per idea: what it changes, the switch that turns it on, the file,
and its figures at every step it reached.

The page is generated, never written by hand. Its only sources are the
log (`ladon/v3/log.tsv`), the variants themselves
(`experiments/fresh/programs.py`) and the idea list
(`ladon/v3/ideas.tsv`), so it cannot say something the judge did not.
`check` fails when the file is not what `render` produces; it runs in
`make test`.

An idea *left Ladon* when its screen (G1) ended in `leaves Ladon` or
`leaves Ladon as promising`. The word on its card is the outcome at the
furthest step it reached since. A screen figure is not a result: the
card says which step each figure comes from.

Usage:
    python -m ladon.v3 kept            # print
    python -m ladon.v3 kept --write    # rewrite ladon/KEPT.md
"""

# pyright: strict

import csv
from collections.abc import Sequence

from experiments.fresh import programs
from ladon.v3 import log
from runtime.paths import OMPHALOS_ROOT

PAGE = OMPHALOS_ROOT / "ladon/KEPT.md"
IDEAS = OMPHALOS_ROOT / "ladon/v3/ideas.tsv"

HEADER = """\
# Ideas that left Ladon

*Which program changes did Ladon produce, where are they, what did each
show?* GENERATED from `ladon/v3/log.tsv` by `python -m ladon.v3 kept
--write`; do not edit. How to read a card:

- **Switch**: the value of `Job.program` that turns the change on
  (`experiments/fresh/campaign.py`). Each change is one module and runs
  alone or inside a merge.
- **Steps**: G1 is the screen inside the search; I1 the idea alone
  against the baseline, outside the search; I2 the same on another
  model; I3 a merge. Cost is the treatment's over the baseline's at the
  reference tariff, minus one: negative saves.
- **Outcome words**: supported, promising, unclear, no effect shown,
  harmful (`ladon/v3/verdict.py`). None of them is a thesis result;
  that needs the confirmation panel (T1).
- Making a change the default needs Guille.
"""


def ideas() -> dict[str, dict[str, str]]:
    """The idea list by id."""
    with IDEAS.open(newline="") as stream:
        return {
            row["id"]: row for row in csv.DictReader(stream, delimiter="\t")
        }


def left(lines: Sequence[log.Line]) -> list[str]:
    """Candidates that left Ladon, latest first."""
    names: list[str] = []
    for entry in lines:
        if (
            entry.step == "G1"
            and entry.follows in log.LEFT
            and entry.candidate not in names
        ):
            names.append(entry.candidate)
    return names[::-1]


def _share(text: str) -> str:
    return f"{float(text):+.1%}" if text else "-"


def card(name: str, lines: Sequence[log.Line]) -> str:
    program = programs.resolve(name)
    idea = ideas().get(program.idea, {})
    last = log.latest(lines, name)
    rows = [
        f"## `{name}`: {last.outcome} at {last.step}",
        "",
        f"- **Changes**: {program.summary}",
        f'- **Switch**: `Job(program="{name}")`; code in '
        f"`ladon/v3/candidates/{name}/program.py`",
        f"- **Idea**: {program.idea}"
        + (f", {idea['idea']}" if idea else "")
        + (f" (hint {idea['hint']})" if idea.get("hint") else ""),
        "",
        "| Step | Model | Problems × draws | Cost | Interval | Proofs, "
        "baseline against change | Outcome | Comparison |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in lines:
        if e.candidate != name or not e.comparison:
            continue
        rows.append(
            f"| {e.step}{' ' + e.note if e.note else ''} | {e.model} | "
            f"{e.problems} × {e.draws} | {_share(e.relative)} | "
            f"{_share(e.low)} to {_share(e.high)} | "
            f"{e.proofs_control} against {e.proofs_treatment} | "
            f"{e.outcome} | `{e.comparison}` look {e.look} |"
        )
    return "\n".join(rows)


def render(lines: Sequence[log.Line] | None = None) -> str:
    lines = log.read() if lines is None else lines
    gone = left(lines)
    parts = [HEADER]
    if not gone:
        parts.append("No idea has left Ladon yet.\n")
    parts += [card(name, lines) + "\n" for name in gone]
    others: list[str] = []
    seen: set[str] = set()
    for entry in lines:
        if entry.candidate in gone or entry.candidate in seen:
            continue
        seen.add(entry.candidate)
        last = log.latest(lines, entry.candidate)
        figure = f", cost {_share(last.relative)}" if last.relative else ""
        note = f" {last.note}" if last.note and not last.comparison else ""
        where = f" at {last.step}" if last.comparison else ""
        others.append(
            f"- `{entry.candidate}`: {last.outcome}{where}"
            f"{figure}; {last.follows}.{note}"
        )
    if others:
        parts.append(
            "## Judged, not left\n\nSo that nothing is tried twice "
            "unknowingly. The code of each stays in "
            "`ladon/v3/candidates/`.\n\n" + "\n".join(others) + "\n"
        )
    tried = {programs.resolve(c).idea for c in {e.candidate for e in lines}}
    waiting = [
        f"- {key}: {row['idea']}"
        for key, row in ideas().items()
        if key not in tried
    ]
    if waiting:
        parts.append(
            "## Ideas without a candidate yet\n\nFrom "
            "`ladon/v3/ideas.tsv`, which holds the old record of each.\n\n"
            + "\n".join(waiting)
            + "\n"
        )
    return "\n".join(parts)


def write() -> None:
    PAGE.write_text(render())


def check() -> None:
    """Raise unless `ladon/KEPT.md` is what the log produces."""
    if not PAGE.exists() or PAGE.read_text() != render():
        raise ValueError(
            "ladon/KEPT.md is not what the log produces. Run "
            "python -m ladon.v3 kept --write."
        )
