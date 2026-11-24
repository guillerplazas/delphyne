"""
The layout after the old experiments moved to `obsolete/` (2026-11-24):
the closed-data guard still recognizes the protected files there, no live
module names a moved package by its old name, and the folder is marked.

No file under `obsolete/experiments/{output,campaigns,previous}` is
opened or listed: the guard is asked about path strings only.
"""

from pathlib import Path

import pytest

from runtime import development_only
from runtime.paths import OBSOLETE_ROOT, OMPHALOS_ROOT
from tools.maintenance import move_obsolete


@pytest.mark.parametrize(
    "relative",
    [
        # Recognized by the folder they lie in.
        "experiments/output/coverage_20260911/test/D/cache.yaml",
        "experiments/campaigns/coverage_20260911/test_cells.json",
        "experiments/campaigns/ace_models_20260910/test.log",
        # Recognized by name, wherever they lie.
        "experiments/output/ace_online_x3-online-testX_agentic/x.yaml",
        "experiments/campaigns/coverage_20260911/registration.json",
    ],
)
def test_the_guard_refuses_closed_files_where_they_now_lie(
    relative: str,
) -> None:
    assert development_only.forbidden(str(OBSOLETE_ROOT / relative))


def test_the_guard_still_lets_development_files_through() -> None:
    allowed = (
        OBSOLETE_ROOT
        / "report/ace_independent_audit/writing_brief_v2/cells.csv",
        OBSOLETE_ROOT
        / "experiments/campaigns/ace_independent_audit/books/x.json",
        OMPHALOS_ROOT / "experiments/campaigns/e1_matrix/ledger.sqlite3",
    )
    assert not any(development_only.forbidden(str(p)) for p in allowed)


def test_the_migration_left_nothing_behind() -> None:
    assert move_obsolete.check() == []


def test_new_runs_do_not_land_in_the_obsolete_folder() -> None:
    from experiments.common import omphalos_launch
    from experiments.fresh import campaign

    for live in (campaign.CAMPAIGNS, omphalos_launch.LOG_DIR):
        assert OBSOLETE_ROOT not in Path(live).parents


def test_the_fresh_solver_reads_no_obsolete_template() -> None:
    from experiments.fresh import solver

    assert not any(d.startswith("obsolete") for d in solver.PROMPT_DIRS)
