"""Real four-worker quota-stop prefixes; replay only, no model dispatch."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import sqlite3
import threading
import time
from typing import Any

import pytest

from ladon.v2 import cycle_recovery, cycle_repairs
from ladon.v2.artifacts import digest, file_sha, save
from ladon.v2.concurrent import ConcurrentBudget, Coordinator
from ladon.v2.contracts import ConcurrentTrialSpec
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal
from ladon.v2.registration import load
from ladon.v2.runner import run_cell
from runtime.paths import OMPHALOS_ROOT

STOP = "dbd38bd15d3456af6b45bd682eef2653f708e31f5646624bed3a7d9590e85d9e"


def fixture(root: Path) -> tuple[Path, dict[str, Any]]:
    original = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/night-20261001"
    archive = original / "pre-admission-recoveries" / STOP
    saved = json.loads((archive / "record.json").read_text())
    for name in ("study.json", "live-window.json"):
        shutil.copyfile(original / name, root / name)
    for name in ("quota-state.json", "stopped.json"):
        shutil.copyfile(archive / name, root / name)
    for name in ("pre-admission-recovery", "operational-revisions"):
        # Only revision 1 belongs to this immutable stopped-state fixture.
        if name == "operational-revisions":
            shutil.copytree(original / name / "01", root / name / "01")
        else:
            shutil.copytree(original / name, root / name)
    record = json.loads((root / "study.json").read_text())
    for stage in record["stages"]:
        source, target = original / stage, root / stage
        if not (source / "registration.json").exists():
            continue
        target.mkdir(parents=True, exist_ok=True)
        for name in ("registration.json", "journal.sqlite3", "problems.json"):
            if (source / name).exists():
                shutil.copyfile(source / name, target / name)
    folder = root / saved["stage"]
    shutil.copytree(
        original / saved["stage"] / "snapshots", folder / "snapshots"
    )
    shutil.copytree(archive / "attempts", folder / "attempts")
    shutil.copyfile(archive / "local.sqlite3", folder / "journal.sqlite3")
    shutil.copyfile(archive / "shared.sqlite3", root / "allowance.sqlite3")
    return folder, saved


@pytest.mark.parametrize("position", range(4))
def test_each_paid_prefix_reaches_exact_unadmitted_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, position: int
) -> None:
    folder, saved = fixture(tmp_path)
    batch = cycle_recovery.prepare(tmp_path)
    assert batch is not None and batch["new_attempts"] == 0
    values = cycle_recovery.pending(tmp_path)
    assert len(values) == 4
    wanted = saved["attempts"][position]
    value = next(
        v for v in values.values() if v["attempt"] == wanted["attempt"]
    )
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
    global_before = budget.read()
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
                folder / "snapshots" / cell.arm,
                spec,
                cell,
                problems[cell.problem],
                resume=value,
            )
        )
    after = Journal(folder / "journal.sqlite3").read()
    assert before["requests"] == after["requests"]
    assert len(before["attempts"]) == len(after["attempts"]) == 19
    assert global_before["requests"] == budget.read()["requests"]
    resume = json.loads(
        next(
            e["value"]
            for e in after["events"]
            if e["id"] == "resume:" + value["attempt"]
        )
    )
    assert (
        resume["remaining_seconds"]
        == spec.cell_seconds - wanted["elapsed_seconds"]
    )
    assert resume["new_attempt_reserved"] is False


def test_four_prefixes_resume_concurrently_without_new_reservations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder, _ = fixture(tmp_path)
    cycle_recovery.prepare(tmp_path)
    values = list(cycle_recovery.pending(tmp_path).values())
    spec = load(folder)
    assert isinstance(spec, ConcurrentTrialSpec)
    active = Coordinator(
        tmp_path,
        spec.study_identity,
        workers=4,
        deadline=time.time() + 1000,
    )
    active.expected_host = None
    budget = ConcurrentBudget(tmp_path, spec.study_identity)

    def owning(_spec: Any) -> Coordinator:
        return active

    def shared(_spec: Any) -> ConcurrentBudget:
        return budget

    monkeypatch.setattr("ladon.v2.concurrent.coordinator", owning)
    monkeypatch.setattr("ladon.v2.study_budget.for_spec", shared)
    before = budget.read()
    journal = Journal(folder / "journal.sqlite3")
    local_before = journal.read()
    barrier = threading.Barrier(4, timeout=30)

    def resume(value: dict[str, Any]) -> None:
        def job() -> None:
            journal.resume(
                spec,
                value["attempt"],
                spec.cell_seconds - value["elapsed_seconds"],
            )
            barrier.wait()

        active.work(job)

    with active.running(), ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(resume, values))
    after = journal.read()
    assert sum(a["state"] == "running" for a in after["attempts"]) == 4
    assert len(local_before["attempts"]) == len(after["attempts"]) == 19
    assert local_before["requests"] == after["requests"]
    assert before["requests"] == budget.read()["requests"]
    assert cycle_recovery.pending(tmp_path) == {}


@pytest.mark.parametrize("corruption", ["unknown", "dispatch", "confirmation"])
def test_multiworker_recovery_rejects_incomplete_evidence(
    tmp_path: Path, corruption: str
) -> None:
    folder, saved = fixture(tmp_path)
    attempt = saved["attempts"][0]
    if corruption == "unknown":
        with sqlite3.connect(folder / "journal.sqlite3") as db:
            db.execute(
                "UPDATE requests SET receipt=NULL,cost=NULL WHERE id=?",
                (attempt["attempt"] + ":0",),
            )
    elif corruption == "dispatch":
        path = (
            folder
            / "attempts"
            / attempt["attempt"]
            / f"events-{attempt['previous_admissions']}.jsonl"
        )
        with path.open("a") as stream:
            stream.write(
                json.dumps(
                    {
                        "method": "ladon/rpc_started",
                        "params": {"method": "turn/start"},
                    }
                )
                + "\n"
            )
    else:
        for path in (folder / "attempts").glob("*/events-*.jsonl"):
            events = [json.loads(s) for s in path.read_text().splitlines()]
            for event in events:
                if (
                    event.get("method") == "ladon/quota"
                    and event["params"].get("source") == "read"
                ):
                    event["params"]["buckets"]["codex"]["primary"][
                        "resetsAt"
                    ] = 1791191897
            path.write_text("".join(json.dumps(e) + "\n" for e in events))
    with pytest.raises(Halt, match="unresolved|unadmitted|two subsequent"):
        cycle_recovery.prepare(tmp_path)


def test_consumed_quota_recovery_does_not_acknowledge_unrelated_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder, _ = fixture(tmp_path)
    with sqlite3.connect(folder / "journal.sqlite3") as db:
        db.execute("UPDATE attempts SET state='failed' WHERE state='censored'")
    with sqlite3.connect(tmp_path / "allowance.sqlite3") as db:
        db.execute("UPDATE attempts SET state='failed' WHERE state='censored'")
    save(
        tmp_path / "stopped.json",
        {"reason": "Unrelated host failure"},
        immutable=False,
    )
    quota = tmp_path / "quota-state.json"
    save(
        quota,
        {
            "stop_reason": "Different quota uncertainty",
            "high_water_used_percent": 46,
        },
        immutable=False,
    )
    before = file_sha(quota)
    record = json.loads((tmp_path / "study.json").read_text())
    current = dict(cycle_repairs.current_manifest(tmp_path, record))
    current["ladon/v2/cycle_recovery.py"] = "tested-fixture-revision"

    def identity() -> dict[str, str]:
        return current

    monkeypatch.setattr(cycle_repairs, "code_identity", identity)
    evidence = tmp_path / "verification.json"
    save(evidence, {"passed": True, "code_manifest": current})
    budget = ConcurrentBudget(tmp_path, digest(record))
    ledger = budget.read()
    value = cycle_repairs.repair(tmp_path, evidence, "Unrelated tested repair")
    assert value["index"] == 2
    assert value["pre_admission_recovery"] is None
    assert file_sha(quota) == before
    assert budget.read() == ledger
    assert not (
        tmp_path / "operational-revisions/02/quota-before.json"
    ).exists()
