"""Cohort accounting keeps shared preparation and unknown bills honest."""

import math
from pathlib import Path
from typing import Any

import pytest

from ladon.v2.artifacts import canonical, save
from ladon.v2.summary import accounting
from tools.reports import ladon_cohort


def bill(cost: float | None) -> dict[str, Any]:
    return accounting(
        {
            "requests": [
                {
                    "id": "request",
                    "cost": cost,
                    "receipt": canonical(
                        {
                            "usage": {
                                "input_tokens": 100,
                                "cached_input_tokens": 0,
                                "output_tokens": 10,
                                "reasoning_tokens": 5,
                            }
                        }
                    ),
                }
            ],
        }
    )


def test_cohort_deduplicates_preparation_and_preserves_unknown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    names = [f"run-{i}" for i in range(4)]
    folder = tmp_path / "cohort"
    save(
        folder / "authorization.json",
        {
            "runs": names,
            "run_ceiling": 4,
            "benchmark_attempt_ceiling": 952,
            "fresh_research_request_ceiling": 4,
        },
    )
    for name in names:
        save(tmp_path / name / "study.json", {})
        save(tmp_path / name / "run-exit.json", {"exit_code": 1})

    def summarize(path: Path) -> dict[str, Any]:
        index = names.index(path.name)
        measured = bill(None if index == 3 else 0.1)
        return {
            "campaign": path.name,
            "status": "incomplete",
            "finished": False,
            "registered_cells": 6,
            "attempted_cells": 1,
            "new_consumption": measured,
            "new_research": measured,
            "new_solver": accounting({}),
            "api_charge": 0,
            "candidates": [
                {
                    "source": "reused",
                    "origin": {"id": "same-original"},
                    "historical_accounting": bill(0.4),
                }
            ],
            "proposal_yield": {
                "fresh_requests": 1,
                "fresh_retained": 0,
                "fresh_gates_passed": 0,
                "fresh_mechanism_failures": 0,
                "fresh_validated": 0,
                "fresh_validation_practical_successes": 0,
            },
        }

    monkeypatch.setattr(ladon_cohort, "BASE", tmp_path)
    monkeypatch.setattr(ladon_cohort, "OMPHALOS_ROOT", tmp_path)
    monkeypatch.setattr(ladon_cohort, "summarize", summarize)
    value = ladon_cohort.report(folder)
    assert value["terminal_runs"] == 4 and value["finished_runs"] == 0
    assert value["attempted_cells"] == 4 and value["registered_cells"] == 24
    assert value["new_consumption"]["cost"] is None
    assert math.isclose(
        value["new_consumption"]["recorded_cost_lower_bound"], 0.3
    )
    assert value["new_consumption"]["unknown_cost_requests"] == 1
    assert value["historical_origins"] == 1
    assert value["historical_research_unique"]["cost"] == 0.4
    assert value["historical_research_unique"]["requests"] == 1
    dest = ladon_cohort.export(value, tmp_path / "report")
    assert (
        "recorded lower bound $0.30000000" in (dest / "cohort.md").read_text()
    )
    assert "1 unresolved receipt(s)" in (dest / "cohort.md").read_text()
    assert ladon_cohort.export(value, tmp_path / "report") == dest
    (dest / "runs.csv").write_text("altered")
    with pytest.raises(ValueError, match="after sealing"):
        ladon_cohort.export(value, tmp_path / "report")


def test_cohort_refuses_extra_or_duplicate_runs(tmp_path: Path) -> None:
    save(
        tmp_path / "authorization.json",
        {
            "runs": ["first", "first", "third", "fourth"],
            "run_ceiling": 4,
        },
    )
    with pytest.raises(ValueError, match="distinct authorized run"):
        ladon_cohort.report(tmp_path)
