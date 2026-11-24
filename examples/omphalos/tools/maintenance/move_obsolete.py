"""
One-off migration of 2026-11-24: move the experiments of July to October
2026, their data and their reports to `obsolete/`.

Why. Every run is being redone through a new gateway, with corrected
programs and more models (`docs/experiment_plan.md`). The old collection
stays as paid evidence, but no run in it is a control for a fresh one,
and it should no longer sit among the code a new campaign starts from
(Guille, 2026-11-24).

What moves. `obsolete/` mirrors the tree, so a path recorded in an old
report (`experiments/campaigns/...`, `report/ace_independent_audit/...`)
is still right when read relative to `obsolete/`:

- the script packages `PACKAGES` and every loose script of
  `experiments/`;
- `experiments/output/*` except the folders of the new gateway check and
  of Ladon, `experiments/previous`, `experiments/campaigns/*` except
  `ladon_v2`, `experiments/playbooks`, `experiments/logs/*`;
- the old reports `REPORTS`.

What does not move: `experiments/{common,fresh,smoke,ladon}`, Ladon's
data and reports (Guille decides about Ladon separately), the proposal of
November (`report/experiment_proposal`), and every tool, test, strategy
and make target.

Why it is safe.

- A move is a rename on one filesystem. This script never opens, lists
  or reads anything below the entries it moves: closed data stays unread.
- The closed-data guard (`runtime/development_only.py`) recognizes two
  kinds of files by `/experiments/output/` and `/campaigns/<name>/` in
  their path. The mirror keeps both, so the guard is not touched.
- Nothing is overwritten: an existing target stops the script.

The rewrite. Code that stays and code that moves both name the moved
packages and folders. After the move this script rewrites, in source
files only:

- module names, `experiments.<moved>` to `obsolete.experiments.<moved>`;
- path strings of the moved folders, by prefixing `obsolete/`.

Files in `BY_HAND` are skipped by the path rewrite: the new code, Ladon,
and the tools behind the November proposal, whose printed paths must not
change. Moved scripts were byte-identical to the committed ones before
this rewrite; the commit before the move has the originals that the old
hash manifests name.

Usage:
    python -m tools.maintenance.move_obsolete            # print the plan
    python -m tools.maintenance.move_obsolete --apply
    python -m tools.maintenance.move_obsolete --check
"""

# pyright: strict

import re
import sys
from pathlib import Path

from runtime.paths import OMPHALOS_ROOT as ROOT
from tools.maintenance import stop_launches

OBSOLETE = ROOT / "obsolete"

PACKAGES = (
    "ablations",
    "ace",
    "ace_independent_audit",
    "ace_sanitized",
    "ace_thesis",
    "ace_x3_reproduction",
    "baselines",
    "economy_refinement",
)
"""Script packages of `experiments/` that move."""

STAYING = ("common", "fresh", "smoke", "ladon")
"""Packages of `experiments/` that stay."""

KEPT_OUTPUT = re.compile(
    r"^(kit_gateway_smoke|_smoke_launch|(ace_)?ladon_.*|x_ladon_agentic)$"
)
"""Folders of `experiments/output` that stay: the gateway check of
November, the launcher's smoke folder, and Ladon's own runs."""

KEPT_CAMPAIGNS = ("ladon_v2",)

REPORTS = (
    "ace_independent_audit",
    "ace_retrospective",
    "ace_report.html",
    "ace_x_report.html",
    "ace_x_report.data.json",
    "cost_report.html",
    "meeting_report.html",
)

SOURCE_DIRS = (
    "ace",
    "docs/usage.md",
    "experiments/common",
    "experiments/fresh",
    "experiments/ladon",
    "experiments/smoke",
    "ladon",
    "obsolete/experiments",
    "runtime",
    "tests",
    "tools",
)
"""Where source files are rewritten, besides the files at the root."""

TEMPLATE = "arm_template.py.txt"
"""Legacy Ladon's script template, which names experiment modules."""

DATA = re.compile(
    r"(^|/)(obsolete/experiments/(output|previous|campaigns|playbooks|logs)"
    r"|ladon/nights|__pycache__|minif2f_x\.py)(/|$)"
)
"""Never entered or read by the rewrite: the data folders, and the loader
of the closed partition."""

BY_HAND = re.compile(
    r"^(experiments/(fresh|smoke|ladon)/"
    r"|experiments/common/omphalos_launch\.py$"
    r"|ladon/"
    r"|runtime/(development_only|paths)\.py$"
    r"|tests/test_(ladon|fresh|obsolete|launch_state|guarded|matrix_cascade"
    r"|experiment_proposal|proof_blocks|kit_gateway)"
    r"|tools/maintenance/(move_obsolete|agents_check)\.py$"
    r"|tools/analysis/(audit_cells|noise_floor|stop_rule_replay|savings"
    r"|name_origin|rule_use|trace_facts|family_coverage|matrix|cascade)\.py$"
    r"|tools/reports/experiment_proposal\.py$)"
)
"""Files whose path strings are edited by hand, not by the rewrite."""


#####
##### The moves
#####


def loose_scripts() -> list[str]:
    """The scripts lying directly in `experiments/`."""
    return sorted(
        p.name
        for p in (ROOT / "experiments").glob("*.py")
        if p.name != "__init__.py"
    )


def _children(folder: str) -> list[str]:
    """First-level names of `folder`. Nothing below them is listed."""
    directory = ROOT / folder
    if not directory.is_dir():
        return []
    return sorted(p.name for p in directory.iterdir())


def moves() -> list[tuple[str, str]]:
    """Pairs of paths relative to the project: from, to."""
    sources = [f"experiments/{name}" for name in PACKAGES]
    sources += [f"experiments/{name}" for name in loose_scripts()]
    sources += [
        f"experiments/output/{name}"
        for name in _children("experiments/output")
        if not KEPT_OUTPUT.match(name)
    ]
    sources += ["experiments/previous", "experiments/playbooks"]
    sources += [
        f"experiments/campaigns/{name}"
        for name in _children("experiments/campaigns")
        if name not in KEPT_CAMPAIGNS
    ]
    sources += [
        f"experiments/logs/{name}" for name in _children("experiments/logs")
    ]
    sources += [f"report/{name}" for name in REPORTS]
    return [(s, f"obsolete/{s}") for s in sources if (ROOT / s).exists()]


def _running() -> list[str]:
    """The launches that hold a lock right now, as the launcher sees
    them (`make launches`)."""
    return [str(holder) for holder in stop_launches.held_locks()]


def apply_moves(pairs: list[tuple[str, str]]) -> None:
    clashes = [t for _, t in pairs if (ROOT / t).exists()]
    if clashes:
        raise SystemExit(f"Targets exist, nothing moved: {clashes[:5]}")
    device = ROOT.stat().st_dev
    for source, target in pairs:
        if (ROOT / source).stat().st_dev != device:
            raise SystemExit(f"{source} is on another filesystem")
    for source, target in pairs:
        destination = ROOT / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        (ROOT / source).rename(destination)
    for package in (OBSOLETE, OBSOLETE / "experiments"):
        marker = package / "__init__.py"
        if not marker.exists():
            marker.write_text(
                '"""Obsolete experiments: see `obsolete/README.md`."""\n'
            )


#####
##### The rewrite
#####


def _modules() -> str:
    names = [*PACKAGES, *(n.removesuffix(".py") for n in _loose_names())]
    return "|".join(sorted(names, key=len, reverse=True))


def _loose_names() -> list[str]:
    """Loose scripts, before or after the move."""
    moved = OBSOLETE / "experiments"
    here = loose_scripts()
    there = (
        sorted(p.name for p in moved.glob("*.py") if p.name != "__init__.py")
        if moved.is_dir()
        else []
    )
    return sorted({*here, *there})


def rewrite_imports(text: str) -> str:
    """`experiments.<moved>` and `from experiments import <moved>`."""
    modules = _modules()
    text = re.sub(
        rf"(?<![\w.])experiments\.({modules})(?![\w])",
        r"obsolete.experiments.\1",
        text,
    )

    def block(match: re.Match[str]) -> str:
        names = re.findall(r"[A-Za-z_]\w*", match.group(2))
        if any(name in STAYING for name in names):
            return match.group(0)
        return (
            f"{match.group(1)}from obsolete.experiments import{match.group(2)}"
        )

    return re.sub(
        r"(?m)^(\s*)from experiments import(\s*\([^)]*\)|[^\n]*)",
        block,
        text,
    )


_PACKAGE_PATHS = "|".join(sorted(PACKAGES, key=len, reverse=True))
_REPORT_PATHS = "|".join(re.escape(r) for r in REPORTS)
_KEPT = (
    r"(?!/(?:kit_gateway_smoke|_smoke_launch|(?:ace_)?ladon_|x_ladon_agentic))"
)

PATH_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            rf"(?<!obsolete/)experiments/(output|previous|playbooks)\b{_KEPT}"
        ),
        r"obsolete/experiments/\1",
    ),
    (
        re.compile(r"(?<!obsolete/)experiments/campaigns\b(?!/ladon_v2)"),
        "obsolete/experiments/campaigns",
    ),
    (
        re.compile(
            rf"(?<!obsolete/)experiments/({_PACKAGE_PATHS})(?=[/\"'`])"
        ),
        r"obsolete/experiments/\1",
    ),
    (
        re.compile(rf"(?<!obsolete/)report/({_REPORT_PATHS})\b"),
        r"obsolete/report/\1",
    ),
    (
        re.compile(
            r'(?<!"obsolete" / )"experiments"\s*/\s*'
            r'"(output|previous|campaigns|playbooks)"'
        ),
        r'"obsolete" / "experiments" / "\1"',
    ),
    (
        re.compile(rf'(?<!"obsolete" / )"report"\s*/\s*"({_REPORT_PATHS})"'),
        r'"obsolete" / "report" / "\1"',
    ),
)


def rewrite_paths(text: str) -> str:
    loose = "|".join(re.escape(n) for n in _loose_names())
    if loose:
        text = re.sub(
            rf"(?<!obsolete/)experiments/({loose})\b",
            r"obsolete/experiments/\1",
            text,
        )
    for pattern, replacement in PATH_RULES:
        text = pattern.sub(replacement, text)
    return text


def source_files() -> list[Path]:
    """The source files the rewrite may touch."""
    files = [
        p
        for p in ROOT.iterdir()
        if p.is_file() and (p.suffix == ".py" or p.name == "Makefile")
    ]
    for entry in SOURCE_DIRS:
        path = ROOT / entry
        if path.is_file():
            files.append(path)
            continue
        for found in path.rglob("*"):
            if DATA.search(str(found.relative_to(ROOT))):
                continue
            source = found.suffix in (".py", ".mk")
            if found.is_file() and (source or found.name == TEMPLATE):
                files.append(found)
    return sorted(set(files))


def rewritten(path: Path) -> str:
    relative = str(path.relative_to(ROOT))
    text = rewrite_imports(path.read_text())
    if BY_HAND.match(relative):
        return text
    if path.name == "Makefile":
        kept = [
            line if line.startswith("\trm -rf ") else rewrite_paths(line)
            for line in text.splitlines(keepends=True)
        ]
        return "".join(kept)
    return rewrite_paths(text)


def apply_rewrite() -> list[str]:
    changed: list[str] = []
    for path in source_files():
        before = path.read_text()
        after = rewritten(path)
        if after != before:
            path.write_text(after)
            changed.append(str(path.relative_to(ROOT)))
    return changed


#####
##### Check
#####


def check() -> list[str]:
    """What is wrong after the migration; empty when all is in place."""
    problems: list[str] = []
    for name in (*PACKAGES, "previous", "playbooks"):
        if (ROOT / "experiments" / name).exists():
            problems.append(f"experiments/{name} is still in place")
        if not (OBSOLETE / "experiments" / name).exists():
            problems.append(f"obsolete/experiments/{name} is missing")
    problems += [
        f"experiments/{name} is still in place" for name in loose_scripts()
    ]
    for name in REPORTS:
        if (ROOT / "report" / name).exists():
            problems.append(f"report/{name} is still in place")
    if not (OBSOLETE / "README.md").exists():
        problems.append("obsolete/README.md is missing")
    stale = re.compile(rf"(?<![\w.])experiments\.({_modules()})(?![\w])")
    for path in source_files():
        if path.name == "move_obsolete.py":
            continue
        if stale.search(path.read_text()):
            problems.append(
                f"{path.relative_to(ROOT)} names a moved module by its "
                "old name"
            )
    return problems


def main() -> None:
    arguments = sys.argv[1:]
    if arguments == ["--check"]:
        problems = check()
        print("\n".join(problems) or "The old collection is in obsolete/.")
        raise SystemExit(1 if problems else 0)
    pairs = moves()
    if arguments == ["--apply"]:
        locks = _running()
        if locks:
            raise SystemExit(f"A launch holds a lock: {locks[:3]}")
        apply_moves(pairs)
        changed = apply_rewrite()
        print(f"Moved {len(pairs)} entries; rewrote {len(changed)} files.")
        return
    if arguments:
        raise SystemExit(__doc__)
    by_folder: dict[str, int] = {}
    for source, _ in pairs:
        folder = str(Path(source).parent)
        by_folder[folder] = by_folder.get(folder, 0) + 1
    for folder, count in by_folder.items():
        print(f"{count:4d} entries of {folder}/ -> obsolete/{folder}/")
    print(f"{len(pairs)} entries in all. Nothing moved (use --apply).")


if __name__ == "__main__":
    main()
