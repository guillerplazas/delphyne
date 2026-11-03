"""Replay both output guards over a permitted Ladon study, without inference.

Both harnesses: python -m tools.reports.ladon_periodic_output CAMPAIGN
Pass --output PATH to save an immutable audit. Pre-admission event streams
are counted separately; their lack of a terminal event is not missing usage.
"""
# ruff: noqa: E402 -- close protected data before framework imports

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sqlite3
from typing import Any

from runtime.development_only import install

install()

from ladon.v2.artifacts import file_sha, save
from ladon.v2.output_control import TextGuard
from runtime.paths import OMPHALOS_ROOT

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"


def audit(campaign: str) -> dict[str, Any]:
    root = (BASE / campaign).resolve()
    if root.parent != BASE.resolve():
        raise ValueError("Expected a single campaign name")
    record = json.loads((root / "study.json").read_text())
    if record.get("protocol") not in ("ladon-study-1", "ladon-study-2"):
        raise ValueError("Expected a development-only Ladon study")
    paths = sorted(
        p
        for pattern in (
            "train/attempts/*/events-*.jsonl",
            "qualification/attempts/*/events-*.jsonl",
            "candidates/*/attempts/*/events-*.jsonl",
        )
        for p in root.glob(pattern)
        if re.fullmatch(r"events-\d+\.jsonl", p.name)
    )
    admissions: dict[Path, set[str]] = {}
    rows: list[dict[str, Any]] = []
    for path in paths:
        journal = path.parents[2] / "journal.sqlite3"
        if journal not in admissions:
            with sqlite3.connect(f"file:{journal}?mode=ro", uri=True) as db:
                admissions[journal] = {
                    r[0] for r in db.execute("SELECT id FROM requests")
                }
        index = int(path.stem.removeprefix("events-"))
        request = path.parent.name + ":" + str(index)
        row: dict[str, Any] = {
            "path": str(path.relative_to(root)),
            "sha256": file_sha(path),
            "admitted": request in admissions[journal],
            "terminal": None,
            "usage_updates": 0,
            "legacy_guard": None,
            "new_guard": None,
        }
        limit = 262144 if "candidates" in path.parts else 65536
        guards = {
            "legacy_guard": TextGuard(limit),
            "new_guard": TextGuard(limit, repetitions=True),
        }
        stream = ""
        turn_ms: int | None = None
        for event_index, line in enumerate(path.read_text().splitlines()):
            event = json.loads(line)
            method, data = event.get("method"), event.get("params", {})
            if method == "turn/started":
                turn_ms = event.get("emittedAtMs")
            if method == "turn/completed":
                row["terminal"] = data["turn"]["status"]
            if method == "thread/tokenUsage/updated":
                row["usage_updates"] += 1
            if method == "item/agentMessage/delta":
                text, item, done = data["delta"], data["itemId"], False
                stream += text
            elif (
                method == "item/completed"
                and data["item"]["type"] == "agentMessage"
            ):
                text, item, done = (
                    data["item"]["text"],
                    data["item"]["id"],
                    True,
                )
            else:
                continue
            for name, guard in guards.items():
                if row[name] is not None:
                    continue
                reason = guard.feed(item, text, completed=done)
                if reason:
                    stamp = event.get("emittedAtMs")
                    row[name] = {
                        "reason": reason,
                        "event_index": event_index,
                        "captured_characters": len(stream),
                        "emitted_at_ms": stamp,
                        "seconds_from_turn_start": (stamp - turn_ms) / 1000
                        if stamp is not None and turn_ms is not None
                        else None,
                    }
        row["visible_characters"] = len(stream)
        if row["admitted"] and row["terminal"] != "completed":
            row["closing_brace_count"] = stream.count("}")
            row["longest_closing_brace_run_characters"] = max(
                (len(s) for s in re.findall(r"(?: }|})+", stream)), default=0
            )
        rows.append(row)
    return {
        "campaign": campaign,
        "fresh_inference": 0,
        "streams": len(rows),
        "admitted_streams": sum(r["admitted"] for r in rows),
        "pre_admission_streams": sum(not r["admitted"] for r in rows),
        "terminal_counts": dict(
            Counter(r["terminal"] or "no_terminal" for r in rows)
        ),
        "completed_flagged": [
            r for r in rows if r["terminal"] == "completed" and r["new_guard"]
        ],
        "unknown_streams": [
            r for r in rows if r["admitted"] and r["terminal"] != "completed"
        ],
        "output_guard_source_sha256": file_sha(
            OMPHALOS_ROOT / "ladon/v2/output_control.py"
        ),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(args.campaign)
    if args.output:
        save(args.output, result)
    print(
        json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2)
    )


if __name__ == "__main__":
    main()
