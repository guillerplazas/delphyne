"""Censored exports retain missing measurements and known cost prefixes."""

import csv
import json
from pathlib import Path
from typing import Any

import pytest

from ladon.v2.contracts import Cell
from tools.reports.ladon_development_report import arms, export


def report() -> dict[str, Any]:
    control = Cell("problem", 0, "control", "validation")
    candidate = Cell("problem", 0, "candidate", "validation")
    return {
        "campaign": "fixture",
        "status": "finished",
        "new_total": {
            "requests": 3,
            "recorded_cost_lower_bound": 0.025,
            "unknown_cost_requests": 1,
        },
        "cells": [
            {
                "stage": "validation",
                "arm": "control",
                "problem": "problem",
                "replicate": 0,
                "state": "complete",
                "cost": 0.02,
                "solved": True,
                "qualified_solve": True,
            },
            {
                "stage": "validation",
                "arm": "candidate",
                "problem": "problem",
                "replicate": 0,
                "state": "censored",
                "cost": None,
                "solved": False,
                "qualified_solve": False,
            },
        ],
        "requests": [
            {
                "stage": "validation",
                "role": "solver",
                "request": control.key + ":0:0",
                "cost": 0.02,
            },
            {
                "stage": "validation",
                "role": "solver",
                "request": candidate.key + ":0:0",
                "cost": 0.005,
            },
            {
                "stage": "validation",
                "role": "solver",
                "request": candidate.key + ":0:1",
                "cost": None,
            },
        ],
        "opportunities": [],
        "limitations": ["Missing cost remains unavailable."],
        "outcome": {
            "reports": {
                "candidate": {
                    "complete": False,
                    "practical": {
                        "eligible": False,
                        "decision": "inconclusive",
                    },
                    "primary_p_holm": None,
                }
            }
        },
    }


def test_missing_cost_exports_without_imputation_or_losing_known_prefix(
    tmp_path: Path,
) -> None:
    original = report()
    rows = arms(original)
    candidate = next(r for r in rows if r["arm"] == "candidate")
    assert candidate["registered"] == candidate["attempted"] == 1
    assert candidate["complete_cost_cells"] == 0
    assert candidate["known_cost_lower_bound"] == 0.005
    assert candidate["complete_panel_cost"] is None
    assert candidate["unpriced_requests"] == 1
    folder = export(original, tmp_path)
    assert json.loads((folder / "summary.json").read_text()) == original
    assert "inconclusive and ineligible" in (folder / "summary.md").read_text()
    with (folder / "arms.csv").open() as stream:
        cells = list(csv.DictReader(stream))
    assert cells[1]["complete_panel_cost"] == ""
    assert cells[1]["known_cost_lower_bound"] == "0.005"
    assert export(original, tmp_path) == folder
    (folder / "arms.csv").write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        export(original, tmp_path)


def test_complete_comparison_can_be_reported_beside_missing_one(
    tmp_path: Path,
) -> None:
    value = report()
    value["outcome"]["reports"]["complete_candidate"] = {
        "complete": True,
        "practical": {"decision": "efficiency", "eligible": True},
        "solved_b": 8,
        "solved_a": 8,
        "cells": 10,
        "cost_ratio": 0.8,
        "primary_p_holm": 0.08,
        "effect_ci90": [-0.1, 0.1],
        "cost_ratio_ci90": [0.7, 0.9],
    }
    folder = export(value, tmp_path)
    text = (folder / "summary.md").read_text()
    assert "inconclusive and ineligible" in text
    assert "complete_candidate: efficiency" in text and "Holm p=0.08" in text
    assert (
        len(
            json.loads((folder / "summary.json").read_text())["outcome"][
                "reports"
            ]
        )
        == 2
    )
