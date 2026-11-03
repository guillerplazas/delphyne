"""Missing usage consumes cells; only proven terminal interruptions can close."""

from dataclasses import replace
import json
from pathlib import Path
from typing import Any, Literal

import pytest

from ladon.v2.artifacts import digest, save
from ladon.v2.contracts import Cell, OutputTrialSpec, Tariff, Usage
from ladon.v2.evaluation import Result, evaluate
from ladon.v2.journal import Halt, Journal
from ladon.v2.solver_censoring import FAILURE, POLICY, censor
from ladon.v2.study_budget import OUTPUT_CEILINGS, StudyBudget
from ladon.v2.study_runner import primary_inference, require_closed_panel
from ladon.v2.task_contracts import practical


def fixture(
    root: Path,
    *,
    amended: bool = True,
    phase: Literal["train", "qualification"] = "train",
) -> tuple[StudyBudget, OutputTrialSpec, Journal, str]:
    record = {
        "protocol": "ladon-study-2",
        "ceilings": OUTPUT_CEILINGS,
        **({"solver_censoring": POLICY} if amended else {}),
    }
    save(root / "study.json", record)
    budget = StudyBudget(root, digest(record))
    budget.create()
    spec = OutputTrialSpec(
        phase,
        "codex_chatgpt",
        "test",
        "medium",
        (
            Cell("target", 0, "candidate", phase),
            Cell("target", 0, "control", phase),
        ),
        {},
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0.1, 2),
        study_root=str(root),
        study_identity=digest(record),
        output_control="output-control-2",
    )
    journal = Journal(root / phase / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    known = journal.admit(attempt, {}, spec)
    journal.settle(known, Usage(100, 0, 10), spec, {})
    request = journal.admit(attempt, {}, spec)
    journal.settle(request, None, spec, {"error_type": "Halt"})
    stop = {
        "request_id": request,
        "thread": "thread",
        "turn": "turn",
        "version": "output-control-2",
        "reason": "periodic_output",
        "elapsed_seconds": 40,
        "visible_bytes": 600,
    }
    sent = {**stop, "interrupt_rpc_id": 7}
    events: list[dict[str, Any]] = [
        {
            "method": "turn/started",
            "params": {
                "threadId": "thread",
                "turn": {"id": "turn", "status": "inProgress"},
            },
        },
        {"method": "ladon/output_stop", "params": stop},
        {"method": "ladon/interrupt_sent", "params": sent},
        {"id": 7, "result": {}},
        {
            "method": "turn/completed",
            "params": {
                "threadId": "thread",
                "turn": {"id": "turn", "status": "interrupted", "error": None},
            },
        },
        {
            "method": "ladon/settlement",
            "params": {
                **sent,
                "terminal": "interrupted",
                "authoritative": False,
                "interrupt_acknowledged": True,
                "evidence_error": None,
                "usage": None,
                "usage_updates": 0,
                "stop": sent,
            },
        },
    ]
    evidence = root / phase / "attempts" / attempt
    save(
        evidence / "failure.json",
        {"type": "Halt", "message": FAILURE, "elapsed_seconds": 120},
    )
    (evidence / "events-1.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in events)
    )
    return budget, spec, journal, attempt


def test_closure_preserves_bill_and_opportunity_then_allows_other_cell(
    tmp_path: Path,
) -> None:
    budget, spec, journal, attempt = fixture(tmp_path)
    original = journal.read()["requests"]
    with pytest.raises(Halt, match="unresolved"):
        budget.check()
    result = censor(tmp_path / "train", spec, attempt)
    assert result["cost"] is None and not result["solved"]
    assert journal.read()["requests"] == original
    assert len(budget.read()["attempts"]) == 1
    assert len(budget.read()["requests"]) == 2
    budget.check()
    with pytest.raises(Halt, match="cannot be retried"):
        journal.begin(spec.cells[0], spec)
    with pytest.raises(Halt, match="cannot be retried"):
        budget.resume(spec, attempt)
    with pytest.raises(Halt, match="cannot be retried"):
        budget.admit(spec, attempt + ":2")
    with pytest.raises(Halt, match="Conflicting terminal result"):
        journal.finish(attempt, {"solved": True})
    record = json.loads((tmp_path / "study.json").read_text())
    with pytest.raises(Halt, match="unconsumed"):
        require_closed_panel(tmp_path / "train", spec, record)
    next_attempt = journal.begin(spec.cells[1], spec)
    request = journal.admit(next_attempt, {}, spec)
    journal.settle(request, Usage(50, 0, 5), spec, {})
    journal.finish(next_attempt, {"solved": False})
    require_closed_panel(tmp_path / "train", spec, record)
    assert sum(q["cost"] is None for q in budget.read()["requests"]) == 1
    assert budget.read()["corrections"] == []


@pytest.mark.parametrize(
    "fault",
    [
        "no_ack",
        "no_terminal",
        "foreign_terminal",
        "completed",
        "failed",
        "quota",
        "error",
        "evidence_error",
        "wrong_request",
        "wrong_stop",
        "no_settlement",
        "duplicate_terminal",
        "rpc_error",
        "unexpected_failure",
    ],
)
def test_uncertain_or_contradictory_evidence_never_releases_admission(
    tmp_path: Path, fault: str
) -> None:
    budget, spec, journal, attempt = fixture(tmp_path)
    evidence = tmp_path / "train/attempts" / attempt
    path = evidence / "events-1.jsonl"
    events = [json.loads(line) for line in path.read_text().splitlines()]
    if fault == "no_ack":
        del events[3]
    elif fault == "no_terminal":
        del events[4]
    elif fault == "foreign_terminal":
        events[4]["params"]["threadId"] = "foreign"
    elif fault in ("completed", "failed"):
        events[4]["params"]["turn"]["status"] = fault
    elif fault == "quota":
        events.insert(
            0, {"method": "ladon/quota", "params": {"quota_rejected": True}}
        )
    elif fault == "error":
        events.insert(0, {"method": "error", "params": {}})
    elif fault == "evidence_error":
        events[-1]["params"]["evidence_error"] = "control_lane_overflow"
    elif fault == "wrong_request":
        events[-1]["params"]["request_id"] = "foreign"
    elif fault == "wrong_stop":
        events[1]["params"]["reason"] = "invalid_provider_evidence"
    elif fault == "no_settlement":
        events.pop()
    elif fault == "duplicate_terminal":
        events.insert(5, events[4])
    elif fault == "rpc_error":
        events[3] = {"id": 7, "error": {"message": "failed"}}
    elif fault == "unexpected_failure":
        save(
            evidence / "failure.json",
            {
                "type": "Halt",
                "message": "process survived",
                "elapsed_seconds": 120,
            },
            immutable=False,
        )
    path.write_text("".join(json.dumps(e) + "\n" for e in events))
    with pytest.raises(Halt):
        censor(tmp_path / "train", spec, attempt)
    assert journal.read()["attempts"][0]["state"] == "usage_unknown"
    with pytest.raises(Halt, match="unresolved"):
        budget.begin(spec, spec.cells[1], "other")


def test_closure_is_idempotent_and_crash_gap_stays_blocked(
    tmp_path: Path,
) -> None:
    budget, spec, journal, attempt = fixture(tmp_path)
    censor(tmp_path / "train", spec, attempt)
    original = journal.read()
    with budget.connect() as db:
        db.execute("DELETE FROM solver_censoring")
        db.execute("UPDATE attempts SET state='running'")
    with pytest.raises(Halt, match="unresolved"):
        budget.check()
    censor(tmp_path / "train", spec, attempt)
    censor(tmp_path / "train", spec, attempt)
    assert journal.read() == original
    assert len(budget.read()["requests"]) == 2


@pytest.mark.parametrize(
    "artifact", ["events-1.jsonl", "censored.json", "failure.json"]
)
def test_changed_evidence_blocks_further_work(
    tmp_path: Path, artifact: str
) -> None:
    budget, spec, _, attempt = fixture(tmp_path)
    censor(tmp_path / "train", spec, attempt)
    path = tmp_path / "train/attempts" / attempt / artifact
    path.write_text(path.read_text() + " ")
    with pytest.raises(Halt, match="changed"):
        budget.begin(spec, spec.cells[1], "other")


@pytest.mark.parametrize(
    "amended,phase,role",
    [
        (False, "train", "solver"),
        (True, "qualification", "solver"),
        (True, "train", "researcher"),
    ],
)
def test_amendment_cannot_apply_to_other_roles_or_stages(
    tmp_path: Path,
    amended: bool,
    phase: Literal["train", "qualification"],
    role: Literal["solver", "researcher"],
) -> None:
    _, spec, _, attempt = fixture(tmp_path, amended=amended, phase=phase)
    with pytest.raises(Halt, match="outside"):
        censor(tmp_path / phase, replace(spec, role=role), attempt)


def test_new_unconfirmed_unknown_still_blocks_after_prior_closure(
    tmp_path: Path,
) -> None:
    budget, spec, journal, attempt = fixture(tmp_path)
    censor(tmp_path / "train", spec, attempt)
    next_attempt = journal.begin(spec.cells[1], spec)
    request = journal.admit(next_attempt, {}, spec)
    journal.settle(request, None, spec, {})
    with pytest.raises(Halt, match="unresolved"):
        budget.check()


@pytest.mark.parametrize("unknown_arm", ["candidate", "control"])
def test_unknown_cost_is_inconclusive_and_cannot_qualify(
    tmp_path: Path, unknown_arm: str
) -> None:
    _, spec, _, _ = fixture(tmp_path)
    rows = [
        Result(
            c,
            False,
            None if c.arm == unknown_arm else 0.01,
            "censored" if c.arm == unknown_arm else "complete",
        )
        for c in spec.cells
    ]
    report = evaluate(spec, rows, "control", "candidate")
    assert not report["complete"]
    decision = practical(report)
    assert decision["decision"] == "inconclusive" and not decision["eligible"]


def test_missing_test_retains_its_place_in_holm_family() -> None:
    reports: dict[str, dict[str, Any]] = {
        "complete": {
            "complete": True,
            "primary_endpoint": "cost",
            "p_cost_two_sided": 0.04,
            "cost_ratio": 0.8,
        },
        "missing": {"complete": False, "primary_endpoint": "cost"},
    }
    primary_inference(reports)
    assert reports["complete"]["primary_p_holm"] == 0.08
    assert reports["missing"]["primary_p_holm"] is None
    assert not reports["missing"]["primary_statistical_support"]
    assert reports["complete"]["primary_family_size"] == 2


def test_execute_skips_consumed_cells_and_closes_a_new_confirmed_interrupt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ladon.v2 import study

    budget, spec, journal, attempt = fixture(tmp_path)
    censor(tmp_path / "train", spec, attempt)
    save(tmp_path / "train/problems.json", {"target": "unused"})
    dispatched: list[str] = []

    def interrupted(
        folder: Path,
        _snapshot: Path,
        trial: OutputTrialSpec,
        cell: Cell,
        _problem: str,
    ) -> dict[str, Any]:
        dispatched.append(cell.key)
        new_attempt = journal.begin(cell, trial)
        request = journal.admit(new_attempt, {}, trial)
        journal.settle(request, None, trial, {"error_type": "Halt"})
        evidence = folder / "attempts" / new_attempt
        save(
            evidence / "failure.json",
            {"type": "Halt", "message": FAILURE, "elapsed_seconds": 120},
        )
        original = folder / "attempts" / attempt / "events-1.jsonl"
        (evidence / "events-0.jsonl").write_text(
            original.read_text().replace(attempt + ":1", request)
        )
        raise Halt(FAILURE)

    monkeypatch.setattr(study, "run_cell", interrupted)
    study.execute(tmp_path / "train", spec)
    study.execute(tmp_path / "train", spec)
    assert dispatched == [spec.cells[1].key]
    assert len(budget.closed_solver(spec)) == 2
    assert len(journal.read()["attempts"]) == 2
