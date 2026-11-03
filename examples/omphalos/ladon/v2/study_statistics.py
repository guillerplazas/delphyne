"""Matched prover timing, separate from model cost and proof coverage."""

import json
from pathlib import Path
from typing import Any

from tools.analysis.paired_evaluation import (
    Observation,
    compare,
    cost_cluster_p,
)

from .contracts import TrialSpec
from .journal import Journal


def runtime_comparison(
    folder: Path, spec: TrialSpec, arm: str
) -> dict[str, Any]:
    rows = Journal(folder / "journal.sqlite3").read()
    by_cell = {a["cell"]: a for a in rows["attempts"]}
    observations: dict[str, dict[tuple[str, str], Observation]] = {
        "control": {},
        arm: {},
    }
    calls = {"control": 0, arm: 0}
    for cell in spec.cells:
        if cell.arm not in observations:
            continue
        attempt = by_cell.get(cell.key)
        if (
            attempt is None
            or attempt["state"] not in ("complete", "failed")
            or not attempt["result"]
        ):
            return {
                "complete": False,
                "ratio": None,
                "reason": "missing_timing",
            }
        result = json.loads(attempt["result"])
        if "prover_seconds" not in result or not result.get(
            "prover_timing_complete", False
        ):
            return {
                "complete": False,
                "ratio": None,
                "reason": "missing_timing",
            }
        observations[cell.arm][cell.problem, str(cell.replicate)] = (
            Observation(False, result["prover_seconds"])
        )
        calls[cell.arm] += result["prover_calls"]
    expected = sorted(observations["control"])
    groups = {c.problem: c.problem for c in spec.cells}
    a, b = observations["control"], observations[arm]
    report = compare(a, b, expected, families=groups)
    return {
        "complete": report["complete"],
        "ratio": report.get("cost_ratio"),
        "ratio_ci90": report.get("cost_ratio_ci90"),
        "p_two_sided": cost_cluster_p(a, b, expected, groups),
        "method_family_p_two_sided": cost_cluster_p(
            a, b, expected, spec.families
        ),
        "seconds_a": report.get("cost_a"),
        "seconds_b": report.get("cost_b"),
        "calls": calls,
        "unit": "host_observed_verification_seconds",
    }
