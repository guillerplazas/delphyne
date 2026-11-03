"""Frozen denominators, source reuse and exact old-study carry, offline only."""

from dataclasses import replace
import json
from pathlib import Path
import time
from typing import Any
import shutil

import pytest

from ladon.v2 import cycles, inference, validation_continuation
from ladon.v2.actions import schema, validate
from ladon.v2.artifacts import digest, save
from ladon.v2.concurrent import ConcurrentBudget, Coordinator, execute
from ladon.v2.contracts import ConcurrentTrialSpec, Usage
from ladon.v2.journal import Halt, Journal
from ladon.v2.registration import load
from tests.test_ladon_output_control import req


def forbid(*_: Any, **__: Any) -> Any:
    raise AssertionError("Offline check attempted inference")


def test_registration_freezes_three_cycles_and_120_attempts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(inference.Broker, "_ready_login", forbid)
    record = cycles.prepare(tmp_path)
    assert record["ceilings"]["solver_attempts"] == 24 + 3 * (16 + 16)
    assert record["ceilings"]["all_requests"] == 120 * 32 + 3
    assert record["live_seconds"] == 14400
    assert record["max_operational_revisions"] == 2
    assert [c["hint"] for c in record["cycles"]] == [109, 127, 146]
    assert [c["workers"] for c in record["qualification_order"]] == [
        1,
        4,
        4,
        1,
    ]
    for phase in ("train", "validation"):
        assert len(record["panels"][phase]) == 8
        assert (
            sum(n.startswith("mathd_") for n in record["panels"][phase]) == 4
        )
    for workers in (1, 4):
        spec = load(tmp_path / f"qualification-w{workers}")
        assert isinstance(spec, ConcurrentTrialSpec)
        assert len(spec.cells) == 12
    assert not (tmp_path / "live-window.json").exists()
    assert ConcurrentBudget(tmp_path, digest(record)).read()["requests"] == []
    assert cycles.prepare(tmp_path) == record


def test_frozen_control_is_used_for_later_stage(tmp_path: Path) -> None:
    record = cycles.prepare(tmp_path)
    baseline = load(tmp_path / "qualification-w1")
    spec = cycles.stage(tmp_path, record, "cycle-1/train", "train")
    assert len(spec.cells) == 8
    assert {
        p: h
        for p, h in spec.source_manifest.items()
        if not p.startswith("miniF2F/")
    } == {
        p: h
        for p, h in baseline.source_manifest.items()
        if not p.startswith("miniF2F/")
    }


def test_no_tools_schema_rejects_empty_content_without_changing_ordinary_tools() -> (
    None
):
    from jsonschema.exceptions import ValidationError

    request = req()
    assert schema(request, require_submission=True) == schema(request)
    no_tools = replace(request, tools=())
    empty: dict[str, Any] = {"content": "", "tool_calls": []}
    validate(schema(no_tools), empty)
    with pytest.raises(ValidationError):
        validate(schema(no_tools, require_submission=True), empty)
    validate(
        schema(no_tools, require_submission=True),
        {"content": "```coq\nexact I.\n```", "tool_calls": []},
    )


def test_distinct_research_slots_cannot_collide(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import delphyne as dp
    from delphyne.stdlib.models import LLMResponse, LLMOutput
    from delphyne.utils.typing import pydantic_dump
    from ladon.v2 import candidates

    record = cycles.prepare(tmp_path)
    baseline = load(tmp_path / "qualification-w1")
    assert isinstance(baseline, ConcurrentTrialSpec)
    active = Coordinator(
        tmp_path, digest(record), workers=4, deadline=time.time() + 1000
    )

    def malformed(broker: inference.Broker, payload: dict[str, Any]) -> Any:
        request = broker.journal.admit(broker.attempt, payload, broker.spec)
        broker.journal.settle(request, Usage(100, 0, 10), broker.spec, {})
        return pydantic_dump(
            LLMResponse,
            LLMResponse(
                [LLMOutput(content="{}")],
                dp.Budget({}),
                model_name=broker.spec.model,
            ),
        )

    monkeypatch.setattr(inference.Broker, "request", malformed)
    with active.running():
        for i in (1, 2):

            def generate() -> None:
                with pytest.raises(ValueError, match="proposal fields"):
                    candidates.propose(
                        tmp_path / "qualification-w1/snapshots/control",
                        tmp_path / f"cycle-{i}/candidate",
                        baseline,
                        109,
                        task_contract={"hint": "fixture"},
                    )

            active.work(generate)
        ConcurrentBudget(tmp_path, digest(record)).check()
    assert (
        load(tmp_path / "cycle-1/candidate").identity
        != load(tmp_path / "cycle-2/candidate").identity
    )
    rows = ConcurrentBudget(tmp_path, digest(record)).read()
    assert len(rows["requests"]) == len(rows["attempts"]) == 2
    assert all(a["state"] == "failed" for a in rows["attempts"])


def test_deadline_prevents_new_attempts_without_consuming_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = cycles.prepare(tmp_path)
    spec = load(tmp_path / "qualification-w1")
    assert isinstance(spec, ConcurrentTrialSpec)
    monkeypatch.setattr(inference.Broker, "_ready_login", forbid)
    with Coordinator(
        tmp_path, digest(record), workers=4, deadline=time.time() + 60
    ).running() as active:
        outcome = execute(
            tmp_path / "qualification-w1", spec, active, workers=4
        )
    assert outcome["unstarted"] == 12
    assert ConcurrentBudget(tmp_path, digest(record)).read()["attempts"] == []


def test_real_r4_carry_is_exact_and_never_dispatches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(inference.Broker, "_ready_login", forbid)
    monkeypatch.setattr(inference.Broker, "_api", forbid)
    previous_cycles = tmp_path / "cycles"
    save(previous_cycles / "finished.json", {"reason": "fixture"})
    save(
        previous_cycles / "scheduler-qualification.json",
        {"selected_workers": 4},
    )
    root = tmp_path / "validation"
    record = validation_continuation.prepare(root, previous_cycles)
    spec = load(root / "validation")
    assert isinstance(spec, ConcurrentTrialSpec)
    assert spec.action_contract == "typed-actions-1"
    assert spec.cells == load(cycles.PARENT / "validation").cells
    budget = ConcurrentBudget(root, digest(record))
    before = budget.read()
    assert len(before["requests"]) == 4091
    assert len(before["attempts"]) == 271
    assert sum(q["cost"] is None for q in before["requests"]) == 4
    assert len(record["unstarted_cells"]) == 229
    assert len(record["partial_block_serial_cells"]) == 1
    assert (
        sum(
            a["state"] == "censored"
            for a in Journal(root / "validation/journal.sqlite3").read()[
                "attempts"
            ]
        )
        == 1
    )
    with Coordinator(
        root, digest(record), workers=4, deadline=time.time() + 1000
    ).running() as active:
        execute(root / "validation", spec, active, workers=4, cells=())
    assert budget.read() == before
    assert validation_continuation.prepare(root, previous_cycles) == record
    assert budget.read() == before
    monkeypatch.setattr(validation_continuation, "OMPHALOS_ROOT", tmp_path)
    report = validation_continuation.report(root)
    assert report["fresh_admissions"] == 0
    assert report["validation_unstarted"] == 229
    assert report["comparisons"]["h109_p1"]["complete"] is False


def test_missing_parent_completion_blocks_continuation(tmp_path: Path) -> None:
    with pytest.raises(Halt, match="must finish"):
        validation_continuation.prepare(
            tmp_path / "continuation", tmp_path / "cycles"
        )


def test_modified_capacity_evidence_blocks_further_admission(
    tmp_path: Path,
) -> None:
    from tests.test_ladon_concurrent import (
        fixture,
        failure_events,
        write_events,
    )
    from ladon.v2.concurrent import close_attempt

    budget, spec, journal, active = fixture(tmp_path)
    with active.running():
        attempt = journal.begin(spec.cells[0], spec)
        request = journal.admit(attempt, {}, spec)
        native = tmp_path / "train/attempts" / attempt / "events-0.jsonl"
        write_events(native, failure_events(request))
        journal.settle(request, None, spec, {})
        close_attempt(tmp_path / "train", spec, attempt)
        values = failure_events(request)
        values[0]["params"]["turnId"] = "changed"
        write_events(native, values)
        with pytest.raises(Halt, match="evidence changed"):
            budget.check()


def test_report_distinguishes_unrun_replays(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2.cycle_report import summarize

    monkeypatch.setattr(inference.Broker, "_ready_login", forbid)
    cycles.prepare(tmp_path)
    report = summarize(tmp_path)
    assert report["admissions"] == 0
    assert all(
        s["replays"] == {"passed": 0, "failed": 0, "not_run": 0}
        for s in report["stages"]
    )
    assert all(i["disposition"] == "unstarted" for i in report["ideas"])
    assert len(report["validation_inference"]) == 3
    assert all(
        v["primary_p_holm"] is None
        for v in report["validation_inference"].values()
    )


def test_two_host_repairs_preserve_window_and_spent_allowance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2 import cycle_repairs
    from ladon.v2.concurrent import CEILINGS

    record = {
        "protocol": "ladon-cycles-1",
        "ceilings": CEILINGS,
        "code_manifest": {"ladon/v2/concurrent.py": "original"},
        "max_operational_revisions": 2,
    }
    save(tmp_path / "study.json", record)
    budget = ConcurrentBudget(tmp_path, digest(record))
    budget.create()
    with budget.connect() as db:
        db.execute(
            "INSERT INTO attempts VALUES ('consumed', 'solver', 'train', 'complete')"
        )
        db.execute(
            "INSERT INTO requests VALUES ('consumed:0', 'solver', ?, 0.001)",
            (json.dumps({"input_tokens": 100, "output_tokens": 10}),),
        )
    window = {"started_at": time.time(), "deadline": time.time() + 14400}
    save(tmp_path / "live-window.json", window)
    ledger_before = budget.read()
    for i in (1, 2):
        current = {"ladon/v2/concurrent.py": str(i)}
        monkeypatch.setattr(cycle_repairs, "code_identity", lambda: current)
        save(tmp_path / "stopped.json", {"reason": "fixture", "revision": i})
        evidence = tmp_path / f"verification-{i}.json"
        save(evidence, {"passed": True, "code_manifest": current})
        value = cycle_repairs.repair(tmp_path, evidence, "Host fix fixture")
        assert value["deadline"] == window["deadline"]
        assert value["allowances_replenished"] is False
        assert budget.read() == ledger_before
        assert (
            json.loads((tmp_path / "live-window.json").read_text()) == window
        )
        assert not (tmp_path / "stopped.json").exists()
    with pytest.raises(Halt, match="allowance exhausted"):
        cycle_repairs.repair(
            tmp_path, tmp_path / "verification-2.json", "Third fix"
        )
    saved = tmp_path / "operational-revisions/01/verification.json"
    save(saved, {"passed": False}, immutable=False)
    with pytest.raises(Halt, match="verification evidence changed"):
        cycle_repairs.revisions(tmp_path)


def test_startup_continuation_replays_exact_unadmitted_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2 import cycle_recovery
    from ladon.v2.runner import run_cell
    from runtime.paths import OMPHALOS_ROOT

    original = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/cycles-20260930"
    archive = original / "pre-admission-recovery"
    shutil.copyfile(original / "study.json", tmp_path / "study.json")
    shutil.copyfile(
        archive / "shared.sqlite3"
        if archive.exists()
        else original / "allowance.sqlite3",
        tmp_path / "allowance.sqlite3",
    )
    shutil.copytree(
        original / "qualification-w1",
        tmp_path / "qualification-w1",
        ignore=shutil.ignore_patterns("scratch", "__pycache__"),
    )
    if archive.exists():
        saved = json.loads((archive / "record.json").read_text())
        shutil.copyfile(
            archive / "local.sqlite3",
            tmp_path / "qualification-w1/journal.sqlite3",
        )
        attempt_folder = (
            tmp_path / "qualification-w1/attempts" / saved["attempt"]
        )
        # Copy only the immutable pre-admission prefix for this fixture.
        shutil.rmtree(tmp_path / "qualification-w1/attempts")
        attempt_folder.mkdir(parents=True)
        for name in (
            "failure.json",
            "intent-0000.json",
            "events-0.jsonl",
            "job.json",
            "worker-events.jsonl",
        ):
            shutil.copyfile(archive / name, attempt_folder / name)
    value = cycle_recovery.prepare(tmp_path)
    assert value is not None and value["previous_admissions"] == 0
    folder = tmp_path / value["stage"]
    baseline = load(folder)
    monkeypatch.setattr(
        "ladon.v2.runner.identity", lambda: baseline.runtime_identity
    )

    # Remap only the fixture's owning root; retain the exact captured worker
    # payload identity by running a copy whose registered path is redirected.
    def owning(_spec: Any) -> Coordinator:
        return active

    def shared(_spec: Any) -> ConcurrentBudget:
        return budget

    monkeypatch.setattr("ladon.v2.concurrent.coordinator", owning)
    monkeypatch.setattr("ladon.v2.study_budget.for_spec", shared)
    budget = ConcurrentBudget(tmp_path, value["study_identity"])
    active = Coordinator(
        tmp_path,
        value["study_identity"],
        workers=4,
        deadline=time.time() + 1000,
    )
    active.expected_host = None
    cell = next(c for c in baseline.cells if c.key + ":0" == value["attempt"])

    class BoundaryReached(Exception):
        pass

    def capture(
        _broker: inference.Broker, payload: dict[str, Any], _event: Any
    ) -> Any:
        assert payload == value["request"]
        assert (
            folder / "attempts" / value["attempt"] / "resume-boundary.json"
        ).exists()
        raise BoundaryReached()

    monkeypatch.setattr(inference.Broker, "_ready_login", capture)
    problems = json.loads((folder / "problems.json").read_text())
    with active.running(), pytest.raises(BoundaryReached):
        cycle_recovery.release_intent(tmp_path, value)
        active.work(
            lambda: run_cell(
                folder,
                folder / "snapshots/control",
                baseline,
                cell,
                problems[cell.problem],
                resume=value,
            )
        )
    state = Journal(folder / "journal.sqlite3").read()
    assert len(state["attempts"]) == 1 and state["requests"] == []
    assert (
        len(budget.read()["attempts"]) == 1 and budget.read()["requests"] == []
    )
    event = json.loads(
        next(
            e["value"]
            for e in state["events"]
            if e["id"].startswith("resume:")
        )
    )
    assert (
        event["remaining_seconds"]
        == baseline.cell_seconds - value["elapsed_seconds"]
    )
    assert event["new_attempt_reserved"] is False


def test_new_cli_version_requires_concurrent_opt_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ladon.v2 import codex
    from types import SimpleNamespace

    def version(*_: Any, **__: Any) -> SimpleNamespace:
        return SimpleNamespace(stdout="codex-cli 0.159.2")

    monkeypatch.setattr(codex.subprocess, "run", version)
    with pytest.raises(Halt, match="version changed"):
        codex.AppServer().__enter__()

    class AcceptedVersion(Exception):
        pass

    def stop(*_: Any, **__: Any) -> Any:
        raise AcceptedVersion()

    monkeypatch.setattr(codex.subprocess, "Popen", stop)
    driver = codex.AppServer(client_versions=codex.CONCURRENT_CLIENT_VERSIONS)
    with pytest.raises(AcceptedVersion):
        driver.__enter__()
    assert driver.client_version == "0.159.2"


def test_repair_downtime_cannot_qualify_concurrency(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.test_ladon_concurrent import fixture

    _, spec, _, active = fixture(tmp_path)
    order = [
        {"draw": draw, "workers": w}
        for draw, workers in ((0, (1, 4)), (1, (4, 1)))
        for w in workers
    ]

    def specification(*_: Any, **__: Any) -> ConcurrentTrialSpec:
        return spec

    def qualified(*_: Any) -> dict[str, Any]:
        return {"qualified": True}

    monkeypatch.setattr(cycles, "stage", specification)
    monkeypatch.setattr(cycles, "load", specification)
    monkeypatch.setattr(cycles, "qualify", qualified)
    for i, block in enumerate(order):
        seconds = 10 if block["workers"] == 1 else 6
        save(
            tmp_path / "qualification-blocks" / f"{i}.json",
            {
                "active_wall_seconds": seconds,
                "wall_seconds": seconds + (3600 if i == 0 else 0),
            },
        )
    result = cycles.qualification(
        tmp_path, {"qualification_order": order}, active
    )
    assert result["selected_workers"] == 1
    assert result["speedup"] == 20 / 12
    assert result["wall_seconds_including_repairs"][1] == 3620
