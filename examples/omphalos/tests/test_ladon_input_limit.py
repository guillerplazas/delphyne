"""Input bounds end one known attempt; exact recovery never redispatches."""

from dataclasses import replace
import json
from pathlib import Path
import shutil
import sqlite3
import time
from typing import Any, cast

import pytest
from delphyne.stdlib.models import LLMRequest, UserMessage
from delphyne.utils.typing import pydantic_dump

from ladon.v2 import cycle_recovery, cycle_repairs, runner
from ladon.v2.artifacts import canonical, digest, file_sha, manifest, save
from ladon.v2.concurrent import ConcurrentBudget, Coordinator, execute
from ladon.v2.contracts import Usage
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal
from ladon.v2.registration import load
from ladon.v2.runner import CandidateFailure, run_cell
from runtime.paths import OMPHALOS_ROOT
from tests.test_ladon_concurrent import fixture as budget_fixture
from tests.test_ladon_time_budget import spec as basic_spec

OUT = (
    OMPHALOS_ROOT / "report/ladon_v2/night-20261001/offline-input-limit-repair"
)
EVIDENCE = OUT / "stopped-evidence"


def payload(size: int = 524289) -> dict[str, Any]:
    value = cast(
        dict[str, Any],
        pydantic_dump(
            LLMRequest, LLMRequest(chat=(UserMessage(""),), options={})
        ),
    )
    value["chat"][0]["content"] = "x" * (size - len(canonical(value).encode()))
    assert len(canonical(value).encode()) == size
    return value


@pytest.mark.parametrize("size", [524287, 524288, 524289])
def test_exact_input_boundary_without_provider_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, size: int
) -> None:
    spec = basic_spec()
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    broker = Broker(
        journal, spec, attempt, tmp_path / "attempt", time.monotonic() + 600
    )

    class ReadyBoundary(Exception):
        pass

    def readiness(*_: Any, **__: Any) -> Any:
        raise ReadyBoundary()

    monkeypatch.setattr(Broker, "_ready_login", readiness)
    with pytest.raises(CandidateFailure if size > 524288 else ReadyBoundary):
        broker.request(payload(size))
    assert journal.read()["requests"] == []
    path = tmp_path / "attempt/input-limit.json"
    assert path.exists() == (size > 524288)
    if path.exists():
        value = json.loads(path.read_text())
        assert value["request_bytes"] == size and value["admitted"] is False
        assert "request" not in value and value["limit_bytes"] == 524288


@pytest.mark.parametrize("unknown", [False, True])
def test_local_size_failure_cannot_erase_unknown_usage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, unknown: bool
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "target.v").write_text(
        "Theorem target : True. Proof. Admitted.\n"
    )
    spec = replace(
        basic_spec(), source_manifest=manifest(source, ["target.v"])
    )
    folder = tmp_path / "trial"
    journal = Journal(folder / "journal.sqlite3")
    journal.create(spec)

    def worker(*args: Any, **_: Any) -> dict[str, Any]:
        broker: Broker = args[3]
        key = journal.admit(broker.attempt, {}, spec)
        journal.settle(key, None if unknown else Usage(100, 0, 10), spec, {})
        broker.index = 1
        return broker.request(payload())

    monkeypatch.setattr(runner, "execute_worker", worker)
    with pytest.raises(CandidateFailure):
        run_cell(folder, source, spec, spec.cells[0], "target.v")
    state = journal.read()
    assert len(state["requests"]) == 1
    assert state["attempts"][0]["state"] == (
        "usage_unknown" if unknown else "failed"
    )
    assert (state["requests"][0]["cost"] is None) == unknown


def test_one_input_rejection_does_not_stop_other_workers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    budget, spec, journal, active = budget_fixture(tmp_path)
    folder = tmp_path / "train"
    save(
        folder / "problems.json",
        {c.problem: c.problem + ".v" for c in spec.cells},
    )

    def worker(
        folder: Path,
        _snapshot: Path,
        _spec: Any,
        cell: Any,
        _problem: str,
        **_: Any,
    ) -> dict[str, Any]:
        attempt = journal.begin(cell, spec)
        result = {"solved": False}
        if cell.problem == "t0":
            broker = Broker(
                journal,
                spec,
                attempt,
                folder / "attempts" / attempt,
                time.monotonic() + 600,
            )
            try:
                broker.request(payload())
            except CandidateFailure:
                journal.finish(attempt, result, state="failed")
                raise
        journal.finish(attempt, result)
        return result

    monkeypatch.setattr(runner, "run_cell", worker)
    with active.running():
        result = execute(folder, spec, active, workers=4)
        budget.check()
    states = [a["state"] for a in journal.read()["attempts"]]
    assert states.count("failed") == 1 and states.count("complete") == 7
    assert result["fault"] is None and result["unstarted"] == 0
    assert budget.read()["requests"] == []


def fixture(root: Path) -> Path:
    original = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/night-20261001"
    for name in (
        "study.json",
        "live-window.json",
        "quota-state.json",
        "stopped.json",
        "allowance.sqlite3",
        "operational-extension.json",
    ):
        shutil.copyfile(EVIDENCE / name, root / name)
    shutil.copyfile(
        OUT / "reconstructed-boundary.json",
        root / "input-boundary-reconstruction.json",
    )
    shutil.copytree(
        original / "pre-admission-recovery", root / "pre-admission-recovery"
    )
    for index in (1, 2, 3):
        name = f"operational-revisions/{index:02}"
        shutil.copytree(original / name, root / name)
        if index > 1:
            stop = json.loads((original / name / "stopped.json").read_text())
            name = "pre-admission-recoveries/" + digest(stop)
            shutil.copytree(original / name, root / name)
    study = json.loads((root / "study.json").read_text())
    for stage in study["stages"]:
        source, target = original / stage, root / stage
        if not (source / "registration.json").exists():
            continue
        target.mkdir(parents=True, exist_ok=True)
        for name in ("registration.json", "journal.sqlite3", "problems.json"):
            if (source / name).exists():
                shutil.copyfile(source / name, target / name)
    folder = root / "validation"
    shutil.copytree(original / "validation/snapshots", folder / "snapshots")
    shutil.copytree(EVIDENCE / "validation/attempts", folder / "attempts")
    shutil.copyfile(
        EVIDENCE / "validation/journal.sqlite3", folder / "journal.sqlite3"
    )
    return folder


@pytest.mark.parametrize("position", range(4))
def test_real_prefix_reaches_its_exact_boundary_without_an_admission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, position: int
) -> None:
    folder = fixture(tmp_path)
    batch = cycle_recovery.prepare(tmp_path)
    assert batch and batch["kind"] == "input_byte_boundary"
    values = list(cycle_recovery.pending(tmp_path).values())
    assert sorted(v["previous_admissions"] for v in values) == [4, 17, 20, 21]
    value = values[position]
    spec = load(folder)
    monkeypatch.setattr(runner, "identity", lambda: spec.runtime_identity)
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

    def capture(broker: Broker, request: dict[str, Any], _event: Any) -> Any:
        assert not value["expected_input_rejection"]
        assert request == value["request"] and broker.resume_request is None
        assert broker.index == value["previous_admissions"]
        raise BoundaryReached()

    monkeypatch.setattr(Broker, "_ready_login", capture)
    with (
        active.running(),
        pytest.raises(
            CandidateFailure
            if value["expected_input_rejection"]
            else BoundaryReached
        ),
    ):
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
    assert global_before["requests"] == budget.read()["requests"]
    assert len(before["attempts"]) == len(after["attempts"]) == 91
    evidence = folder / "attempts" / value["attempt"]
    boundary = json.loads((evidence / "resume-boundary.json").read_text())
    assert boundary["request"] == value["request"]
    assert boundary["fresh_inference_before_boundary"] == 0
    if value["expected_input_rejection"]:
        assert (
            next(a for a in after["attempts"] if a["id"] == value["attempt"])[
                "state"
            ]
            == "failed"
        )
        rejection = json.loads((evidence / "input-limit.json").read_text())
        assert rejection["request_sha256"] == digest(value["request"])
        assert rejection["request_bytes"] == 4256477
    resume = json.loads(
        next(
            e["value"]
            for e in after["events"]
            if e["id"] == "resume:" + value["attempt"]
        )
    )
    assert (
        resume["remaining_seconds"]
        == spec.cell_seconds - value["elapsed_seconds"]
    )
    assert resume["new_attempt_reserved"] is False


@pytest.mark.parametrize(
    "corruption", ["unknown", "dispatch", "request", "events", "resume"]
)
def test_input_recovery_rejects_unsafe_evidence(
    tmp_path: Path, corruption: str
) -> None:
    folder = fixture(tmp_path)
    with sqlite3.connect(folder / "journal.sqlite3") as db:
        attempt = db.execute(
            "SELECT id FROM attempts WHERE state='censored' ORDER BY id LIMIT 1"
        ).fetchone()[0]
        count = db.execute(
            "SELECT COUNT(*) FROM requests WHERE attempt=?", (attempt,)
        ).fetchone()[0]
        if corruption == "unknown":
            db.execute(
                "UPDATE requests SET receipt=NULL,cost=NULL WHERE id=?",
                (attempt + ":0",),
            )
        if corruption == "resume":
            db.execute(
                "INSERT INTO events VALUES (?,?)", ("resume:" + attempt, "{}")
            )
    if corruption == "dispatch":
        with (folder / "attempts" / attempt / f"events-{count}.jsonl").open(
            "a"
        ) as stream:
            stream.write(
                json.dumps(
                    {
                        "method": "ladon/rpc_started",
                        "params": {"operation": "turn/start"},
                    }
                )
                + "\n"
            )
    if corruption in ("request", "events"):
        path = tmp_path / "input-boundary-reconstruction.json"
        value = json.loads(path.read_text())
        value[
            "request_sha256"
            if corruption == "request"
            else "worker_events_sha256"
        ] = "wrong"
        save(path, value, immutable=False)
    with pytest.raises(Halt):
        cycle_recovery.prepare(tmp_path)


def test_fourth_revision_requires_new_approval_and_cannot_enable_a_fifth(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture(tmp_path)
    record = json.loads((tmp_path / "study.json").read_text())
    assert cycle_repairs.repair_limit(tmp_path, record) == 3
    with pytest.raises(Halt, match="allowance exhausted"):
        cycle_repairs.repair(tmp_path, tmp_path / "missing.json", "unapproved")
    value = json.loads((tmp_path / "operational-extension.json").read_text())
    value.update(
        protocol="ladon-night-fourth-repair-1",
        authorization="Offline fixture, not live approval",
        previous_revision_sha256=file_sha(
            tmp_path / "operational-revisions/03/revision.json"
        ),
        stopped_sha256=file_sha(tmp_path / "stopped.json"),
    )
    save(tmp_path / "operational-extension-4.json", value)
    current = {
        **cycle_repairs.current_manifest(tmp_path, record),
        "ladon/v2/inference.py": "tested-fixture",
    }
    monkeypatch.setattr(cycle_repairs, "code_identity", lambda: current)
    save(
        tmp_path / "fixture-verification.json",
        {"passed": True, "code_manifest": current},
    )
    revision = cycle_repairs.repair(
        tmp_path, tmp_path / "fixture-verification.json", "Offline fixture"
    )
    assert (
        revision["index"] == 4 and revision["allowances_replenished"] is False
    )
    assert len(cycle_recovery.pending(tmp_path)) == 4
    assert len(cycle_repairs.revisions(tmp_path)) == 4
    with pytest.raises(Halt, match="allowance exhausted"):
        cycle_repairs.repair(
            tmp_path, tmp_path / "fixture-verification.json", "Forbidden fifth"
        )
