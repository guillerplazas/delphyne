"""Concurrent accounting, capacity evidence and crash boundaries, no inference."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import json
from pathlib import Path
import threading
import time
from typing import Any

import pytest

from ladon.v2.artifacts import digest, save
from ladon.v2.concurrent import (
    CEILINGS,
    ConcurrentBudget,
    Coordinator,
    LaunchDeferred,
    close_attempt,
)
from ladon.v2.contracts import (
    Cell,
    ConcurrentTrialSpec,
    Tariff,
    Usage,
    decode_spec,
)
from ladon.v2.failure_evidence import capacity
from ladon.v2.journal import Halt, Journal
from ladon.v2.output_control import Limits
from tests.test_ladon_output_control import Fake, terminal


def fixture(
    root: Path, *, ceiling: int = 120
) -> tuple[ConcurrentBudget, ConcurrentTrialSpec, Journal, Coordinator]:
    record = {
        "protocol": "ladon-cycles-1",
        "ceilings": {**CEILINGS, "solver_attempts": ceiling},
    }
    save(root / "study.json", record)
    budget = ConcurrentBudget(root, digest(record))
    budget.create()
    spec = ConcurrentTrialSpec(
        "train",
        "codex_chatgpt",
        "test",
        "medium",
        tuple(Cell(f"t{i}", 0, "control", "train") for i in range(8)),
        {},
        {f"t{i}": f"t{i}" for i in range(8)},
        Tariff("test", "2026-09-30", 1, 0, 2),
        study_root=str(root),
        study_identity=digest(record),
    )
    journal = Journal(root / "train/journal.sqlite3")
    journal.create(spec)
    active = Coordinator(
        root, digest(record), workers=4, deadline=time.time() + 14400
    )
    return budget, spec, journal, active


def failure_events(request: str) -> list[dict[str, Any]]:
    error = {
        "codexErrorInfo": "serverOverloaded",
        "message": "Selected model is at capacity.",
    }
    final = terminal("failed")
    final["params"]["turn"].update(error=error, items=[])
    return [
        {
            "method": "error",
            "params": {
                "threadId": "thread",
                "turnId": "turn",
                "error": error,
                "willRetry": False,
            },
        },
        final,
        {"id": 1, "result": {"turn": {"id": "turn", "status": "inProgress"}}},
        {
            "method": "ladon/settlement",
            "params": {
                "request_id": request,
                "thread": "thread",
                "turn": "turn",
                "version": "output-control-3",
                "authoritative": False,
                "terminal": "failed",
                "usage": None,
                "usage_updates": 0,
                "provider_error": error,
                "evidence_error": "provider_failure",
                "interrupt_error": None,
                "interrupt_rpc_id": None,
                "start_rpc_id": 1,
            },
        },
    ]


def write_events(path: Path, events: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in events))


def test_v4_round_trip_preserves_old_contracts(tmp_path: Path) -> None:
    _, spec, _, _ = fixture(tmp_path)
    assert decode_spec(asdict(spec)) == spec
    with pytest.raises(ValueError):
        replace(spec, output_control="output-control-2")


def test_four_owned_pending_requests_settle_without_crossing_attempts(
    tmp_path: Path,
) -> None:
    budget, spec, journal, active = fixture(tmp_path)
    barrier = threading.Barrier(4)

    def job(i: int) -> None:
        attempt = journal.begin(spec.cells[i], spec)
        request = journal.admit(attempt, {"i": i}, spec)
        barrier.wait(timeout=10)
        journal.settle(request, Usage(100, 0, 10), spec, {})
        journal.finish(attempt, {"solved": False})

    with active.running(), ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(active.work, lambda i=i: job(i)) for i in range(4)
        ]
        for f in futures:
            f.result(timeout=15)
        budget.check()
    state = budget.read()
    assert len(state["requests"]) == 4
    assert all(a["state"] == "complete" for a in state["attempts"])
    assert all(abs(q["cost"] - 0.00012) < 1e-12 for q in state["requests"])


def test_atomic_ceiling_and_no_redispatch(tmp_path: Path) -> None:
    budget, spec, journal, active = fixture(tmp_path, ceiling=1)
    with active.running():

        def first() -> None:
            attempt = journal.begin(spec.cells[0], spec)
            journal.finish(attempt, {"solved": False})

        active.work(first)
        with pytest.raises(Halt, match="allowance"):
            active.work(lambda: journal.begin(spec.cells[1], spec))
    assert len(budget.read()["attempts"]) == 1


@pytest.mark.parametrize(
    "gap", ["pending", "global_only", "settled_global_only"]
)
def test_restart_never_reuses_orphaned_reservations(
    tmp_path: Path, gap: str
) -> None:
    budget, spec, journal, active = fixture(tmp_path)
    with active.running():
        attempt = journal.begin(spec.cells[0], spec)
        request = journal.admit(attempt, {}, spec)
        if gap == "global_only":
            with journal.transaction() as db:
                db.execute("DELETE FROM requests")
        if gap == "settled_global_only":
            with budget.connect() as db:
                db.execute("UPDATE requests SET receipt='null'")
        # Simulate process loss, not graceful worker completion.
        active.owners.clear()
    fresh = Coordinator(
        tmp_path, spec.study_identity, workers=4, deadline=time.time() + 1000
    )
    with pytest.raises(Halt):
        with fresh.running():
            pass
    assert budget.read()["requests"][0]["id"] == spec.identity + ":" + request


def test_capacity_remains_unknown_and_consumed_then_other_cell_proceeds(
    tmp_path: Path,
) -> None:
    budget, spec, journal, active = fixture(tmp_path)
    with active.running():

        def failed() -> None:
            attempt = journal.begin(spec.cells[0], spec)
            request = journal.admit(attempt, {}, spec)
            native = tmp_path / "train/attempts" / attempt / "events-0.jsonl"
            write_events(native, failure_events(request))
            journal.settle(request, None, spec, {})
            close_attempt(tmp_path / "train", spec, attempt)

        active.work(failed)
        assert active.cooldown_until > time.time() + 59
        budget.check()

        def other() -> None:
            attempt = journal.begin(spec.cells[1], spec)
            journal.finish(attempt, {"solved": False})

        with pytest.raises(LaunchDeferred):
            active.work(other)
        assert active.fault is None
        active.cooldown_until = 0  # Advance the launch gate without sleeping.
        active.work(other)
        with pytest.raises(Halt, match="cannot be retried"):
            journal.begin(spec.cells[0], spec)
    assert budget.read()["requests"][0]["cost"] is None
    assert len(budget.read()["attempts"]) == 2


@pytest.mark.parametrize(
    "fault",
    [
        "foreign",
        "quota",
        "usage",
        "extra_terminal",
        "retry",
        "missing_terminal",
        "foreign_start",
        "extra_rpc",
    ],
)
def test_capacity_classification_is_narrow(tmp_path: Path, fault: str) -> None:
    events = failure_events("request")
    if fault == "foreign":
        events[0]["params"]["turnId"] = "foreign"
    elif fault == "quota":
        events.insert(
            0, {"method": "ladon/quota", "params": {"quota_ok": False}}
        )
    elif fault == "usage":
        events[-1]["params"]["usage_updates"] = 1
    elif fault == "extra_terminal":
        events.insert(1, terminal())
    elif fault == "retry":
        events[0]["params"]["willRetry"] = True
    elif fault == "foreign_start":
        events[2]["result"]["turn"]["id"] = "foreign"
    elif fault == "extra_rpc":
        events.insert(2, {"id": 99, "result": {}})
    else:
        events.pop(1)
    path = tmp_path / "events.jsonl"
    write_events(path, events)
    with pytest.raises(Halt):
        capacity(path, "request")


def test_failure_does_not_interrupt_a_dead_turn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [0.0]
    monkeypatch.setattr(
        "ladon.v2.output_control.time.monotonic", lambda: clock[0]
    )
    driver = Fake(failure_events("request")[:2], clock)
    driver.control = Limits(
        "solver", 600, "request", version="output-control-3"
    )
    with pytest.raises(Halt, match="Provider turn failed"):
        driver.complete("", {}, model="test", effort="medium")
    assert [e["method"] for e in driver.sent] == ["turn/start"]
    assert (
        driver.recorded[-1]["params"]["provider_error"]["codexErrorInfo"]
        == "serverOverloaded"
    )
    assert clock == [0.0]


def test_cooldown_escalation_and_circuit_breaker(tmp_path: Path) -> None:
    _, _, _, active = fixture(tmp_path)
    for i, delay in enumerate((60, 120, 240)):
        active.capacity_failure(str(i))
        assert delay - 1 < active.cooldown_until - time.time() <= delay
    assert active.fault and "Three provider capacity" in active.fault
    assert len(json.loads(active.events_path.read_text())) == 3


def test_known_settlement_resets_backoff_but_not_failure_window(
    tmp_path: Path,
) -> None:
    _, _, _, active = fixture(tmp_path)
    active.capacity_failure("a", known_settlements=0)
    active.capacity_failure("b", known_settlements=1)
    assert 59 < active.cooldown_until - time.time() <= 60
    active.capacity_failure("c", known_settlements=2)
    assert active.fault and "Three provider capacity" in active.fault


def test_host_change_blocks_before_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    budget, spec, journal, active = fixture(tmp_path)
    active.expected_host = {"fixture": "original"}
    monkeypatch.setattr(
        "ladon.v2.study_runner.code_identity", lambda: {"fixture": "changed"}
    )
    with active.running(), pytest.raises(Halt, match="host sources changed"):
        active.work(lambda: journal.begin(spec.cells[0], spec))
    assert budget.read()["attempts"] == []


def test_contended_attempt_ceiling_reserves_exactly_once(
    tmp_path: Path,
) -> None:
    budget, spec, journal, active = fixture(tmp_path, ceiling=1)
    barrier = threading.Barrier(4)

    def job(i: int) -> bool:
        barrier.wait(timeout=10)
        try:
            attempt = journal.begin(spec.cells[i], spec)
            journal.finish(attempt, {"solved": False})
        except Halt:
            return False
        return True

    with active.running(), ThreadPoolExecutor(max_workers=4) as pool:
        results = [
            pool.submit(active.work, lambda i=i: job(i)) for i in range(4)
        ]
        assert sum(f.result(timeout=15) for f in results) == 1
    assert len(budget.read()["attempts"]) == 1
