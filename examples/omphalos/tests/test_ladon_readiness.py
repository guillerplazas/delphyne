"""Readiness recovery cannot leak credentials, reset time or retry inference."""

from pathlib import Path
import json
from dataclasses import replace
from typing import Any, cast

import pytest
from delphyne.stdlib.models import LLMRequest, UserMessage
from delphyne.utils.typing import pydantic_dump

from ladon.v2 import (
    inference,
    readiness,
    readiness_smoke,
    readiness_qualification,
)
from ladon.v2.artifacts import canonical, digest, save
from ladon.v2.codex import AppServer, Completion
from ladon.v2.contracts import Usage
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal
from ladon.v2.login_errors import RPCError, ReadinessError, retryable
from ladon.v2.study_budget import MAX_CEILINGS, StudyBudget
from tests.test_ladon_time_budget import spec
from tests.test_ladon_study import spec as study_spec


def rpc_error(
    *,
    code: int = -32603,
    message: str = "Internal error",
    info: Any = None,
    method: str = "account/read",
    admitted: bool = False,
) -> RPCError:
    return RPCError(
        method,
        {"code": code, "message": message, "data": {"codexErrorInfo": info}},
        rpc_id=3,
        elapsed_seconds=0.1,
        inference_admitted=admitted,
    )


@pytest.mark.parametrize(
    "code,message,info,category,retry",
    [
        (-32603, "Internal error", None, "unknown", False),
        (-32603, "HTTP 503", None, "unknown", False),
        (-32001, "Server overloaded; retry later.", None, "overloaded", True),
        (-32001, "Different meaning", None, "unknown", False),
        (-32603, "Failure", "unauthorized", "authentication_required", False),
        (-32603, "Failure", "usageLimitExceeded", "quota_rejected", False),
        (-32603, "Failure", "serverOverloaded", "overloaded", True),
        *[
            (
                -32603,
                "Failure",
                {"httpConnectionFailed": {"httpStatusCode": status}},
                category,
                retry,
            )
            for status, category, retry in (
                (401, "authentication_required", False),
                (403, "access_denied", False),
                (429, "quota_rejected", False),
                (500, "unknown", False),
                (502, "upstream_unavailable", True),
                (503, "upstream_unavailable", True),
                (504, "upstream_unavailable", True),
            )
        ],
        (-32602, "Failure", "serverOverloaded", "invalid_request", False),
    ],
)
def test_rpc_classification_requires_explicit_evidence(
    code: int, message: str, info: Any, category: str, retry: bool
) -> None:
    error = rpc_error(code=code, message=message, info=info)
    assert error.category == category and retryable(error) is retry
    assert not retryable(rpc_error(info=info, method="turn/start"))
    assert not retryable(rpc_error(info=info, admitted=True))


def test_rpc_error_event_preserves_cause_without_private_payloads() -> None:
    events: list[dict[str, Any]] = []
    secrets = [
        "shortsecret",
        "somebody@example.test",
        "sk-private-test-token",
        "opaque_account",
        "unrelated_payload",
        "/home/private/auth.json",
        "session_secret",
        "quoted private name",
    ]

    class Driver(AppServer):
        def send(self, value: dict[str, Any]) -> None:
            pass

        def receive(self) -> dict[str, Any]:
            return {
                "id": 1,
                "error": {
                    "code": -32603,
                    "message": (
                        "upstream unavailable; Authorization: Bearer shortsecret; "
                        "somebody@example.test sk-private-test-token "
                        "accountId=opaque_account /home/private/auth.json "
                        'https://host.test/?token=session_secret "quoted private name"'
                    ),
                    "data": {
                        "codexErrorInfo": {
                            "httpConnectionFailed": {"httpStatusCode": 503}
                        },
                        "private": "unrelated_payload",
                    },
                },
            }

    with pytest.raises(RPCError) as captured:
        Driver(events=events.append).rpc("account/read", {"private": secrets})
    event = events[0]
    assert event["method"] == "ladon/rpc_error"
    assert event["params"]["http_status"] == 503
    assert "upstream unavailable" in event["params"]["message"]
    assert not event["params"]["inference_admitted"]
    for secret in secrets:
        assert secret not in canonical(events) + str(captured.value)


@pytest.mark.parametrize("persistent", [False, True])
def test_recovery_shares_deadline_and_backoff(
    monkeypatch: pytest.MonkeyPatch, persistent: bool
) -> None:
    clock = [0.0]
    starts: list[float] = []
    resets: list[float] = []
    events: list[dict[str, Any]] = []
    monkeypatch.setattr(readiness.time, "monotonic", lambda: clock[0])

    def sleep(seconds: float) -> None:
        clock[0] += seconds

    monkeypatch.setattr(readiness.time, "sleep", sleep)

    def check(deadline: float) -> str:
        starts.append(deadline)
        if len(starts) == 1 or persistent:
            clock[0] = deadline
            raise TimeoutError("quota read")
        return "ready"

    def run() -> str:
        return readiness.ready(
            check, lambda: resets.append(clock[0]), events.append, deadline=100
        )

    if persistent:
        with pytest.raises(TimeoutError):
            run()
        assert clock[0] == 60 and len(resets) == 2
    else:
        assert run() == "ready" and clock[0] == 31
        assert resets == [30]
    assert starts == [30, 60]
    assert events[0]["params"]["retry"] is True
    assert events[-1]["params"].get("retry", False) is False


def test_no_retry_when_cleanup_or_backoff_exhausts_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [0.0]
    starts: list[float] = []
    events: list[dict[str, Any]] = []
    monkeypatch.setattr(readiness.time, "monotonic", lambda: clock[0])

    def check(deadline: float) -> None:
        starts.append(deadline)
        clock[0] = 10
        raise rpc_error(info="serverOverloaded")

    with pytest.raises(RPCError):
        readiness.ready(
            check,
            lambda: clock.__setitem__(0, 59.5),
            events.append,
            deadline=100,
        )
    assert starts == [30] and events[0]["params"]["retry"] is False


@pytest.mark.parametrize("when", ["readiness", "inference"])
@pytest.mark.parametrize("lifetime", ["legacy", "per_request", "per_attempt"])
def test_rpc_recovery_stays_outside_inference_admission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, when: str, lifetime: str
) -> None:
    specification = (
        spec()
        if lifetime == "legacy"
        else study_spec(tmp_path, process_lifetime=lifetime)
    )
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(specification)
    attempt = journal.begin(specification.cells[0], specification)
    starts: list[int] = []
    closed: list[int] = []
    completions: list[int] = []

    def sleep(_seconds: float) -> None:
        pass

    monkeypatch.setattr(readiness.time, "sleep", sleep)

    class Driver:
        def __init__(self, **_: Any) -> None:
            self.index = len(starts) + 1
            starts.append(self.index)

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            closed.append(self.index)

        def preflight(self, *_: Any) -> None:
            assert not journal.read()["requests"]
            if self.index == 1 and when == "readiness":
                raise rpc_error(info="serverOverloaded")

        def complete(self, *_: Any, **__: Any) -> Completion:
            completions.append(self.index)
            if when == "inference":
                raise rpc_error(info="serverOverloaded", admitted=True)
            return Completion(
                {"content": "proof", "tool_calls": []},
                Usage(100, 0, 10),
                "test",
                "thread",
                "turn",
            )

    monkeypatch.setattr(inference, "AppServer", Driver)
    broker = Broker(
        journal,
        specification,
        attempt,
        tmp_path / "evidence",
        readiness.time.monotonic() + 600,
    )
    request = cast(
        dict[str, Any],
        pydantic_dump(
            LLMRequest, LLMRequest(chat=(UserMessage("fixture"),), options={})
        ),
    )
    if when == "readiness":
        broker.request(request)
        assert starts == [1, 2] and completions == [2]
        assert journal.read()["requests"][0]["cost"] is not None
    else:
        with pytest.raises(RPCError):
            broker.request(request)
        assert starts == completions == [1]
        assert journal.read()["requests"][0]["cost"] is None
    broker.close()
    assert closed == starts and len(journal.read()["requests"]) == 1


@pytest.mark.parametrize(
    "method,params",
    [
        ("turn/start", {}),
        ("thread/start", {}),
        ("account/login/start", {}),
        ("account/logout", {}),
        ("account/read", {"refreshToken": True}),
    ],
)
def test_smoke_rejects_inference_and_auth_mutations(
    monkeypatch: pytest.MonkeyPatch, method: str, params: dict[str, Any]
) -> None:
    sent: list[dict[str, Any]] = []

    def send(_self: AppServer, value: dict[str, Any]) -> None:
        sent.append(value)

    monkeypatch.setattr(AppServer, "send", send)
    with pytest.raises(Halt, match="forbids"):
        readiness_smoke.ReadOnlyServer().send(
            {"method": method, "params": params}
        )
    assert not sent


@pytest.mark.parametrize("fail_at", [None, 3])
def test_smoke_registration_denominator_and_no_resampling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fail_at: int | None
) -> None:
    starts: list[int] = []
    monkeypatch.setattr(
        readiness_smoke, "identity", lambda: {"fixture": "true"}
    )

    class Driver:
        def __init__(self, **_: Any) -> None:
            assert (tmp_path / "registration.json").exists()
            starts.append(len(starts))

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            pass

        def preflight(self, model: str, effort: str) -> dict[str, Any]:
            if len(starts) - 1 == fail_at:
                raise rpc_error()
            return {"model": model, "effort": effort}

    monkeypatch.setattr(readiness_smoke, "ReadOnlyServer", Driver)
    result = readiness_smoke.run(tmp_path)
    assert result["completed"] == (32 if fail_at is None else fail_at + 1)
    assert result["completed"] + result["unstarted"] == 32
    assert result["passed"] is (fail_at is None)
    assert result["inference_requests"] == 0
    assert readiness_smoke.run(tmp_path) == result
    assert len(starts) == result["completed"]
    registration = json.loads((tmp_path / "registration.json").read_text())
    assert registration["checks"] == 32


def test_interrupted_smoke_cannot_restart(tmp_path: Path) -> None:
    (tmp_path / "registration.json").write_text("{}")
    with pytest.raises(Halt, match="cannot be resampled"):
        readiness_smoke.run(tmp_path)


@pytest.mark.parametrize(
    "data",
    [
        {"protocol": "ladon-readiness-smoke-1", "passed": False},
        {
            "protocol": "ladon-readiness-smoke-1",
            "passed": True,
            "registered": 32,
            "completed": 31,
            "terminal_failures": 0,
        },
    ],
)
def test_qualification_requires_complete_readiness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, data: dict[str, Any]
) -> None:
    save(tmp_path / "readiness-smoke/result.json", data)

    def forbidden(*_: Any, **__: Any) -> None:
        pytest.fail("Failed readiness reached qualification registration")

    monkeypatch.setattr(readiness_qualification, "register", forbidden)
    with pytest.raises(Halt, match="requires complete"):
        readiness_qualification.run(tmp_path)
    assert not (tmp_path / "study.json").exists()


def test_qualification_cannot_restart_an_interruption(tmp_path: Path) -> None:
    save(tmp_path / "study.json", {})
    with pytest.raises(Halt, match="cannot be redispatched"):
        readiness_qualification.run(tmp_path)


def test_smaller_registered_allowance_blocks_other_stages_and_roles(
    tmp_path: Path,
) -> None:
    original = study_spec(tmp_path / "original")
    root = tmp_path / "restricted"
    record = {
        "ceilings": {
            **MAX_CEILINGS,
            "qualification": 1,
            "train": 0,
            "validation": 0,
            "solver_attempts": 1,
            "research_requests": 0,
            "all_requests": 1,
        }
    }
    save(root / "study.json", record)
    budget = StudyBudget(root, digest(record))
    budget.create()
    value = replace(
        original, study_root=str(root), study_identity=digest(record)
    )
    for partition in ("train", "validation"):
        with pytest.raises(Halt, match="stage allowance"):
            budget.begin(
                value, replace(value.cells[0], partition=partition), "blocked"
            )  # type: ignore[arg-type]
    with pytest.raises(Halt, match="attempt allowance"):
        budget.begin(
            replace(value, role="researcher"), value.cells[0], "blocked"
        )
    budget.begin(value, value.cells[0], "one")
    budget.admit(value, "one")
    budget.settle(value, "one", Usage(10, 0, 1))
    with pytest.raises(Halt, match="request allowance"):
        budget.admit(value, "two")
    budget.finish(value, "one", "complete")
    with pytest.raises(Halt, match="attempt allowance"):
        budget.begin(value, value.cells[0], "two")


def test_permanent_error_takes_precedence_over_overload_message() -> None:
    error = rpc_error(
        code=-32001,
        message="Server overloaded; retry later.",
        info="unauthorized",
    )
    assert error.category == "authentication_required" and not retryable(error)


@pytest.mark.parametrize(
    "failure,category",
    [
        ("missing_login", "authentication_required"),
        ("wrong_login", "authentication_mode"),
        ("denied_quota", "quota_rejected"),
        ("missing_quota", "quota_unknown"),
        ("missing_model", "model_unavailable"),
    ],
)
def test_preflight_failures_have_distinct_nonretryable_reasons(
    failure: str, category: str
) -> None:
    class Driver(AppServer):
        def rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
            if method == "account/read":
                return {
                    "account": None
                    if failure == "missing_login"
                    else {
                        "type": "apiKey"
                        if failure == "wrong_login"
                        else "chatgpt"
                    }
                }
            if method == "account/rateLimits/read":
                if failure == "denied_quota":
                    return {"ordinaryUsageAllowed": False}
                if failure == "missing_quota":
                    return {"rateLimits": {"primary": {}}}
                return {"rateLimits": {"primary": {"usedPercent": 5}}}
            assert method == "model/list"
            return {"data": []}

    with pytest.raises(ReadinessError) as captured:
        Driver().preflight("test", "medium")
    assert captured.value.category == category
    assert not retryable(captured.value)
