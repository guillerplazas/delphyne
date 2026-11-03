"""Read-only HTTP recovery and exact-prefix continuation without redispatch."""

import json
from pathlib import Path
from typing import Any

import pytest
from delphyne.stdlib.models import LLMRequest, UserMessage
from delphyne.utils.typing import pydantic_dump

from ladon.v2 import inference, runner
from ladon.v2.artifacts import digest, manifest, save
from ladon.v2.codex import ControlledCompletion
from ladon.v2.contracts import Cell, OutputTrialSpec, Tariff, Usage
from ladon.v2.journal import Halt, Journal
from ladon.v2.login_errors import RPCError, retryable
from ladon.v2.sandbox import snapshot
from ladon.v2.study_budget import OUTPUT_CEILINGS, StudyBudget


def rpc(
    message: str,
    method: str = "account/rateLimits/read",
    admitted: bool = False,
) -> RPCError:
    return RPCError(
        method,
        {"code": -32603, "message": message},
        rpc_id=3,
        elapsed_seconds=1,
        inference_admitted=admitted,
    )


@pytest.mark.parametrize(
    "status",
    ["502 Bad Gateway", "503 Service Unavailable", "504 Gateway Timeout"],
)
def test_pinned_quota_http_envelope_recovers(status: str) -> None:
    message = f"failed to fetch codex rate limits: GET https://example.test/private failed: {status}; body=temporary"
    error = rpc(message)
    assert retryable(error)
    assert error.evidence["http_status"] == int(status[:3])
    assert "example.test" not in str(error.evidence["message"])
    assert not retryable(rpc(message, admitted=True))
    assert not retryable(rpc(message, method="turn/start"))


@pytest.mark.parametrize(
    "message",
    [
        "HTTP 503 Service Unavailable",
        "failed to fetch codex rate limits: GET https://example.test failed: 401 Unauthorized; body=503 Service Unavailable",
        "failed to fetch codex rate limits: GET https://example.test failed: 403 Forbidden; body=503 Service Unavailable",
        "failed to fetch codex rate limits: GET https://example.test failed: 429 Too Many Requests; body=503 Service Unavailable",
        "failed to fetch codex rate limits: GET https://example.test failed: 500 Internal Server Error; body=503 Service Unavailable",
    ],
)
def test_http_body_does_not_authorize_retry(message: str) -> None:
    assert not retryable(rpc(message))


@pytest.mark.parametrize("bad_progress", [False, True])
def test_resume_mismatch_never_reaches_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_progress: bool
) -> None:
    def forbidden(**_: Any) -> None:
        raise AssertionError("A mismatching continuation reached the provider")

    monkeypatch.setattr(inference, "AppServer", forbidden)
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
        study_identity="test",
    )
    payload: Any = pydantic_dump(
        LLMRequest, LLMRequest(chat=(UserMessage("pending"),), options={})
    )
    (tmp_path / "worker-events.jsonl").write_text(
        "{}\n" if bad_progress else ""
    )
    broker = inference.Broker(
        Journal(tmp_path / "journal.sqlite3"),
        spec,
        "test",
        tmp_path,
        1e30,
        replay=[],
        resume_request=payload if bad_progress else {"different": True},
    )
    with pytest.raises(Halt, match="prefix or pending request diverged"):
        broker.request(payload)
    assert not (tmp_path / "journal.sqlite3").exists()


def test_real_worker_continues_paid_prefix_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "source"
    files = snapshot(source)
    (source / "target.v").write_text(
        "Theorem target : True.\nProof.\nAdmitted.\n"
    )
    files.update(manifest(source, ["target.v"]))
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
        files,
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0, 2),
        study_root=str(tmp_path),
        study_identity=digest(record),
    )
    folder = tmp_path / "trial"
    journal = Journal(folder / "journal.sqlite3")
    journal.create(spec)
    generated: list[str] = []
    failing = True

    class Driver:
        def __init__(self, **_: Any) -> None:
            pass

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            pass

        def preflight(self, *_: Any) -> None:
            if generated and failing:
                raise rpc(
                    "failed to fetch codex rate limits: GET https://example.test failed: 503 Service Unavailable; body=temporary"
                )

        def complete(self, *_: Any, **__: Any) -> ControlledCompletion:
            generated.append("search" if not generated else "proof")
            return ControlledCompletion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "name": "SearchRocq",
                            "arguments": {"command": "Check nat."},
                        }
                    ],
                }
                if len(generated) == 1
                else {"content": "```coq\nexact I.\n```", "tool_calls": []},
                Usage(100, 0, 10),
                "test",
                "thread",
                f"turn-{len(generated)}",
                None,
            )

    monkeypatch.setattr(inference, "AppServer", Driver)
    with pytest.raises(RPCError):
        runner.run_cell(folder, source, spec, spec.cells[0], "target.v")
    state = journal.read()
    assert (
        len(state["requests"]) == 1
        and state["attempts"][0]["state"] == "censored"
    )
    attempt = state["attempts"][0]["id"]
    evidence = folder / "attempts" / attempt
    before_receipt = state["requests"][0]["receipt"]
    intent = json.loads((evidence / "intent-0001.json").read_text())
    failure = json.loads((evidence / "failure.json").read_text())
    for name in ("intent-0001.json", "events-1.jsonl"):
        (evidence / name).rename(evidence / ("prior-" + name))
    failing = False
    result = runner.run_cell(
        folder,
        source,
        spec,
        spec.cells[0],
        "target.v",
        resume={
            "attempt": attempt,
            "request": intent["request"],
            "elapsed_seconds": failure["elapsed_seconds"],
        },
    )
    assert result["solved"]
    assert generated == ["search", "proof"]
    state = journal.read()
    assert len(state["attempts"]) == 1 and len(state["requests"]) == 2
    assert state["requests"][0]["receipt"] == before_receipt
    assert result["elapsed_seconds"] >= failure["elapsed_seconds"]
    assert len(budget.read()["attempts"]) == 1
    assert len(budget.read()["requests"]) == 2
    assert (
        json.loads((evidence / "resume-boundary.json").read_text())[
            "fresh_inference_before_boundary"
        ]
        == 0
    )
    assert runner.replay_cell(folder, source, spec, attempt)["passed"]
    assert generated == ["search", "proof"]
    with pytest.raises(Halt, match="censored"):
        journal.resume(spec, attempt, 100)
