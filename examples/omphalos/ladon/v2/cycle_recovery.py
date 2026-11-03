"""Continue verified pre-admission stops without replacing paid work.

The original attempts, payloads, elapsed time and batch deadline survive.
Version-check and bounded quota-jitter evidence have separate validators.
Neither excuses a dispatched unknown request or authorizes another draw.
"""

import json
from pathlib import Path
import re
import shutil
import sqlite3
from typing import Any

from .artifacts import canonical, digest, file_sha, manifest, save
from .contracts import ConcurrentTrialSpec, TIME_ADMISSION_RESERVE_SECONDS
from .journal import Halt, Journal
from .registration import load

VERSION_STOP = "Codex version changed; requalify the adapter before inference"


def dispatched(events: list[dict[str, Any]]) -> bool:
    """Recognize both native turn events and our pre-send RPC marker."""
    return any(
        e.get("method")
        in ("turn/started", "turn/completed", "thread/tokenUsage/updated")
        or (
            e.get("method") == "ladon/rpc_started"
            and (
                e.get("params", {}).get("operation") == "turn/start"
                or e.get("params", {}).get("method") == "turn/start"
            )
        )
        for e in events
    )


def recovery(root: Path) -> dict[str, Any] | None:
    path = root / "pre-admission-recovery/record.json"
    if not path.exists():
        return None
    value = json.loads(path.read_text())
    if (
        value["study_identity"]
        != digest(json.loads((root / "study.json").read_text()))
        or value["new_attempts"] != 0
        or (
            value.get("kind") != "quota_notification_jitter"
            and value["previous_admissions"] != 0
        )
        or manifest(path.parent, value["files"]) != value["files"]
    ):
        raise Halt("Pre-admission continuation evidence changed")
    return value


def pending(root: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for value in recoveries(root):
        item = pending_one(root, value)
        if out.keys() & item.keys():
            raise Halt("Duplicate pre-admission continuation")
        out.update(item)
    return out


def recoveries(root: Path) -> list[dict[str, Any]]:
    """Retain the legacy continuation and each separately sealed stop."""
    legacy = recovery(root)
    values = [legacy] if legacy else []
    for path in sorted(
        (root / "pre-admission-recoveries").glob("*/record.json")
    ):
        batch = json.loads(path.read_text())
        if (
            batch["kind"]
            not in (
                "quota_reset_jitter",
                "readiness_time_boundary",
                "input_byte_boundary",
                "retry_notification_boundary",
            )
            or batch["archive"] != str(path.parent.relative_to(root))
            or batch["study_identity"]
            != digest(json.loads((root / "study.json").read_text()))
            or batch["new_attempts"] != 0
            or not 1
            <= len(batch["attempts"])
            <= (5 if batch["kind"] == "retry_notification_boundary" else 4)
            or manifest(path.parent, batch["files"]) != batch["files"]
        ):
            raise Halt("Batch continuation evidence changed")
        for row in batch["attempts"]:
            values.append(
                {
                    **row,
                    "kind": batch["kind"],
                    "study_identity": batch["study_identity"],
                    "archive": str(path.parent.relative_to(root)),
                    "batch_identity": digest(batch),
                    "files": batch["files"],
                    "new_attempts": 0,
                }
            )
    return values


def pending_one(
    root: Path, value: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    journal_path = root / value["stage"] / "journal.sqlite3"
    # This check runs on every admission. Consumed continuations must not
    # scan a growing validation transcript on every later model request.
    with sqlite3.connect(
        journal_path.resolve().as_uri() + "?mode=ro", uri=True
    ) as db:
        current = db.execute(
            "SELECT state FROM attempts WHERE id=?", (value["attempt"],)
        ).fetchone()
    if current is None:
        raise Halt("Continuation attempt disappeared from its journal")
    if current[0] in ("complete", "failed", "running", "usage_unknown"):
        return {}
    state = Journal(journal_path).read()
    row = next(a for a in state["attempts"] if a["id"] == value["attempt"])
    if row["state"] in ("complete", "failed", "running", "usage_unknown"):
        return {}
    requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
    if (
        row["state"] != "censored"
        or len(requests) != value["previous_admissions"]
        or any(q["receipt"] is None or q["cost"] is None for q in requests)
        or (
            value.get("kind")
            in (
                "quota_notification_jitter",
                "quota_reset_jitter",
                "readiness_time_boundary",
                "input_byte_boundary",
                "retry_notification_boundary",
            )
            and digest(requests) != value["prior_requests_sha256"]
        )
        or any(e["id"] == "resume:" + row["id"] for e in state["events"])
    ):
        raise Halt("Pre-admission continuation was already consumed")
    return {value["spec_identity"] + ":" + value["attempt"]: value}


def prepare(root: Path) -> dict[str, Any] | None:
    """Called only by a tested repair while the batch is stopped and locked."""
    if (root / "pre-admission-recovery/record.json").exists():
        old = recovery(root)
        assert old is not None
        if pending_one(root, old):
            archived_stop = root / "pre-admission-recovery/stopped.json"
            if archived_stop.exists() and file_sha(archived_stop) != file_sha(
                root / "stopped.json"
            ):
                raise Halt("Pending continuation belongs to another stop")
            return old
    record = json.loads((root / "study.json").read_text())
    if record.get("protocol") == "ladon-night-1":
        from .retry_recovery import prepare as prepare_retry

        retry_boundary = prepare_retry(root)
        if retry_boundary is not None:
            return retry_boundary
        input_boundary = prepare_input_batch(root)
        if input_boundary is not None:
            return input_boundary
        boundary = prepare_deadline_batch(root)
        if boundary is not None:
            return boundary
        if not (root / "pre-admission-recovery/record.json").exists():
            return prepare_quota_stop(root)
        return prepare_quota_batch(root)
    with sqlite3.connect(root / "allowance.sqlite3") as db:
        attempts = db.execute("SELECT * FROM attempts").fetchall()
        requests = db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    # This recovery is deliberately limited to the observed first startup
    # failure. Every other incomplete attempt keeps its existing halt rule.
    if requests or len(attempts) != 1 or attempts[0][3] != "censored":
        return None
    stage = "qualification-w1"
    folder = root / stage
    state = Journal(folder / "journal.sqlite3").read()
    if not state["exists"] or len(state["attempts"]) != 1 or state["requests"]:
        raise Halt("Startup continuation has inconsistent local accounting")
    row = state["attempts"][0]
    spec = load(folder)
    if not isinstance(spec, ConcurrentTrialSpec):
        raise Halt("Startup continuation requires a concurrent registration")
    if attempts[0][0] != spec.identity + ":" + row["id"]:
        raise Halt("Startup continuation identifies another reservation")
    evidence = folder / "attempts" / row["id"]
    failure = json.loads((evidence / "failure.json").read_text())
    intent = json.loads((evidence / "intent-0000.json").read_text())
    events = [
        json.loads(line)
        for line in (evidence / "events-0.jsonl").read_text().splitlines()
    ]
    if (
        row["state"] != "censored"
        or failure["type"] != "Halt"
        or failure["message"] != VERSION_STOP
        or intent["admitted"] is not False
        or intent["request_index"] != 0
        or len(events) != 1
        or events[0].get("method") != "ladon/readiness"
        or events[0]["params"].get("inference_admitted") is not False
        or events[0]["params"].get("message") != VERSION_STOP
        or list(evidence.glob("call-*.json"))
        or any(e["id"] == "resume:" + row["id"] for e in state["events"])
    ):
        raise Halt("Startup continuation lacks exact pre-admission evidence")
    elapsed = max(
        failure["elapsed_seconds"],
        json.loads(row["result"])["elapsed_seconds"],
        spec.cell_seconds - intent["remaining_seconds"],
    )
    if not 0 < elapsed < spec.cell_seconds:
        raise Halt("Startup continuation has invalid elapsed time")
    archive = root / "pre-admission-recovery"
    archive.mkdir(exist_ok=True)
    names = [
        "failure.json",
        "intent-0000.json",
        "events-0.jsonl",
        "job.json",
        "worker-events.jsonl",
    ]
    for name in names:
        target = archive / name
        if not target.exists():
            shutil.copyfile(evidence / name, target)
    for source, name in (
        (folder / "journal.sqlite3", "local.sqlite3"),
        (root / "allowance.sqlite3", "shared.sqlite3"),
    ):
        if not (archive / name).exists():
            with (
                sqlite3.connect(source) as original,
                sqlite3.connect(archive / name) as dest,
            ):
                original.backup(dest)
    value: dict[str, Any] = {
        "study_identity": spec.study_identity,
        "spec_identity": spec.identity,
        "stage": stage,
        "attempt": row["id"],
        "elapsed_seconds": elapsed,
        "request": intent["request"],
        "previous_admissions": 0,
        "new_attempts": 0,
        "files": manifest(
            archive, [*names, "local.sqlite3", "shared.sqlite3"]
        ),
    }
    save(archive / "record.json", value)
    return value


def prepare_input_batch(root: Path) -> dict[str, Any] | None:
    """Reconstruct a rejected input and three unadmitted collateral stops.

    The oversized request remains forbidden. Its original attempt replays
    to the same rejection and ends locally, without another model request.
    """
    stop = json.loads((root / "stopped.json").read_text())
    if stop.get("reason") != "Halt: Oversized inference request":
        return None
    stage = stop.get("phase")
    if stage not in ("qualification", "train", "validation"):
        raise Halt("Input continuation requires a registered solver stage")
    archive = root / "pre-admission-recoveries" / digest(stop)
    if (archive / "record.json").exists():
        recoveries(root)
        return json.loads((archive / "record.json").read_text())
    folder = root / stage
    spec = load(folder)
    if not isinstance(spec, ConcurrentTrialSpec) or spec.role != "solver":
        raise Halt("Input continuation requires a concurrent solver")
    reconstruction = json.loads(
        (root / "input-boundary-reconstruction.json").read_text()
    )
    state = Journal(folder / "journal.sqlite3").read()
    if any(
        q["receipt"] is None or q["cost"] is None for q in state["requests"]
    ):
        raise Halt("Input continuation has unresolved admissions")
    with sqlite3.connect(root / "allowance.sqlite3") as db:
        if db.execute(
            "SELECT 1 FROM requests WHERE receipt IS NULL OR cost IS NULL"
        ).fetchone():
            raise Halt("Shared allowance has unresolved admissions")
    incomplete = [
        a
        for a in state["attempts"]
        if a["state"] not in ("complete", "failed")
    ]
    if not 1 <= len(incomplete) <= 4 or any(
        a["state"] != "censored" for a in incomplete
    ):
        raise Halt("Input continuation has an unexpected attempt boundary")
    rows: list[dict[str, Any]] = []
    triggers = 0
    for row in incomplete:
        requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
        index = len(requests)
        if not 0 < index < spec.max_decisions or any(
            e["id"] == "resume:" + row["id"] for e in state["events"]
        ):
            raise Halt("Input continuation has repeated or invalid admissions")
        evidence = folder / "attempts" / row["id"]
        failure = json.loads((evidence / "failure.json").read_text())
        trigger = failure.get("message") == "Oversized inference request"
        if (
            failure.get("type") != "Halt"
            or failure.get("message")
            not in ("Oversized inference request", stop["reason"])
            or sorted(p.name for p in evidence.glob("call-*.json"))
            != [f"call-{i:04}.json" for i in range(index)]
            or sorted(p.name for p in evidence.glob("completion-*.json"))
            != [f"completion-{i:04}.json" for i in range(index)]
        ):
            raise Halt("Input continuation lacks a contiguous known prefix")
        intent_path = evidence / f"intent-{index:04}.json"
        native_path = evidence / f"events-{index}.jsonl"
        if trigger:
            triggers += 1
            request = reconstruction["request"]
            progress = (
                (evidence / "worker-events.jsonl").read_text().splitlines()
            )
            if (
                reconstruction.get("attempt") != row["id"]
                or reconstruction.get("request_index") != index
                or reconstruction.get("request_bytes")
                != len(canonical(request).encode())
                or reconstruction["request_bytes"] <= 512 * 1024
                or reconstruction.get("limit_bytes") != 512 * 1024
                or reconstruction.get("request_sha256") != digest(request)
                or reconstruction.get("progress_count") != len(progress)
                or reconstruction.get("worker_events_sha256")
                != file_sha(evidence / "worker-events.jsonl")
                or reconstruction.get("admitted") is not False
                or reconstruction.get("fresh_inference") != 0
                or intent_path.exists()
                or native_path.exists()
            ):
                raise Halt(
                    "Input rejection lacks an exact reconstructed boundary"
                )
            elapsed = max(
                failure["elapsed_seconds"],
                json.loads(row["result"])["elapsed_seconds"],
            )
        else:
            intent = json.loads(intent_path.read_text())
            native = [
                json.loads(s) for s in native_path.read_text().splitlines()
            ]
            if (
                intent.get("admitted") is not False
                or intent.get("request_index") != index
                or dispatched(native)
            ):
                raise Halt(
                    "Input continuation lacks an exact unadmitted boundary"
                )
            request = intent["request"]
            elapsed = max(
                failure["elapsed_seconds"],
                json.loads(row["result"])["elapsed_seconds"],
                spec.cell_seconds - intent["remaining_seconds"],
            )
        if (
            not 0
            < elapsed
            < spec.cell_seconds - TIME_ADMISSION_RESERVE_SECONDS
        ):
            raise Halt("Input continuation has no remaining admission time")
        rows.append(
            {
                "spec_identity": spec.identity,
                "stage": stage,
                "attempt": row["id"],
                "elapsed_seconds": elapsed,
                "request": request,
                "previous_admissions": index,
                "prior_requests_sha256": digest(requests),
                "expected_input_rejection": trigger,
            }
        )
    if triggers != 1:
        raise Halt(
            "Input continuation requires one identified rejected request"
        )
    names: list[str] = []
    for row in incomplete:
        evidence = folder / "attempts" / row["id"]
        target = archive / "attempts" / row["id"]
        target.mkdir(parents=True)
        for path in sorted(evidence.iterdir()):
            if path.is_file():
                shutil.copyfile(path, target / path.name)
                names.append(str((target / path.name).relative_to(archive)))
    for source, name in (
        (folder / "journal.sqlite3", "local.sqlite3"),
        (root / "allowance.sqlite3", "shared.sqlite3"),
    ):
        with (
            sqlite3.connect(source) as original,
            sqlite3.connect(archive / name) as dest,
        ):
            original.backup(dest)
        names.append(name)
    for name in (
        "stopped.json",
        "quota-state.json",
        "input-boundary-reconstruction.json",
    ):
        shutil.copyfile(root / name, archive / name)
        names.append(name)
    value: dict[str, Any] = {
        "kind": "input_byte_boundary",
        "study_identity": spec.study_identity,
        "archive": str(archive.relative_to(root)),
        "stage": stage,
        "attempts": rows,
        "new_attempts": 0,
        "files": manifest(archive, names),
    }
    save(archive / "record.json", value)
    return value


def prepare_deadline_batch(root: Path) -> dict[str, Any] | None:
    """Continue collateral stops after a local version-check time boundary.

    The triggering failed opportunity stays failed and is never retried.
    This validates evidence only; a separately authorized host revision is
    required to clear the campaign stop. No quota state is acknowledged.
    """
    stop = json.loads((root / "stopped.json").read_text())
    reason = stop.get("reason", "")
    match = re.fullmatch(
        r"TimeoutExpired: Command '\['codex', '--version'\]' "
        r"timed out after ([0-9.]+) seconds",
        reason,
    )
    if match is None:
        return None
    if not 0 < float(match[1]) <= 0.1:
        raise Halt("Version timeout is not an admission-boundary event")
    stage = stop.get("phase")
    if stage not in ("qualification", "train", "validation"):
        raise Halt("Deadline continuation requires a registered solver stage")
    archive = root / "pre-admission-recoveries" / digest(stop)
    if (archive / "record.json").exists():
        recoveries(root)
        return json.loads((archive / "record.json").read_text())
    folder = root / stage
    spec = load(folder)
    if not isinstance(spec, ConcurrentTrialSpec) or spec.role != "solver":
        raise Halt("Deadline continuation requires a concurrent solver")
    state = Journal(folder / "journal.sqlite3").read()
    if any(
        q["receipt"] is None or q["cost"] is None for q in state["requests"]
    ):
        raise Halt("Deadline continuation has unresolved admissions")
    with sqlite3.connect(root / "allowance.sqlite3") as db:
        if db.execute(
            "SELECT 1 FROM requests WHERE receipt IS NULL OR cost IS NULL"
        ).fetchone():
            raise Halt("Shared allowance has unresolved admissions")
    incomplete = [
        a
        for a in state["attempts"]
        if a["state"] not in ("complete", "failed")
    ]
    if not 1 <= len(incomplete) <= 3 or any(
        a["state"] != "censored" for a in incomplete
    ):
        raise Halt("Deadline continuation has an unexpected attempt boundary")
    failed = [
        a
        for a in state["attempts"]
        if a["state"] == "failed"
        and json.loads(a["result"]).get("error_type") == "TimeoutExpired"
    ]
    if len(failed) != 1:
        raise Halt("Deadline continuation needs one identified failed trigger")
    rows: list[dict[str, Any]] = []
    for row in [*failed, *incomplete]:
        requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
        index = len(requests)
        if not 0 < index < spec.max_decisions or any(
            e["id"] == "resume:" + row["id"] for e in state["events"]
        ):
            raise Halt(
                "Deadline continuation has repeated or invalid admissions"
            )
        evidence = folder / "attempts" / row["id"]
        failure = json.loads((evidence / "failure.json").read_text())
        intent = json.loads((evidence / f"intent-{index:04}.json").read_text())
        native = [
            json.loads(line)
            for line in (evidence / f"events-{index}.jsonl")
            .read_text()
            .splitlines()
        ]
        trigger = row["state"] == "failed"
        expected_failure = (
            ("TimeoutExpired", reason.removeprefix("TimeoutExpired: "))
            if trigger
            else ("Halt", reason)
        )
        if (
            (failure.get("type"), failure.get("message")) != expected_failure
            or intent.get("admitted") is not False
            or intent.get("request_index") != index
            or sorted(p.name for p in evidence.glob("call-*.json"))
            != [f"call-{i:04}.json" for i in range(index)]
            or sorted(p.name for p in evidence.glob("completion-*.json"))
            != [f"completion-{i:04}.json" for i in range(index)]
            or dispatched(native)
        ):
            raise Halt(
                "Deadline continuation lacks an exact unadmitted boundary"
            )
        elapsed = max(
            failure["elapsed_seconds"],
            json.loads(row["result"])["elapsed_seconds"],
            spec.cell_seconds - intent["remaining_seconds"],
        )
        if not 0 < elapsed < spec.cell_seconds:
            raise Halt("Deadline continuation has no remaining original time")
        if trigger:
            if (
                elapsed < spec.cell_seconds - TIME_ADMISSION_RESERVE_SECONDS
                or not TIME_ADMISSION_RESERVE_SECONDS
                <= intent["remaining_seconds"]
                <= TIME_ADMISSION_RESERVE_SECONDS + 1
                or len(native) != 1
                or native[0].get("method") != "ladon/readiness"
                or native[0].get("params", {}).get("inference_admitted")
                is not False
                or native[0]["params"].get("error_type") != "TimeoutExpired"
                or native[0]["params"].get("retry") is not False
            ):
                raise Halt(
                    "Failed trigger does not establish the time boundary"
                )
            continue
        if elapsed >= spec.cell_seconds - TIME_ADMISSION_RESERVE_SECONDS:
            raise Halt("Collateral stop has exhausted its admission reserve")
        rows.append(
            {
                "spec_identity": spec.identity,
                "stage": stage,
                "attempt": row["id"],
                "elapsed_seconds": elapsed,
                "request": intent["request"],
                "previous_admissions": index,
                "prior_requests_sha256": digest(requests),
            }
        )
    names: list[str] = []
    for row in [*failed, *incomplete]:
        evidence = folder / "attempts" / row["id"]
        target = archive / "attempts" / row["id"]
        target.mkdir(parents=True)
        for path in sorted(evidence.iterdir()):
            if path.is_file():
                shutil.copyfile(path, target / path.name)
                names.append(str((target / path.name).relative_to(archive)))
    for source, name in (
        (folder / "journal.sqlite3", "local.sqlite3"),
        (root / "allowance.sqlite3", "shared.sqlite3"),
    ):
        with (
            sqlite3.connect(source) as original,
            sqlite3.connect(archive / name) as dest,
        ):
            original.backup(dest)
        names.append(name)
    for name in ("stopped.json", "quota-state.json"):
        shutil.copyfile(root / name, archive / name)
        names.append(name)
    value: dict[str, Any] = {
        "kind": "readiness_time_boundary",
        "study_identity": spec.study_identity,
        "archive": str(archive.relative_to(root)),
        "stage": stage,
        "attempts": rows,
        "retained_failed_attempt": failed[0]["id"],
        "new_attempts": 0,
        "files": manifest(archive, names),
    }
    save(archive / "record.json", value)
    return value


def prepare_quota_batch(root: Path) -> dict[str, Any] | None:
    """Seal known prefixes stopped before admission by bounded quota jitter.

    Every interrupted worker must have a complete paid prefix and unused
    original time. Two other full reads must confirm the exact frozen reset
    after the discrepant read. This never repairs a dispatched unknown turn.
    """
    from .night_quota import POLICY, RESET_JITTER_SECONDS

    reason = "Unknown quota: Weekly quota reset identity changed"
    stop = json.loads((root / "stopped.json").read_text())
    if stop.get("reason") != "QuotaStop: " + reason:
        return None
    archive = root / "pre-admission-recoveries" / digest(stop)
    if (archive / "record.json").exists():
        recoveries(root)  # Verify all sealed evidence before returning it.
        return json.loads((archive / "record.json").read_text())
    stage = stop.get("phase")
    if stage not in ("qualification", "train", "validation"):
        raise Halt("Quota continuation requires a registered solver stage")
    folder = root / stage
    state = Journal(folder / "journal.sqlite3").read()
    spec = load(folder)
    if not isinstance(spec, ConcurrentTrialSpec) or spec.role != "solver":
        raise Halt("Quota continuation requires a concurrent solver")
    incomplete = [
        a
        for a in state["attempts"]
        if a["state"] not in ("complete", "failed")
    ]
    if not 1 <= len(incomplete) <= 4 or any(
        a["state"] != "censored" for a in incomplete
    ):
        raise Halt("Quota continuation has an unexpected attempt boundary")
    if any(
        q["receipt"] is None or q["cost"] is None for q in state["requests"]
    ):
        raise Halt("Quota continuation has unresolved admissions")
    rows: list[dict[str, Any]] = []
    snapshots: list[dict[str, Any]] = []
    for row in incomplete:
        requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
        index = len(requests)
        if not 0 < index < spec.max_decisions or any(
            e["id"] == "resume:" + row["id"] for e in state["events"]
        ):
            raise Halt("Quota continuation has repeated or invalid admissions")
        evidence = folder / "attempts" / row["id"]
        failure = json.loads((evidence / "failure.json").read_text())
        intent = json.loads((evidence / f"intent-{index:04}.json").read_text())
        native = [
            json.loads(line)
            for line in (evidence / f"events-{index}.jsonl")
            .read_text()
            .splitlines()
        ]
        if (
            (failure.get("type"), failure.get("message"))
            not in (("QuotaStop", reason), ("Halt", "QuotaStop: " + reason))
            or intent.get("admitted") is not False
            or intent.get("request_index") != index
            or sorted(p.name for p in evidence.glob("call-*.json"))
            != [f"call-{i:04}.json" for i in range(index)]
            or sorted(p.name for p in evidence.glob("completion-*.json"))
            != [f"completion-{i:04}.json" for i in range(index)]
            or dispatched(native)
        ):
            raise Halt("Quota continuation lacks an exact unadmitted boundary")
        elapsed = max(
            failure["elapsed_seconds"],
            json.loads(row["result"])["elapsed_seconds"],
            spec.cell_seconds - intent["remaining_seconds"],
        )
        if not 0 < elapsed < spec.cell_seconds:
            raise Halt("Quota continuation has no remaining original time")
        rows.append(
            {
                "spec_identity": spec.identity,
                "stage": stage,
                "attempt": row["id"],
                "elapsed_seconds": elapsed,
                "request": intent["request"],
                "previous_admissions": index,
                "prior_requests_sha256": digest(requests),
            }
        )
        for path in evidence.glob("events-*.jsonl"):
            for line in path.read_text().splitlines():
                event = json.loads(line)
                if event.get("method") == "ladon/quota":
                    snapshots.append(
                        {"attempt": row["id"], "snapshot": event["params"]}
                    )
    snapshots.sort(key=lambda s: s["snapshot"]["observed_at"])
    changed: list[dict[str, Any]] = []
    exact: list[dict[str, Any]] = []
    for item in snapshots:
        s = item["snapshot"]
        source = s.get("source")
        windows = [
            w
            for w in s.get("buckets", {}).get("codex", {}).values()
            if w.get("windowDurationMins") == POLICY["window_minutes"]
        ]
        if (
            len(windows) != 1
            or source not in ("notification", "read")
            or s.get("quota_ok") is not True
            or s.get("quota_rejected") is not False
            or not (
                s.get("ordinary_usage_allowed") is True
                or (
                    source == "notification"
                    and s.get("ordinary_usage_allowed") is None
                )
            )
        ):
            raise Halt("Ambiguous quota recovery evidence")
        window = windows[0]
        reset, used = window.get("resetsAt"), window.get("usedPercent")
        if (
            type(reset) is not int
            or abs(reset - POLICY["resets_at"]) > RESET_JITTER_SECONDS
            or type(used) not in (int, float)
            or not 0 <= used < POLICY["stop_admission_used_percent"]
        ):
            raise Halt("Quota evidence exceeds the fixed window or reserve")
        if reset != POLICY["resets_at"]:
            changed.append(item)
        elif source == "read":
            exact.append(item)
    confirmations = (
        [
            s
            for s in exact
            if s["snapshot"]["observed_at"]
            > changed[-1]["snapshot"]["observed_at"]
        ]
        if changed
        else []
    )
    if len({s["attempt"] for s in confirmations}) < 2:
        raise Halt("Quota jitter lacks two subsequent exact full reads")
    names: list[str] = []
    for row in rows:
        evidence = folder / "attempts" / row["attempt"]
        target = archive / "attempts" / row["attempt"]
        target.mkdir(parents=True)
        for path in sorted(evidence.iterdir()):
            if path.is_file():
                shutil.copyfile(path, target / path.name)
                names.append(str((target / path.name).relative_to(archive)))
    for source, name in (
        (folder / "journal.sqlite3", "local.sqlite3"),
        (root / "allowance.sqlite3", "shared.sqlite3"),
    ):
        with (
            sqlite3.connect(source) as original,
            sqlite3.connect(archive / name) as dest,
        ):
            original.backup(dest)
        names.append(name)
    for name in ("stopped.json", "quota-state.json"):
        shutil.copyfile(root / name, archive / name)
        names.append(name)
    value: dict[str, Any] = {
        "kind": "quota_reset_jitter",
        "study_identity": spec.study_identity,
        "archive": str(archive.relative_to(root)),
        "stage": stage,
        "attempts": rows,
        "new_attempts": 0,
        "quota_anomalies": changed,
        "subsequent_exact_full_reads": confirmations,
        "files": manifest(archive, names),
    }
    save(archive / "record.json", value)
    return value


def release_intent(root: Path, value: dict[str, Any]) -> None:
    """Archive the unadmitted readiness artifacts before exact worker replay."""
    if value not in recoveries(root):
        raise Halt("Continuation does not match its sealed evidence")
    folder = root / value["stage"] / "attempts" / value["attempt"]
    index = value["previous_admissions"]
    for name in (f"intent-{index:04}.json", f"events-{index}.jsonl"):
        original = folder / name
        preserved = folder / ("pre-admission-" + name)
        if original.exists() and not preserved.exists():
            prefix = (
                "attempts/" + value["attempt"] + "/"
                if value.get("kind")
                in (
                    "quota_reset_jitter",
                    "readiness_time_boundary",
                    "input_byte_boundary",
                    "retry_notification_boundary",
                )
                else ""
            )
            if manifest(folder, [name])[name] != value["files"][prefix + name]:
                raise Halt("Unadmitted intent changed before continuation")
            original.rename(preserved)


def prepare_quota_stop(root: Path) -> dict[str, Any] | None:
    """Recover only a known prefix stopped by reset-notification jitter.

    A subsequent strict full read must have confirmed the original weekly
    window. No model request at the pending index may exist. Other quota
    failures, dispatched unknowns and previously resumed cells still stop.
    """
    from .night_quota import POLICY, NOTIFICATION_RESET_JITTER_SECONDS

    reason = "Unknown quota: Weekly quota reset identity changed"
    stop = json.loads((root / "stopped.json").read_text())
    if stop.get("reason") != "QuotaStop: " + reason:
        return None
    stage = "qualification"
    folder = root / stage
    state = Journal(folder / "journal.sqlite3").read()
    spec = load(folder)
    if not isinstance(spec, ConcurrentTrialSpec) or spec.role != "solver":
        raise Halt("Quota continuation requires a concurrent solver")
    incomplete = [a for a in state["attempts"] if a["state"] != "complete"]
    if len(incomplete) != 1 or incomplete[0]["state"] != "censored":
        raise Halt("Quota continuation has an unexpected attempt boundary")
    row = incomplete[0]
    requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
    index = len(requests)
    if (
        not 0 < index < spec.max_decisions
        or any(
            q["receipt"] is None or q["cost"] is None
            for q in state["requests"]
        )
        or any(e["id"] == "resume:" + row["id"] for e in state["events"])
    ):
        raise Halt("Quota continuation has unresolved or repeated admissions")
    evidence = folder / "attempts" / row["id"]
    failure = json.loads((evidence / "failure.json").read_text())
    intent_name, native_name = (
        f"intent-{index:04}.json",
        f"events-{index}.jsonl",
    )
    intent = json.loads((evidence / intent_name).read_text())
    native = [
        json.loads(line)
        for line in (evidence / native_name).read_text().splitlines()
    ]
    calls = sorted(evidence.glob("call-*.json"))
    if (
        failure.get("type") != "QuotaStop"
        or failure.get("message") != reason
        or intent.get("admitted") is not False
        or intent.get("request_index") != index
        or [p.name for p in calls]
        != [f"call-{i:04}.json" for i in range(index)]
        or dispatched(native)
    ):
        raise Halt("Quota continuation lacks an exact unadmitted boundary")
    snapshots: list[dict[str, Any]] = []
    for path in evidence.glob("events-*.jsonl"):
        snapshots.extend(
            json.loads(line)["params"]
            for line in path.read_text().splitlines()
            if json.loads(line).get("method") == "ladon/quota"
        )
    snapshots.sort(key=lambda q: q["observed_at"])
    changed: list[dict[str, Any]] = []
    for snapshot in snapshots:
        windows = [
            w
            for w in snapshot.get("buckets", {}).get("codex", {}).values()
            if w.get("windowDurationMins") == 10080
        ]
        if len(windows) != 1:
            raise Halt("Ambiguous quota evidence")
        window = windows[0]
        if (
            type(window.get("usedPercent")) not in (int, float)
            or not 0 <= window["usedPercent"] < 77
        ):
            raise Halt("Quota evidence does not preserve the usage reserve")
        offset = window.get("resetsAt", 0) - POLICY["resets_at"]
        if offset:
            if (
                snapshot.get("source") != "notification"
                or not abs(offset) <= NOTIFICATION_RESET_JITTER_SECONDS
                or window["usedPercent"] >= 77
            ):
                raise Halt("Quota evidence is not bounded notification jitter")
            changed.append(snapshot)
    last = snapshots[-1]
    if (
        not changed
        or last.get("source") != "read"
        or last.get("ordinary_usage_allowed") is not True
        or last.get("quota_ok") is not True
        or last.get("quota_rejected") is not False
        or last["observed_at"] <= changed[-1]["observed_at"]
    ):
        raise Halt("Quota jitter lacks a subsequent strict full read")
    elapsed = max(
        failure["elapsed_seconds"],
        json.loads(row["result"])["elapsed_seconds"],
        spec.cell_seconds - intent["remaining_seconds"],
    )
    if not 0 < elapsed < spec.cell_seconds:
        raise Halt("Quota continuation has no remaining original time")
    archive = root / "pre-admission-recovery"
    archive.mkdir(exist_ok=True)
    names: list[str] = []
    for path in sorted(evidence.iterdir()):
        if path.is_file():
            shutil.copyfile(path, archive / path.name)
            names.append(path.name)
    for source, name in (
        (folder / "journal.sqlite3", "local.sqlite3"),
        (root / "allowance.sqlite3", "shared.sqlite3"),
    ):
        with (
            sqlite3.connect(source) as original,
            sqlite3.connect(archive / name) as dest,
        ):
            original.backup(dest)
        names.append(name)
    for name in ("quota-state.json", "stopped.json"):
        shutil.copyfile(root / name, archive / name)
        names.append(name)
    value: dict[str, Any] = {
        "kind": "quota_notification_jitter",
        "study_identity": spec.study_identity,
        "spec_identity": spec.identity,
        "stage": stage,
        "attempt": row["id"],
        "elapsed_seconds": elapsed,
        "request": intent["request"],
        "previous_admissions": index,
        "new_attempts": 0,
        "prior_requests_sha256": digest(requests),
        "notification_anomalies": changed,
        "subsequent_full_read": last,
        "files": manifest(archive, names),
    }
    save(archive / "record.json", value)
    return value
