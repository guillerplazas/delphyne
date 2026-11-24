"""
The independent audit's paid attempts, all of them.

The evidence pack first read the cell export of the October writing brief
(`writing_brief_v2/cells.csv`). That export leaves out three panels the
audit ran and reports: the playbooks B1, B2 and P1 on trainX. A document
that claims to rest on the audit has to rest on all of its runs, so this
module joins the export with the audit's own cell list
(`report/ace_independent_audit/fresh_cells.json`) and checks that the two
agree wherever they overlap.

Only frozen-configuration panels are returned: paid model runs at the
original $0.10 allowance, 40 problems and two draws per partition and
configuration. The audit's online-learning passes (`online_*`), where the
playbook changes during the pass, are a different kind of run and are left
out. Replays at lower allowances are not read here either: they are
recomputed from these attempts (`tools/analysis/stop_rule_replay.py`).

One attempt has no final bill: a request of B1 on trainX timed out and the
audit keeps its upper liability. Rows carry `cost_exact` so that a table
can say so.

Rows use the export's columns. No model call; trainX and validationX only.
"""

from runtime.paths import OBSOLETE_ROOT

# pyright: strict

import csv
import json
from collections.abc import Mapping, Sequence
from functools import cache
from typing import Any, cast

AUDIT = OBSOLETE_ROOT / "report/ace_independent_audit"
EXPORT = AUDIT / "writing_brief_v2/cells.csv"
FRESH = AUDIT / "fresh_cells.json"
PAID = "paid model run"
ALLOWANCE = "0.1"
ONLINE = "online_"
TOLERANCE = 1e-9

Row = Mapping[str, str]
Key = tuple[str, str, str, str]


def _key(row: Row) -> Key:
    return (row["stage"], row["arm"], row["theorem"], row["replicate"])


def _fresh_rows() -> list[dict[str, str]]:
    raw: Any = json.loads(FRESH.read_text())
    rows: list[dict[str, str]] = []
    for cell in cast(Sequence[Mapping[str, Any]], raw):
        if str(cell["arm"]).startswith(ONLINE):
            continue
        rows.append(
            dict(
                stage=str(cell["stage"]),
                arm=str(cell["arm"]),
                allowance=ALLOWANCE,
                theorem=str(cell["theorem"]),
                replicate=str(cell["seed"]),
                solved=str(bool(cell["solved"])),
                cost=repr(float(cell["costs"]["price"])),
                evidence=PAID,
                cell=str(cell["cell"]),
                raw_directory=str(cell["path"]),
                category="",
                category_group="",
                cost_exact=str(bool(cell["exact_cost"])),
            )
        )
    return rows


@cache
def paid_rows() -> tuple[Row, ...]:
    """Every paid attempt of a frozen configuration at the original
    allowance: the export's rows, then the panels only the audit's own
    cell list holds."""
    with EXPORT.open() as f:
        exported = [
            {**row, "cost_exact": "True"}
            for row in csv.DictReader(f)
            if row["evidence"] == PAID and row["allowance"] == ALLOWANCE
        ]
    by_key = {_key(row): row for row in exported}
    panels = {(row["stage"], row["arm"]) for row in exported}
    added: list[Row] = []
    for row in _fresh_rows():
        known = by_key.get(_key(row))
        if known is None:
            assert (row["stage"], row["arm"]) not in panels, (
                f"{row['cell']}: cell missing from an exported panel"
            )
            added.append(row)
            continue
        assert (
            known["solved"] == row["solved"]
            and known["raw_directory"] == row["raw_directory"]
            and abs(float(known["cost"]) - float(row["cost"])) < TOLERANCE
        ), f"{row['cell']}: export and audit cell list disagree"
    return (*exported, *added)


def inexact_panels() -> set[tuple[str, str]]:
    """(stage, configuration) panels holding an attempt without a final
    bill, whose cost is the audit's upper liability."""
    return {
        (row["stage"], row["arm"])
        for row in paid_rows()
        if row["cost_exact"] != "True"
    }
