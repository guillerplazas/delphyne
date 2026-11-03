"""Carry sealed R3 evidence into the approved finite solver continuation.

Both harnesses use ``python -m ladon.v2 resume-solver CAMPAIGN``. Preparation
is offline: no proposal, qualification draw, microbenchmark timing or paid
solver decision is repeated. Historical journals retain their raw receipts.
"""

from dataclasses import asdict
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
from .solver_censoring import POLICY, censor
from .study_budget import StudyBudget
from .study_runner import code_identity, gate, read, run as run_study, stage

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
PARENT = BASE / "research-continuation-20260928-r3"
CAMPAIGN = "research-continuation-20260929-r4"
PARENT_SHA = "babe8ed9afca00401540e4656bcfd7cf655461a562c150bc1eb47c4e24f8650f"
FAILED = "0d22b3346643edbb5c7bceda4dd7e8ce7170b4c43167c3c811191cd9149ac514:0"
HOST_FILES = {
    "ladon/v2/contracts.py",
    "ladon/v2/inference.py",
    "ladon/v2/output_control.py",
    "ladon/v2/journal.py",
    "ladon/v2/study_budget.py",
    "ladon/v2/study.py",
    "ladon/v2/study_runner.py",
    "ladon/v2/registration.py",
    "ladon/v2/study_report.py",
    "ladon/v2/__main__.py",
    "ladon/v2/solver_resume.py",
    "ladon/v2/solver_censoring.py",
}
AUTHORIZATION = "Where did we eaty at? The terminal closed, resume progres sif there is something pending"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def copy_sealed(
    seal: dict[str, str],
    prefix: str,
    target: Path,
    *,
    omit: tuple[str, ...] = (),
) -> None:
    for name in seal:
        if not name.startswith(prefix + "/"):
            continue
        relative = name[len(prefix) + 1 :]
        if any(relative == p or relative.startswith(p + "/") for p in omit):
            continue
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PARENT / name, dest)


def boundary(previous: dict[str, Any]) -> dict[str, Any]:
    budget = StudyBudget(PARENT, digest(previous)).read()
    qualification = Journal(PARENT / "qualification/journal.sqlite3").read()
    train = Journal(PARENT / "train/journal.sqlite3").read()
    unknown = [q for q in budget["requests"] if q["cost"] is None]
    if (
        len(budget["attempts"]) != 74
        or len(budget["requests"]) != 909
        or budget["corrections"]
        or len(unknown) != 2
        or sorted(q["role"] for q in unknown) != ["researcher", "solver"]
        or len(qualification["attempts"]) != 12
        or any(a["state"] != "complete" for a in qualification["attempts"])
        or len(qualification["requests"]) != 135
        or any(q["cost"] is None for q in qualification["requests"])
        or not read_json(PARENT / "qualification/qualification.json")[
            "qualified"
        ]
        or len(train["attempts"]) != 54
        or len(train["requests"]) != 762
        or sum(a["state"] == "complete" for a in train["attempts"]) != 53
        or [
            a["id"] for a in train["attempts"] if a["state"] == "usage_unknown"
        ]
        != [FAILED]
        or [q["id"] for q in train["requests"] if q["cost"] is None]
        != [FAILED + ":25"]
        or (PARENT / "validation").exists()
    ):
        raise Halt("Parent differs from the approved solver boundary")
    for slot in previous["slots"]:
        path = PARENT / "candidates" / slot["name"]
        state = Journal(path / "journal.sqlite3").read()
        failed = slot["name"] == "h143_p2"
        if (
            len(state["attempts"]) != 1
            or len(state["requests"]) != 1
            or state["attempts"][0]["state"]
            != ("censored" if failed else "complete")
            or (state["requests"][0]["cost"] is None) != failed
            or (path / "candidate.json").exists() == failed
        ):
            raise Halt("Research opportunity changed or is unconsumed")
    return budget


def carry_stage(
    folder: Path,
    seal: dict[str, str],
    record: dict[str, Any],
    name: str,
    candidates: dict[str, Path] | None = None,
) -> tuple[str, str]:
    old, fresh = load(PARENT / name), stage(folder, record, name, candidates)
    if (
        old.cells != fresh.cells
        or old.tariff != fresh.tariff
        or old.runtime_identity != fresh.runtime_identity
        or old.model != fresh.model
        or old.effort != fresh.effort
        or old.max_decisions != fresh.max_decisions
        or old.normalized_stop != fresh.normalized_stop
        or old.cell_seconds != fresh.cell_seconds
    ):
        raise Halt("Carried stage changed cells, prices, runtime or budgets")
    state = Journal(PARENT / name / "journal.sqlite3").read()
    with Journal(folder / name / "journal.sqlite3").transaction() as db:
        for table in ("attempts", "requests", "events"):
            for row in state[table]:
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    if read_json(folder / name / "problems.json") != read_json(
        PARENT / name / "problems.json"
    ):
        raise Halt("Carried problem paths changed")
    copy_sealed(
        seal,
        name,
        folder / name,
        omit=(
            "registration.json",
            "journal.sqlite3",
            "snapshots",
            "candidate-gates",
            "runtime.json",
            "problems.json",
            "campaign.lock",
        ),
    )
    save(
        folder / name / "r3-registration.json",
        read_json(PARENT / name / "registration.json"),
    )
    return old.identity, fresh.identity


def carry_microbenchmark(folder: Path, seal: dict[str, str]) -> None:
    from .microbenchmark import corpus

    registration = read_json(PARENT / "microbenchmark/registration.json")
    result = read_json(PARENT / "microbenchmark/result.json")
    if (
        registration["cases"] != corpus()
        or result["measurements"] != 120
        or result["fresh_inference"] != 0
        or not result["parity"]
    ):
        raise Halt("Offline microbenchmark changed or is incomplete")
    for relative in (
        "qualification/snapshots/control",
        "candidates/saved_64/repo",
    ):
        old = read_json(PARENT / relative / "snapshot.json")
        unchanged = [p for p in old if p not in HOST_FILES]
        if manifest(PARENT / relative, unchanged) != manifest(
            folder / relative, unchanged
        ):
            raise Halt("Microbenchmark runtime or candidate changed")
    copy_sealed(seal, "microbenchmark", folder / "microbenchmark")
    save(
        folder / "microbenchmark/r4-reuse.json",
        {
            "origin": str(PARENT.relative_to(OMPHALOS_ROOT)),
            "parent_archive_sha256": PARENT_SHA,
            "new_measurements": 0,
            "fresh_inference": 0,
        },
    )


def prepare(folder: Path) -> dict[str, Any]:
    if folder.resolve() != (BASE / CAMPAIGN).resolve():
        raise Halt("This amendment has one registered destination")
    if (folder / "study.json").exists():
        raise Halt("Continuation already registered; never reset it")
    if file_sha(PARENT / "archive-manifest.json") != PARENT_SHA:
        raise Halt("Parent seal changed")
    seal = read_json(PARENT / "archive-manifest.json")["files"]
    if manifest(PARENT, seal) != seal:
        raise Halt("Parent archive changed")
    previous = read(PARENT)
    prior_budget = boundary(previous)
    current = code_identity()
    changed = {
        p
        for p in set(current) | set(previous["code_manifest"])
        if current.get(p) != previous["code_manifest"].get(p)
    }
    if not changed or not changed.issubset(HOST_FILES):
        raise Halt("Continuation changed solver or unregistered code")
    proof_dir = OMPHALOS_ROOT / "report/ladon_v2" / PARENT.name
    replay = read_json(proof_dir / "completed-training-replays.json")
    guard = read_json(proof_dir / "periodic-guard-corpus.json")
    if (
        not replay["passed"]
        or replay["completed_cells"] != 53
        or replay["fresh_inference"] != 0
        or guard["completed_flagged"]
        or guard["output_guard_source_sha256"]
        != current["ladon/v2/output_control.py"]
    ):
        raise Halt("Missing replay or guard compatibility evidence")
    if snapshot(folder / "source") != current:
        raise Halt("Source changed during registration")
    provenance = {
        "kind": "closed_solver_accounting",
        "campaign": str(PARENT.relative_to(OMPHALOS_ROOT)),
        "archive_sha256": PARENT_SHA,
        "study_identity": digest(previous),
        "source_manifest": previous["code_manifest"],
        "host_changes": sorted(changed),
        "carried_requests": 909,
        "carried_unknown_requests": 2,
        "carried_attempts": 74,
        "carried_cost": sum(q["cost"] or 0 for q in prior_budget["requests"]),
        "new_qualification_draws": 0,
        "remaining_research_slots": [],
        "remaining_training_cells": 186,
        "replay_evidence_sha256": file_sha(
            proof_dir / "completed-training-replays.json"
        ),
        "guard_evidence_sha256": file_sha(
            proof_dir / "periodic-guard-corpus.json"
        ),
    }
    save(
        folder / "authorization.json",
        {
            "user_instruction": AUTHORIZATION,
            "amendment": "docs/ladon_solver_accounting_amendment.md",
            "amendment_sha256": file_sha(
                OMPHALOS_ROOT / "docs/ladon_solver_accounting_amendment.md"
            ),
            "provenance": provenance,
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
        "solver_censoring": POLICY,
        "output_control": "output-control-2",
        "solver_tariff": asdict(load(PARENT / "train").tariff),
    }
    save(folder / "study.json", record)
    budget = StudyBudget(folder, digest(record))
    budget.create()
    identities = dict([carry_stage(folder, seal, record, "qualification")])
    control = folder / "qualification/snapshots/control"
    selected = read_json(PARENT / "benchmark-selection.json")
    names = ["saved_64", "saved_79", *[s["name"] for s in previous["slots"]]]
    candidates: dict[str, Path] = {}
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
                save(dest / ("r3-" + artifact), read_json(source / artifact))
        if name == "h143_p2":
            save(dest / "outcome.json", read_json(source / "outcome.json"))
            continue
        old = read_json(source / "candidate.json")
        fresh = retain(control, dest, old["proposal"])
        if fresh["changed"] != old["changed"]:
            raise Halt("Carried candidate edit changed")
        if not gate(dest, control, selected["hints"][name])["passed"]:
            raise Halt("Carried candidate no longer passes its gates")
        if (source / "outcome.json").exists():
            save(dest / "outcome.json", read_json(source / "outcome.json"))
        candidates[name] = dest
    if list(candidates) != selected["candidates"] or len(candidates) != 9:
        raise Halt("Carried candidate schedule changed")
    identities.update([carry_stage(folder, seal, record, "train", candidates)])
    with budget.connect() as db:
        for table in ("attempts", "requests"):
            for original in prior_budget[table]:
                row = dict(original)
                if row["role"] == "solver":
                    old, rest = row["id"].split(":", 1)
                    if old not in identities:
                        raise Halt("Unexpected solver reservation")
                    row["id"] = identities[old] + ":" + rest
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    training = load(folder / "train")
    assert isinstance(training, StudyTrialSpec)
    censor(folder / "train", training, FAILED)
    carry_microbenchmark(folder, seal)
    from .output_diagnostics import require_pass

    require_pass(folder, record)
    budget.check()
    save(folder / "continuation.json", provenance)
    return record


def run(folder: Path) -> dict[str, Any]:
    if not (folder / "study.json").exists():
        prepare(folder)
    if not (folder / "continuation.json").exists():
        raise Halt(
            "Continuation preparation is incomplete; inspect before running"
        )
    return run_study(folder, through="validation")
