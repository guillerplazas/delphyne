"""Close captured retry cancellations and continue only known prefixes.

This repair is specific to the stopped October 1 validation batch. Unknown
receipts remain unknown and consumed. No request or attempt is replaced.
"""

import json
from pathlib import Path
import shutil
import sqlite3
from typing import Any

from .artifacts import canonical, digest, file_sha, manifest, save
from .contracts import ConcurrentTrialSpec, TIME_ADMISSION_RESERVE_SECONDS
from .failure_evidence import POLICY, retry_interruption
from .journal import Halt, Journal
from .registration import load

REASON = (
    "Unconfirmed terminal failure: "
    "Unconfirmed or contradictory provider capacity failure"
)
KIND = "retry_notification_boundary"


def prepare(root: Path) -> dict[str, Any] | None:
    from .cycle_recovery import dispatched, recoveries

    stop = json.loads((root / "stopped.json").read_text())
    if stop.get("reason") != REASON:
        return None
    if stop.get("phase") != "validation":
        raise Halt("Retry repair requires the captured validation stop")
    archive = root / "pre-admission-recoveries" / digest(stop)
    folder = root / "validation"
    spec = load(folder)
    if not isinstance(spec, ConcurrentTrialSpec) or spec.role != "solver":
        raise Halt("Retry repair requires a concurrent solver")
    if (archive / "record.json").exists():
        recoveries(root)
        batch = json.loads((archive / "record.json").read_text())
        close_unknowns(root, spec, batch)
        return batch
    state = Journal(folder / "journal.sqlite3").read()
    interrupted = [
        a for a in state["attempts"] if a["state"] == "usage_unknown"
    ]
    prefixes = [a for a in state["attempts"] if a["state"] == "censored"]
    if (
        len(interrupted) != 9
        or len(prefixes) != 5
        or any(
            a["state"]
            not in ("complete", "failed", "usage_unknown", "censored")
            for a in state["attempts"]
        )
    ):
        raise Halt("Retry repair does not match the captured 9/5 boundary")
    unknowns: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    for row in interrupted + prefixes:
        evidence = folder / "attempts" / row["id"]
        failure = json.loads((evidence / "failure.json").read_text())
        requests = [q for q in state["requests"] if q["attempt"] == row["id"]]
        if (
            not requests
            or failure.get("type") != "Halt"
            or any(e["id"] == "resume:" + row["id"] for e in state["events"])
        ):
            raise Halt("Invalid or previously resumed retry prefix")
        index = len(requests)
        if row in interrupted:
            unknown = [q for q in requests if q["cost"] is None]
            request = row["id"] + ":" + str(index - 1)
            if (
                len(unknown) != 1
                or unknown[0]["id"] != request
                or row["result"] is not None
                or failure.get("message")
                != "Settlement window ended without authoritative full usage"
            ):
                raise Halt("Cancellation is not the final consumed request")
            native = evidence / f"events-{index - 1}.jsonl"
            terminal = retry_interruption(native, request)
            unknowns.append(
                {
                    "attempt": row["id"],
                    "request": request,
                    "thread": terminal["thread"],
                    "turn": terminal["turn"],
                    "kind": terminal["failure_kind"],
                    "elapsed_seconds": failure["elapsed_seconds"],
                    "native": str(native.relative_to(root)),
                }
            )
            continue
        intent = json.loads((evidence / f"intent-{index:04}.json").read_text())
        native = [
            json.loads(s)
            for s in (evidence / f"events-{index}.jsonl")
            .read_text()
            .splitlines()
        ]
        if (
            any(q["receipt"] is None or q["cost"] is None for q in requests)
            or failure.get("message") != "Campaign has unresolved usage"
            or intent.get("admitted") is not False
            or intent.get("request_index") != index
            or dispatched(native)
            or not 0 < index < spec.max_decisions
            or sorted(p.name for p in evidence.glob("call-*.json"))
            != [f"call-{i:04}.json" for i in range(index)]
            or sorted(p.name for p in evidence.glob("completion-*.json"))
            != [f"completion-{i:04}.json" for i in range(index)]
        ):
            raise Halt("Retry collateral lacks an exact unadmitted boundary")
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
            raise Halt("Retry collateral has exhausted its original time")
        rows.append(
            {
                "spec_identity": spec.identity,
                "stage": "validation",
                "attempt": row["id"],
                "elapsed_seconds": elapsed,
                "request": intent["request"],
                "previous_admissions": index,
                "prior_requests_sha256": digest(requests),
            }
        )
    with sqlite3.connect(root / "allowance.sqlite3") as db:
        actual = dict(
            db.execute("SELECT id,receipt FROM requests WHERE cost IS NULL")
        )
        expected = {
            spec.identity + ":" + u["request"]: "null" for u in unknowns
        }
        if actual != expected:
            raise Halt("Retry repair has unrelated shared unknown receipts")
        for row in interrupted + prefixes:
            shared = db.execute(
                "SELECT state FROM attempts WHERE id=?",
                (spec.identity + ":" + row["id"],),
            ).fetchone()
            expected_state = "running" if row in interrupted else "censored"
            if shared != (expected_state,):
                raise Halt("Retry repair has inconsistent shared attempts")
    # Validate every request and prefix before any ledger mutation.
    names: list[str] = []
    for row in interrupted + prefixes:
        target = archive / "attempts" / row["id"]
        target.mkdir(parents=True)
        for path in sorted((folder / "attempts" / row["id"]).iterdir()):
            if path.is_file():
                shutil.copyfile(path, target / path.name)
                names.append(str((target / path.name).relative_to(archive)))
    for source, name in (
        (folder / "journal.sqlite3", "local.sqlite3"),
        (root / "allowance.sqlite3", "shared.sqlite3"),
    ):
        with (
            sqlite3.connect(source) as src,
            sqlite3.connect(archive / name) as dst,
        ):
            src.backup(dst)
        names.append(name)
    for name in ("stopped.json", "quota-state.json"):
        shutil.copyfile(root / name, archive / name)
        names.append(name)
    batch: dict[str, Any] = {
        "kind": KIND,
        "study_identity": spec.study_identity,
        "archive": str(archive.relative_to(root)),
        "stage": "validation",
        "attempts": rows,
        "unknowns": unknowns,
        "new_attempts": 0,
        "files": manifest(archive, names),
    }
    save(archive / "record.json", batch)
    close_unknowns(root, spec, batch)
    return batch


def close_unknowns(
    root: Path, spec: ConcurrentTrialSpec, batch: dict[str, Any]
) -> None:
    """Idempotent closure; keep every request row and all unknown costs."""
    journal = Journal(root / "validation/journal.sqlite3")
    for row in batch["unknowns"]:
        closure = {
            "policy": POLICY,
            "spec_identity": spec.identity,
            "request": row["request"],
            "attempt": row["attempt"],
            "kind": row["kind"],
            "cost": None,
            "redispatch": False,
            "thread": row["thread"],
            "turn": row["turn"],
            "files": manifest(root, [row["native"]]),
        }
        path = (
            root
            / "validation/attempts"
            / row["attempt"]
            / "terminal-closure.json"
        )
        save(path, closure)
        journal.censor_solver(
            spec,
            row["attempt"],
            closure,
            {
                "solved": False,
                "certificate": None,
                "cost": None,
                "termination": row["kind"] + "_usage_unknown",
                "elapsed_seconds": row["elapsed_seconds"],
            },
        )
        value = canonical(
            {"path": str(path.relative_to(root)), "sha256": file_sha(path)}
        )
        key = spec.identity + ":" + row["request"]
        with sqlite3.connect(root / "allowance.sqlite3") as db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute(
                "SELECT value FROM terminal_failures WHERE id=?", (key,)
            ).fetchone()
            if old is not None and old != (value,):
                raise Halt("Retry terminal closure changed")
            if old is None:
                db.execute(
                    "INSERT INTO terminal_failures VALUES (?,?)", (key, value)
                )
            db.execute(
                "UPDATE attempts SET state='censored' WHERE id=?",
                (spec.identity + ":" + row["attempt"],),
            )
