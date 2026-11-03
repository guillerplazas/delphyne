"""Offline positive-list regression against the sealed failure assessment."""

import csv
import json
from pathlib import Path
from typing import Any

from delphyne.stdlib.models import LLMRequest
from delphyne.utils.typing import pydantic_load
from runtime.paths import OMPHALOS_ROOT

from . import actions
from .artifacts import file_sha, save
from .inference import action_output
from .output_control import TextGuard
from .output_diagnostics import FAILED_CONTEXT
from .recovery import native_usage


def audit(destination: Path) -> dict[str, Any]:
    table = (
        OMPHALOS_ROOT
        / "report/ladon_v2/output-control-assessment-20260928/turns.csv"
    )
    base = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
    known = converted = 0
    rejected: list[str] = []
    receipts: dict[str, str] = {}
    with table.open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        if row["known"] != "True":
            continue
        attempt, index = row["request"].rsplit(":", 1)
        folder = base / row["campaign"] / "attempts" / attempt
        if not folder.resolve().is_relative_to(base.resolve()):
            raise ValueError("Corpus path escaped the registered archive")
        path = folder / f"events-{index}.jsonl"
        events = [json.loads(line) for line in path.read_text().splitlines()]
        guard = TextGuard(262144 if row["role"] == "researcher" else 65536)
        messages: dict[str, str] = {}
        for event in events:
            params = event.get("params", {})
            if event.get("method") == "item/agentMessage/delta":
                assert guard.feed(params["itemId"], params["delta"]) is None, (
                    str(path)
                )
            if (
                event.get("method") == "item/completed"
                and params["item"]["type"] == "agentMessage"
            ):
                item = params["item"]
                assert (
                    guard.feed(item["id"], item["text"], completed=True)
                    is None
                ), str(path)
                if item.get("phase") != "commentary":
                    messages[item["id"]] = item["text"]
        native_usage(path)
        receipts[str(path.relative_to(OMPHALOS_ROOT))] = file_sha(path)
        known += 1
        if row["role"] != "solver":
            continue
        call = json.loads((folder / f"call-{int(index):04}.json").read_text())
        req = pydantic_load(LLMRequest, call["request"])
        assert len(messages) == 1
        old = json.loads(next(iter(messages.values())))
        try:
            accepted = action_output(old, req)
        except (ValueError, TypeError, KeyError):
            # No valid ToolCall exists to convert. The historical malformed
            # content remains exact parser feedback in old replay files.
            assert not call["response"]["outputs"][0].get("tool_calls")
            rejected.append(str(path.relative_to(OMPHALOS_ROOT)))
            continue
        typed = {
            "content": old["content"],
            "tool_calls": [
                {"name": c["name"], "arguments": json.loads(c["arguments"])}
                for c in old["tool_calls"]
            ],
        }
        assert actions.output(typed, req) == accepted, str(path)
        converted += 1
    failed = (OMPHALOS_ROOT / FAILED_CONTEXT).with_name("events-12.jsonl")
    guard = TextGuard(65536)
    trigger: dict[str, Any] | None = None
    count = 0
    for line in failed.read_text().splitlines():
        event = json.loads(line)
        if event.get("method") != "item/agentMessage/delta":
            continue
        count += 1
        params = event["params"]
        reason = guard.feed(params["itemId"], params["delta"])
        if reason:
            trigger = {
                "reason": reason,
                "delta_number": count,
                "visible_bytes": guard.total,
                "emitted_at_ms": event["emittedAtMs"],
            }
            break
    assert known == 233 and converted + len(rejected) == 228
    assert (
        trigger
        and trigger["delta_number"] == 82
        and trigger["reason"] == "backslash_run"
    )
    value = {
        "passed": True,
        "fresh_inference": 0,
        "known_turns": known,
        "solver_actions_preserved": converted,
        "solver_turns_checked": converted + len(rejected),
        "historical_parser_rejections_preserved": rejected,
        "false_guard_hits": 0,
        "failed_stream_trigger": trigger,
        "table_sha256": file_sha(table),
        "failed_stream_sha256": file_sha(failed),
        "native_receipts": receipts,
    }
    save(destination, value)
    return value
