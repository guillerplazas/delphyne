"""Expected resource exhaustion cannot erase an unknown provider bill."""

from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest
from delphyne.stdlib.models import LLMRequest, UserMessage
from delphyne.utils.typing import pydantic_dump

from ladon.v2 import inference, runner
from ladon.v2.artifacts import canonical, manifest
from ladon.v2.codex import AppServer, Completion
from ladon.v2.contracts import (
    Cell,
    Tariff,
    TimeBudgetExhausted,
    TrialSpec,
    Usage,
)
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal


def spec() -> TrialSpec:
    return TrialSpec(
        "time-fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "train"),),
        {},
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0.1, 2),
    )


@pytest.mark.parametrize("before_startup", [True, False])
def test_admission_reserve_before_and_after_startup(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    before_startup: bool,
) -> None:
    specification = spec()
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(specification)
    attempt = journal.begin(specification.cells[0], specification)
    elapsed = [50.0 if before_startup else 0.0]
    starts: list[bool] = []

    class Driver:
        def __init__(self, **_: Any) -> None:
            starts.append(True)

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            pass

        def preflight(self, *_: Any) -> None:
            elapsed[0] = 50.0

        def complete(self, *_: Any, **__: Any) -> None:
            pytest.fail("A late request reached the provider")

    monkeypatch.setattr(inference, "AppServer", Driver)
    monkeypatch.setattr(inference.time, "monotonic", lambda: elapsed[0])
    broker = Broker(
        journal, specification, attempt, tmp_path / "evidence", 100.0
    )
    request = LLMRequest(chat=(UserMessage("fixture"),), options={})
    with pytest.raises(TimeBudgetExhausted):
        broker.request(
            cast(dict[str, Any], pydantic_dump(LLMRequest, request))
        )
    assert starts == ([] if before_startup else [True])
    assert journal.read()["requests"] == []
    assert (tmp_path / "evidence/time-budget.json").exists()


@pytest.mark.parametrize("unknown", [False, True])
def test_budget_stop_finishes_only_with_known_usage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    unknown: bool,
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "target.v").write_text(
        "Theorem target : True. Proof. Admitted.\n"
    )
    specification = replace(
        spec(), source_manifest=manifest(source, ["target.v"])
    )
    folder = tmp_path / "trial"
    journal = Journal(folder / "journal.sqlite3")
    journal.create(specification)

    def worker(*args: Any, **_: Any) -> dict[str, Any]:
        broker: Broker = args[3]
        key = journal.admit(broker.attempt, {}, specification)
        journal.settle(
            key, None if unknown else Usage(100, 0, 10), specification, {}
        )
        raise TimeBudgetExhausted("Registered time reserve reached")

    monkeypatch.setattr(runner, "execute_worker", worker)
    if unknown:
        with pytest.raises(Halt, match="unresolved usage"):
            runner.run_cell(
                folder,
                source,
                specification,
                specification.cells[0],
                "target.v",
            )
        assert journal.read()["attempts"][0]["state"] == "usage_unknown"
        assert journal.read()["requests"][0]["cost"] is None
    else:
        result = runner.run_cell(
            folder, source, specification, specification.cells[0], "target.v"
        )
        assert result["termination"] == "time_budget" and not result["solved"]
        assert journal.read()["attempts"][0]["state"] == "complete"
        assert journal.read()["requests"][0]["cost"] > 0


@pytest.mark.parametrize(
    "failure",
    ["startup_once", "readiness_once", "readiness_always", "quota", "turn"],
)
def test_only_readiness_timeouts_retry_before_admission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    specification = spec()
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(specification)
    attempt = journal.begin(specification.cells[0], specification)
    starts: list[float] = []
    closed: list[int] = []
    completions: list[int] = []

    class Driver:
        def __init__(self, *, seconds: float, **_: Any) -> None:
            starts.append(seconds)
            self.index = len(starts)

        def __enter__(self) -> "Driver":
            if failure == "startup_once" and self.index == 1:
                # Real AppServer.__enter__ cleans itself if it raises.
                closed.append(self.index)
                raise TimeoutError("initialize")
            return self

        def __exit__(self, *_: Any) -> None:
            closed.append(self.index)

        def preflight(self, *_: Any) -> None:
            assert not journal.read()["requests"]
            if self.index == 2:
                assert closed == [1]
            if failure == "quota":
                raise Halt("Quota unavailable")
            if failure == "readiness_always" or (
                failure == "readiness_once" and self.index == 1
            ):
                raise TimeoutError("account/rateLimits/read")

        def complete(self, *_: Any, **__: Any) -> Completion:
            completions.append(self.index)
            if failure == "turn":
                raise TimeoutError("Admitted turn")
            return Completion(
                {"content": "```rocq\nexact I.\n```", "tool_calls": []},
                Usage(100, 0, 10),
                "test",
                "thread",
                "turn",
            )

    monkeypatch.setattr(inference, "AppServer", Driver)
    monkeypatch.setattr(inference.time, "monotonic", lambda: 0.0)
    broker = Broker(journal, specification, attempt, tmp_path / "calls", 600)
    request = cast(
        dict[str, Any],
        pydantic_dump(
            LLMRequest, LLMRequest(chat=(UserMessage("fixture"),), options={})
        ),
    )
    if failure in ("startup_once", "readiness_once"):
        broker.request(request)
        assert starts == [30, 30] and completions == [2]
        assert journal.read()["requests"][0]["cost"] is not None
    else:
        with pytest.raises(Halt if failure == "quota" else TimeoutError):
            broker.request(request)
        if failure == "turn":
            assert starts == [30] and completions == [1]
            assert len(journal.read()["requests"]) == 1
            assert journal.read()["requests"][0]["cost"] is None
        else:
            assert starts == ([30] if failure == "quota" else [30, 30])
            assert not completions and not journal.read()["requests"]
    assert closed == list(range(1, len(starts) + 1))


def test_rpc_timeout_identifies_operation_without_private_params() -> None:
    events: list[dict[str, Any]] = []

    class Driver(AppServer):
        def send(self, value: dict[str, Any]) -> None:
            pass

        def receive(self) -> dict[str, Any]:
            raise TimeoutError("deadline")

    with pytest.raises(TimeoutError, match="account/rateLimits/read"):
        Driver(events=events.append).rpc(
            "account/rateLimits/read", {"private": "secret-value"}
        )
    assert events[0]["params"] == {"operation": "account/rateLimits/read"}
    assert "secret-value" not in canonical(events)
