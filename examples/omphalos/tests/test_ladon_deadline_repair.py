"""Offline timeout regressions and exact continuation of three paid prefixes."""

import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time
from typing import Any, cast

import pytest
from delphyne.stdlib.models import LLMRequest, UserMessage
from delphyne.utils.typing import pydantic_dump

from ladon.v2 import codex, cycle_recovery, cycle_repairs
from ladon.v2.artifacts import digest, file_sha, save
from ladon.v2.concurrent import ConcurrentBudget, Coordinator
from ladon.v2.contracts import Cell, Tariff, TimeBudgetExhausted, TrialSpec
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal
from ladon.v2.registration import load
from ladon.v2.runner import run_cell
from runtime.paths import OMPHALOS_ROOT

EVIDENCE = (
    OMPHALOS_ROOT
    / "report/ladon_v2/night-20261001/offline-timeout-repair/stopped-evidence"
)


@pytest.mark.parametrize(
    "mode", ["reserve", "early", "version", "missing", "exit"]
)
def test_real_version_check_obeys_existing_readiness_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    spec = TrialSpec(
        "version-timeout-fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "train"),),
        {},
        {"target": "target"},
        Tariff("test", "2026-10-01", 1, 0.1, 2),
    )
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    clock = [539.992 if mode == "reserve" else 0.0]
    timeouts: list[float] = []

    def version(
        args: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        assert args == ["codex", "--version"]
        if mode == "version":
            return subprocess.CompletedProcess(args, 0, "codex-cli wrong")
        if mode == "missing":
            raise FileNotFoundError("codex")
        if mode == "exit":
            raise subprocess.CalledProcessError(2, args)
        limit = float(kwargs["timeout"])
        timeouts.append(limit)
        clock[0] += limit + 0.001
        raise subprocess.TimeoutExpired(args, limit)

    def sleep(seconds: float) -> None:
        clock[0] += seconds

    def forbidden(*_: Any, **__: Any) -> Any:
        pytest.fail("Version-check regression attempted to launch app-server")

    monkeypatch.setattr(codex.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(codex.time, "sleep", sleep)
    monkeypatch.setattr(codex.subprocess, "run", version)
    monkeypatch.setattr(codex.subprocess, "Popen", forbidden)
    broker = Broker(journal, spec, attempt, tmp_path / "evidence", 600)
    payload = cast(
        dict[str, Any],
        pydantic_dump(
            LLMRequest, LLMRequest(chat=(UserMessage("fixture"),), options={})
        ),
    )
    error = {
        "reserve": TimeBudgetExhausted,
        "early": TimeoutError,
        "version": Halt,
        "missing": FileNotFoundError,
        "exit": subprocess.CalledProcessError,
    }[mode]
    with pytest.raises(error) as raised:
        broker.request(payload)
    assert journal.read()["requests"] == []
    assert broker.login is None
    if mode == "reserve":
        assert len(timeouts) == 1 and abs(timeouts[0] - 0.008) < 1e-9
        stop = json.loads((tmp_path / "evidence/time-budget.json").read_text())
        assert stop["admitted"] is False and stop["request_index"] == 0
        assert stop["remaining_seconds"] <= 60
    else:
        assert not (tmp_path / "evidence/time-budget.json").exists()
    if mode == "early":
        assert timeouts == [10, 10]
        assert isinstance(raised.value.__cause__, subprocess.TimeoutExpired)
        assert clock[0] < 60
    if mode in ("early", "reserve"):
        events = [
            json.loads(s)
            for s in (tmp_path / "evidence/events-0.jsonl")
            .read_text()
            .splitlines()
        ]
        assert all(e["params"]["category"] == "timeout" for e in events)
        assert all(e["params"]["inference_admitted"] is False for e in events)


def fixture(root: Path) -> Path:
    original = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/night-20261001"
    for name in (
        "study.json",
        "live-window.json",
        "quota-state.json",
        "stopped.json",
        "allowance.sqlite3",
    ):
        shutil.copyfile(EVIDENCE / name, root / name)
    for name in (
        "pre-admission-recovery",
        "pre-admission-recoveries/dbd38bd15d3456af6b45bd682eef2653f708e31f5646624bed3a7d9590e85d9e",
        "operational-revisions/01",
        "operational-revisions/02",
    ):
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


@pytest.mark.parametrize("position", range(3))
def test_collateral_prefix_reaches_exact_boundary_without_new_admission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, position: int
) -> None:
    folder = fixture(tmp_path)
    original_stop = file_sha(tmp_path / "stopped.json")
    original_quota = file_sha(tmp_path / "quota-state.json")
    batch = cycle_recovery.prepare(tmp_path)
    assert batch and batch["kind"] == "readiness_time_boundary"
    values = list(cycle_recovery.pending(tmp_path).values())
    assert sorted(v["previous_admissions"] for v in values) == [3, 6, 9]
    assert batch["retained_failed_attempt"] not in {
        v["attempt"] for v in values
    }
    value = values[position]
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
        saved = json.loads(
            (
                folder / "attempts" / value["attempt"] / "resume-boundary.json"
            ).read_text()
        )
        assert saved["fresh_inference_before_boundary"] == 0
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
    assert len(before["attempts"]) == len(after["attempts"]) == 56
    assert global_before["requests"] == budget.read()["requests"]
    trigger = batch["retained_failed_attempt"]
    assert next(a for a in before["attempts"] if a["id"] == trigger) == next(
        a for a in after["attempts"] if a["id"] == trigger
    )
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
    assert file_sha(tmp_path / "stopped.json") == original_stop
    assert file_sha(tmp_path / "quota-state.json") == original_quota


@pytest.mark.parametrize(
    "corruption",
    [
        "unknown",
        "dispatch_operation",
        "dispatch_method",
        "early_trigger",
        "wrong_stop",
        "elapsed",
        "resume",
    ],
)
def test_continuation_rejects_unsafe_evidence(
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
        elif corruption == "resume":
            db.execute(
                "INSERT INTO events VALUES (?,?)", ("resume:" + attempt, "{}")
            )
        trigger = db.execute(
            "SELECT id FROM attempts WHERE state='failed'"
        ).fetchone()[0]
    evidence = folder / "attempts" / attempt
    if corruption.startswith("dispatch"):
        with (evidence / f"events-{count}.jsonl").open("a") as stream:
            stream.write(
                json.dumps(
                    {
                        "method": "ladon/rpc_started",
                        "params": {
                            corruption.removeprefix("dispatch_"): "turn/start"
                        },
                    }
                )
                + "\n"
            )
    elif corruption == "early_trigger":
        path = folder / "attempts" / trigger / "intent-0014.json"
        value = json.loads(path.read_text())
        value["remaining_seconds"] = 599
        save(path, value, immutable=False)
    elif corruption in ("wrong_stop", "elapsed"):
        path = evidence / "failure.json"
        value = json.loads(path.read_text())
        value[
            "message" if corruption == "wrong_stop" else "elapsed_seconds"
        ] = "unrelated" if corruption == "wrong_stop" else 600
        save(path, value, immutable=False)
    with pytest.raises(Halt):
        cycle_recovery.prepare(tmp_path)


def amendment(root: Path) -> dict[str, Any]:
    record = json.loads((root / "study.json").read_text())
    window = json.loads((root / "live-window.json").read_text())
    return {
        "protocol": "ladon-night-third-repair-1",
        "study_identity": digest(record),
        "authorized_by": "Guille",
        "authorization": "Offline test fixture; not live authorization.",
        "authorized_at": window["started_at"] + 1,
        "additional_revisions": 1,
        "previous_revision_sha256": file_sha(
            root / "operational-revisions/02/revision.json"
        ),
        "stopped_sha256": file_sha(root / "stopped.json"),
        "deadline": window["deadline"],
        "allowances_replenished": False,
    }


def test_third_repair_preserves_stop_evidence_and_failed_opportunity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = fixture(tmp_path)
    record = json.loads((tmp_path / "study.json").read_text())
    prior = cycle_repairs.current_manifest(tmp_path, record)
    current = {**prior, "ladon/v2/codex.py": "tested-fixture"}
    monkeypatch.setattr(cycle_repairs, "code_identity", lambda: current)
    save(tmp_path / "operational-extension.json", amendment(tmp_path))
    save(
        tmp_path / "test-verification.json",
        {"passed": True, "code_manifest": current},
    )
    before = Journal(folder / "journal.sqlite3").read()
    quota_before = file_sha(tmp_path / "quota-state.json")
    study_before = file_sha(tmp_path / "study.json")
    stop_before = file_sha(tmp_path / "stopped.json")
    revision = cycle_repairs.repair(
        tmp_path, tmp_path / "test-verification.json", "Offline tested fixture"
    )
    assert revision["index"] == 3
    assert revision["stopped_sha256"] == stop_before
    assert revision["allowances_replenished"] is False
    assert (
        file_sha(tmp_path / "operational-revisions/03/stopped.json")
        == stop_before
    )
    assert not (tmp_path / "stopped.json").exists()
    assert file_sha(tmp_path / "quota-state.json") == quota_before
    assert file_sha(tmp_path / "study.json") == study_before
    assert before == Journal(folder / "journal.sqlite3").read()
    assert len(cycle_recovery.pending(tmp_path)) == 3
    assert len(cycle_repairs.revisions(tmp_path)) == 3
    with pytest.raises(Halt, match="allowance exhausted"):
        cycle_repairs.repair(
            tmp_path,
            tmp_path / "test-verification.json",
            "Forbidden fourth repair",
        )


@pytest.mark.parametrize(
    "corruption",
    [
        None,
        "deadline",
        "additional_revisions",
        "study_identity",
        "authorization",
        "previous_revision_sha256",
    ],
)
def test_third_revision_needs_a_bound_explicit_amendment(
    tmp_path: Path, corruption: str | None
) -> None:
    fixture(tmp_path)
    record = json.loads((tmp_path / "study.json").read_text())
    before = file_sha(tmp_path / "study.json")
    assert cycle_repairs.repair_limit(tmp_path, record) == 2
    with pytest.raises(Halt, match="allowance exhausted"):
        cycle_repairs.repair(
            tmp_path, tmp_path / "nonexistent.json", "fixture"
        )
    value = amendment(tmp_path)
    if corruption:
        value[corruption] = (
            ""
            if corruption
            in ("study_identity", "authorization", "previous_revision_sha256")
            else 4
        )
    save(tmp_path / "operational-extension.json", value)
    if corruption:
        with pytest.raises(Halt, match="authorization amendment"):
            cycle_repairs.repair_limit(tmp_path, record)
    else:
        assert cycle_repairs.repair_limit(tmp_path, record) == 3
    assert file_sha(tmp_path / "study.json") == before
