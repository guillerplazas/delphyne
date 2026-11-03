"""Continue the original study after the approved research-cost exception.

Both harnesses use ``python -m ladon.v2 resume-research CAMPAIGN``. No
qualification draw, consumed proposal or offline timing is repeated. Exact
proposal edits are reapplied to a control with host-only repairs. Historical
research journals keep their original identities and are never dispatched.
"""

import json
from pathlib import Path
import shutil
from typing import Any

from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, file_sha, manifest, save
from .candidates import retain
from .contracts import StudyTrialSpec
from .journal import Halt, Journal
from .registration import load
from .sandbox import snapshot
from .study_budget import StudyBudget
from .study_runner import code_identity, read, run as run_study, stage

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
PARENT = BASE / "research-continuation-20260928-r2"
CAMPAIGN = "research-continuation-20260928-r3"
PARENT_SHA = "20e97f06cd42f159d5ad48c799dea0d44674a9c81fa401eb0b1358183453a9cf"
MICRO = (
    OMPHALOS_ROOT
    / "report/ladon_v2/research-continuation-20260928-r2/offline-evaluation"
)
HOST_FILES = {
    "ladon/v2/candidates.py",
    "ladon/v2/task_gates.py",
    "ladon/v2/journal.py",
    "ladon/v2/study_budget.py",
    "ladon/v2/output_diagnostics.py",
    "ladon/v2/study_report.py",
    "ladon/v2/__main__.py",
    "ladon/v2/research_resume.py",
}
AUTHORIZATION = "you have as much session usage as you want continue"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def copy_sealed(
    seal: dict[str, str],
    prefix: str,
    target: Path,
    *,
    omit: tuple[str, ...] = (),
) -> None:
    """Copy only the parent's sealed files, excluding scratch and Git state."""
    for name in seal:
        if not name.startswith(prefix + "/"):
            continue
        relative = name[len(prefix) + 1 :]
        if any(relative == p or relative.startswith(p + "/") for p in omit):
            continue
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PARENT / name, dest)


def boundary(
    previous: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Require precisely the completed qualification and six issued slots."""
    budget = StudyBudget(PARENT, digest(previous)).read()
    qualification = Journal(PARENT / "qualification/journal.sqlite3").read()
    certificate = read_json(PARENT / "qualification/qualification.json")
    if (
        not certificate.get("qualified")
        or certificate.get("replays") != 12
        or len(qualification["attempts"]) != 12
        or any(a["state"] != "complete" for a in qualification["attempts"])
        or len(qualification["requests"]) != 135
        or any(q["cost"] is None for q in qualification["requests"])
        or len(budget["attempts"]) != 18
        or len(budget["requests"]) != 145
        or budget["corrections"]
        or any(a["stage"] != "qualification" for a in budget["attempts"])
        or (PARENT / "train").exists()
        or (PARENT / "validation").exists()
    ):
        raise Halt("Parent differs from the approved continuation boundary")
    unknown = [q for q in budget["requests"] if q["cost"] is None]
    failed = PARENT / "candidates/h143_p2"
    spec = load(failed)
    state = Journal(failed / "journal.sqlite3").read()
    terminal = read_json(PARENT / "terminal-reconciliation.json")
    request = spec.identity + ":" + terminal["request"]
    attempt = spec.identity + ":" + terminal["attempt"]
    if (
        spec.role != "researcher"
        or len(unknown) != 1
        or unknown[0]
        != {
            "id": request,
            "role": "researcher",
            "receipt": "null",
            "cost": None,
        }
        or len(state["attempts"]) != 1
        or state["attempts"][0]["id"] != terminal["attempt"]
        or state["attempts"][0]["state"] != "censored"
        or len(state["requests"]) != 1
        or state["requests"][0]["id"] != terminal["request"]
        or state["requests"][0]["cost"] is not None
        or (failed / "candidate.json").exists()
        or (failed / "proposal.json").exists()
        or not any(
            a["id"] == attempt and a["state"] == "censored"
            for a in budget["attempts"]
        )
    ):
        raise Halt("Missing receipt is not the approved closed research slot")
    for slot in previous["slots"]:
        name = slot["name"]
        path = PARENT / "candidates" / name
        if name in ("h146_p1", "h146_p2"):
            if path.exists():
                raise Halt("An unstarted proposal was already consumed")
        elif name != "h143_p2":
            journal = Journal(path / "journal.sqlite3").read()
            if (
                not (path / "candidate.json").exists()
                or len(journal["attempts"]) != 1
                or journal["attempts"][0]["state"] != "complete"
                or len(journal["requests"]) != 1
                or journal["requests"][0]["cost"] is None
            ):
                raise Halt(
                    "A completed proposal no longer matches its evidence"
                )
    return budget, {
        "request": request,
        "attempt": attempt,
        "parent_archive_sha256": PARENT_SHA,
        "evidence_sha256": file_sha(PARENT / "terminal-reconciliation.json"),
    }


def carry_microbenchmark(folder: Path) -> None:
    """Reuse the exact fixed corpus and runtime measurements, with provenance."""
    from .microbenchmark import corpus

    registration = read_json(MICRO / "microbenchmark/registration.json")
    result = read_json(MICRO / "microbenchmark/result.json")
    if (
        registration["cases"] != corpus()
        or result["measurements"] != 120
        or result["fresh_inference"] != 0
        or not result["parity"]
    ):
        raise Halt("Prior microbenchmark is incomplete or its corpus changed")
    for relative in (
        "qualification/snapshots/control",
        "candidates/saved_64/repo",
    ):
        old = read_json(MICRO / relative / "snapshot.json")
        # The host repair surface is not executed by the microbenchmark.
        unchanged = [p for p in old if p not in HOST_FILES]
        if manifest(MICRO / relative, unchanged) != manifest(
            folder / relative, unchanged
        ):
            raise Halt("Microbenchmark runtime or candidate source changed")
    root = MICRO / "microbenchmark"
    files = manifest(
        root,
        [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()],
    )
    shutil.copytree(root, folder / "microbenchmark")
    save(
        folder / "microbenchmark/reuse.json",
        {
            "origin": str(root.relative_to(OMPHALOS_ROOT)),
            "files": files,
            "new_measurements": 0,
            "fresh_inference": 0,
        },
    )


def prepare(folder: Path) -> dict[str, Any]:
    if folder.resolve() != (BASE / CAMPAIGN).resolve():
        raise Halt("This amendment has one registered destination")
    if (folder / "study.json").exists():
        raise Halt(
            "Amendment already registered; never reset its continuation"
        )
    if file_sha(PARENT / "archive-manifest.json") != PARENT_SHA:
        raise Halt("Parent seal changed")
    seal = read_json(PARENT / "archive-manifest.json")["files"]
    if manifest(PARENT, seal) != seal:
        raise Halt("Parent archive changed")
    previous = read(PARENT)
    prior_budget, exception = boundary(previous)
    old_spec = load(PARENT / "qualification")
    if not isinstance(old_spec, StudyTrialSpec):
        raise Halt("Continuation requires the original shared reservation")
    current = code_identity()
    changed = {
        p
        for p in set(current) | set(previous["code_manifest"])
        if current.get(p) != previous["code_manifest"].get(p)
    }
    if not changed or not changed.issubset(HOST_FILES):
        raise Halt("Amendment changed solver or unregistered code")
    if snapshot(folder / "source") != current:
        raise Halt("Source changed during registration")
    provenance = {
        "kind": "closed_research_accounting",
        "campaign": str(PARENT.relative_to(OMPHALOS_ROOT)),
        "archive_sha256": PARENT_SHA,
        "study_identity": digest(previous),
        "source_manifest": previous["code_manifest"],
        "host_changes": sorted(changed),
        "carried_requests": len(prior_budget["requests"]),
        "carried_cost": sum(q["cost"] or 0 for q in prior_budget["requests"]),
        "carried_unknown_requests": 1,
        "carried_attempts": len(prior_budget["attempts"]),
        "new_qualification_draws": 0,
        "remaining_research_slots": ["h146_p1", "h146_p2"],
    }
    save(
        folder / "authorization.json",
        {
            "user_instruction": AUTHORIZATION,
            "amendment": "docs/ladon_research_accounting_amendment.md",
            "amendment_sha256": file_sha(
                OMPHALOS_ROOT / "docs/ladon_research_accounting_amendment.md"
            ),
            "provenance": provenance,
            "closed_research_receipts": [exception],
            "login_only": True,
            "no_replacements": True,
        },
    )
    for name in ("output-diagnostics", "readiness-smoke"):
        copy_sealed(seal, name, folder / name)
    record = {
        **previous,
        "campaign": folder.name,
        "code_manifest": current,
        "authorization_sha256": file_sha(folder / "authorization.json"),
        "operational_parent": provenance,
        "closed_research_receipts": [exception],
        "diagnostic_source_manifest": read_json(
            folder / "output-diagnostics/registration.json"
        )["code_manifest"],
    }
    save(folder / "study.json", record)
    budget = StudyBudget(folder, digest(record))
    budget.create()
    spec = stage(folder, record, "qualification")
    if (
        spec.cells != old_spec.cells
        or spec.tariff != old_spec.tariff
        or spec.runtime_identity != old_spec.runtime_identity
    ):
        raise Halt("Amendment changed qualification cells, prices or runtime")
    state = Journal(PARENT / "qualification/journal.sqlite3").read()
    journal = Journal(folder / "qualification/journal.sqlite3")
    with journal.transaction() as db:
        for table in ("attempts", "requests", "events"):
            for row in state[table]:
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    copy_sealed(
        seal,
        "qualification",
        folder / "qualification",
        omit=(
            "registration.json",
            "journal.sqlite3",
            "snapshots",
            "campaign.lock",
        ),
    )
    save(
        folder / "qualification/prior-registration.json",
        read_json(PARENT / "qualification/registration.json"),
    )
    control = folder / "qualification/snapshots/control"
    names = [
        "saved_64",
        "saved_79",
        *[s["name"] for s in previous["slots"][:6]],
    ]
    for name in names:
        source, dest = (
            PARENT / "candidates" / name,
            folder / "candidates" / name,
        )
        copy_sealed(
            seal,
            "candidates/" + name,
            dest,
            omit=(
                "repo",
                "candidate.json",
                "patch.json",
                "gates.json",
                "outcome.json",
            ),
        )
        for artifact in (
            "candidate.json",
            "patch.json",
            "gates.json",
            "outcome.json",
        ):
            if (source / artifact).exists():
                save(
                    dest / ("prior-" + artifact), read_json(source / artifact)
                )
        if name == "h143_p2":
            save(
                dest / "outcome.json",
                {
                    "hint": 143,
                    "retained": False,
                    "mechanism_valid": False,
                    "decision": "censored_provider",
                    "new_requests": 1,
                    "unknown_preparation_usage": True,
                },
            )
            continue
        old = read_json(source / "candidate.json")
        fresh = retain(control, dest, old["proposal"])
        if fresh["changed"] != old["changed"]:
            raise Halt("A carried candidate edit changed")
        save(
            dest / "continuation.json",
            {
                "origin": str(source.relative_to(OMPHALOS_ROOT)),
                "candidate_sha256": file_sha(source / "candidate.json"),
                "changed": fresh["changed"],
                "new_research_requests": 0,
            },
        )
    with budget.connect() as db:
        for table in ("attempts", "requests"):
            for original in prior_budget[table]:
                row = dict(original)
                if row["role"] == "solver":
                    prefix = old_spec.identity + ":"
                    if not row["id"].startswith(prefix):
                        raise Halt("Unexpected qualification reservation")
                    row["id"] = spec.identity + ":" + row["id"][len(prefix) :]
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    budget.check()
    carry_microbenchmark(folder)
    from .output_diagnostics import require_pass

    require_pass(folder, record)
    save(folder / "continuation.json", provenance)
    return record


def run(folder: Path) -> dict[str, Any]:
    prepare(folder)
    return run_study(folder, through="validation")
