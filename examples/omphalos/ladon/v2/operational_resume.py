"""A registered fork that preserves a paid prefix after a read-only failure.

No completed cell or admitted inference is repeated. The interrupted worker
replays its exact saved responses, then continues at the unadmitted request.
All charges and opportunity reservations carry forward into one ledger.
"""

from dataclasses import asdict
import json
from pathlib import Path
import shutil
from typing import Any

from runtime.paths import OMPHALOS_ROOT

from .artifacts import canonical, digest, file_sha, manifest, save
from .continuation import AUTHORIZATION
from .contracts import StudyTrialSpec
from .journal import Halt, Journal
from .registration import load
from .runner import run_cell
from .sandbox import snapshot
from .study_budget import StudyBudget
from .study_runner import code_identity, read, run as run_study, stage

PARENT = (
    OMPHALOS_ROOT
    / "experiments/campaigns/ladon_v2/research-continuation-20260928"
)
CAMPAIGN = "research-continuation-20260928-r2"
HOST_FILES = {
    "ladon/v2/__main__.py",
    "ladon/v2/login_errors.py",
    "ladon/v2/inference.py",
    "ladon/v2/runner.py",
    "ladon/v2/journal.py",
    "ladon/v2/study_budget.py",
    "ladon/v2/output_diagnostics.py",
    "ladon/v2/study_report.py",
    "ladon/v2/operational_resume.py",
}


def pending(parent: Path) -> dict[str, Any]:
    """Validate the exact failure boundary before allowing a resumed call."""
    folder = parent / "qualification"
    state = Journal(folder / "journal.sqlite3").read()
    interrupted = [a for a in state["attempts"] if a["state"] == "censored"]
    if len(interrupted) != 1 or any(
        q["cost"] is None for q in state["requests"]
    ):
        raise Halt(
            "Continuation requires one fully accounted pre-admission stop"
        )
    attempt = interrupted[0]
    evidence = folder / "attempts" / attempt["id"]
    calls = sorted(evidence.glob("call-*.json"))
    count = len(calls)
    requests = [q for q in state["requests"] if q["attempt"] == attempt["id"]]
    if count != len(requests) or any(
        p.name != f"call-{i:04}.json" for i, p in enumerate(calls)
    ):
        raise Halt("The saved prefix does not cover every admitted request")
    events = [
        json.loads(s)
        for s in (evidence / f"events-{count}.jsonl").read_text().splitlines()
    ]
    errors = [
        e["params"] for e in events if e.get("method") == "ladon/rpc_error"
    ]
    if (
        not errors
        or errors[-1]["operation"] != "account/rateLimits/read"
        or errors[-1]["inference_admitted"]
        or errors[-1]["code"] != -32603
        or not errors[-1]["message"].startswith(
            "failed to fetch codex rate limits: GET [REDACTED] failed: 503 Service Unavailable;"
        )
        or any(e.get("method") == "turn/started" for e in events)
    ):
        raise Halt(
            "The saved failure is not the registered read-only HTTP 503"
        )
    intent = json.loads((evidence / f"intent-{count:04}.json").read_text())
    result = json.loads(attempt["result"])
    if intent["admitted"] or intent["request_index"] != count:
        raise Halt("Pending decision was already admitted")
    return {
        "attempt": attempt["id"],
        "cell": attempt["cell"],
        "request": intent["request"],
        "recorded_calls": count,
        "elapsed_seconds": result["elapsed_seconds"],
        "original_result": result,
        "original_intent_sha256": file_sha(
            evidence / f"intent-{count:04}.json"
        ),
        "original_failure_sha256": file_sha(evidence / "failure.json"),
        "classification": errors[-1],
    }


def prepare(folder: Path) -> dict[str, Any]:
    if folder.name != CAMPAIGN:
        raise Halt("This amendment has one registered destination")
    if (folder / "study.json").exists():
        raise Halt(
            "Amendment already registered; never reset its continuation"
        )
    seal = json.loads((PARENT / "archive-manifest.json").read_text())
    if manifest(PARENT, seal["files"]) != seal["files"]:
        raise Halt("Parent archive changed")
    previous = read(PARENT)
    boundary = pending(PARENT)
    old_spec = load(PARENT / "qualification")
    if not isinstance(old_spec, StudyTrialSpec):
        raise Halt("Continuation requires a shared study reservation")
    current = code_identity()
    changed = {
        p
        for p in set(current) | set(previous["code_manifest"])
        if current.get(p) != previous["code_manifest"].get(p)
    }
    if not changed or not changed.issubset(HOST_FILES):
        raise Halt("Operational amendment changed solver or unregistered code")
    frozen = snapshot(folder / "source")
    if frozen != current:
        raise Halt("Source changed while registering the amendment")
    prior_budget = StudyBudget(PARENT, digest(previous)).read()
    if (
        prior_budget["corrections"]
        or any(r["cost"] is None for r in prior_budget["requests"])
        or any(a["stage"] != "qualification" for a in prior_budget["attempts"])
    ):
        raise Halt("Parent no longer matches this bounded amendment")
    provenance = {
        "campaign": str(PARENT.relative_to(OMPHALOS_ROOT)),
        "archive_sha256": file_sha(PARENT / "archive-manifest.json"),
        "study_identity": digest(previous),
        "source_manifest": previous["code_manifest"],
        "host_changes": sorted(changed),
        "carried_requests": len(prior_budget["requests"]),
        "carried_cost": sum(r["cost"] for r in prior_budget["requests"]),
        "carried_attempts": len(prior_budget["attempts"]),
        "boundary": boundary,
        "new_qualification_draws": 0,
        "clock_policy": "Retain spent active time and charge replay/restart overhead to the original remaining 600 seconds; administrative downtime is recorded separately.",
    }
    save(
        folder / "authorization.json",
        {
            "user_instruction": AUTHORIZATION,
            "amendment": "docs/ladon_readiness_continuation.md",
            "amendment_sha256": file_sha(
                OMPHALOS_ROOT / "docs/ladon_readiness_continuation.md"
            ),
            "provenance": provenance,
            "login_only": True,
            "no_replacements": True,
        },
    )
    for name in ("output-diagnostics", "readiness-smoke"):
        shutil.copytree(PARENT / name, folder / name)
    record = {
        **previous,
        "campaign": folder.name,
        "code_manifest": current,
        "authorization_sha256": file_sha(folder / "authorization.json"),
        "operational_parent": provenance,
    }
    save(folder / "study.json", record)
    budget = StudyBudget(folder, digest(record))
    budget.create()
    spec = stage(folder, record, "qualification")
    if spec.cells != old_spec.cells or spec.tariff != old_spec.tariff:
        raise Halt("The amendment changed cells or prices")
    state = Journal(PARENT / "qualification/journal.sqlite3").read()
    journal = Journal(folder / "qualification/journal.sqlite3")
    with journal.transaction() as db:
        for table in ("attempts", "requests", "events"):
            for row in state[table]:
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    for attempt in state["attempts"]:
        target = folder / "qualification/attempts" / attempt["id"]
        shutil.copytree(
            PARENT / "qualification/attempts" / attempt["id"],
            target,
            ignore=shutil.ignore_patterns("scratch", "replay.json"),
        )
    evidence = folder / "qualification/attempts" / boundary["attempt"]
    index = boundary["recorded_calls"]
    for name in (f"events-{index}.jsonl", f"intent-{index:04}.json"):
        (evidence / name).rename(evidence / ("prior-" + name))
    with budget.connect() as db:
        for table in ("attempts", "requests"):
            for original in prior_budget[table]:
                row = dict(original)
                if row["role"] != "diagnostic":
                    prefix = old_spec.identity + ":"
                    if not row["id"].startswith(prefix):
                        raise Halt("Unexpected parent reservation identity")
                    row["id"] = spec.identity + ":" + row["id"][len(prefix) :]
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    save(folder / "continuation.json", provenance)
    return record


def run(folder: Path) -> dict[str, Any]:
    record = prepare(folder)
    from .output_diagnostics import require_pass

    require_pass(folder, record)
    provenance = record["operational_parent"]
    boundary = provenance["boundary"]
    spec = load(folder / "qualification")
    cell = next(c for c in spec.cells if c.key == boundary["cell"])
    problems = json.loads((folder / "qualification/problems.json").read_text())
    save(
        folder / "continuation-started.json",
        {
            "attempt": boundary["attempt"],
            "remaining_seconds": spec.cell_seconds
            - boundary["elapsed_seconds"],
            "reserved_new_attempts": 0,
        },
    )
    try:
        result = run_cell(
            folder / "qualification",
            folder / "qualification/snapshots/control",
            spec,
            cell,
            problems[cell.problem],
            resume=boundary,
        )
        print(
            canonical({"continued": asdict(cell), "result": result}),
            flush=True,
        )
    except BaseException as exc:
        value = {
            "phase": "qualification_continuation",
            "error_type": type(exc).__name__,
            "reason": str(exc),
            "permanently_closed": True,
        }
        save(folder / "stopped.json", value)
        return value
    return run_study(folder, through="validation")
