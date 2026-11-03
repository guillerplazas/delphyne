"""Narrow terminal-failure evidence; unknown usage is never imputed as zero."""

import json
from pathlib import Path
from typing import Any

from .journal import Halt
from .output_control import Receipt
from .solver_censoring import interruption

POLICY = "confirmed-terminal-failure-1"


def capacity(
    path: Path, request: str, *, historical: bool = False
) -> dict[str, Any]:
    events = [json.loads(line) for line in path.read_text().splitlines()]

    def one(method: str) -> dict[str, Any]:
        rows = [e["params"] for e in events if e.get("method") == method]
        if len(rows) != 1:
            raise Halt("Capacity evidence requires one " + method)
        return rows[0]

    settled, error, terminal = (
        one(m) for m in ("ladon/settlement", "error", "turn/completed")
    )
    thread, turn = settled.get("thread"), settled.get("turn")
    starts = [
        e
        for e in events
        if isinstance(e.get("result"), dict)
        and isinstance(e["result"].get("turn"), dict)
    ]
    if (
        len(starts) != 1
        or type(starts[0].get("id")) is not int
        or starts[0]["result"]["turn"].get("id") != turn
    ):
        raise Halt("Missing or foreign turn/start acknowledgment")
    provider = error.get("error", {})
    if (
        not thread
        or not turn
        or settled.get("request_id") != request
        or settled.get("authoritative") is not False
        or settled.get("terminal") != "failed"
        or settled.get("usage") is not None
        or settled.get("usage_updates") != 0
        or settled.get("dropped_text_events", 0) != 0
        or provider.get("codexErrorInfo") != "serverOverloaded"
        or not isinstance(provider.get("message"), str)
        or error.get("willRetry") is not False
        or error.get("threadId") != thread
        or error.get("turnId") != turn
        or terminal.get("threadId") != thread
        or terminal.get("turn", {}).get("id") != turn
        or terminal["turn"].get("status") != "failed"
        or terminal["turn"].get("error") != provider
        or terminal["turn"].get("items") != []
        or events[-1].get("method") != "ladon/settlement"
    ):
        raise Halt("Unconfirmed or contradictory provider capacity failure")
    interrupt = [
        e for e in events if e.get("method") == "ladon/interrupt_sent"
    ]
    benign_rpc: int | None = None
    if historical:
        sent = one("ladon/interrupt_sent")
        stop = one("ladon/output_stop")
        benign_rpc = sent.get("interrupt_rpc_id")
        acks = [e for e in events if e.get("id") == benign_rpc]
        if (
            type(benign_rpc) is not int
            or len(acks) != 1
            or acks[0].get("error")
            != {"code": -32600, "message": "no active turn to interrupt"}
            or settled.get("version") != "output-control-2"
            or settled.get("evidence_error") != "interrupt_rpc_error"
            or settled.get("interrupt_acknowledged") is not False
            or settled.get("interrupt_rpc_id") != benign_rpc
            or settled.get("stop") != sent
            or {k: v for k, v in sent.items() if k != "interrupt_rpc_id"}
            != stop
            or stop.get("reason") != "invalid_provider_evidence"
            or any(
                stop.get(k) != v
                for k, v in {
                    "thread": thread,
                    "turn": turn,
                    "request_id": request,
                    "version": "output-control-2",
                    "visible_bytes": 0,
                }.items()
            )
        ):
            raise Halt("Unexpected historical interrupt evidence")
    elif (
        interrupt
        or starts[0]["id"] != settled.get("start_rpc_id")
        or settled.get("version") != "output-control-3"
        or settled.get("provider_error") != provider
        or settled.get("evidence_error") != "provider_failure"
        or settled.get("interrupt_error") is not None
        or settled.get("interrupt_rpc_id") is not None
    ):
        raise Halt("Unexpected failure settlement")
    receipt = Receipt(thread, turn, failures=True)
    for event in events:
        if "id" in event and event["id"] not in (
            starts[0]["id"],
            benign_rpc,
        ):
            raise Halt("Unregistered RPC response in capacity evidence")
        if "error" in event and event.get("id") != benign_rpc:
            raise Halt("Additional RPC failure in capacity evidence")
        if event.get("method") == "ladon/quota" and (
            event["params"].get("quota_rejected") is True
            or event["params"].get("quota_ok") is False
        ):
            raise Halt("Quota refusal is not a capacity failure")
        receipt.feed(event)
    if (
        receipt.usage is not None
        or receipt.text_revision
        or receipt.terminal != "failed"
    ):
        raise Halt("Capacity failure contains contradictory output or usage")
    return {
        **settled,
        "failure_kind": "serverOverloaded",
        "provider_error": provider,
    }


def terminal_failure(path: Path, request: str) -> dict[str, Any]:
    """Both allowed classes require native terminal evidence and exact IDs."""
    events = [json.loads(line) for line in path.read_text().splitlines()]
    stops = [
        e.get("params", {})
        for e in events
        if e.get("method") == "ladon/output_stop"
    ]
    if (
        len(stops) == 1
        and stops[0].get("reason") == "invalid_provider_evidence"
    ):
        return retry_interruption(path, request)
    if any(e.get("method") == "error" for e in events):
        return capacity(path, request)
    return {**interruption(path, request), "failure_kind": "interrupted"}


def retry_interruption(path: Path, request: str) -> dict[str, Any]:
    """Verify the captured host cancellation of one pre-output retry notice.

    This closes a consumed opportunity with unknown cost. It never prices or
    repeats its request, and rejects genuine terminal provider refusals.
    """
    events = [json.loads(line) for line in path.read_text().splitlines()]

    def one(method: str) -> dict[str, Any]:
        rows = [e["params"] for e in events if e.get("method") == method]
        if len(rows) != 1:
            raise Halt("Retry cancellation requires one " + method)
        return rows[0]

    error, stop, sent, settled, terminal = (
        one(m)
        for m in (
            "error",
            "ladon/output_stop",
            "ladon/interrupt_sent",
            "ladon/settlement",
            "turn/completed",
        )
    )
    thread, turn = settled.get("thread"), settled.get("turn")
    if (
        not thread
        or not turn
        or error.get("threadId") != thread
        or error.get("turnId") != turn
        or error.get("willRetry") is not True
        or error.get("error", {}).get("codexErrorInfo")
        != {"responseStreamDisconnected": {"httpStatusCode": 403}}
        or stop.get("reason") != "invalid_provider_evidence"
        or stop.get("visible_bytes") != 0
        or settled.get("evidence_error")
        != "Invalid provider failure identity or retry state"
        or settled.get("authoritative") is not False
        or settled.get("terminal") != "interrupted"
        or settled.get("usage") is not None
        or settled.get("usage_updates") != 0
        or settled.get("dropped_text_events", 0) != 0
        or settled.get("provider_error") is not None
        or settled.get("interrupt_acknowledged") is not True
        or settled.get("interrupt_error") is not None
        or settled.get("stop") != sent
        or {k: v for k, v in sent.items() if k != "interrupt_rpc_id"} != stop
        or terminal.get("threadId") != thread
        or terminal.get("turn", {}).get("id") != turn
        or terminal["turn"].get("status") != "interrupted"
        or terminal["turn"].get("error") is not None
        or events[-1].get("method") != "ladon/settlement"
    ):
        raise Halt("Unconfirmed host cancellation of retry notification")
    for value in (stop, sent, settled):
        if any(
            value.get(k) != v
            for k, v in {
                "request_id": request,
                "thread": thread,
                "turn": turn,
                "version": "output-control-3",
            }.items()
        ):
            raise Halt("Retry cancellation identity mismatch")
    start_id, interrupt_id = (
        settled.get("start_rpc_id"),
        sent.get("interrupt_rpc_id"),
    )
    responses = [e for e in events if "id" in e]
    starts = [e for e in responses if e["id"] == start_id]
    acks = [e for e in responses if e["id"] == interrupt_id]
    if (
        type(start_id) is not int
        or type(interrupt_id) is not int
        or start_id == interrupt_id
        or settled.get("interrupt_rpc_id") != interrupt_id
        or len(responses) != 2
        or len(starts) != 1
        or len(acks) != 1
        or starts[0].get("result", {}).get("turn", {}).get("id") != turn
        or acks[0].get("result") != {}
        or any("error" in e for e in responses)
    ):
        raise Halt(
            "Retry cancellation lacks exact start/interrupt acknowledgments"
        )
    receipt = Receipt(thread, turn, failures=True)
    for event in events:
        if event.get("method") == "ladon/quota" and (
            event["params"].get("quota_rejected") is True
            or event["params"].get("quota_ok") is False
        ):
            raise Halt("Quota refusal cannot be closed as retry cancellation")
        receipt.feed(event)
    if (
        receipt.terminal != "interrupted"
        or receipt.usage is not None
        or receipt.text_revision
    ):
        raise Halt("Retry cancellation contains output or usage")
    return {**settled, "failure_kind": "host_interrupted_retry_notice"}
