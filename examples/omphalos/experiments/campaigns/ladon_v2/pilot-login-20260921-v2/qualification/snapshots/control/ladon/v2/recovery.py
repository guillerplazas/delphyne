"""Explicit recovery from trusted saved receipts; never repeat inference."""

import json
from pathlib import Path
from typing import Any

from .artifacts import file_sha
from .contracts import TrialSpec, Usage
from .journal import Halt, Journal


def native_usage(path: Path) -> Usage:
    usage: Usage | None = None
    completed: set[str] = set()
    threads: set[str] = set()
    for line in path.read_text().splitlines():
        event: dict[str, Any] = json.loads(line)
        method = event.get("method")
        if method in ("error", "model/rerouted"):
            raise Halt(
                "Receipt contains a retry/error/reroute; manual billing reconciliation required"
            )
        if method == "thread/tokenUsage/updated":
            params = event["params"]
            threads.add(params["threadId"])
            raw = params["tokenUsage"]["total"]
            if raw.get("cacheWriteInputTokens", 0):
                raise Halt("Unqualified cache-write usage")
            current = Usage(
                raw["inputTokens"],
                raw["cachedInputTokens"],
                raw["outputTokens"],
                raw["reasoningOutputTokens"],
            )
            if (
                raw["totalTokens"]
                != current.input_tokens + current.output_tokens
            ):
                raise Halt("Inconsistent native receipt")
            usage = current
        if method == "turn/completed":
            turn = event["params"]["turn"]
            if turn["status"] != "completed":
                raise Halt("No final successful provider turn")
            completed.add(turn["id"])
    if usage is None or len(completed) != 1 or len(threads) != 1:
        raise Halt("Incomplete/ambiguous native evidence; usage stays unknown")
    return usage


def recover(
    folder: Path, spec: TrialSpec, attempt: str, reason: str
) -> dict[str, Any]:
    journal = Journal(folder / "journal.sqlite3")
    rows = journal.read()
    if not any(a["id"] == attempt for a in rows["attempts"]):
        raise ValueError("Unregistered attempt")
    corrected: list[str] = []
    for request in rows["requests"]:
        if request["attempt"] != attempt or request["cost"] is not None:
            continue
        index = int(request["id"].rsplit(":", 1)[1])
        evidence = folder / "attempts" / attempt
        if spec.backend == "codex_chatgpt":
            path = evidence / f"events-{index}.jsonl"
            usage = native_usage(path)
        else:
            # The shared API liability ledger remains authoritative for cash
            # admission. Recovering this analytical receipt does not release
            # a held reservation or silently unfreeze the shared ledger.
            path = evidence / f"provider-{index:04}.json"
            response = json.loads(path.read_text())
            raw = response["usage"]
            usage = Usage(
                raw["input_tokens"],
                raw["input_tokens_details"]["cached_tokens"],
                raw["output_tokens"],
                raw["output_tokens_details"]["reasoning_tokens"],
            )
        journal.reconcile(
            request["id"], usage, spec, evidence_sha=file_sha(path)
        )
        corrected.append(request["id"])
    journal.abandon(attempt, reason=reason)
    return {
        "corrected": corrected,
        "state": "censored",
        "redispatched": False,
        "fresh_inference": 0,
    }
