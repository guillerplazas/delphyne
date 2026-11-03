"""Close confirmed interruptions without pricing them or replacing a cell.

Only the registered accounting amendment enables this path. Native terminal
evidence, the local journal and the shared reservation must agree. A crash
between the durable writes blocks admission until the same closure finishes.
"""

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from .artifacts import canonical, file_sha, manifest, save
from .contracts import StudyTrialSpec
from .journal import Halt, Journal
from .output_control import Receipt

POLICY = "confirmed-interruption-1"
REASONS = {
    "work_deadline",
    "active_generation_seconds",
    "backslash_run",
    "periodic_output",
    "visible_output_bytes",
    "text_buffer_overflow",
}
FAILURE = "Settlement window ended without authoritative full usage"


def enabled(record: dict[str, Any]) -> bool:
    value = record.get("solver_censoring")
    if value not in (None, POLICY):
        raise Halt("Unknown solver accounting amendment")
    return value == POLICY


def interruption(path: Path, request: str) -> dict[str, Any]:
    events = [json.loads(line) for line in path.read_text().splitlines()]

    def one(method: str) -> dict[str, Any]:
        matches = [e["params"] for e in events if e.get("method") == method]
        if len(matches) != 1:
            raise Halt("Interruption requires one " + method)
        return matches[0]

    stop = one("ladon/output_stop")
    sent = one("ladon/interrupt_sent")
    settled = one("ladon/settlement")
    terminal = one("turn/completed")
    if (
        settled.get("authoritative") is not False
        or settled.get("terminal") != "interrupted"
        or settled.get("evidence_error") is not None
        or settled.get("interrupt_acknowledged") is not True
        or settled.get("stop") != sent
        or {k: v for k, v in sent.items() if k != "interrupt_rpc_id"} != stop
        or stop.get("reason") not in REASONS
        or terminal["turn"].get("error") is not None
        or terminal["turn"].get("status") != "interrupted"
        or events[-1].get("method") != "ladon/settlement"
    ):
        raise Halt("Unconfirmed or contradictory solver interruption")
    for item in (stop, sent, settled):
        if (
            item.get("request_id") != request
            or item.get("thread") != settled.get("thread")
            or item.get("turn") != settled.get("turn")
            or item.get("version") != settled.get("version")
            or item.get("version")
            not in ("output-control-1", "output-control-2", "output-control-3")
            or not item.get("thread")
            or not item.get("turn")
        ):
            raise Halt("Interruption identity mismatch")
    rpc = sent.get("interrupt_rpc_id")
    acknowledgments = [e for e in events if e.get("id") == rpc]
    if (
        type(rpc) is not int
        or settled.get("interrupt_rpc_id") != rpc
        or len(acknowledgments) != 1
        or acknowledgments[0].get("result") != {}
        or "error" in acknowledgments[0]
    ):
        raise Halt("Missing interrupt acknowledgment")
    receipt = Receipt(settled["thread"], settled["turn"])
    for event in events:
        if "error" in event:
            raise Halt("Provider error during interruption")
        if event.get("method") == "ladon/quota" and (
            event["params"].get("quota_rejected") is True
            or event["params"].get("quota_ok") is False
        ):
            raise Halt("Quota refusal is not a censorable interruption")
        receipt.feed(event)
    if (
        receipt.terminal != "interrupted"
        or receipt.authoritative() is not None
        or settled.get("usage_updates") != receipt.updates
        or settled.get("usage")
        != (asdict(receipt.usage) if receipt.usage else None)
    ):
        raise Halt("Settlement disagrees with native evidence")
    return settled


def verify_files(root: Path, closure: dict[str, Any]) -> None:
    if manifest(root, closure["files"]) != closure["files"]:
        raise Halt("Censored solver evidence changed")


def censor(folder: Path, spec: StudyTrialSpec, attempt: str) -> dict[str, Any]:
    from .study_budget import for_spec

    budget = for_spec(spec)
    record = json.loads((budget.root / "study.json").read_text())
    phase = folder.name
    if (
        not enabled(record)
        or spec.role != "solver"
        or spec.backend != "codex_chatgpt"
        or spec.process_lifetime != "per_request"
        or phase not in ("train", "validation")
        or folder.resolve() != (budget.root / phase).resolve()
    ):
        raise Halt("Solver censoring is outside the registered amendment")
    journal = Journal(folder / "journal.sqlite3")
    state = journal.read()
    attempts = [a for a in state["attempts"] if a["id"] == attempt]
    calls = [q for q in state["requests"] if q["attempt"] == attempt]
    unknown = [q for q in calls if q["cost"] is None]
    if (
        len(attempts) != 1
        or attempts[0]["state"] not in ("usage_unknown", "censored")
        or len(unknown) != 1
        or unknown[0] != calls[-1]
        or unknown[0]["receipt"] is None
        or json.loads(unknown[0]["receipt"])["usage"] is not None
        or [q["id"] for q in calls]
        != [f"{attempt}:{i}" for i in range(len(calls))]
    ):
        raise Halt("Censoring requires one terminal unknown admission")
    request = unknown[0]["id"]
    evidence = folder / "attempts" / attempt
    failure = json.loads((evidence / "failure.json").read_text())
    if failure.get("type") != "Halt" or failure.get("message") != FAILURE:
        raise Halt("Unexpected failure requires investigation")
    event_path = evidence / f"events-{len(calls) - 1}.jsonl"
    settled = interruption(event_path, request)
    closure = {
        "policy": POLICY,
        "spec_identity": spec.identity,
        "phase": phase,
        "attempt": attempt,
        "request": request,
        "thread": settled["thread"],
        "turn": settled["turn"],
        "reason": settled["stop"]["reason"],
        "cost": None,
        "redispatch": False,
        "files": manifest(
            budget.root,
            [
                str(p.relative_to(budget.root))
                for p in (event_path, evidence / "failure.json")
            ],
        ),
    }
    key = spec.identity + ":" + request
    owner = spec.identity + ":" + attempt
    with budget.connect() as db:
        row = db.execute(
            "SELECT role,receipt,cost FROM requests WHERE id=?", (key,)
        ).fetchone()
        reservation = db.execute(
            "SELECT role,stage,state FROM attempts WHERE id=?", (owner,)
        ).fetchone()
        if (
            row is None
            or tuple(row) != ("solver", "null", None)
            or reservation is None
            or tuple(reservation[:2]) != ("solver", phase)
            or reservation[2] not in ("running", "censored")
        ):
            raise Halt("Shared reservation disagrees with solver interruption")
    closure_path = evidence / "censored.json"
    save(closure_path, closure)
    result = {
        "solved": False,
        "certificate": None,
        "termination": "interrupted_usage_unknown",
        "elapsed_seconds": failure["elapsed_seconds"],
        "cost": None,
    }
    journal.censor_solver(spec, attempt, closure, result)
    index = canonical(
        {
            "path": str(closure_path.relative_to(budget.root)),
            "sha256": file_sha(closure_path),
            "attempt": owner,
        }
    )
    with budget.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute(
            "SELECT value FROM solver_censoring WHERE id=?", (key,)
        ).fetchone()
        if prior is not None and prior[0] != index:
            raise Halt("Conflicting solver closure")
        db.execute(
            "INSERT OR IGNORE INTO solver_censoring VALUES (?,?)", (key, index)
        )
        db.execute("UPDATE attempts SET state='censored' WHERE id=?", (owner,))
    budget.check()
    return result
