"""Finish only R4's 229 unstarted validation opportunities after short cycles.

The parent remains closed. Its ledger is inherited exactly once, including
all four unknown costs. Frozen solver/candidate sources, cells, tariffs and
decision semantics are preserved. New host failure recovery applies; the
partly executed matched block finishes serially and new blocks use the
qualified scheduler. Report execution strata separately.
"""

from dataclasses import asdict, replace
import json
from pathlib import Path
import shutil
import sqlite3
import time
from typing import Any, cast

from runtime.paths import OMPHALOS_ROOT

from .artifacts import canonical, digest, file_sha, manifest, save
from .concurrent import ConcurrentBudget, Coordinator, execute
from .contracts import ConcurrentTrialSpec
from .cycles import FAILED, PARENT
from .evaluation import evaluate
from .failure_evidence import POLICY, capacity
from .journal import Halt, Journal
from .registration import load
from .study import results
from .study_budget import StudyBudget
from .study_runner import code_identity, primary_inference
from .study_statistics import runtime_comparison
from .task_contracts import practical


def read(path: Path) -> Any:
    return json.loads(path.read_text())


def seal_parent(root: Path) -> dict[str, str]:
    if not read(PARENT / "stopped.json").get("permanently_closed"):
        raise Halt("R4 has no permanent terminal record")
    paths = [
        str(p.relative_to(PARENT))
        for p in PARENT.rglob("*")
        if p.is_file()
        and not {"scratch", ".git", "__pycache__"}.intersection(
            p.relative_to(PARENT).parts
        )
        and p.name not in ("campaign.lock", "login.lock")
    ]
    files = manifest(PARENT, paths)
    save(root / "parent-seal.json", {"origin": str(PARENT), "files": files})
    return files


def verify_parent(root: Path) -> None:
    seal = read(root / "parent-seal.json")
    if manifest(PARENT, seal["files"]) != seal["files"]:
        raise Halt("Closed R4 evidence changed")


def copy_file(root: Path, name: str, seal: dict[str, str]) -> None:
    if name not in seal or file_sha(PARENT / name) != seal[name]:
        raise Halt("Unsealed parent file requested")
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PARENT / name, target)


def prepare(root: Path, cycles: Path) -> dict[str, Any]:
    if (root / "prepared.json").exists():
        verify_parent(root)
        return read(root / "study.json")
    if (root / "study.json").exists():
        raise Halt("Partial continuation preparation requires investigation")
    if not (cycles / "finished.json").exists():
        raise Halt("Short-cycle batch must finish before old validation")
    selected = read(cycles / "scheduler-qualification.json")
    workers = selected["selected_workers"]
    if workers not in (1, 4):
        raise Halt("No qualified execution profile for validation")
    seal = seal_parent(root)
    previous = read(PARENT / "study.json")
    old = load(PARENT / "validation")
    local = Journal(PARENT / "validation/journal.sqlite3").read()
    inherited = StudyBudget(PARENT, digest(previous)).read()
    if (
        len(inherited["requests"]) != 4091
        or len(inherited["attempts"]) != 271
        or sum(q["cost"] is None for q in inherited["requests"]) != 4
        or len(old.cells) != 240
        or len(local["attempts"]) != 11
        or sum(a["state"] == "complete" for a in local["attempts"]) != 10
        or [
            a["id"] for a in local["attempts"] if a["state"] == "usage_unknown"
        ]
        != [FAILED]
        or any(q["receipt"] is None for q in inherited["requests"])
    ):
        raise Halt("R4 differs from its approved continuation boundary")
    native_name = f"validation/attempts/{FAILED}/events-5.jsonl"
    terminal = capacity(PARENT / native_name, FAILED + ":5", historical=True)
    consumed = {a["cell"] for a in local["attempts"]}
    started_blocks = {
        (c.problem, c.replicate) for c in old.cells if c.key in consumed
    }
    partial = [
        c.key
        for c in old.cells
        if c.key not in consumed and (c.problem, c.replicate) in started_blocks
    ]
    remaining = [c.key for c in old.cells if c.key not in consumed]
    if len(remaining) != 229 or len(partial) != 1:
        raise Halt("Unexpected matched-block boundary")
    record = {
        "protocol": "ladon-validation-1",
        "campaign": root.name,
        "code_manifest": code_identity(),
        "ceilings": previous["ceilings"],
        "closed_research_receipts": previous["closed_research_receipts"],
        "solver_censoring": previous["solver_censoring"],
        "parent_seal_sha256": file_sha(root / "parent-seal.json"),
        "cycles": str(cycles.resolve()),
        "scheduler_qualification_sha256": file_sha(
            cycles / "scheduler-qualification.json"
        ),
        "workers": workers,
        "inherited_admissions": 4091,
        "inherited_solver_attempts": 263,
        "remaining_solver_attempts": 229,
        "partial_block_serial_cells": partial,
        "unstarted_cells": remaining,
        "inherited_known_cost_lower_bound": sum(
            q["cost"] or 0 for q in inherited["requests"]
        ),
        "fresh_proposals": 0,
        "fresh_qualification": 0,
        "candidate_arms": [a for a in old.arm_manifests if a != "control"],
        "selection": read(PARENT / "selection.json"),
        "action_contract": "typed-actions-1",
        "process_lifetime": "per_request",
        "execution_note": "Original worker and candidate snapshots; new host capacity recovery. Partial matched block remains serial; wholly new blocks use the qualified worker count. Timing is stratified by execution epoch.",
        "default_promoted": False,
        "closed_partitions": ["testX", "ACE challenge"],
    }
    save(root / "study.json", record)
    spec_value = asdict(old)
    spec_value.update(
        protocol="ladon-v2.4",
        study_root=str(root.resolve()),
        study_identity=digest(record),
        output_control="output-control-3",
        execution_profile="owned-workers-1",
    )
    from .contracts import decode_spec

    spec = cast(ConcurrentTrialSpec, decode_spec(spec_value))
    folder = root / "validation"
    for name in seal:
        if name.startswith("validation/") and name not in (
            "validation/journal.sqlite3",
            "validation/registration.json",
        ):
            copy_file(root, name, seal)
    for arm in spec.arm_manifests:
        (folder / "snapshots" / arm / ".rocq_cache").mkdir(exist_ok=True)
        (folder / "snapshots" / arm / "experiments/logs").mkdir(
            parents=True, exist_ok=True
        )
    save(folder / "registration.json", asdict(spec))
    save(folder / "r4-registration.json", asdict(old))
    journal = Journal(folder / "journal.sqlite3")
    journal.create(spec)
    with journal.transaction() as db:
        for table in ("attempts", "requests", "events"):
            for row in local[table]:
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    budget = ConcurrentBudget(root, digest(record))
    budget.create()

    def remap(value: str) -> str:
        return (
            spec.identity + value[len(old.identity) :]
            if value.startswith(old.identity + ":")
            else value
        )

    with budget.connect() as db:
        for table in ("attempts", "requests", "corrections"):
            for row in inherited[table]:
                values = list(row.values())
                values[0] = remap(values[0])
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in values)})",
                    values,
                )
        with sqlite3.connect(
            f"file:{PARENT}/allowance.sqlite3?mode=ro", uri=True
        ) as parent:
            for key, value in parent.execute(
                "SELECT id,value FROM solver_censoring"
            ):
                index = json.loads(value)
                copy_file(root, index["path"], seal)
                closure = read(PARENT / index["path"])
                for name in closure["files"]:
                    copy_file(root, name, seal)
                db.execute(
                    "INSERT INTO solver_censoring VALUES (?,?)", (key, value)
                )
    closure = {
        "policy": POLICY,
        "spec_identity": spec.identity,
        "request": FAILED + ":5",
        "attempt": FAILED,
        "kind": "serverOverloaded",
        "cost": None,
        "redispatch": False,
        "thread": terminal["thread"],
        "turn": terminal["turn"],
        "files": manifest(root, [native_name]),
        "historical": True,
    }
    closure_path = folder / "attempts" / FAILED / "terminal-closure.json"
    save(closure_path, closure)
    journal.censor_solver(
        spec,
        FAILED,
        closure,
        {
            "solved": False,
            "certificate": None,
            "cost": None,
            "termination": "serverOverloaded_usage_unknown",
            "elapsed_seconds": read(
                folder / "attempts" / FAILED / "failure.json"
            )["elapsed_seconds"],
        },
    )
    with budget.connect() as db:
        db.execute(
            "INSERT INTO terminal_failures VALUES (?,?)",
            (
                spec.identity + ":" + FAILED + ":5",
                canonical(
                    {
                        "path": str(closure_path.relative_to(root)),
                        "sha256": file_sha(closure_path),
                    }
                ),
            ),
        )
        db.execute(
            "UPDATE attempts SET state='censored' WHERE id=?",
            (spec.identity + ":" + FAILED,),
        )
    carried = budget.read()
    if (
        len(carried["requests"]) != 4091
        or len(carried["attempts"]) != 271
        or sum(q["cost"] or 0 for q in carried["requests"])
        != record["inherited_known_cost_lower_bound"]
    ):
        raise Halt("Continuation changed consumed allowances")
    save(
        root / "prepared.json",
        {
            "study_identity": digest(record),
            "inherited_admissions": 4091,
            "unstarted": 229,
            "redispatched": 0,
        },
    )
    verify_parent(root)
    return record


def report(root: Path) -> dict[str, Any]:
    record = read(root / "study.json")
    folder = root / "validation"
    spec = cast(ConcurrentTrialSpec, load(folder))
    rows = results(folder)
    comparisons: dict[str, dict[str, Any]] = {}
    strata: dict[str, Any] = {}
    new_ids = set(record["unstarted_cells"]) - set(
        record["partial_block_serial_cells"]
    )
    for arm in record["candidate_arms"]:
        value = evaluate(spec, rows, "control", arm)
        runtime = (
            runtime_comparison(folder, spec, arm)
            if arm == "saved_64" and value["complete"]
            else None
        )
        value.update(
            runtime=runtime,
            primary_endpoint="prover_time" if arm == "saved_64" else "cost",
            practical=practical(
                value,
                runtime_ratio=runtime.get("ratio") if runtime else None,
                runtime_parity=arm == "saved_64",
            ),
        )
        comparisons[arm] = value
        strata[arm] = {}
        for epoch in ("serial_matched_blocks", "new_matched_blocks"):
            cells = tuple(
                c
                for c in spec.cells
                if (c.key in new_ids) == (epoch == "new_matched_blocks")
            )
            keys = {c.key for c in cells}
            subset = replace(spec, cells=cells)
            strata[arm][epoch] = evaluate(
                subset, [r for r in rows if r.cell.key in keys], "control", arm
            )
    primary_inference(comparisons)
    budget = StudyBudget(root, digest(record)).read()
    result = {
        "campaign": root.name,
        "status": "finished"
        if (root / "finished.json").exists()
        else "stopped"
        if (root / "stopped.json").exists()
        else "running",
        "logical_study_admissions": len(budget["requests"]),
        "inherited_admissions": 4091,
        "fresh_admissions": len(budget["requests"]) - 4091,
        "solver_attempts": sum(
            a["role"] == "solver" for a in budget["attempts"]
        ),
        "validation_consumed": len(rows),
        "validation_unstarted": 240 - len(rows),
        "normalized_cost_lower_bound": sum(
            q["cost"] or 0 for q in budget["requests"]
        ),
        "unknown_cost_requests": sum(
            q["cost"] is None for q in budget["requests"]
        ),
        "api_charges": 0,
        "comparisons": comparisons,
        "execution_strata": strata,
        "timing_note": record["execution_note"],
        "default_promoted": False,
    }
    out = OMPHALOS_ROOT / "report/ladon_v2" / root.name
    save(out / "summary.json", result, immutable=False)
    (out / "README.md").write_text(
        f"# Ladon original validation continuation\n\nStatus: **{result['status']}**. "
        f"{len(rows)}/240 validation attempts consumed; {result['validation_unstarted']} unstarted.\n\n"
        f"The logical study has {result['logical_study_admissions']} admissions, including the 4,091 inherited once from R4. "
        f"Known normalized cost: ${result['normalized_cost_lower_bound']:.8f}; {result['unknown_cost_requests']} costs remain unknown. API charges: $0.\n\n"
        "R4 remains closed. No proposal or consumed solver attempt was repeated. The fresh three-cycle batch has a separate ledger.\n\n"
        "See summary.json for full-panel effects, theorem-clustered intervals and results by execution epoch. Comparisons with unknown costs remain incomplete and receive no economic verdict. No default was promoted.\n"
    )
    return result


def run(root: Path, cycles: Path) -> dict[str, Any]:
    record = prepare(root, cycles)
    if (root / "finished.json").exists():
        return report(root)
    if (root / "stopped.json").exists():
        raise Halt("Stopped validation continuation requires investigation")
    if code_identity() != record["code_manifest"]:
        raise Halt("Validation host changed after registration")
    path = root / "live-window.json"
    if not path.exists():
        save(
            path,
            {"started_at": time.time(), "deadline": time.time() + 229 * 720},
        )
    active = Coordinator(
        root, digest(record), workers=4, deadline=read(path)["deadline"]
    )
    folder = root / "validation"
    spec = cast(ConcurrentTrialSpec, load(folder))
    try:
        with active.running():
            partial = set(record["partial_block_serial_cells"])
            active.phase = "validation/partial-serial-block"
            execute(
                folder,
                spec,
                active,
                workers=1,
                cells=tuple(c for c in spec.cells if c.key in partial),
            )
            active.phase = "validation/new-matched-blocks"
            execute(
                folder,
                spec,
                active,
                workers=record["workers"],
                cells=tuple(c for c in spec.cells if c.key not in partial),
            )
            if (
                len(Journal(folder / "journal.sqlite3").read()["attempts"])
                != 240
            ):
                raise Halt("Validation window ended with unstarted cells")
            save(
                root / "finished.json",
                {
                    "at": time.time(),
                    "completed_schedule": True,
                    "default_promoted": False,
                },
            )
    except BaseException as exc:
        active.block(str(exc))
        save(
            root / "stopped.json",
            {
                "at": time.time(),
                "phase": active.phase,
                "reason": str(exc),
                "error_type": type(exc).__name__,
            },
        )
        raise
    finally:
        report(root)
    verify_parent(root)
    return report(root)
