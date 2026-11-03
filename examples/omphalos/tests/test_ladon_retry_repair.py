"""Native retry notices and the captured 9/5 boundary; no live inference."""

from dataclasses import replace
import json
from pathlib import Path
import shutil
import sqlite3
import time
from types import SimpleNamespace
from typing import Any

import pytest

from ladon.v2 import cycle_recovery, night, runner
from ladon.v2.artifacts import digest
from ladon.v2.concurrent import ConcurrentBudget, Coordinator
from ladon.v2.contracts import Cell, ConcurrentTrialSpec
from ladon.v2.failure_evidence import retry_interruption
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal
from ladon.v2.output_control import Receipt
from ladon.v2.registration import load
from ladon.v2.runner import run_cell
from runtime.paths import OMPHALOS_ROOT
from tests.test_ladon_concurrent import fixture as budget_fixture
from tests.test_ladon_output_control import (
    Fake,
    delta,
    message,
    terminal,
    usage,
)

ORIGINAL = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/night-20261001"
EVIDENCE = (
    OMPHALOS_ROOT
    / "report/ladon_v2/night-20261001/provider-retry-repair/stopped-evidence"
)


def retry() -> dict[str, Any]:
    return {
        "method": "error",
        "params": {
            "threadId": "thread",
            "turnId": "turn",
            "willRetry": True,
            "error": {
                "message": "Reconnecting... 2/5",
                "codexErrorInfo": {
                    "responseStreamDisconnected": {"httpStatusCode": 403}
                },
            },
        },
    }


def test_native_retry_keeps_one_admission_and_requires_final_usage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [0.0]
    monkeypatch.setattr("ladon.v2.inference.time.monotonic", lambda: clock[0])
    driver = Fake([retry(), retry(), message(), usage(), terminal()], clock)
    assert driver.control is not None
    driver.control = replace(driver.control, version="output-control-3")
    result = driver.complete("fixture", {}, model="test", effort="medium")
    assert result.usage.output_tokens == 10
    assert len(driver.sent) == 1 and driver.sent[0]["method"] == "turn/start"
    assert driver.recorded[-1]["params"]["authoritative"] is True


def test_retry_never_renews_generation_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [0.0]
    monkeypatch.setattr("ladon.v2.inference.time.monotonic", lambda: clock[0])
    driver = Fake([retry()], clock, work=15)
    assert driver.control is not None
    driver.control = replace(driver.control, version="output-control-3")
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("fixture", {}, model="test", effort="medium")
    assert sum(v["method"] == "turn/start" for v in driver.sent) == 1
    assert sum(v["method"] == "turn/interrupt" for v in driver.sent) == 1
    assert clock[0] <= 75


@pytest.mark.parametrize(
    "corruption", ["thread", "turn", "boolean", "output", "usage", "terminal"]
)
def test_retry_rejects_ambiguous_evidence(corruption: str) -> None:
    receipt = Receipt("thread", "turn", failures=True)
    event = retry()
    if corruption in ("thread", "turn"):
        event["params"][corruption + "Id"] = "foreign"
    elif corruption == "boolean":
        event["params"]["willRetry"] = 1
    elif corruption == "output":
        receipt.feed(delta("x"))
    elif corruption == "usage":
        receipt.feed(usage())
    else:
        receipt.feed(terminal())
    with pytest.raises(Halt):
        receipt.feed(event)


def fixture(root: Path) -> Path:
    for name in (
        "study.json",
        "stopped.json",
        "quota-state.json",
        "execution-extension.json",
    ):
        shutil.copyfile(EVIDENCE / name, root / name)
    for name in (
        "live-window.json",
        "operational-extension.json",
        "operational-extension-4.json",
    ):
        shutil.copyfile(ORIGINAL / name, root / name)
    for name in ("pre-admission-recovery", "operational-revisions"):
        shutil.copytree(
            ORIGINAL / name,
            root / name,
            ignore=shutil.ignore_patterns("05", "sources"),
        )
    for index in (2, 3, 4):
        stop = json.loads(
            (
                ORIGINAL / f"operational-revisions/{index:02}/stopped.json"
            ).read_text()
        )
        name = "pre-admission-recoveries/" + digest(stop)
        shutil.copytree(ORIGINAL / name, root / name)
    for stage in json.loads((root / "study.json").read_text())["stages"]:
        source, target = ORIGINAL / stage, root / stage
        if not (source / "registration.json").exists():
            continue
        target.mkdir(parents=True, exist_ok=True)
        for name in ("registration.json", "journal.sqlite3", "problems.json"):
            if (source / name).exists():
                shutil.copyfile(source / name, target / name)
    folder = root / "validation"
    shutil.copyfile(EVIDENCE / "shared.sqlite3", root / "allowance.sqlite3")
    shutil.copyfile(EVIDENCE / "local.sqlite3", folder / "journal.sqlite3")
    shutil.copytree(EVIDENCE / "attempts", folder / "attempts")
    shutil.copytree(ORIGINAL / "validation/snapshots", folder / "snapshots")
    return folder


def test_all_nine_native_cancellations_require_exact_terminal_evidence(
    tmp_path: Path,
) -> None:
    seen = 0
    for folder in sorted((EVIDENCE / "attempts").iterdir()):
        if "Settlement window" not in (folder / "failure.json").read_text():
            continue
        index = len(list(folder.glob("call-*.json")))
        source = folder / f"events-{index}.jsonl"
        request = folder.name + ":" + str(index)
        assert retry_interruption(source, request)["usage"] is None
        events = [json.loads(s) for s in source.read_text().splitlines()]
        ack = next(e for e in events if e.get("result") == {})
        ack["id"] += 1
        path = tmp_path / "corrupt.jsonl"
        path.write_text("\n".join(json.dumps(e) for e in events))
        with pytest.raises(Halt):
            retry_interruption(path, request)
        seen += 1
    assert seen == 9


@pytest.mark.parametrize("position", range(5))
def test_five_real_prefixes_preserve_boundary_and_remaining_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, position: int
) -> None:
    folder = fixture(tmp_path)
    before = Journal(folder / "journal.sqlite3").read()
    batch = cycle_recovery.prepare(tmp_path)
    assert batch and batch["kind"] == "retry_notification_boundary"
    assert len(batch["unknowns"]) == 9
    assert cycle_recovery.prepare(tmp_path) == batch
    values = list(cycle_recovery.pending(tmp_path).values())
    assert sorted(v["previous_admissions"] for v in values) == [
        5,
        7,
        10,
        19,
        25,
    ]
    value = values[position]
    spec = load(folder)
    assert isinstance(spec, ConcurrentTrialSpec)
    monkeypatch.setattr(runner, "identity", lambda: spec.runtime_identity)
    active = Coordinator(
        tmp_path,
        value["study_identity"],
        workers=4,
        deadline=time.time() + 1000,
    )
    active.expected_host = None
    budget = ConcurrentBudget(tmp_path, value["study_identity"])

    def owning(_: Any) -> Coordinator:
        return active

    def shared(_: Any) -> ConcurrentBudget:
        return budget

    monkeypatch.setattr("ladon.v2.concurrent.coordinator", owning)
    monkeypatch.setattr("ladon.v2.study_budget.for_spec", shared)
    global_before = budget.read()
    cell = next(c for c in spec.cells if c.key + ":0" == value["attempt"])
    problems = json.loads((folder / "problems.json").read_text())

    class BoundaryReached(Exception):
        pass

    def capture(broker: Broker, request: dict[str, Any], _event: Any) -> Any:
        assert request == value["request"] and broker.resume_request is None
        assert broker.index == value["previous_admissions"]
        raise BoundaryReached()

    monkeypatch.setattr(Broker, "_ready_login", capture)
    exhausted = False
    with active.running():
        budget.check()
        assert len(budget.closed_solver(spec)) == 9
        cycle_recovery.release_intent(tmp_path, value)
        try:
            result = active.work(
                lambda: run_cell(
                    folder,
                    folder / "snapshots" / cell.arm,
                    spec,
                    cell,
                    problems[cell.problem],
                    resume=value,
                )
            )
        except BoundaryReached:
            pass
        else:
            # Replaying this costly prover prefix consumed the 181 seconds
            # left in its original attempt. No renewed clock is allowed.
            assert value["attempt"].startswith("1bddde85")
            assert result["termination"] == "time_budget"
            assert (
                spec.cell_seconds
                <= result["elapsed_seconds"]
                <= spec.cell_seconds + 5
            )
            exhausted = True
    after = Journal(folder / "journal.sqlite3").read()
    assert before["requests"] == after["requests"]
    assert global_before["requests"] == budget.read()["requests"]
    assert len(after["attempts"]) == len(before["attempts"]) == 148
    evidence = folder / "attempts" / value["attempt"]
    if exhausted:
        assert not (evidence / "resume-boundary.json").exists()
        stop = json.loads((evidence / "time-budget.json").read_text())
        assert stop["admitted"] is False and stop["request_index"] == 10
    else:
        boundary = json.loads((evidence / "resume-boundary.json").read_text())
        assert boundary["request"] == value["request"]
        assert boundary["fresh_inference_before_boundary"] == 0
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


@pytest.mark.parametrize("corruption", ["dispatch", "unknown", "ack"])
def test_recovery_validates_every_boundary_before_ledger_mutation(
    tmp_path: Path, corruption: str
) -> None:
    folder = fixture(tmp_path)
    journal = Journal(folder / "journal.sqlite3")
    state = journal.read()
    row = next(a for a in state["attempts"] if a["state"] == "censored")
    requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
    if corruption == "unknown":
        with sqlite3.connect(folder / "journal.sqlite3") as db:
            db.execute(
                "UPDATE requests SET cost=NULL WHERE id=?",
                (requests[0]["id"],),
            )
    elif corruption == "dispatch":
        path = (
            folder / "attempts" / row["id"] / f"events-{len(requests)}.jsonl"
        )
        with path.open("a") as stream:
            stream.write(
                json.dumps(
                    {
                        "method": "ladon/rpc_started",
                        "params": {"operation": "turn/start"},
                    }
                )
                + "\n"
            )
    else:
        row = next(
            a for a in state["attempts"] if a["state"] == "usage_unknown"
        )
        index = (
            len([q for q in state["requests"] if q["attempt"] == row["id"]])
            - 1
        )
        path = folder / "attempts" / row["id"] / f"events-{index}.jsonl"
        events = [json.loads(s) for s in path.read_text().splitlines()]
        next(e for e in events if e.get("result") == {})["id"] = -1
        path.write_text("\n".join(json.dumps(e) for e in events))
    before = journal.read()
    with pytest.raises(Halt):
        cycle_recovery.prepare(tmp_path)
    assert journal.read() == before
    with sqlite3.connect(tmp_path / "allowance.sqlite3") as db:
        assert (
            db.execute("SELECT COUNT(*) FROM terminal_failures").fetchone()[0]
            == 0
        )


@pytest.mark.parametrize("known", [True, False])
def test_canary_uses_one_original_cell_and_requires_complete_usage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, known: bool
) -> None:
    _, spec, _, active = budget_fixture(tmp_path)
    (tmp_path / "operational-extension-5.json").write_text("{}")
    state: dict[str, Any] = {
        "attempts": [{"cell": spec.cells[0].key, "state": "complete"}],
        "requests": [],
    }
    dispatched: list[Cell] = []

    def journal(_: Path) -> Any:
        return SimpleNamespace(read=lambda: state)

    def execute(
        _folder: Path,
        _spec: ConcurrentTrialSpec,
        _active: Coordinator,
        *,
        workers: int,
        cells: tuple[Cell, ...],
    ) -> dict[str, Any]:
        assert workers == 1 and cells == (spec.cells[1],)
        dispatched.extend(cells)
        cell = cells[0]
        state["attempts"].append(
            {"cell": cell.key, "state": "complete" if known else "censored"}
        )
        state["requests"].append(
            {
                "attempt": cell.key + ":0",
                "receipt": "{}",
                "cost": 0.01 if known else None,
            }
        )
        return {}

    monkeypatch.setattr(night, "Journal", journal)
    monkeypatch.setattr(night, "execute", execute)
    for _ in range(2):
        if known:
            night.retry_canary(tmp_path, spec, active)
        else:
            with pytest.raises(Halt, match="canary"):
                night.retry_canary(tmp_path, spec, active)
    assert dispatched == [spec.cells[1]]
