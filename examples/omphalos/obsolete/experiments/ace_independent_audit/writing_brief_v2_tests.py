"""Offline checks for V2 accounting, baselines and preservation guards.

Both harnesses: pytest -q obsolete/experiments/ace_independent_audit/writing_brief_v2_tests.py
No solver, network, closed partition or historical driver is invoked.
"""

import math
from copy import deepcopy
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from . import writing_brief_v2 as brief
from . import writing_brief_v2_evidence as evidence


def test_percentage_columns_use_named_control_and_all_attempt_cost() -> None:
    panels: dict[str, Any] = {
        "plain": dict(
            n=80, solves=49, cost=1.86279672, cost_per_solve=1.86279672 / 49
        ),
        "assisted": dict(
            n=80, solves=56, cost=1.75434101, cost_per_solve=1.75434101 / 56
        ),
        "higher": dict(
            n=80, solves=53, cost=3.60115333, cost_per_solve=3.60115333 / 53
        ),
        "earlier": dict(
            n=80, solves=46, cost=1.63411179, cost_per_solve=1.63411179 / 46
        ),
    }
    text = brief.result_table(
        panels,
        [
            ("Automation", "assisted", "plain"),
            ("Money", "higher", "earlier"),
        ],
    )
    assert (
        "| Automation | 56/80 (70.0%) | 1.754 | 0.0313 | +14.3 | +5.8 |"
        in text
    )
    assert (
        "| Money | 53/80 (66.2%) | 3.601 | 0.0679 | +15.2 | -120.4 |" in text
    )


def test_coverage_uses_rates_when_partition_repetitions_differ() -> None:
    panels: dict[str, Any] = {
        "one": dict(n=40, solves=20, cost=1, cost_per_solve=0.05),
        "two": dict(n=80, solves=40, cost=2, cost_per_solve=0.05),
    }
    assert "| +0.0 | -100.0 |" in brief.result_table(
        panels, [("same coverage", "two", "one")]
    )


def test_zero_reference_does_not_invent_a_percentage() -> None:
    panels: dict[str, Any] = {
        "zero": dict(n=80, solves=0, cost=0, cost_per_solve=None),
        "one": dict(n=80, solves=1, cost=0.1, cost_per_solve=0.1),
    }
    assert "| — | — |" in brief.result_table(panels, [("one", "one", "zero")])


def test_failed_attempt_cost_is_preserved() -> None:
    rows: list[dict[str, Any]] = [
        dict(theorem="a", replicate=0, solved=True, cost=0.01),
        dict(theorem="b", replicate=0, solved=False, cost=0.09),
    ]
    result = evidence.summary(rows)
    assert result["n"] == 2 and result["solves"] == 1
    assert math.isclose(result["cost"], 0.1)
    assert math.isclose(result["cost_per_solve"], 0.1)
    assert result["failure_cost"] == 0.09


def test_duplicate_or_missing_observations_are_rejected() -> None:
    row = dict(theorem="a", replicate=0, solved=True, cost=0.01)
    with pytest.raises(ValueError, match="Missing or duplicated"):
        evidence.summary([row, row])
    with pytest.raises(ValueError, match="Missing or duplicated"):
        evidence.summary([])


def test_v1_change_blocks_rebuild_without_modifying_checkpoint() -> None:
    with (
        patch.object(
            brief, "read", return_value={"files": {"report/mock": "original"}}
        ),
        patch.object(brief, "sha", return_value="changed"),
    ):
        with pytest.raises(ValueError, match="V1 checkpoint changed"):
            brief.verify_checkpoint()


def test_changed_supplement_source_blocks_loading() -> None:
    with (
        patch.object(
            evidence,
            "read",
            return_value={"files": {"report/mock": "original"}},
        ),
        patch.object(evidence, "sha", return_value="changed"),
    ):
        with pytest.raises(ValueError, match="Supplement source changed"):
            evidence.load()


def test_dated_v2_snapshot_change_blocks_rebuild() -> None:
    with (
        patch.object(
            brief,
            "read",
            side_effect=[
                {"files": {}},
                {"files": {"report/previous.pdf": "original"}},
            ],
        ),
        patch.object(brief, "sha", return_value="changed"),
    ):
        with pytest.raises(ValueError, match="V2 checkpoint changed"):
            brief.verify_checkpoint()


def test_cache_diagnostic_allows_only_the_cache_policy_change() -> None:
    original: dict[str, Any] = {
        "payload": {"model": "author", "input": "fixed evidence"}
    }
    actual = deepcopy(original)
    actual["payload"]["extra_body"] = {
        "prompt_cache_options": {"mode": "explicit"}
    }
    evidence.verify_cache_pair(original, actual)
    assert "extra_body" not in original["payload"]


@pytest.mark.parametrize("field", ["model", "input"])
def test_cache_diagnostic_rejects_other_treatment_changes(field: str) -> None:
    original: dict[str, Any] = {
        "payload": {"model": "author", "input": "fixed evidence"}
    }
    actual = deepcopy(original)
    actual["payload"]["extra_body"] = {
        "prompt_cache_options": {"mode": "explicit"}
    }
    actual["payload"][field] = "changed"
    with pytest.raises(ValueError, match="changed model input"):
        evidence.verify_cache_pair(original, actual)


def test_composition_never_opens_referenced_files_or_exports_names() -> None:
    raw = (
        "# Synthetic list: no real statements or results.\n"
        + "\n".join(f"miniF2F/test/imo/synthetic_{i}.v" for i in range(40))
        + "\n"
    ).encode()
    with patch.object(Path, "open", side_effect=AssertionError("File access")):
        result = evidence.partition_composition(raw)
    assert result["problems"] == 40
    assert result["categories"]["imo"] == 40
    assert sum(result["categories"].values()) == 40
    assert "synthetic_" not in str(result)


@pytest.mark.parametrize(
    "bad_entry",
    [
        "miniF2F/test/imo/synthetic_0.v",  # Duplicate identity.
        "miniF2F/test/unknown/synthetic_39.v",  # Unknown category.
        "../miniF2F/test/imo/synthetic_39.v",  # Unexpected path.
        "",  # Incomplete partition.
    ],
)
def test_composition_rejects_invalid_or_incomplete_lists(
    bad_entry: str,
) -> None:
    raw = "\n".join(
        [f"miniF2F/test/imo/synthetic_{i}.v" for i in range(39)] + [bad_entry]
    ).encode()
    with pytest.raises(ValueError):
        evidence.partition_composition(raw)
