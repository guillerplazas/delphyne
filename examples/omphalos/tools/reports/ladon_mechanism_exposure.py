"""Audit observed mechanisms in completed Ladon study cells, without inference.

Both harnesses: python -m tools.reports.ladon_mechanism_exposure CAMPAIGN
Optional --output writes one immutable JSON snapshot. Incomplete panels are
labelled as such. This descriptive audit never changes selection or outcomes.
"""
# ruff: noqa: E402 -- close protected data before framework imports

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sqlite3
from typing import Any, cast

from runtime.development_only import install

install()

import delphyne as dp
from delphyne.stdlib.models import LLMRequest
from delphyne.utils.typing import pydantic_dump, pydantic_load
from jsonschema.exceptions import ValidationError
from runtime.paths import OMPHALOS_ROOT
from ladon.v2 import actions
from ladon.v2.artifacts import digest, file_sha, save

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
PITFALLS = "## Pitfalls that burn turns (observed on this benchmark)"


def canonical_size(raw: list[dict[str, Any]]) -> int:
    prefix = cast(dp.AnswerPrefix, pydantic_load(dp.AnswerPrefix, raw))
    return len(
        json.dumps(
            pydantic_dump(dp.AnswerPrefix, prefix),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
    )


def exposure(
    arm: str,
    call: dict[str, Any],
    raw: list[dict[str, Any]],
    limit: int,
    *,
    history_limit: int = 24000,
    tool_streak: int = 6,
) -> dict[str, Any]:
    request = call["request"]
    chat = request["chat"]
    oracles = [m["answer"] for m in raw if m["kind"] == "oracle"]
    row: dict[str, Any] = {}
    if arm.startswith("h127_"):
        streak = 0
        for oracle in reversed(oracles):
            if not oracle["tool_calls"]:
                break
            streak += 1
        triggered = streak >= tool_streak or len(oracles) >= limit - 1
        suppressed = not request.get("tools")
        if triggered != suppressed:
            raise ValueError("Observed tools violate #127's registered rule")
        row.update(
            mechanism_exposed=suppressed,
            tool_streak=streak,
            last_decision_trigger=len(oracles) >= limit - 1,
        )
    elif arm.startswith("h109_"):
        # The frozen prompt has six fixed messages: two examples plus
        # system/current-query context. Raw interaction entries each render
        # one message. Reject any unexpected expansion instead of guessing.
        omitted = len(raw) + 6 - len(chat)
        size = canonical_size(raw)
        if omitted < 0 or (omitted and size <= history_limit):
            raise ValueError("Unexpected #109 rendering/trigger relationship")
        row.update(
            mechanism_exposed=omitted > 0,
            trigger_exceeded=size > history_limit,
            canonical_prefix_characters=size,
            omitted_rendered_messages=omitted,
        )
    elif arm == "h143_p1":
        originals = {
            digest(m["meta"])
            for m in raw
            if m["kind"] == "feedback"
            and m["label"] in ("feedback", "incomplete")
            and isinstance(m.get("meta"), dict)
            and not m["meta"].get("success")
        }
        hashes: list[str] = []
        for message in chat:
            content = message.get("content", "")
            if not content.startswith("Verification feedback excerpt.\n"):
                continue
            found = re.findall(r"SHA-256=([0-9a-f]{64})\]", content)
            if len(found) != 1 or found[0] not in originals:
                raise ValueError("Truncated feedback lacks its raw evidence")
            if len(content) > 16000:
                raise ValueError("Rendered feedback exceeds #143's cap")
            hashes.extend(found)
        row.update(
            mechanism_exposed=bool(hashes),
            truncated_feedback_hashes=hashes,
        )
    elif arm == "saved_79":
        failed = any(
            m["kind"] == "feedback"
            and m["label"] in ("feedback", "incomplete")
            for m in raw
        )
        shown = PITFALLS in chat[0]["content"]
        if failed != shown:
            raise ValueError("Guidance differs from #79's feedback trigger")
        row.update(mechanism_exposed=not shown, guidance_shown=shown)
    return row


def native_action(
    evidence: Path,
    index: int,
    call: dict[str, Any],
    *,
    require_submission: bool = False,
) -> dict[str, Any]:
    """Separate schema validity, usable actions and proof correctness."""
    path = evidence / f"completion-{index:04}.json"
    completion = json.loads(path.read_text())
    value = completion["value"]
    request = pydantic_load(LLMRequest, call["request"])
    schema_valid = True
    try:
        actions.validate(
            actions.schema(request, require_submission=require_submission),
            value,
        )
    except ValidationError:
        schema_valid = False
    valid = True
    try:
        actions.output(value, request)
    except (ValueError, TypeError, KeyError, ValidationError):
        valid = False
    return {
        "native_completion_sha256": file_sha(path),
        "wire_schema_valid": schema_valid,
        "usable_action": valid,
        "empty_action": value == {"content": "", "tool_calls": []},
        **(
            {
                "nonempty_action_content": valid
                and bool(value.get("content", "").strip())
            }
            if require_submission
            else {}
        ),
    }


def audit_attempt(
    phase: Path,
    attempt: str,
    cell: dict[str, Any],
    limit: int,
    normalized_stop: float,
    typed_actions: bool,
    *,
    require_submission: bool = False,
    history_limit: int = 24000,
    tool_streak: int = 6,
) -> dict[str, Any]:
    evidence = phase / "attempts" / attempt
    event_path = evidence / "worker-events.jsonl"
    events = [json.loads(line) for line in event_path.read_text().splitlines()]
    raw = [e["prefix"] for e in events if e.get("event") == "raw_prefix"]
    if len(raw) % 3 or any(
        raw[i] or raw[i + 1] for i in range(0, len(raw), 3)
    ):
        raise ValueError("Unexpected fixed-example/live-prefix ordering")
    prefixes = raw[2::3]
    if any(b[: len(a)] != a for a, b in zip(prefixes, prefixes[1:])):
        raise ValueError("Raw history ceased to be append-only")
    paths = sorted(evidence.glob("call-*.json"))
    extra = len(prefixes) - len(paths)
    exclusion = None
    if extra:
        stop_path = evidence / "time-budget.json"
        stop: dict[str, Any] = (
            json.loads(stop_path.read_text()) if stop_path.exists() else {}
        )
        if (
            extra == 1
            and stop.get("admitted") is False
            and (stop.get("request_index") == len(paths))
        ):
            exclusion = "host_time_admission_boundary"
        elif extra == 1 and (evidence / "worker.json").exists():
            worker = json.loads((evidence / "worker.json").read_text())
            spent = worker["spent_budget"]
            if not worker["success"] and spent.get("num_requests") == len(
                paths
            ):
                if len(paths) == limit:
                    exclusion = "delphyne_decision_budget"
                elif spent.get("price", 0) >= normalized_stop:
                    exclusion = "delphyne_normalized_cost_budget"
        if exclusion is None:
            raise ValueError("Cannot explain an unadmitted prepared query")
    rows: list[dict[str, Any]] = []
    for i, path in enumerate(paths):
        call = json.loads(path.read_text())
        rows.append(
            {
                "decision": i + 1,
                "call_sha256": file_sha(path),
                "delivered": call["delivered"],
                **(
                    native_action(
                        evidence,
                        i,
                        call,
                        require_submission=require_submission,
                    )
                    if typed_actions
                    else {}
                ),
                **exposure(
                    cell["arm"],
                    call,
                    prefixes[i],
                    limit,
                    history_limit=history_limit,
                    tool_streak=tool_streak,
                ),
            }
        )
    return {
        **cell,
        "attempt": attempt,
        "worker_events_sha256": file_sha(event_path),
        "result_sha256": file_sha(evidence / "result.json"),
        "raw_history_append_only": True,
        "unadmitted_prepared_queries_excluded": extra,
        "prepared_query_exclusion_reason": exclusion,
        "rows": rows,
    }


def audit(folder: Path, phase_name: str) -> dict[str, Any]:
    phase = folder / phase_name
    spec = json.loads((folder / "study.json").read_text())
    if spec.get("protocol") not in ("ladon-study-1", "ladon-study-2"):
        raise ValueError("Expected a registered shared Ladon study")
    if spec["protocol"] == "ladon-study-2" and (
        file_sha(OMPHALOS_ROOT / "ladon/v2/actions.py")
        != spec["code_manifest"]["ladon/v2/actions.py"]
    ):
        raise ValueError("Action audit requires the registered schema source")
    with sqlite3.connect(
        f"file:{phase}/journal.sqlite3?mode=ro", uri=True
    ) as db:
        registered = db.execute("SELECT COUNT(*) FROM cells").fetchone()[0]
        states = dict(
            db.execute("SELECT state,COUNT(*) FROM attempts GROUP BY state")
        )
        completed = db.execute(
            "SELECT a.id,c.value FROM attempts a JOIN cells c ON c.id=a.cell WHERE a.state='complete' ORDER BY a.rowid"
        ).fetchall()
    records = [
        audit_attempt(
            phase,
            attempt,
            json.loads(cell),
            spec["max_decisions"],
            spec["normalized_stop"],
            spec["protocol"] == "ladon-study-2",
        )
        for attempt, cell in completed
    ]
    counts: dict[str, Counter[str]] = {}
    for record in records:
        count = counts.setdefault(record["arm"], Counter())
        count["completed_cells"] += 1
        measured = [r for r in record["rows"] if "mechanism_exposed" in r]
        count["admitted_measured_requests"] += len(measured)
        count["exposed_admitted_requests"] += sum(
            r["mechanism_exposed"] for r in measured
        )
        count["exposed_cells"] += any(r["mechanism_exposed"] for r in measured)
        decoded = [r for r in record["rows"] if "usable_action" in r]
        count["actions_audited"] += len(decoded)
        count["invalid_actions"] += sum(
            not r["usable_action"] for r in decoded
        )
        count["empty_actions"] += sum(r["empty_action"] for r in decoded)
        count["schema_invalid_actions"] += sum(
            not r["wire_schema_valid"] for r in decoded
        )
    return {
        "campaign": folder.name,
        "phase": phase_name,
        "study_sha256": file_sha(folder / "study.json"),
        "registered_cells": registered,
        "attempt_states": states,
        "audited_complete_cells": len(records),
        "all_registered_cells_audited": len(records) == registered,
        "counts": {
            name: {
                "completed_cells": count["completed_cells"],
                "exposure_measured": bool(count["admitted_measured_requests"]),
                "admitted_measured_requests": count[
                    "admitted_measured_requests"
                ],
                "exposed_admitted_requests": count["exposed_admitted_requests"]
                if count["admitted_measured_requests"]
                else None,
                "exposed_cells": count["exposed_cells"]
                if count["admitted_measured_requests"]
                else None,
                "actions_audited": count["actions_audited"],
                "invalid_actions": count["invalid_actions"]
                if count["actions_audited"]
                else None,
                "empty_actions": count["empty_actions"]
                if count["actions_audited"]
                else None,
                "schema_invalid_actions": count["schema_invalid_actions"]
                if count["actions_audited"]
                else None,
            }
            for name, count in counts.items()
        },
        "records": records,
        "fresh_inference": 0,
        "limitations": [
            "Descriptive mechanism exposure, not causal benefit or a new selection gate.",
            "#109 message omissions use the six fixed messages in this frozen prompt.",
            "#143 counts repeated rendered impressions, not independent feedback events.",
            "#79 exposure denotes guidance omitted before its trigger; later guidance remains present.",
            "No live differential-exposure metric for #64/#146; their offline gates and economic endpoints remain separate evidence.",
            "Only complete cells are audited; omitted incomplete cells remain in the benchmark denominator.",
            "Native action auditing applies to typed-action studies. A usable action can still contain a malformed or incorrect proof.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign")
    parser.add_argument(
        "--phase", choices=("train", "validation"), default="train"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if Path(args.campaign).name != args.campaign:
        parser.error("Pass a campaign name, not a path")
    result = audit(BASE / args.campaign, args.phase)
    if args.output:
        save(args.output, result)
    print(
        json.dumps(
            {k: v for k, v in result.items() if k != "records"}, indent=2
        )
    )


if __name__ == "__main__":
    main()
