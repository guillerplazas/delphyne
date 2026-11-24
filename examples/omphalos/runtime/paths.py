"""Stable paths shared by Omphalos packages and both agent harnesses."""

from pathlib import Path

OMPHALOS_ROOT = Path(__file__).resolve().parent.parent

OBSOLETE_ROOT = OMPHALOS_ROOT / "obsolete"
"""The experiments of July to October 2026, their data and their reports
(`obsolete/README.md`). The folder mirrors the project, so a path
recorded in an old report (`experiments/campaigns/...`,
`report/ace_independent_audit/...`) is read relative to it. A module
that still reads those records names this constant."""


def recorded(path: str | Path) -> Path:
    """
    The file behind a project-relative path that an old record holds (a
    manifest, a frozen configuration). Such a path was written before the
    move of 2026-11-24, so the file is looked for in `obsolete/` first,
    then in the project.
    """
    moved = OBSOLETE_ROOT / path
    return moved if moved.exists() else OMPHALOS_ROOT / path
