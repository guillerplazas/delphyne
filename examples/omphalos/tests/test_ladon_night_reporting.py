"""A failed replay stays immutable and cannot abort unrelated audit rows."""

import json
from pathlib import Path
import time
from types import SimpleNamespace
from typing import Any

import pytest

from ladon.v2 import night_report
from ladon.v2.artifacts import save
from ladon.v2.contracts import ConcurrentTrialSpec
from ladon.v2.journal import Halt
from tests.test_ladon_concurrent import fixture


def test_written_mismatch_survives_exception_and_audit_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, spec, _, _ = fixture(tmp_path)
    save(
        tmp_path / "study.json",
        {"report_deadline": time.time() + 3600},
        immutable=False,
    )
    save(tmp_path / "train/registration.json", {})
    attempts = [
        {"id": c.key + ":0", "cell": c.key, "state": "complete"}
        for c in spec.cells[:2]
    ]
    calls: list[str] = []

    def journal(_: Path) -> Any:
        return SimpleNamespace(read=lambda: {"attempts": attempts})

    def load(_: Path) -> ConcurrentTrialSpec:
        return spec

    def replay(
        folder: Path, _snapshot: Path, _spec: Any, attempt: str, **_: Any
    ) -> dict[str, Any]:
        calls.append(attempt)
        outcome = {
            "passed": attempt != attempts[0]["id"],
            "calls": 10,
            "fresh_inference": 0,
        }
        save(folder / "attempts" / attempt / "replay.json", outcome)
        if not outcome["passed"]:
            raise Halt("Exact strategy replay mismatch")
        return outcome

    monkeypatch.setattr(night_report, "Journal", journal)
    monkeypatch.setattr(night_report, "load", load)
    monkeypatch.setattr(night_report, "replay_cell", replay)
    result = night_report.audit(tmp_path, phases=("train",))
    assert result["completed_trajectories"] == 2
    assert result["passed_trajectories"] == result["failed_trajectories"] == 1
    failed = next(r for r in result["rows"] if not r["passed"])
    assert failed["calls"] == 10 and failed["error_type"] == "Halt"
    path = tmp_path / "train/attempts" / attempts[0]["id"] / "replay.json"
    before = path.read_bytes()
    assert json.loads(before) == {
        "passed": False,
        "calls": 10,
        "fresh_inference": 0,
    }
    save(tmp_path / "study.json", {"report_deadline": 0}, immutable=False)
    assert night_report.audit(tmp_path, phases=("train",)) == result
    assert len(calls) == 2 and path.read_bytes() == before


@pytest.mark.parametrize(
    ("endpoint", "effect", "p", "complete", "exposed", "expected"),
    [
        ("cost", -1, 0.05, True, True, True),
        ("cost", 1, 0.05, True, True, False),
        ("cost", 0, 0.05, True, True, False),
        ("coverage", 1, 0.05, True, True, True),
        ("coverage", -1, 0.05, True, True, False),
        ("coverage", 1, 0.10, True, True, False),
        ("coverage", 1, 0.05, False, True, False),
        ("coverage", 1, 0.05, True, False, False),
    ],
)
def test_statistical_support_requires_favorable_primary_effect(
    endpoint: str,
    effect: int,
    p: float,
    complete: bool,
    exposed: bool,
    expected: bool,
) -> None:
    report = {
        "primary_endpoint": endpoint,
        "complete": complete,
        "exposure_eligible": exposed,
        "cost_a": 2,
        "cost_b": 2 + effect,
        "solved_a": 5,
        "solved_b": 5 + effect,
    }
    assert night_report.supported_primary(report, p) is expected
