"""Wire/settlement fault tests; no provider connection or model calls."""

from collections import deque
from dataclasses import asdict, replace
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from delphyne.stdlib.models import LLMRequest, Schema, UserMessage
import pytest
from jsonschema.exceptions import ValidationError

from ladon.v2 import actions, inference
from ladon.v2.artifacts import digest, save
from ladon.v2.codex import AppServer, ControlledCompletion
from ladon.v2.contracts import (
    Cell,
    ControlledStop,
    OutputTrialSpec,
    Tariff,
    Usage,
    decode_spec,
)
from ladon.v2.inference import Broker, action_output
from ladon.v2.journal import Halt, Journal
from ladon.v2.output_control import (
    Inbox,
    Limits,
    Receipt,
    REPETITION_VERSION,
    RepetitionGuard,
    TextGuard,
)
from ladon.v2.recovery import native_usage
from ladon.v2.study_budget import OUTPUT_CEILINGS, StudyBudget


def req() -> LLMRequest:
    return LLMRequest(
        chat=(UserMessage("fixture"),),
        options={},
        tools=(
            Schema(
                "SearchRocq",
                None,
                {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string"},
                        "limit": {"type": "integer", "default": 10},
                    },
                    "required": ["command"],
                },
            ),
        ),
    )


@pytest.mark.parametrize(
    "command",
    [
        "Search (_ /\\ _ \\/ _).",
        'Print "λ".\n(* quote \\" *)',
        "```coq\nexact I.\n```",
        "Search (x = x).",
    ],
)
@pytest.mark.parametrize("explicit_default", [False, True])
def test_typed_actions_preserve_tool_arguments(
    command: str, explicit_default: bool
) -> None:
    args: dict[str, Any] = {"command": command}
    if explicit_default:
        args["limit"] = 10
    old = {
        "content": "",
        "tool_calls": [{"name": "SearchRocq", "arguments": json.dumps(args)}],
    }
    new = {
        "content": "",
        "tool_calls": [{"name": "SearchRocq", "arguments": args}],
    }
    assert actions.output(new, req()) == action_output(old, req())
    assert (
        "limit" in actions.output(new, req()).tool_calls[0].args
    ) == explicit_default


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {"command": "ok", "extra": 1},
        {"command": "ok", "limit": None},
        {"command": 3},
    ],
)
def test_typed_schema_rejects_invalid_arguments(bad: Any) -> None:
    with pytest.raises(ValidationError):
        actions.output(
            {
                "content": "",
                "tool_calls": [{"name": "SearchRocq", "arguments": bad}],
            },
            req(),
        )


def test_action_exclusion_batch_bounds_and_no_tools() -> None:
    call = {"name": "SearchRocq", "arguments": {"command": "Check nat."}}
    assert (
        len(
            actions.output(
                {"content": "", "tool_calls": [call] * 8}, req()
            ).tool_calls
        )
        == 8
    )
    with pytest.raises(ValidationError):
        actions.output({"content": "", "tool_calls": [call] * 9}, req())
    with pytest.raises(ValueError):
        actions.output({"content": "proof", "tool_calls": [call]}, req())
    no_tools = replace(req(), tools=())
    assert actions.output(
        {"content": "```coq\nexact I.\n```", "tool_calls": []}, no_tools
    ).content
    with pytest.raises(ValidationError):
        actions.output({"content": "", "tool_calls": [call]}, no_tools)


def delta(text: str, item: str = "text") -> dict[str, Any]:
    return {
        "method": "item/agentMessage/delta",
        "params": {
            "threadId": "thread",
            "turnId": "turn",
            "itemId": item,
            "delta": text,
        },
    }


def usage(
    n: int = 10, *, thread: str = "thread", turn: str = "turn"
) -> dict[str, Any]:
    return {
        "method": "thread/tokenUsage/updated",
        "params": {
            "threadId": thread,
            "turnId": turn,
            "tokenUsage": {
                "total": {
                    "inputTokens": 100,
                    "cachedInputTokens": 0,
                    "outputTokens": n,
                    "reasoningOutputTokens": 0,
                    "totalTokens": 100 + n,
                }
            },
        },
    }


def terminal(status: str = "completed") -> dict[str, Any]:
    return {
        "method": "turn/completed",
        "params": {
            "threadId": "thread",
            "turn": {"id": "turn", "status": status},
        },
    }


def message() -> dict[str, Any]:
    return {
        "method": "item/completed",
        "params": {
            "threadId": "thread",
            "turnId": "turn",
            "item": {
                "type": "agentMessage",
                "id": "text",
                "text": '{"content":"proof","tool_calls":[]}',
            },
        },
    }


class Fake(AppServer):
    def __init__(
        self,
        events: list[dict[str, Any]],
        clock: list[float],
        *,
        interrupt: str | None = None,
        work: float = 600,
    ) -> None:
        self.recorded: list[dict[str, Any]] = []
        super().__init__(
            events=self.recorded.append,
            tracked=True,
            control=Limits("solver", work, "request", interrupt),
        )
        self.temp = cast(Any, SimpleNamespace(name="unused"))
        self.incoming = deque(events)
        self.clock = clock
        self.sent: list[dict[str, Any]] = []

    def rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert method == "thread/start"
        return {"thread": {"id": "thread"}}

    def send(self, value: dict[str, Any]) -> None:
        self.sent.append(value)
        if value["method"] == "turn/start":
            self.incoming.appendleft(
                {"id": value["id"], "result": {"turn": {"id": "turn"}}}
            )
        if value["method"] == "turn/interrupt":
            self.incoming.append({"id": value["id"], "result": {}})

    def receive(self) -> dict[str, Any]:
        if self.incoming:
            return self.incoming.popleft()
        self.clock[0] = self.deadline
        raise TimeoutError("fixture silence")

    def has_pending_events(self) -> bool:
        return bool(self.incoming)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    value = [0.0]
    monkeypatch.setattr(inference.time, "monotonic", lambda: value[0])
    return value


@pytest.mark.parametrize("reverse", [False, True])
def test_success_settlement_order(clock: list[float], reverse: bool) -> None:
    ending = [usage(), terminal()]
    if reverse:
        ending.reverse()
    driver = Fake([message(), *ending], clock)
    result = driver.complete("fixture", {}, model="test", effort="medium")
    assert result.usage == Usage(100, 0, 10)
    assert result.value["content"] == "proof"
    assert len(driver.sent) == 1


def test_intermediate_counter_is_not_final(clock: list[float]) -> None:
    driver = Fake([usage(5), message(), terminal(), usage(10)], clock)
    assert (
        driver.complete(
            "", {}, model="test", effort="medium"
        ).usage.output_tokens
        == 10
    )


@pytest.mark.parametrize("trigger", ["before_output", "during_output"])
@pytest.mark.parametrize("status", ["interrupted", "failed"])
@pytest.mark.parametrize("reverse", [False, True])
def test_cancelled_counter_remains_unknown(
    clock: list[float], trigger: str, status: str, reverse: bool
) -> None:
    ending = [usage(), terminal(status)]
    if reverse:
        ending.reverse()
    driver = Fake([delta("x"), *ending], clock, interrupt=trigger)
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("", {}, model="test", effort="medium")
    interrupts = [v for v in driver.sent if v["method"] == "turn/interrupt"]
    assert len(interrupts) == 1 and clock[0] == 60
    settlement = driver.recorded[-1]["params"]
    assert (
        settlement["interrupt_acknowledged"]
        and not settlement["authoritative"]
    )
    assert settlement["usage"]["output_tokens"] == 10


def test_guarded_completion_race_is_charged_without_action(
    clock: list[float],
) -> None:
    driver = Fake([delta("\\" * 256), message(), usage(), terminal()], clock)
    result = driver.complete("", {}, model="test", effort="medium")
    assert isinstance(result, ControlledCompletion)
    assert (
        result.value == {}
        and result.stop
        and result.stop["reason"] == "backslash_run"
    )
    assert result.usage.output_tokens == 10


@pytest.mark.parametrize("work,expected", [(600, 180), (80, 140)])
def test_silence_has_bounded_generation_and_settlement(
    clock: list[float], work: float, expected: float
) -> None:
    driver = Fake([], clock, work=work)
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("", {}, model="test", effort="medium")
    assert clock[0] == expected
    assert sum(x["method"] == "turn/interrupt" for x in driver.sent) == 1


@pytest.mark.parametrize(
    "bad",
    [
        usage(thread="foreign"),
        usage(turn="foreign"),
        {
            **terminal(),
            "params": {
                "threadId": "thread",
                "turn": {"id": "wrong", "status": "completed"},
            },
        },
        usage(2),
    ],
)
def test_foreign_or_regressing_evidence_blocks_settlement(
    clock: list[float], bad: dict[str, Any]
) -> None:
    driver = Fake([message(), usage(10), bad, terminal()], clock)
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("", {}, model="test", effort="medium")
    assert not driver.recorded[-1]["params"]["authoritative"]


def test_guard_resets_per_item_counts_utf8_and_bounds_complete_items() -> None:
    guard = TextGuard(4096)
    assert guard.feed("a", "\\" * 200) is None
    assert guard.feed("b", "\\" * 200) is None
    assert guard.feed("a", "\\" * 56) == "backslash_run"
    guard = TextGuard(3)
    assert guard.feed("a", "λ") is None
    assert guard.feed("a", "λ", completed=True) is None
    assert guard.feed("a", "λλ", completed=True) == "visible_output_bytes"


def test_text_overflow_never_blocks_usage_and_control_is_bounded() -> None:
    inbox = Inbox()
    for _ in range(1100):
        inbox.put(delta("x" * 2048))
    inbox.put(usage())
    assert inbox.overflow and inbox.dropped > 0
    assert sum(inbox.sizes) < 2 * 1024 * 1024
    read = [inbox.get(0) for _ in range(sum(map(len, inbox.lanes)))]
    assert read[-1] == usage()
    for _ in range(1100):
        inbox.put(usage())
    assert isinstance(inbox.get(0), Halt)


def test_duplicate_terminal_and_recovery_identity(tmp_path: Path) -> None:
    receipt = Receipt("thread", "turn")
    for event in [usage(), terminal(), terminal()]:
        receipt.feed(event)
    assert receipt.authoritative() == Usage(100, 0, 10)
    with pytest.raises(Halt, match="Contradictory"):
        receipt.feed(terminal("interrupted"))
    path = tmp_path / "native.jsonl"
    path.write_text(
        "\n".join(
            json.dumps(e)
            for e in [usage(thread="other", turn="other"), terminal()]
        )
    )
    with pytest.raises(Halt, match="foreign"):
        native_usage(path)


def test_contradictory_terminal_buffer_is_not_ignored(
    clock: list[float],
) -> None:
    driver = Fake([message(), usage(), terminal(), terminal("failed")], clock)
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("", {}, model="test", effort="medium")
    assert driver.recorded[-1]["params"]["authoritative"] is False


def test_process_death_preserves_unknown(clock: list[float]) -> None:
    class Dead(Fake):
        def receive(self) -> dict[str, Any]:
            if self.incoming:
                return super().receive()
            raise Halt("App-server stream closed")

    driver = Dead([delta("partial"), usage()], clock)
    with pytest.raises(Halt, match="stream closed"):
        driver.complete("", {}, model="test", effort="medium")
    assert not driver.recorded[-1]["params"]["authoritative"]


def test_completed_without_usage_does_not_restart_settlement(
    clock: list[float],
) -> None:
    driver = Fake([message(), terminal()], clock)
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("", {}, model="test", effort="medium")
    assert clock[0] == 60
    assert sum(e["method"] == "turn/interrupt" for e in driver.sent) == 0


def test_large_chunk_and_late_success_never_dispatch(
    clock: list[float],
) -> None:
    driver = Fake([delta("x" * 65537), message(), usage(), terminal()], clock)
    result = driver.complete("", {}, model="test", effort="medium")
    assert isinstance(result, ControlledCompletion) and result.stop
    assert (
        result.stop["reason"] == "visible_output_bytes" and result.value == {}
    )

    class Late(Fake):
        def receive(self) -> dict[str, Any]:
            event = super().receive()
            if event.get("method") == "turn/completed":
                self.clock[0] = 601
            return event

    late = Late([message(), usage(), terminal()], clock)
    result = late.complete("", {}, model="test", effort="medium")
    assert isinstance(result, ControlledCompletion) and result.stop
    assert result.stop["reason"] == "work_deadline" and result.value == {}
    assert result.usage == Usage(100, 0, 10)
    assert sum(e["method"] == "turn/interrupt" for e in late.sent) == 0


@pytest.mark.parametrize("unit", ["}", " }", " ", "abc", "abcdefgh"])
@pytest.mark.parametrize("chunk", [1, 3, 127, 1000])
def test_periodic_output_across_arbitrary_delta_boundaries(
    unit: str, chunk: int
) -> None:
    stream = unit * (512 // len(unit) + 1)
    guard = RepetitionGuard()
    for start in range(0, len(stream), chunk):
        piece = stream[start : start + chunk]
        hit = guard.feed(piece)
        if start + len(piece) < 512:
            assert not hit
        if hit:
            assert start + len(piece) >= 512
            break
    else:
        pytest.fail("Periodic run escaped containment")


def test_periodic_guard_resets_and_does_not_join_items_or_snapshots() -> None:
    guard = TextGuard(65536, repetitions=True)
    for item in ("one", "two"):
        assert guard.feed(item, " }" * 150) is None
        assert guard.feed(item, " }" * 150, completed=True) is None
    assert guard.total == 600
    # Distinct runs separated by meaningful text do not accumulate.
    assert guard.feed("three", (" }" * 150 + "not periodic") * 4) is None
    assert guard.feed("four", " }" * 256, completed=True) == "periodic_output"
    assert len(guard.periodic["three"].tail) <= 8
    assert len(guard.periodic["three"].matches) == 8


def test_periodic_guard_preserves_legacy_version() -> None:
    assert TextGuard(65536).feed("one", " }" * 300) is None
    assert Limits("solver", 600, "request").version == "output-control-1"
    with pytest.raises(ValueError, match="version"):
        Limits("solver", 600, "request", version="unknown")


def test_periodic_interruption_is_once_and_does_not_invent_usage(
    clock: list[float],
) -> None:
    driver = Fake([delta(" }" * 256), terminal("interrupted")], clock)
    driver.control = Limits(
        "solver", 600, "request", version=REPETITION_VERSION
    )
    with pytest.raises(Halt, match="Settlement"):
        driver.complete("fixture", {}, model="test", effort="medium")
    assert sum(e["method"] == "turn/interrupt" for e in driver.sent) == 1
    settlement = driver.recorded[-1]["params"]
    assert settlement["version"] == REPETITION_VERSION
    assert settlement["stop"]["reason"] == "periodic_output"
    assert settlement["usage"] is None
    assert settlement["authoritative"] is False
    assert clock[0] == 60


def test_periodic_stop_charges_late_completion_without_delivering_action(
    clock: list[float],
) -> None:
    driver = Fake([delta(" }" * 256), message(), usage(), terminal()], clock)
    driver.control = Limits(
        "solver", 600, "request", version=REPETITION_VERSION
    )
    result = driver.complete("fixture", {}, model="test", effort="medium")
    assert isinstance(result, ControlledCompletion) and result.stop
    assert result.stop["reason"] == "periodic_output"
    assert result.value == {}
    assert result.usage == Usage(100, 0, 10)


def test_dropped_text_lane_cannot_drop_usage_or_terminal() -> None:
    inbox = Inbox()
    inbox.discard_text = True
    inbox.put(delta("late text"))
    inbox.put(delta("more late text"))
    inbox.put(usage())
    inbox.put(terminal("interrupted"))
    assert inbox.dropped == 2
    assert inbox.get(0) == usage()
    assert inbox.get(0) == terminal("interrupted")
    assert inbox.empty()


def test_diagnostic_spend_stops_after_crossing_request(tmp_path: Path) -> None:
    record = {"protocol": "ladon-study-2", "ceilings": OUTPUT_CEILINGS}
    save(tmp_path / "study.json", record)
    budget = StudyBudget(tmp_path, digest(record))
    budget.create()
    budget.admit_diagnostic("0")
    budget.settle_diagnostic(
        "0", Usage(100, 0, 10), Tariff("test", "2026-09-28", 30000, 0, 2)
    )
    assert budget.read()["requests"][0]["cost"] > 2
    with pytest.raises(Halt, match="allowance"):
        budget.admit_diagnostic("1")


def test_diagnostic_freeze_and_conditional_study_gate(tmp_path: Path) -> None:
    from ladon.v2.output_diagnostics import register, require_pass
    from ladon.v2.study_runner import code_identity, options, stage

    record = register(tmp_path)
    assert record["protocol"] == "ladon-study-2"
    assert record["ceilings"] == OUTPUT_CEILINGS
    assert record["code_manifest"] == code_identity()
    assert (tmp_path / "source/ladon/v2/output_control.py").exists()
    reporter = "tools/reports/ladon_mechanism_exposure.py"
    assert reporter in record["code_manifest"]
    assert not (tmp_path / "source" / reporter).exists()
    spec = stage(tmp_path, record, "qualification")
    assert reporter not in spec.source_manifest
    registration = json.loads(
        (tmp_path / "output-diagnostics/registration.json").read_text()
    )
    assert len(registration["rows"]) == 12
    assert options(tmp_path, record)["protocol"] == "ladon-v2.3"
    assert len(record["panels"]["qualification"]) == 6
    assert not StudyBudget(tmp_path, digest(record)).read()["requests"]
    with pytest.raises(Halt, match="did not qualify"):
        require_pass(tmp_path, record)
    from ladon.v2.study_report import summarize, markdown

    budget = StudyBudget(tmp_path, digest(record))
    rates = Tariff("test", "2026-09-28", 1, 0, 2)
    for i in range(3):
        budget.admit_diagnostic(f"diagnostic:{i}")
        budget.settle_diagnostic(
            f"diagnostic:{i}", Usage(100, 0, 10) if i < 2 else None, rates
        )
    save(
        tmp_path / "readiness-smoke/result.json",
        {"checks": [], "registered": 32, "passed": False},
    )
    save(
        tmp_path / "output-diagnostics/result.json",
        {"completed": 3, "registered": 12, "unstarted": 9, "passed": False},
    )
    report = summarize(tmp_path)
    assert report["new_total"]["requests"] == 3
    assert report["new_total"]["cost"] is None
    assert report["new_total"]["unknown_cost_requests"] == 1
    assert math.isclose(
        report["new_total"]["recorded_cost_lower_bound"], 0.00024
    )
    assert len(report["requests"]) == 3
    assert "3/12" in markdown(report)


def test_new_contract_and_shared_diagnostic_allowance(tmp_path: Path) -> None:
    record = {"protocol": "ladon-study-2", "ceilings": OUTPUT_CEILINGS}
    save(tmp_path / "study.json", record)
    budget = StudyBudget(tmp_path, digest(record))
    budget.create()
    rates = Tariff("test", "2026-09-28", 1, 0, 2)
    value = OutputTrialSpec(
        "fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "qualification"),),
        {},
        {"target": "target"},
        rates,
        study_root=str(tmp_path),
        study_identity=digest(record),
    )
    assert decode_spec(asdict(value)) == value
    updated = replace(value, output_control=REPETITION_VERSION)
    assert decode_spec(asdict(updated)) == updated
    assert updated.identity != value.identity
    with pytest.raises(ValueError, match="contract"):
        replace(value, output_control="unknown")
    budget.admit_diagnostic("0")
    with pytest.raises(Halt, match="unresolved"):
        budget.begin(value, value.cells[0], "attempt")
    budget.settle_diagnostic("0", Usage(100, 0, 10), rates)
    for i in range(1, 12):
        budget.admit_diagnostic(str(i))
        budget.settle_diagnostic(str(i), Usage(100, 0, 10), rates)
    with pytest.raises(Halt, match="allowance"):
        budget.admit_diagnostic("12")
    assert len(budget.read()["requests"]) == 12


@pytest.mark.parametrize("version", ["output-control-1", REPETITION_VERSION])
def test_controlled_stop_replays_without_a_fake_response(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str
) -> None:
    record = {"protocol": "ladon-study-2", "ceilings": OUTPUT_CEILINGS}
    save(tmp_path / "study.json", record)
    budget = StudyBudget(tmp_path, digest(record))
    budget.create()
    spec = OutputTrialSpec(
        "fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "qualification"),),
        {},
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0, 2),
        study_root=str(tmp_path),
        study_identity=digest(record),
        output_control=version,
    )
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    from delphyne.utils.typing import pydantic_dump

    payload = cast(
        dict[str, Any],
        json.loads(json.dumps(pydantic_dump(LLMRequest, req()))),
    )

    class Driver:
        def __init__(self, *, control: Limits, **_: Any) -> None:
            self.control = control
            assert self.control.version == version

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            pass

        def preflight(self, *_: Any) -> None:
            pass

        def complete(self, *_: Any, **__: Any) -> ControlledCompletion:
            assert self.control.version == version
            assert self.control.request_id != "pending"
            return ControlledCompletion(
                {},
                Usage(100, 0, 10),
                "test",
                "thread",
                "turn",
                {"reason": "backslash_run"},
            )

    monkeypatch.setattr(inference, "AppServer", Driver)
    import time

    evidence = tmp_path / "evidence"
    broker = Broker(journal, spec, attempt, evidence, time.monotonic() + 600)
    with pytest.raises(ControlledStop):
        broker.request(payload)
    assert journal.read()["requests"][0]["cost"] > 0
    assert not list(evidence.glob("call-*.json"))
    stop = json.loads((evidence / "control-stop.json").read_text())
    replay = Broker(
        journal, spec, attempt, evidence, 600, replay=[], replay_stop=stop
    )
    with pytest.raises(ControlledStop):
        replay.request(payload)
    assert replay.index == 0 and len(journal.read()["requests"]) == 1


def test_real_worker_controlled_stop_exact_replay(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2 import runner
    from ladon.v2.artifacts import manifest
    from ladon.v2.sandbox import snapshot

    source = tmp_path / "source"
    files = snapshot(source)
    (source / "target.v").write_text(
        "Theorem target : True.\nProof.\nAdmitted.\n"
    )
    files.update(manifest(source, ["target.v"]))
    record = {"protocol": "ladon-study-2", "ceilings": OUTPUT_CEILINGS}
    save(tmp_path / "study.json", record)
    StudyBudget(tmp_path, digest(record)).create()
    spec = OutputTrialSpec(
        "fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "qualification"),),
        files,
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0, 2),
        study_root=str(tmp_path),
        study_identity=digest(record),
    )
    folder = tmp_path / "trial"
    journal = Journal(folder / "journal.sqlite3")
    journal.create(spec)

    class StoppingBroker(Broker):
        def request(self, payload: dict[str, Any]) -> dict[str, Any]:
            key = self.journal.admit(self.attempt, payload, self.spec)
            self.journal.settle(key, Usage(100, 0, 10), self.spec, {})
            save(
                self.evidence / "control-stop.json",
                {
                    "kind": "controlled_stop",
                    "boundary": "request",
                    "request": payload,
                    "request_index": self.index,
                    "progress_count": self.progress_count,
                    "admitted": True,
                    "receipt_id": key,
                    "stop": {"reason": "backslash_run"},
                },
            )
            raise ControlledStop("backslash_run")

    monkeypatch.setattr(runner, "Broker", StoppingBroker)
    result = runner.run_cell(folder, source, spec, spec.cells[0], "target.v")
    assert result["termination"] == "controlled_stop" and not result["solved"]
    assert not (
        folder / "attempts" / (spec.cells[0].key + ":0") / "time-budget.json"
    ).exists()
    monkeypatch.setattr(runner, "Broker", Broker)
    replay = runner.replay_cell(
        folder, source, spec, journal.read()["attempts"][0]["id"]
    )
    assert (
        replay["passed"]
        and replay["fresh_inference"] == 0
        and replay["calls"] == 0
    )
    assert len(journal.read()["requests"]) == 1
