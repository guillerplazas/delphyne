"""
Where do the names come from that the solver writes and Rocq does not know?

Reading the recorded conversations suggested that the solver writes Rocq
with Lean habits: Lean tactics, Lean projections, lemma names that do not
exist. This module checks the last point against the libraries themselves.
Every name that Rocq reported as "not found" is looked up in two places:

- the Lean side: the declarations and tactic keywords of Lean 4, Std and
  Mathlib, dumped from a compiled Mathlib;
- the Rocq side: the standard library and Coquelicot with every file
  loaded, asked with `Locate` (so a name that only needs an import or a
  module qualifier is found).

A name known to Lean and absent from Rocq's libraries is evidence that the
solver transfers Lean knowledge. It is not proof: both libraries name
lemmas systematically, so a guess can coincide with a Lean name. The
opposite error also exists: the Mathlib copy is older than the solver, so
Lean names introduced later count as "in neither".

Most unknown names are in neither library. Some of those are a Lean name
in Rocq dress, which three fixed rewrites detect (`LEAN_VARIANTS`): put
`Real.` in front, drop a leading `R`, or read `Z.` as `Int.`. The rules
are deliberately few; word-for-word translations (`Rmult` for `mul`) are
not attempted, so this count is a lower bound too. Names that look like a
local variable or hypothesis (`LOCAL`) are set apart: they are scoping
slips, not library guesses.

Names come from two places in a conversation: a *proof* check that stopped
on an unknown name, and a *lookup* (`Check`, `Print`, `About`) through the
search tool that Rocq rejected. A check stops at its first error, so
proofs undercount; a lookup is the solver testing a guess.

The lookups are recorded in `name_reference.json` next to the report, so
the analysis needs neither Lean nor a second Rocq session; the file is
rebuilt with `--build-reference`, which needs both. No model call.
trainX and validationX only.

Two limits of the lookups. `Locate` does not see tactics that Rocq defines
in OCaml or by notation, so a Rocq tactic that only needs an import can
count as a Lean tactic (`field`, one report). And the contrast between the
baseline and the ACE book is exploratory: it was not registered before the
recorded runs were read, and its test treats each problem as one unit.

Usage (both harnesses):
    python -m tools.analysis.name_origin
    python -m tools.analysis.name_origin --markdown out.md --json out.json
    python -m tools.analysis.name_origin --build-reference \
        --lean-project ~/amc_lean
"""

from runtime.paths import OBSOLETE_ROOT, OMPHALOS_ROOT

# pyright: strict

import argparse
import csv
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml

import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.audit_cells as audit_cells  # noqa: E402
import tools.analysis.stop_rule_replay as sr  # noqa: E402
from tools.analysis.paired_evaluation import exact_cluster_p  # noqa: E402
from tools.analysis.noise_floor import table  # noqa: E402

ARMS = ("B0", "A0", "B1", "B2", "O1")
STAGES = ("validation", "train")
SOURCES = ("proof", "lookup")
REFERENCE = OMPHALOS_ROOT / "report/experiment_proposal/name_reference.json"
ROCQ_LIBRARIES = ("Stdlib", "Coquelicot")
"""The libraries the benchmark's problem files import from."""

LEAN_TACTIC = "Lean tactic"
LEAN_ONLY = "Lean lemma, not in Rocq"
BOTH = "in Lean and in Rocq"
ROCQ_ONLY = "in Rocq only, out of reach"
DRESSED = "in neither; Lean name in Rocq dress"
NEITHER = "in neither"
LOCAL_NAME = "local name"
ORIGINS: tuple[str, ...] = (
    LEAN_TACTIC,
    LEAN_ONLY,
    BOTH,
    ROCQ_ONLY,
    DRESSED,
    NEITHER,
    LOCAL_NAME,
)
MEANING = {
    LEAN_TACTIC: "a keyword that starts a tactic in Lean or Mathlib, and "
    "nothing in Rocq's libraries",
    LEAN_ONLY: "a declaration of Lean, Std or Mathlib under exactly this "
    "name, and nothing in Rocq's libraries",
    BOTH: "a Lean declaration, and also an object of Rocq's libraries that "
    "the problem file cannot reach under this name",
    ROCQ_ONLY: "an object of Rocq's libraries that needs an import or a "
    "module qualifier, and no Lean declaration",
    DRESSED: "in neither library, but a Lean declaration after one fixed "
    "rewrite (`Real.` in front, leading `R` dropped, `Z.` read as `Int.`)",
    NEITHER: "in neither library, also after the rewrites",
    LOCAL_NAME: "one letter, or `H…`/`IH…`: a variable or hypothesis that "
    "is not in scope, not a library name",
}
LOCAL = re.compile(r"[A-Za-z]'*|I?H[A-Za-z0-9_']*")
"""Names read as a local variable or hypothesis (Rocq's `H…` habit)."""

_NOT_FOUND = re.compile(
    r"The (?:reference|variable)\s+(\S+)\s+was\s+not\s+found"
)
_QUERY_PREFIX = "fun: query"
_LOCATABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_']*(\.[A-Za-z_][A-Za-z0-9_']*)*")
_ABSENT = "No object of"


@dataclass(frozen=True)
class Occurrence:
    """One "not found" report in one recorded attempt."""

    arm: str
    stage: str
    theorem: str
    seed: int
    solved: bool
    source: str
    name: str


def lean_variants(name: str) -> list[str]:
    """Lean spellings of a Rocq-dressed name, in the order tried."""
    variants = ["Real." + name]
    if name.startswith("R") and len(name) > 1:
        variants.append(name[1:])
    if name.startswith("Z."):
        variants.append("Int." + name[2:])
    return variants


def names_in(text: str) -> list[str]:
    return _NOT_FOUND.findall(text)


def read_cache(cache: Path) -> tuple[list[tuple[str, str]], int]:
    """(source, name) for every "not found" report, in recorded order, and
    the number of billed requests of the attempt."""
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    with cache.open() as f:
        raw: Any = yaml.load(f, Loader=loader)  # type: ignore[reportUnknownMemberType]
    found: list[tuple[str, str]] = []
    requests = 0
    for entry in cast(Sequence[Mapping[str, Any]], raw):
        output = cast(Mapping[str, Any] | None, entry.get("output"))
        if output is None:
            continue
        budget = cast(Mapping[str, Any] | None, output.get("budget"))
        if budget is not None:
            requests += "price" in (budget.get("values") or {})
            continue
        request = cast(
            Mapping[str, Any],
            cast(Mapping[str, Any], entry.get("input") or {}).get("request")
            or {},
        )
        chat = cast(Sequence[Mapping[str, Any]], request.get("chat") or ())
        outputs = cast(
            Sequence[Mapping[str, Any]], output.get("outputs") or ()
        )
        if not chat or not outputs:
            continue
        head = str(chat[-1].get("content") or "")
        parsed: Any = yaml.load(  # type: ignore[reportUnknownMemberType]
            str(outputs[0].get("content") or ""), Loader=loader
        )
        if head.startswith(sr.CHECK_PREFIXES) and isinstance(parsed, dict):
            reply = cast(Mapping[str, Any], parsed)
            source, text = "proof", str(reply.get("error_message") or "")
        elif head.startswith(_QUERY_PREFIX) and isinstance(parsed, str):
            source, text = "lookup", parsed
        else:
            continue
        found.extend((source, name) for name in names_in(text))
    return found, requests


def occurrences_of_cache(cache: Path) -> list[tuple[str, str]]:
    return read_cache(cache)[0]


def _scan(row: Mapping[str, str]) -> tuple[list[tuple[str, str]], int]:
    return read_cache(OBSOLETE_ROOT / row["raw_directory"] / "cache.yaml")


Panel = dict[str, dict[str, dict[str, int]]]
"""`panel[arm][outcome]` holds the `attempts` and billed `requests` read,
for the outcomes `failed` and `solved`."""


def load(
    workers: int = 8, cells: Path = sr.CELLS
) -> tuple[list[Occurrence], Panel, dict[str, list[str]]]:
    """The reports, what was read per configuration and outcome (attempts
    without any report included), and the stages each configuration ran."""
    if cells == sr.CELLS:
        source: Sequence[Mapping[str, str]] = audit_cells.paid_rows()
    else:
        with cells.open() as f:
            source = list(csv.DictReader(f))
    rows = [
        row
        for row in source
        if row["arm"] in ARMS
        and row["evidence"] == sr.PAID
        and row["allowance"] == sr.ALLOWANCE
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        scanned = list(pool.map(_scan, rows, chunksize=4))
    panel: Panel = {
        arm: {
            outcome: dict(attempts=0, requests=0)
            for outcome in ("failed", "solved")
        }
        for arm in ARMS
    }
    for row, (_, requests) in zip(rows, scanned):
        cell = panel[row["arm"]][
            "solved" if row["solved"] == "True" else "failed"
        ]
        cell["attempts"] += 1
        cell["requests"] += requests
    occurrences = [
        Occurrence(
            arm=row["arm"],
            stage=row["stage"],
            theorem=row["theorem"],
            seed=int(row["replicate"]),
            solved=row["solved"] == "True",
            source=source,
            name=name,
        )
        for row, (found, _) in zip(rows, scanned)
        for source, name in found
    ]
    stages = {
        arm: sorted({row["stage"] for row in rows if row["arm"] == arm})
        for arm in ARMS
    }
    return occurrences, panel, stages


#####
##### Reference lookups (need Lean with a compiled Mathlib, and Rocq)
#####

_LEAN_DUMP = """\
import Mathlib
open Lean in
#eval show CoreM Unit from do
  let env ← getEnv
  let mut names := #[]
  for (n, _) in env.constants.toList do
    if !n.isInternal then names := names.push n.toString
  IO.FS.writeFile "{names}" (String.intercalate "\\n" names.toList)
  match (Parser.parserExtension.getState env).categories.find? `tactic with
  | none => throwError "no tactic category"
  | some cat =>
    let keys := cat.tables.leadingTable.toList.map (fun (k, _) => k.toString)
    IO.FS.writeFile "{tactics}" (String.intercalate "\\n" keys)
"""


def _run(command: Sequence[str], **kwargs: Any) -> str:
    done = subprocess.run(
        command, capture_output=True, text=True, check=False, **kwargs
    )
    return done.stdout + done.stderr


def lean_reference(project: Path, work: Path) -> dict[str, Any]:
    """Declaration names and tactic keywords of the Mathlib compiled in
    the Lake project `project`. Nothing is written inside the project."""
    packages = project / ".lake/packages"
    lean_path = os.pathsep.join(
        str(p / ".lake/build/lib") for p in sorted(packages.iterdir())
    )
    names, tactics, script = (
        work / "lean_names.txt",
        work / "lean_tactics.txt",
        work / "dump.lean",
    )
    script.write_text(_LEAN_DUMP.format(names=names, tactics=tactics))
    log = _run(
        ["lean", str(script)],
        cwd=project,
        env={**os.environ, "LEAN_PATH": lean_path},
    )
    assert names.exists() and tactics.exists(), f"Lean dump failed:\n{log}"
    mathlib = packages / "mathlib"
    return dict(
        names=set(names.read_text().split("\n")),
        tactics=set(tactics.read_text().split("\n")),
        lean=(project / "lean-toolchain").read_text().strip(),
        mathlib=_run(
            ["git", "log", "-1", "--format=%h %ad", "--date=short"],
            cwd=mathlib,
        ).strip(),
    )


def rocq_reference(names: Iterable[str], work: Path) -> dict[str, Any]:
    """`Locate` each name with every file of `ROCQ_LIBRARIES` loaded.
    Returns, per name, the first line of the answer, or `None`."""
    where = Path(_run(["coqc", "-where"]).strip()) / "user-contrib"
    requires = sorted(
        ".".join(vo.relative_to(where).with_suffix("").parts)
        for library in ROCQ_LIBRARIES
        for vo in (where / library).rglob("*.vo")
    )
    assert requires, f"no compiled libraries under {where}"
    asked = [n for n in names if _LOCATABLE.fullmatch(n)]
    lines = [f"Require {module}." for module in requires]
    lines += [
        f'Redirect "{work / f"locate_{i}"}" Locate {name}.'
        for i, name in enumerate(asked)
    ]
    _run(["coqtop", "-q", "-w", "-all"], input="\n".join(lines) + "\n")
    found: dict[str, str | None] = {}
    for i, name in enumerate(asked):
        answer = (work / f"locate_{i}.out").read_text().strip()
        assert answer, f"Locate {name} gave no answer"
        first = " ".join(answer.splitlines()[0].split())
        found[name] = None if answer.startswith(_ABSENT) else first
    return dict(
        found=found,
        rocq=_run(["coqc", "--version"]).splitlines()[0].strip(),
        files=len(requires),
    )


def build_reference(names: Iterable[str], project: Path) -> dict[str, Any]:
    wanted = sorted(set(names))
    with tempfile.TemporaryDirectory() as tmp:
        lean = lean_reference(project, Path(tmp))
        rocq = rocq_reference(wanted, Path(tmp))
    return dict(
        lean=lean["lean"],
        mathlib=lean["mathlib"],
        lean_declarations=len(lean["names"]),
        rocq=rocq["rocq"],
        rocq_libraries=list(ROCQ_LIBRARIES),
        rocq_files_loaded=rocq["files"],
        names={
            name: dict(
                lean_tactic=name in lean["tactics"],
                lean_declaration=name in lean["names"],
                lean_variant=next(
                    (v for v in lean_variants(name) if v in lean["names"]),
                    None,
                ),
                rocq=rocq["found"].get(name),
            )
            for name in wanted
        },
    )


#####
##### Analysis
#####


def origin(name: str, entry: Mapping[str, Any]) -> str:
    lean = bool(entry["lean_tactic"] or entry["lean_declaration"])
    if lean and entry["rocq"] is not None:
        return BOTH
    if entry["lean_tactic"]:
        return LEAN_TACTIC
    if lean:
        return LEAN_ONLY
    if entry["rocq"] is not None:
        return ROCQ_ONLY
    if LOCAL.fullmatch(name):
        return LOCAL_NAME
    return DRESSED if entry["lean_variant"] else NEITHER


LEAN_SIDE = (LEAN_TACTIC, LEAN_ONLY, DRESSED)
"""Origins that point at Lean."""


def contrast(
    occurrences: Sequence[Occurrence],
    origins: Mapping[str, str],
    kept: Sequence[str],
    pair: tuple[str, str],
    stages: Sequence[str],
) -> dict[str, Any]:
    """Reports of the `kept` origins in a configuration minus its parent
    (`pair`), per problem with both draws summed, on the stages both ran,
    with the exact sign-flip test over problems."""
    modified, parent = pair
    totals: dict[str, dict[str, int]] = {}
    for o in occurrences:
        if o.arm in pair and o.stage in stages and origins[o.name] in kept:
            row = totals.setdefault(o.theorem, dict.fromkeys(pair, 0))
            row[o.arm] += 1
    deltas = [row[modified] - row[parent] for row in totals.values()]
    return dict(
        configuration=modified,
        parent=parent,
        stages=list(stages),
        reports=sum(row[modified] for row in totals.values()),
        reports_parent=sum(row[parent] for row in totals.values()),
        problems_fewer=sum(d < 0 for d in deltas),
        problems_more=sum(d > 0 for d in deltas),
        p=exact_cluster_p(deltas),
    )


def namespace(name: str) -> str:
    return name.split(".", 1)[0] + "." if "." in name else "(none)"


def _reports(
    occurrences: Iterable[Occurrence], origins: Mapping[str, str]
) -> dict[str, int]:
    counts: dict[str, int] = {origin: 0 for origin in ORIGINS}
    for o in occurrences:
        counts[origins[o.name]] += 1
    return counts


def analyse(
    occurrences: Sequence[Occurrence],
    panel: Mapping[str, Mapping[str, Mapping[str, int]]],
    reference: Mapping[str, Any],
    stages: Mapping[str, Sequence[str]] | None = None,
) -> dict[str, Any]:
    """`stages[arm]` lists the stages a configuration ran; by default all
    configurations ran the same ones."""
    arms = [arm for arm in ARMS if arm in panel]
    everywhere = sorted({o.stage for o in occurrences})
    ran = {arm: list((stages or {}).get(arm, everywhere)) for arm in arms}
    pairs = [
        (arm, up)
        for arm in arms
        if (up := arm_names.parent(arm)) is not None and up in panel
    ]
    entries = cast(Mapping[str, Mapping[str, Any]], reference["names"])
    missing = sorted({o.name for o in occurrences} - set(entries))
    assert not missing, (
        f"{len(missing)} names lack a recorded lookup (first: "
        f"{missing[:3]}); rebuild with --build-reference"
    )
    origins = {name: origin(name, entry) for name, entry in entries.items()}
    by_source = [
        dict(
            arm=arm,
            source=source,
            reports=_reports(
                (o for o in occurrences if (o.arm, o.source) == (arm, source)),
                origins,
            ),
        )
        for arm in arms
        for source in SOURCES
    ]
    by_outcome = [
        dict(
            arm=arm,
            outcome=outcome,
            **panel[arm][outcome],
            reports=_reports(
                (
                    o
                    for o in occurrences
                    if o.arm == arm and o.solved == (outcome == "solved")
                ),
                origins,
            ),
        )
        for arm in arms
        for outcome in ("failed", "solved")
    ]
    seeds = sorted({o.seed for o in occurrences})
    by_draw = [
        dict(
            arm=arm,
            seed=seed,
            reports=_reports(
                (o for o in occurrences if (o.arm, o.seed) == (arm, seed)),
                origins,
            ),
        )
        for arm in arms
        for seed in seeds
    ]
    rows: dict[str, dict[str, Any]] = {}
    problems: dict[str, set[str]] = {}
    for o in occurrences:
        row = rows.setdefault(
            o.name,
            dict(
                name=o.name,
                origin=origins[o.name],
                lean_variant=entries[o.name]["lean_variant"],
                rocq=entries[o.name]["rocq"],
                reports=0,
            ),
        )
        row["reports"] += 1
        problems.setdefault(o.name, set()).add(o.theorem)
    for name, row in rows.items():
        row["problems"] = len(problems[name])
    listed = sorted(
        rows.values(),
        key=lambda r: (-r["problems"], -r["reports"], r["name"]),
    )
    spaces: dict[str, int] = {}
    for r in listed:
        if r["origin"] == LEAN_ONLY:
            key = namespace(str(r["name"]))
            spaces[key] = spaces.get(key, 0) + 1
    return dict(
        reference={k: v for k, v in reference.items() if k != "names"},
        attempts={
            arm: sum(c["attempts"] for c in panel[arm].values())
            for arm in arms
        },
        distinct_names=len(listed),
        names_by_origin={
            o: sum(r["origin"] == o for r in listed) for o in ORIGINS
        },
        by_source=by_source,
        by_outcome=by_outcome,
        by_draw=by_draw,
        against_parent=[
            dict(
                kind=kind,
                **contrast(
                    occurrences,
                    origins,
                    kept,
                    pair,
                    [st for st in ran[pair[0]] if st in ran[pair[1]]],
                ),
            )
            for pair in pairs
            for kind, kept in (
                ("pointing at Lean", LEAN_SIDE),
                ("all reports", ORIGINS),
            )
        ],
        lean_only_by_namespace=dict(
            sorted(spaces.items(), key=lambda kv: (-kv[1], kv[0]))
        ),
        non_ascii_in_neither=sum(
            r["origin"] == NEITHER and not str(r["name"]).isascii()
            for r in listed
        ),
        names=listed,
    )


TOP = 12


def _columns(
    cells: Sequence[Mapping[str, Any]], value: Any
) -> list[list[object]]:
    """One row per origin, one column per cell, plus a total row."""
    rows: list[list[object]] = [
        [o, *(value(c, c["reports"][o]) for c in cells)] for o in ORIGINS
    ]
    rows.append(
        ["all", *(value(c, sum(c["reports"].values())) for c in cells)]
    )
    return rows


def render(result: Mapping[str, Any]) -> str:
    ref = cast(Mapping[str, Any], result["reference"])
    names = cast(Sequence[Mapping[str, Any]], result["names"])
    by_name = cast(Mapping[str, int], result["names_by_origin"])
    by_source = cast(Sequence[Mapping[str, Any]], result["by_source"])
    by_outcome = cast(Sequence[Mapping[str, Any]], result["by_outcome"])
    by_draw = cast(Sequence[Mapping[str, Any]], result["by_draw"])
    attempts = cast(Mapping[str, int], result["attempts"])

    def examples(wanted: str) -> str:
        chosen = [r for r in names if r["origin"] == wanted][:3]
        return ", ".join(f"`{r['name']}`" for r in chosen)

    def top(wanted: str) -> str:
        chosen = [r for r in names if r["origin"] == wanted][:TOP]
        extra = wanted == DRESSED
        return table(
            (
                "Name",
                *(("Lean name",) if extra else ()),
                "Problems",
                "Reports",
            ),
            [
                (
                    f"`{r['name']}`",
                    *((f"`{r['lean_variant']}`",) if extra else ()),
                    r["problems"],
                    r["reports"],
                )
                for r in chosen
            ],
        )

    def rate(cell: Mapping[str, Any], reports: int) -> str:
        return f"{100 * reports / cell['requests']:.1f}"

    def count(_: Mapping[str, Any], reports: int) -> int:
        return reports

    lean_side = [
        (
            c["arm"],
            c["seed"],
            sum(c["reports"][o] for o in LEAN_SIDE),
            sum(c["reports"].values()),
        )
        for c in by_draw
    ]
    return "\n".join(
        [
            "# Origin of the names Rocq did not find",
            "",
            'A *report* is one "not found" answer from Rocq: in a *proof* '
            "check, or in a *lookup* (`Check`, `Print`) through the search "
            "tool. A check stops at its first error, so proofs undercount. "
            + arm_names.legend(attempts)
            + " Attempts read (two draws on trainX and on validationX): "
            + ", ".join(f"{arm} {n}" for arm, n in attempts.items())
            + ".",
            "",
            f"Lean side: {ref['lean']}, Mathlib `{ref['mathlib']}`, "
            f"{ref['lean_declarations']} declarations. Rocq side: "
            f"{ref['rocq']}, {ref['rocq_files_loaded']} files of "
            f"{' and '.join(ref['rocq_libraries'])} loaded and asked with "
            "`Locate`. The Mathlib copy is older than the solver, so Lean "
            'names introduced later count as "in neither". `omega` is a '
            "Lean tactic and also a tactic that Rocq removed.",
            "",
            f"## The {result['distinct_names']} distinct names",
            "",
            table(
                ("Origin", "Names", "Meaning", "Most widespread"),
                [(o, by_name[o], MEANING[o], examples(o)) for o in ORIGINS],
            ),
            "",
            f"Of the names in neither library, "
            f"{result['non_ascii_in_neither']} contain a non-ASCII "
            "character (a subscript, for example), which Rocq's libraries "
            "do not use.",
            "",
            "## Reports by configuration and source",
            "",
            table(
                ("Origin", *(f"{c['arm']} {c['source']}" for c in by_source)),
                _columns(by_source, count),
            ),
            "",
            "## Reports per 100 requests, by outcome",
            "",
            "Failed attempts are several times longer than solved ones, so "
            "the rate is per billed request, not per attempt.",
            "",
            table(
                ("", *(f"{c['arm']} {c['outcome']}" for c in by_outcome)),
                [
                    *_columns(by_outcome, rate),
                    ["attempts", *(c["attempts"] for c in by_outcome)],
                    ["requests", *(c["requests"] for c in by_outcome)],
                ],
            ),
            "",
            "## Spread between the two draws",
            "",
            "Reports that point at Lean (Lean tactic, Lean lemma, Lean name "
            "in Rocq dress), per draw (half of the attempts listed above). "
            "The gap between two draws of one configuration is what chance "
            "alone produces.",
            "",
            table(
                ("Configuration", "Draw", "Pointing at Lean", "All reports"),
                lean_side,
            ),
            "",
            "## Each configuration against the one it modifies (exploratory)",
            "",
            "Reports per problem, both draws summed, on the stages both "
            "configurations ran. The p-value is the exact sign-flip test "
            "over problems; no contrast was registered in advance.",
            "",
            table(
                (
                    "Configuration",
                    "Compared with",
                    "Stages",
                    "Reports",
                    "Count",
                    "Count of the parent",
                    "Problems with fewer",
                    "Problems with more",
                    "p",
                ),
                [
                    (
                        c["configuration"],
                        c["parent"],
                        " and ".join(st + "X" for st in c["stages"]),
                        c["kind"],
                        c["reports"],
                        c["reports_parent"],
                        c["problems_fewer"],
                        c["problems_more"],
                        "< 0.0001" if c["p"] < 1e-4 else f"{c['p']:.4f}",
                    )
                    for c in cast(
                        Sequence[Mapping[str, Any]], result["against_parent"]
                    )
                ],
            ),
            "",
            "## Lean-only lemma names by namespace",
            "",
            "Rocq also names lemmas `Nat.…`, so a `Nat.` name may be a "
            "guess by analogy. Unprefixed names (`mul_eq_zero`) follow "
            "Mathlib's convention only: Rocq prefixes them by type.",
            "",
            table(
                ("Namespace", "Names"),
                list(
                    cast(
                        Mapping[str, int], result["lean_only_by_namespace"]
                    ).items()
                ),
            ),
            "",
            f"## Most widespread names per origin (top {TOP})",
            "",
            *(part for o in ORIGINS for part in (f"### {o}", "", top(o), "")),
        ]
    )


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Origin of the names Rocq did not find."
    )
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    parser.add_argument("--build-reference", action="store_true")
    parser.add_argument(
        "--lean-project",
        type=Path,
        help="Lake project with a compiled Mathlib (for --build-reference)",
    )
    args = parser.parse_args()
    occurrences, panel, stages = load(args.workers)
    if args.build_reference:
        assert args.lean_project, "--build-reference needs --lean-project"
        reference = build_reference(
            (o.name for o in occurrences), args.lean_project.expanduser()
        )
        REFERENCE.write_text(json.dumps(reference, indent=1) + "\n")
        print(f"wrote {REFERENCE} ({len(reference['names'])} names)")
    result = analyse(
        occurrences, panel, json.loads(REFERENCE.read_text()), stages
    )
    text = json.dumps(result, indent=2) + "\n"
    if args.json:
        args.json.write_text(text)
    if args.markdown:
        args.markdown.write_text(render(result))
    if not args.json and not args.markdown and not args.build_reference:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
