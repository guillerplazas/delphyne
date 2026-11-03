"""Night quota, finite schedules and prospective port gates; no inference."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sqlite3
import threading
import time
from typing import Any

import pytest

from ladon.v2 import night
from ladon.v2.artifacts import digest, save
from ladon.v2.concurrent import ConcurrentBudget, Coordinator
from ladon.v2.contracts import Cell, ConcurrentTrialSpec, Tariff, Usage
from ladon.v2.inference import Broker
from ladon.v2.journal import Journal
from ladon.v2.night_quota import CEILINGS, POLICY, QuotaGuard, QuotaStop
from ladon.v2.runner import preserve_replay_diagnostics


def observation(used: float = 39, **kwargs: Any) -> dict[str, Any]:
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "ordinary_usage_allowed": True,
        "quota_ok": True,
        "quota_rejected": False,
        "buckets": {
            "codex": {
                "primary": {
                    "usedPercent": used,
                    "windowDurationMins": 10080,
                    "resetsAt": POLICY["resets_at"],
                }
            }
        },
        **kwargs,
    }


def test_quota_requires_current_owner_read_and_persists_high_water(
    tmp_path: Path,
) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    with pytest.raises(QuotaStop, match="fresh"):
        guard.require("one")
    guard.observe(observation(60), "one")
    guard.require("one")
    with pytest.raises(QuotaStop, match="fresh"):
        guard.require("two")
    guard.observe(observation(59), "one")
    assert guard.high_water == 60
    restarted = QuotaGuard(tmp_path, POLICY)
    assert restarted.high_water == 60
    with pytest.raises(QuotaStop, match="fresh"):
        restarted.require("one")


def test_notification_never_grants_admission_but_can_stop_it(
    tmp_path: Path,
) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    guard.observe(
        observation(50, ordinary_usage_allowed=None, source="notification"),
        "one",
    )
    assert guard.reason is None
    with pytest.raises(QuotaStop, match="fresh"):
        guard.require("one")
    guard.observe(observation(76), "one")
    guard.require("one")
    guard.observe(
        observation(77, ordinary_usage_allowed=None, source="notification"),
        "one",
    )
    guard.observe(observation(39), "one")
    with pytest.raises(QuotaStop, match="reserve"):
        guard.require("one")
    assert QuotaGuard(tmp_path, POLICY).reason


@pytest.mark.parametrize("offset", [-6, -5, 2, 5, 6])
def test_only_bounded_notification_reset_jitter_is_tolerated(
    tmp_path: Path,
    offset: int,
) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    value = observation(42, ordinary_usage_allowed=None, source="notification")
    value["buckets"]["codex"]["primary"]["resetsAt"] += offset
    guard.observe(value, "one")
    assert (guard.reason is None) == (abs(offset) <= 5)
    with pytest.raises(QuotaStop):
        guard.require("one")  # Notifications never authorize a request.
    if abs(offset) <= 5:
        guard.observe(observation(42), "one")
        guard.require("one")
        value["buckets"]["codex"]["primary"]["usedPercent"] = 77
        guard.observe(value, "one")
        with pytest.raises(QuotaStop, match="reserve"):
            guard.require("one")


@pytest.mark.parametrize("offset", [-6, -5, 2, 5, 6])
def test_full_quota_read_uses_fixed_bounded_reset_window(
    tmp_path: Path, offset: int
) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    value = observation()
    value["buckets"]["codex"]["primary"]["resetsAt"] += offset
    guard.observe(value, "one")
    if abs(offset) <= 5:
        guard.require("one")
        assert guard.policy["resets_at"] == POLICY["resets_at"]
        value["buckets"]["codex"]["primary"]["usedPercent"] = 77
        guard.observe(value, "one")
        with pytest.raises(QuotaStop, match="reserve"):
            guard.require("one")
    else:
        with pytest.raises(QuotaStop, match="reset identity"):
            guard.require("one")


def test_reset_tolerance_cannot_walk_the_anchor(tmp_path: Path) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    value = observation(46)
    value["buckets"]["codex"]["primary"]["resetsAt"] += 5
    guard.observe(value, "one")
    guard.require("one")
    value["buckets"]["codex"]["primary"]["resetsAt"] += 5
    guard.observe(value, "one")
    with pytest.raises(QuotaStop, match="reset identity"):
        guard.require("one")


def quota_fixture(tmp_path: Path) -> tuple[Path, dict[str, Any]]:
    from runtime.paths import OMPHALOS_ROOT

    original = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/night-20261001"
    archive = original / "pre-admission-recovery"
    saved = json.loads((archive / "record.json").read_text())
    shutil.copyfile(original / "study.json", tmp_path / "study.json")
    for name in ("quota-state.json", "stopped.json"):
        shutil.copyfile(archive / name, tmp_path / name)
    shutil.copyfile(archive / "shared.sqlite3", tmp_path / "allowance.sqlite3")
    folder = tmp_path / saved["stage"]
    shutil.copytree(
        original / saved["stage"],
        folder,
        ignore=shutil.ignore_patterns("attempts", "__pycache__"),
    )
    shutil.copyfile(archive / "local.sqlite3", folder / "journal.sqlite3")
    attempt = folder / "attempts" / saved["attempt"]
    attempt.mkdir(parents=True)
    for name in saved["files"]:
        if name not in (
            "local.sqlite3",
            "shared.sqlite3",
            "quota-state.json",
            "stopped.json",
        ):
            shutil.copyfile(archive / name, attempt / name)
    return folder, saved


def test_known_prefix_quota_stop_resumes_exact_boundary_without_readmission(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ladon.v2 import cycle_recovery
    from ladon.v2.registration import load
    from ladon.v2.runner import run_cell

    folder, saved = quota_fixture(tmp_path)
    value = cycle_recovery.prepare(tmp_path)
    assert value is not None and value["previous_admissions"] == 23
    assert value["new_attempts"] == 0
    spec = load(folder)
    monkeypatch.setattr(
        "ladon.v2.runner.identity", lambda: spec.runtime_identity
    )
    active = Coordinator(
        tmp_path,
        value["study_identity"],
        workers=4,
        deadline=time.time() + 1000,
    )
    active.expected_host = None
    budget = ConcurrentBudget(tmp_path, value["study_identity"])

    def owning(_spec: Any) -> Coordinator:
        return active

    def shared(_spec: Any) -> ConcurrentBudget:
        return budget

    monkeypatch.setattr("ladon.v2.concurrent.coordinator", owning)
    monkeypatch.setattr("ladon.v2.study_budget.for_spec", shared)
    before = Journal(folder / "journal.sqlite3").read()
    shared_before = budget.read()
    cell = next(c for c in spec.cells if c.key + ":0" == value["attempt"])
    problems = json.loads((folder / "problems.json").read_text())

    class BoundaryReached(Exception):
        pass

    def capture(broker: Broker, payload: dict[str, Any], _event: Any) -> Any:
        assert payload == value["request"]
        assert broker.index == value["previous_admissions"]
        assert broker.resume_request is None
        assert (
            folder / "attempts" / value["attempt"] / "resume-boundary.json"
        ).exists()
        raise BoundaryReached()

    monkeypatch.setattr(Broker, "_ready_login", capture)
    with active.running(), pytest.raises(BoundaryReached):
        cycle_recovery.release_intent(tmp_path, value)
        active.work(
            lambda: run_cell(
                folder,
                folder / "snapshots/control",
                spec,
                cell,
                problems[cell.problem],
                resume=value,
            )
        )
    after = Journal(folder / "journal.sqlite3").read()
    assert before["requests"] == after["requests"]
    assert len(before["attempts"]) == len(after["attempts"]) == 12
    assert shared_before["requests"] == budget.read()["requests"]
    event = json.loads(
        next(
            e["value"]
            for e in after["events"]
            if e["id"] == "resume:" + value["attempt"]
        )
    )
    assert (
        event["remaining_seconds"]
        == spec.cell_seconds - saved["elapsed_seconds"]
    )
    assert event["new_attempt_reserved"] is False


def test_quota_recovery_rejects_unknown_prefix_receipt(tmp_path: Path) -> None:
    from ladon.v2 import cycle_recovery
    from ladon.v2.journal import Halt

    folder, saved = quota_fixture(tmp_path)
    with sqlite3.connect(folder / "journal.sqlite3") as db:
        db.execute(
            "UPDATE requests SET receipt=NULL,cost=NULL WHERE id=?",
            (saved["attempt"] + ":0",),
        )
    with pytest.raises(Halt, match="unresolved"):
        cycle_recovery.prepare(tmp_path)


def test_quota_recovery_rejects_a_dispatched_pending_turn(
    tmp_path: Path,
) -> None:
    from ladon.v2 import cycle_recovery
    from ladon.v2.journal import Halt

    folder, saved = quota_fixture(tmp_path)
    path = folder / "attempts" / saved["attempt"] / "events-23.jsonl"
    with path.open("a") as stream:
        stream.write(json.dumps({"method": "turn/started"}) + "\n")
    with pytest.raises(Halt, match="unadmitted boundary"):
        cycle_recovery.prepare(tmp_path)


@pytest.mark.parametrize(
    "fault",
    ["missing", "reset", "bool", "nan", "stale", "permission", "ambiguous"],
)
def test_unknown_quota_fails_closed(tmp_path: Path, fault: str) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    value = observation()
    window = value["buckets"]["codex"]["primary"]
    if fault == "missing":
        value["buckets"] = {}
    elif fault == "reset":
        window["resetsAt"] += 604800
    elif fault == "bool":
        window["usedPercent"] = False
    elif fault == "nan":
        window["usedPercent"] = float("nan")
    elif fault == "stale":
        value["observed_at"] = "2020-01-01T00:00:00+00:00"
    elif fault == "permission":
        value["ordinary_usage_allowed"] = None
    else:
        value["buckets"]["codex"]["secondary"] = dict(window)
    guard.observe(value, "one")
    with pytest.raises(QuotaStop, match="Unknown quota"):
        guard.require("one")


def test_stale_admission_does_not_reuse_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    guard = QuotaGuard(tmp_path, POLICY)
    guard.observe(observation(), "one")
    clock = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: clock + 31)
    with pytest.raises(QuotaStop, match="fresh"):
        guard.require("one")


def test_four_inflight_receipts_settle_after_shared_quota_stop(
    tmp_path: Path,
) -> None:
    record = {
        "protocol": "ladon-night-1",
        "ceilings": CEILINGS,
        "quota_policy": POLICY,
        "stages": ["train"],
    }
    save(tmp_path / "study.json", record)
    budget = ConcurrentBudget(tmp_path, digest(record))
    budget.create()
    spec = ConcurrentTrialSpec(
        "train",
        "codex_chatgpt",
        "test",
        "medium",
        tuple(Cell(f"t{i}", 0, "control", "train") for i in range(4)),
        {},
        {f"t{i}": f"t{i}" for i in range(4)},
        Tariff("test", "2026-10-01", 1, 0, 2),
        study_root=str(tmp_path),
        study_identity=digest(record),
    )
    journal = Journal(tmp_path / "train/journal.sqlite3")
    journal.create(spec)
    active = Coordinator(
        tmp_path, digest(record), workers=4, deadline=time.time() + 3600
    )
    admitted = threading.Barrier(4)
    stopped = threading.Barrier(4)

    def job(i: int) -> None:
        attempt = journal.begin(spec.cells[i], spec)
        assert active.quota
        active.quota.observe(observation(), spec.identity + ":" + attempt)
        request = journal.admit(attempt, {"i": i}, spec)
        admitted.wait(timeout=10)
        if i == 0:
            active.quota.observe(
                observation(77), spec.identity + ":" + attempt
            )
        stopped.wait(timeout=10)
        # The quota event never prevents an admitted response settling.
        journal.settle(request, Usage(100, 0, 10), spec, {})
        with pytest.raises(QuotaStop):
            journal.admit(attempt, {"next": i}, spec)
        journal.finish(attempt, {"solved": False})

    with active.running(), ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(active.work, lambda i=i: job(i)) for i in range(4)
        ]
        for future in futures:
            future.result(timeout=20)
        budget.check()
    assert len(budget.read()["requests"]) == 4
    assert all(r["cost"] is not None for r in budget.read()["requests"])


@pytest.mark.parametrize(
    "hours,finalist,draws,attempts",
    [
        (9, "h109_earlier", 2, 320),
        (7, "h109_earlier", 2, 240),
        (4, None, 1, 120),
        (2, None, 0, 0),
    ],
)
def test_schedule_fits_time_before_any_validation(
    hours: int, finalist: str | None, draws: int, attempts: int
) -> None:
    value = night.choose_schedule(
        finalist, now=night.LIVE_DEADLINE - hours * 3600, observed_rate=49
    )
    assert value["draws"] == draws and value["attempts"] == attempts
    assert value["planning_attempts_per_hour"] == 40
    assert not value["decision_uses_validation_outcomes"]


def test_registration_and_ports_match_initial_requests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*_: Any, **__: Any) -> Any:
        raise AssertionError("Offline qualification attempted inference")

    monkeypatch.setattr(Broker, "_ready_login", forbidden)
    record = night.prepare(tmp_path)
    assert record["ceilings"]["solver_attempts"] == 12 + 48 + 320
    assert record["ceilings"]["all_requests"] == 380 * 32 + 2
    assert len(record["tasks"]) == 2
    assert len(record["panels"]["train"]) == 16
    assert len(record["panels"]["validation"]) == 40
    assert record["quota_policy"]["ceiling_used_percent"] == 79
    assert night.check(tmp_path)["passed"]
    assert ConcurrentBudget(tmp_path, digest(record)).read()["requests"] == []


def test_replay_logs_survive_scratch_and_retain_hashes(tmp_path: Path) -> None:
    scratch = tmp_path / "scratch"
    logs = scratch / "rocq/logs"
    logs.mkdir(parents=True)
    (logs / "process-exits.jsonl").write_text(
        '{"reason":"connection_lost","generation":2,"exit":-9}\n'
    )
    (scratch / "worker.stderr").write_text("stack overflow\n")
    target = tmp_path / "evidence"
    preserve_replay_diagnostics(scratch, target)
    records = json.loads((target / "logs.json").read_text())
    assert len(records["files"]) == 2
    assert all(
        r["original_sha256"] == r["retained_sha256"] for r in records["files"]
    )
    assert (
        "generation"
        in (target / "logs/rocq/logs/process-exits.jsonl").read_text()
    )
