"""Explicit recovery from trusted saved receipts; never repeat inference."""

import json
from pathlib import Path
from typing import Any

from .artifacts import file_sha
from .contracts import TrialSpec, Usage
from .journal import Halt, Journal
from .output_control import Receipt


def native_usage(path: Path) -> Usage:
    receipt: Receipt | None = None
    for line in path.read_text().splitlines():
        event: dict[str, Any] = json.loads(line)
        method = event.get("method")
        if method in ("error", "model/rerouted"):
            raise Halt(
                "Receipt contains a retry/error/reroute; manual billing reconciliation required"
            )
        if isinstance(method, str) and (
            method.startswith("item/")
            or method
            in ("thread/tokenUsage/updated", "turn/started", "turn/completed")
        ):
            thread = event["params"].get("threadId")
            if not isinstance(thread, str) or not thread:
                raise Halt("Receipt has no thread identity")
            if receipt is None:
                receipt = Receipt(thread)
            receipt.feed(event)
        if (
            method == "ladon/settlement"
            and event["params"].get("authoritative") is False
        ):
            raise Halt("Saved settlement explicitly left usage unknown")
    usage = receipt.authoritative() if receipt else None
    if usage is None:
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
