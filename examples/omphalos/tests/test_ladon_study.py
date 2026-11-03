"""New study contracts and interrupted execution, with no model inference."""

from dataclasses import asdict, replace
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import delphyne as dp
import pytest
from delphyne.stdlib.models import (
    LLMOutput,
    LLMRequest,
    LLMResponse,
    UserMessage,
)
from delphyne.utils.typing import pydantic_dump

from ladon.v2 import inference, runner, study_runner
from ladon.v2.artifacts import digest, manifest, save
from ladon.v2.codex import AppServer, Completion
from ladon.v2.contracts import (
    Cell,
    StudyTrialSpec,
    Tariff,
    TimeBudgetExhausted,
    TrialSpec,
    Usage,
    decode_spec,
)
from ladon.v2.inference import Broker
from ladon.v2.interaction_fixtures import PROGRAM
from ladon.v2.journal import Halt, Journal
from ladon.v2.login_diagnostics import choose
from ladon.v2.sandbox import snapshot
from ladon.v2.study_budget import StudyBudget
from ladon.v2.task_contracts import finalists, holm, practical


def spec(root: Path, **changes: Any) -> StudyTrialSpec:
    record = {"protocol": "fixture-study"}
    save(root / "study.json", record)
    StudyBudget(root, digest(record)).create()
    value = StudyTrialSpec(
        "fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "qualification"),),
        {},
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0.1, 2),
        study_root=str(root),
        study_identity=digest(record),
    )
    return replace(value, **changes)


def request(text: str = "fixture") -> dict[str, Any]:
    return json.loads(
        json.dumps(
            pydantic_dump(
                LLMRequest, LLMRequest(chat=(UserMessage(text),), options={})
            )
        )
    )


def test_old_canonical_identity_is_unchanged(tmp_path: Path) -> None:
    fresh = spec(tmp_path)
    value = asdict(fresh)
    for key in (
        "process_lifetime",
        "settlement_grace_seconds",
        "study_root",
        "study_identity",
    ):
        del value[key]
    value["protocol"] = "ladon-v2.1"
    old = decode_spec(value)
    assert type(old) is TrialSpec
    assert old.identity == digest(value)
    assert decode_spec(asdict(fresh)) == fresh
    assert not set(asdict(old)) & {"study_root", "process_lifetime"}


def test_shared_allowance_blocks_other_roles_and_stages(
    tmp_path: Path,
) -> None:
    first = spec(tmp_path)
    other = replace(
        first, campaign="other", role="researcher", max_decisions=1
    )
    j1, j2 = Journal(tmp_path / "one.sqlite"), Journal(tmp_path / "two.sqlite")
    j1.create(first)
    j2.create(other)
    attempt = j1.begin(first.cells[0], first)
    key = j1.admit(attempt, request(), first)
    with pytest.raises(Halt, match="unresolved"):
        j2.begin(other.cells[0], other)
    j1.settle(key, None, first, {"error": "interrupted"})
    with pytest.raises(Halt, match="unresolved"):
        j2.begin(other.cells[0], other)
    state = StudyBudget(tmp_path, first.study_identity).read()
    assert len(state["requests"]) == 1 and state["requests"][0]["cost"] is None


def test_abandon_updates_shared_state_without_releasing_unknown_usage(
    tmp_path: Path,
) -> None:
    value = spec(tmp_path)
    journal = Journal(tmp_path / "journal.sqlite")
    journal.create(value)
    attempt = journal.begin(value.cells[0], value)
    key = journal.admit(attempt, request(), value)
    journal.settle(key, None, value, {"error": "interrupted"})
    journal.abandon(attempt, reason="No live process; receipt unavailable")
    budget = StudyBudget(tmp_path, value.study_identity)
    state = budget.read()
    assert state["attempts"][0]["state"] == "censored"
    assert journal.read()["attempts"][0]["state"] == "censored"
    assert len(state["requests"]) == 1
    assert state["requests"][0]["cost"] is None
    with pytest.raises(Halt, match="unresolved usage"):
        budget.check()


def test_qualification_allowance_cannot_be_refilled(tmp_path: Path) -> None:
    cells = tuple(
        Cell("target", i, "control", "qualification") for i in range(13)
    )
    value = spec(tmp_path, cells=cells)
    journal = Journal(tmp_path / "journal.sqlite")
    journal.create(value)
    for cell in cells[:12]:
        attempt = journal.begin(cell, value)
        journal.finish(attempt, {"solved": False})
    with pytest.raises(Halt, match="stage allowance"):
        journal.begin(cells[-1], value)
    assert len(journal.read()["attempts"]) == 12
    assert (
        len(StudyBudget(tmp_path, value.study_identity).read()["attempts"])
        == 12
    )


def test_late_reply_is_charged_but_never_delivered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    value = spec(tmp_path)
    journal = Journal(tmp_path / "journal.sqlite")
    journal.create(value)
    attempt = journal.begin(value.cells[0], value)
    clock = [0.0]

    class Driver:
        def __init__(self, **_: Any) -> None:
            self.deadline = 0.0

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            pass

        def preflight(self, *_: Any) -> None:
            pass

        def complete(self, *_: Any, **__: Any) -> Completion:
            assert self.deadline == 160
            clock[0] = 120
            return Completion(
                {"content": "```rocq\nexact I.\n```", "tool_calls": []},
                Usage(100, 0, 10),
                "test",
                "thread",
                "turn",
            )

    monkeypatch.setattr(inference, "AppServer", Driver)
    monkeypatch.setattr(inference.time, "monotonic", lambda: clock[0])
    evidence = tmp_path / "evidence"
    broker = Broker(journal, value, attempt, evidence, 100)
    with pytest.raises(TimeBudgetExhausted, match="settled after"):
        broker.request(request())
    broker.close()
    assert journal.read()["requests"][0]["cost"] > 0
    assert (
        json.loads((evidence / "intent-0000.json").read_text())["admitted"]
        is False
    )
    call = json.loads((evidence / "call-0000.json").read_text())
    stop = json.loads((evidence / "time-budget.json").read_text())
    assert call["delivered"] is False and stop["admitted"] is True
    replay = Broker(
        journal, value, attempt, evidence, 600, replay=[call], replay_stop=stop
    )
    with pytest.raises(TimeBudgetExhausted, match="Replay"):
        replay.request(request())
    assert replay.index == 1 and len(journal.read()["requests"]) == 1


@pytest.mark.parametrize("stop_after", [None, 3])
def test_real_worker_replays_long_trajectory_and_budget_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stop_after: int | None
) -> None:
    source = tmp_path / "source"
    files = snapshot(source)
    (source / "target.v").write_text(
        "Theorem target : True.\nProof.\nAdmitted.\n"
    )
    files.update(manifest(source, ["target.v"]))
    value = spec(tmp_path / "study", source_manifest=files)
    folder = tmp_path / "trial"
    journal = Journal(folder / "journal.sqlite3")
    journal.create(value)

    class ControlledBroker(Broker):
        def request(self, payload: dict[str, Any]) -> dict[str, Any]:
            if stop_after is not None and self.index == stop_after:
                self._time_stop(payload, "Controlled admission stop")
            key = self.journal.admit(self.attempt, payload, self.spec)
            self.journal.settle(key, Usage(100, 0, 10), self.spec, {})
            response = LLMResponse(
                [
                    LLMOutput(
                        content="",
                        tool_calls=[
                            dp.ToolCall(
                                "SearchRocq", {"command": "Check nat."}
                            )
                        ],
                    )
                ],
                dp.Budget(
                    {
                        "num_requests": 1,
                        "price": self.spec.tariff.price(Usage(100, 0, 10)),
                    }
                ),
            )
            return self._record(payload, response)

    monkeypatch.setattr(runner, "Broker", ControlledBroker)
    result = runner.run_cell(folder, source, value, value.cells[0], "target.v")
    assert not result["solved"]
    state = journal.read()
    assert len(state["requests"]) == (32 if stop_after is None else stop_after)
    monkeypatch.setattr(runner, "Broker", Broker)
    replay = runner.replay_cell(
        folder, source, value, state["attempts"][0]["id"]
    )
    assert replay["passed"] and replay["fresh_inference"] == 0
    assert len(journal.read()["requests"]) == len(state["requests"])
    if stop_after is not None:
        assert result["termination"] == "time_budget"
        assert replay["termination_replayed"]


def native(thread: str, turn: str, tokens: int) -> list[dict[str, Any]]:
    return [
        {
            "method": "item/completed",
            "params": {
                "threadId": thread,
                "turnId": turn,
                "item": {
                    "id": "message",
                    "type": "agentMessage",
                    "text": '{"content":"ok","tool_calls":[]}',
                },
            },
        },
        {
            "method": "thread/tokenUsage/updated",
            "params": {
                "threadId": thread,
                "turnId": turn,
                "tokenUsage": {
                    "total": {
                        "inputTokens": tokens,
                        "cachedInputTokens": 0,
                        "outputTokens": 1,
                        "reasoningOutputTokens": 0,
                        "totalTokens": tokens + 1,
                    }
                },
            },
        },
        {
            "method": "turn/completed",
            "params": {
                "threadId": thread,
                "turn": {"id": turn, "status": "completed"},
            },
        },
    ]


def test_reused_server_routes_late_events_to_their_thread() -> None:
    class Driver(AppServer):
        def __init__(self) -> None:
            super().__init__(tracked=True)
            self.temp = cast(Any, SimpleNamespace(name="/tmp/fixture"))
            self.number = 0
            self.events_to_read: list[dict[str, Any]] = []

        def rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
            if method == "thread/start":
                self.number += 1
                return {"thread": {"id": str(self.number)}, "model": "test"}
            if self.number == 2:
                self.events_to_read += native("1", "turn1", 999)
            self.events_to_read += native(
                str(self.number), "turn" + str(self.number), 100 // self.number
            )
            return {"turn": {"id": "turn" + str(self.number)}}

        def receive(self) -> dict[str, Any]:
            return self.events_to_read.pop(0)

    driver = Driver()
    assert (
        driver.complete(
            "fixture", {}, model="test", effort="medium"
        ).usage.input_tokens
        == 100
    )
    assert (
        driver.complete(
            "fixture", {}, model="test", effort="medium"
        ).usage.input_tokens
        == 50
    )
    assert driver.retired_threads == {"1", "2"}
    driver.active_thread, driver.active_turn = "3", "turn3"
    with pytest.raises(Halt, match="unregistered thread"):
        driver._event(native("unknown", "turn3", 1)[1])  # pyright: ignore[reportPrivateUsage]


def test_real_interaction_success_never_adds_feedback() -> None:
    namespace: dict[str, Any] = {}
    exec(PROGRAM, namespace)
    cases = list(namespace["guidance_histories"]())
    assert len(cases) == 8
    assert all(
        not isinstance(m, dp.Error) for _, prefix, _ in cases for m in prefix
    )
    assert namespace["histories"]([]) == [()]


def readiness_rows() -> list[dict[str, Any]]:
    return [
        dict(
            variant=v,
            elapsed_seconds=t,
            first_timeout=False,
            exhausted=False,
            error=None,
        )
        for v, t in (("per_request", 1), ("per_attempt", 0.7))
        for _ in range(128)
    ]


def test_readiness_requires_the_whole_registered_schedule() -> None:
    rows = readiness_rows()
    assert choose(rows)["selected"] == "per_attempt"
    assert choose(rows[:-1])["selected"] is None
    rows[-1]["exhausted"] = True
    assert choose(rows)["selected"] == "per_request"
    rows[0]["exhausted"] = True
    assert choose(rows)["selected"] is None


@pytest.mark.parametrize(
    "n,loss,cost,expected",
    [
        (80, 4, 0.8, True),
        (80, 5, 0.8, False),
        (24, 1, 0.8, True),
        (24, 2, 0.8, False),
        (80, 0, 0.9, True),
    ],
)
def test_registered_tradeoff_boundaries(
    n: int, loss: int, cost: float, expected: bool
) -> None:
    report = {
        "complete": True,
        "cells": n,
        "solved_a": n // 2,
        "solved_b": n // 2 - loss,
        "cost_a": 1.0,
        "cost_b": cost,
        "cost_ratio": cost,
    }
    assert practical(report)["eligible"] == expected
    report["complete"] = False
    assert practical(report)["decision"] == "inconclusive"


def test_no_cost_per_solve_claim_for_zero_solves() -> None:
    row = {
        "complete": True,
        "cells": 80,
        "solved_a": 0,
        "solved_b": 0,
        "cost_a": 1.0,
        "cost_b": 0.5,
        "cost_ratio": 0.5,
    }
    assert practical(row)["cost_per_solve_ratio"] is None
    assert not practical(row)["eligible"]


def test_finalists_group_sibling_proposals_and_adjust_primary_tests() -> None:
    reports = {
        name: {
            "solved_a": 10,
            "solved_b": 10,
            "cost_b": cost,
            "practical": {"eligible": True},
        }
        for name, cost in (("a", 0.5), ("b", 0.6), ("c", 0.7))
    }
    assert finalists(reports, {"a": 109, "b": 109, "c": 127}) == ["a", "c"]
    assert holm({"a": 0.03, "c": 0.08}) == {"a": 0.06, "c": 0.08}


def test_stopped_study_never_reaches_model_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(tmp_path / "study.json", {"protocol": "ladon-study-1"})
    save(tmp_path / "stopped.json", {"phase": "readiness"})

    def forbidden(*_: Any, **__: Any) -> None:
        pytest.fail("Stopped study attempted execution")

    monkeypatch.setattr(study_runner, "execute", forbidden)
    assert study_runner.run(tmp_path)["fresh_dispatch"] is False


def test_global_reconciliation_preserves_unknown_receipt_and_censorship(
    tmp_path: Path,
) -> None:
    value = spec(tmp_path)
    journal = Journal(tmp_path / "journal.sqlite")
    journal.create(value)
    attempt = journal.begin(value.cells[0], value)
    key = journal.admit(attempt, request(), value)
    journal.settle(key, None, value, {"error": "lost final event"})
    journal.reconcile(key, Usage(100, 0, 10), value, evidence_sha="a" * 64)
    budget = StudyBudget(tmp_path, value.study_identity)
    rows = budget.read()
    assert rows["requests"][0]["receipt"] == "null"
    assert rows["requests"][0]["cost"] > 0
    assert len(rows["corrections"]) == 1
    assert rows["attempts"][0]["state"] == "censored"
    with pytest.raises(Halt, match="censored"):
        budget.check()
    assert (
        json.loads(journal.read()["requests"][0]["receipt"])["usage"] is None
    )
    from ladon.v2.study_report import request_rows

    report = request_rows(journal.read(), "qualification", "solver")
    assert report[0]["input_tokens"] == 100
    assert report[0]["reasoning_tokens"] == 0


def test_orphaned_attempt_reservation_never_creates_a_replacement(
    tmp_path: Path,
) -> None:
    value = spec(tmp_path)
    budget = StudyBudget(tmp_path, value.study_identity)
    budget.begin(value, value.cells[0], "interrupted-before-local-journal")
    with pytest.raises(Halt, match="interrupted"):
        budget.begin(value, value.cells[0], "replacement")
    assert len(budget.read()["attempts"]) == 1


def test_recorded_worker_boundary_replays_and_detects_divergence(
    tmp_path: Path,
) -> None:
    value = spec(tmp_path)
    journal = Journal(tmp_path / "journal.sqlite")
    journal.create(value)
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    event = {
        "kind": "progress",
        "event": "operation_started",
        "operation": "check_assisted",
        "id": 1,
    }
    original = Broker(journal, value, "fixture", evidence, 600)
    original.progress(event)
    stop = {"boundary": "worker_wait", "progress_count": 1}
    replay = Broker(
        journal, value, "fixture", evidence, 600, replay=[], replay_stop=stop
    )
    with pytest.raises(TimeBudgetExhausted):
        replay.progress(event)
    divergent = Broker(
        journal, value, "fixture", evidence, 600, replay=[], replay_stop=stop
    )
    with pytest.raises(Halt, match="worker event diverged"):
        divergent.progress({**event, "operation": "query"})


@pytest.mark.parametrize("content", ["malformed json", "[]", "{}"])
def test_completed_native_turn_keeps_usage_for_malformed_content(
    content: str,
) -> None:
    class Driver(AppServer):
        def __init__(self) -> None:
            super().__init__(tracked=True)
            self.temp = cast(Any, SimpleNamespace(name="/tmp/fixture"))
            self.messages = native("1", "turn1", 100)
            self.messages[0]["params"]["item"]["text"] = content
            self.messages.insert(
                1, self.messages[0]
            )  # Duplicate notification.

        def rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
            return (
                {"thread": {"id": "1"}}
                if method == "thread/start"
                else {"turn": {"id": "turn1"}}
            )

        def receive(self) -> dict[str, Any]:
            return self.messages.pop(0)

    result = Driver().complete("fixture", {}, model="test", effort="medium")
    assert result.usage == Usage(100, 0, 1)
    assert result.value == (
        {} if content == "{}" else {"malformed_response": [content]}
    )


def test_known_candidate_failure_consumes_cell_and_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2 import study

    cells = tuple(Cell("target", i, "control", "train") for i in range(2))
    value = spec(tmp_path / "study", cells=cells)
    folder = tmp_path / "train"
    journal = Journal(folder / "journal.sqlite3")
    journal.create(value)
    save(folder / "problems.json", {"target": "target.v"})

    def failed(
        _folder: Path,
        _source: Path,
        specification: TrialSpec,
        cell: Cell,
        _problem: str,
    ) -> dict[str, Any]:
        attempt = journal.begin(cell, specification)
        journal.finish(attempt, {"solved": False}, state="failed")
        raise runner.CandidateFailure("TypeError")

    monkeypatch.setattr(study, "run_cell", failed)
    study.execute(folder, value)
    assert len(study.results(folder)) == 2
    assert all(
        r.state == "failed" and r.cost == 0 for r in study.results(folder)
    )


def test_microbenchmark_executes_cold_warm_pairs_and_verifies_proofs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2 import microbenchmark
    from ladon.v2.artifacts import file_sha

    folder = tmp_path / "study"
    source = folder / "qualification/snapshots/control"
    snapshot(source)
    statement = "Theorem target : True.\nProof.\nAdmitted.\n"
    (source / "target.v").write_text(statement)
    candidate = tmp_path / "candidate"
    snapshot(candidate / "repo")
    (candidate / "repo/target.v").write_text(statement)
    cases = [
        {
            "id": "fixture",
            "theorem": "target",
            "problem_file": "target.v",
            "source": statement,
            "source_sha256": file_sha(source / "target.v"),
            "script": "exact I.",
        }
    ]
    monkeypatch.setattr(microbenchmark, "corpus", lambda: cases)
    result = microbenchmark.benchmark(folder, candidate)
    assert result["parity"] and result["measurements"] == 20
    assert result["fresh_inference"] == 0
    assert not result[
        "mechanism_exercised"
    ]  # Identical source, no optimization.
    assert result["certificates"] and all(
        c["passed"] for c in result["certificates"].values()
    )
    assert (
        len(list((folder / "microbenchmark/processes").glob("*.json"))) == 10
    )


def test_report_exports_complete_and_stopped_studies(tmp_path: Path) -> None:
    from ladon.v2.artifacts import file_sha
    from ladon.v2.study_report import export, summarize
    from ladon.v2.task_contracts import TASKS

    folder = tmp_path / "study"
    diagnostic = {**choose(readiness_rows()), "checks": readiness_rows()}
    save(folder / "login-diagnostics/result.json", diagnostic)
    record = {
        "protocol": "ladon-study-1",
        "normalized_stop": 0.1,
        "ceilings": {"qualification": 12, "train": 264, "validation": 240},
        "slots": [
            {"name": f"h{hint}_p{draw}", "hint": hint, "draw": draw}
            for hint in TASKS
            for draw in (1, 2)
        ],
        "reused": {},
        "diagnostics_sha256": file_sha(
            folder / "login-diagnostics/result.json"
        ),
    }
    save(folder / "study.json", record)
    StudyBudget(folder, digest(record)).create()
    save(
        folder / "stopped.json",
        {"phase": "readiness", "reason": "fixture stop"},
    )
    report = summarize(folder)
    assert all(p["registered"] == 0 for p in report["panels"])
    assert report["new_total"]["requests"] == 0
    assert all(
        not (folder / phase).exists()
        for phase in ("qualification", "train", "validation")
    )
    destination = export(report, tmp_path / "exports")
    assert export(report, tmp_path / "exports") == destination
    assert (destination / "requests.csv").exists()
    complete = {
        **report,
        "status": "finished",
        "stop": None,
        "outcome": {
            "reports": {
                "fixture": {
                    "practical": {"decision": "keep_for_review"},
                    "solved_a": 10,
                    "solved_b": 10,
                    "cells": 80,
                    "cost_a": 1.0,
                    "cost_b": 0.8,
                    "effect": 0.0,
                    "effect_ci90": [-0.05, 0.05],
                    "cost_ratio": 0.8,
                    "cost_ratio_ci90": [0.7, 0.9],
                    "primary_p_holm": 0.08,
                }
            }
        },
    }
    destination = export(complete, tmp_path / "exports")
    assert all(
        (destination / (name + ".pdf")).exists()
        for name in ("effects", "cost-coverage", "consumption")
    )


def test_parity_failure_excludes_runtime_candidate_from_all_routes(
    tmp_path: Path,
) -> None:
    candidates = {"saved_64": tmp_path / "64", "saved_79": tmp_path / "79"}
    hints = {"saved_64": 64, "saved_79": 79}
    excluded = study_runner.filter_runtime_candidate(
        candidates, hints, {"parity": False}
    )
    assert list(candidates) == ["saved_79"] and list(hints) == ["saved_79"]
    assert "saved_64" in excluded
    assert not study_runner.filter_runtime_candidate(
        candidates, hints, {"parity": True}
    )
