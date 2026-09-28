"""Bounded pilot: 6 + 72 + 160 benchmark attempts, without default promotion.

Restarts consume existing journals and proposal slots. They cannot add draws
or replace failed candidates. This is a research cycle, not a daemon.
"""

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from .artifacts import digest, save
from .candidates import propose, source_manifest
from .contracts import Backend, Cell, TrialSpec
from .evaluation import Result, evaluate
from .journal import Halt, Journal
from .registration import load, pilot_train, register
from .runner import replay_cell, run_cell


def results(folder: Path) -> list[Result]:
    state = Journal(folder / "journal.sqlite3").read()
    if not state["exists"]:
        return []
    cells = {r["id"]: Cell(**json.loads(r["value"])) for r in state["cells"]}
    rows: list[Result] = []
    for key, cell in cells.items():
        attempts = [a for a in state["attempts"] if a["cell"] == key]
        if not attempts:
            continue
        calls = [
            q
            for q in state["requests"]
            if any(q["attempt"] == a["id"] for a in attempts)
        ]
        cost = (
            sum(q["cost"] for q in calls)
            if all(q["cost"] is not None for q in calls)
            else None
        )
        attempt = attempts[-1]
        result: dict[str, Any] = (
            json.loads(attempt["result"]) if attempt["result"] else {}
        )
        rows.append(
            Result(
                cell,
                result.get("solved", False),
                cost,
                attempt["state"],
                result.get("certificate"),
            )
        )
    return rows


def execute(
    folder: Path, spec: TrialSpec, *, limit: int | None = None
) -> None:
    state = Journal(folder / "journal.sqlite3").read()
    if any(
        a["state"] not in ("complete", "failed") for a in state["attempts"]
    ):
        raise Halt("Interrupted campaign: reconcile; no automatic redispatch")
    completed = {a["cell"] for a in state["attempts"]}
    problems = json.loads((folder / "problems.json").read_text())
    count = 0
    for cell in spec.cells:
        if cell.key in completed:
            continue
        if limit is not None and count >= limit:
            return
        result = run_cell(
            folder,
            folder / "snapshots" / cell.arm,
            spec,
            cell,
            problems[cell.problem],
        )
        print(
            json.dumps(
                {
                    "campaign": spec.campaign,
                    "cell": asdict(cell),
                    "solved": result["solved"],
                }
            ),
            flush=True,
        )
        count += 1


def qualify(folder: Path, spec: TrialSpec) -> dict[str, Any]:
    rows = results(folder)
    if (
        len(rows) != 6
        or len(spec.cells) != 6
        or any(r.state != "complete" or r.cost is None for r in rows)
    ):
        raise Halt(
            "Qualification requires six complete attempts with known usage"
        )
    if sum(r.solved for r in rows) < 2:
        raise Halt(
            "Qualification did not demonstrate sufficient proof execution"
        )
    state = Journal(folder / "journal.sqlite3").read()
    calls = state["requests"]
    if not calls or any(
        q["cost"] is None or q["receipt"] is None for q in calls
    ):
        raise Halt("Qualification lacks complete provider receipts")
    replays: list[dict[str, Any]] = []
    for attempt in state["attempts"]:
        cell = next(c for c in spec.cells if c.key == attempt["cell"])
        replays.append(
            replay_cell(
                folder, folder / "snapshots" / cell.arm, spec, attempt["id"]
            )
        )
    record = {
        "qualified": True,
        "registration": spec.identity,
        "backend": spec.backend,
        "model": spec.model,
        "effort": spec.effort,
        "solved": sum(r.solved for r in rows),
        "attempts": 6,
        "requests": len(calls),
        "recorded_cost": sum(q["cost"] for q in calls),
        "cost_basis": "normalized_api_tariff"
        if spec.backend == "codex_chatgpt"
        else "api_tariff_liability",
        "replays": replays,
        "default_promoted": False,
    }
    save(folder / "qualification.json", record)
    return record


def prepare(
    folder: Path, *, backend: Backend, hints: tuple[int, int] = (64, 80)
) -> dict[str, Any]:
    path = folder / "study.json"
    if path.exists():
        old = json.loads(path.read_text())
        if old["backend"] != backend or tuple(old["hints"]) != hints:
            raise Halt("Pilot already registered with different settings")
        return old
    if len(set(hints)) != 2:
        raise ValueError("Two distinct preregistered research hints required")
    control = register(folder / "qualification", backend=backend)
    record = {
        "version": "ladon-pilot-20260921",
        "backend": backend,
        "hints": hints,
        "solver_model": control.model,
        "solver_effort": control.effort,
        "research_model": "gpt-6-astra",
        "research_effort": "high",
        "research_slots": 2,
        "research_requests_per_slot": 1,
        "qualification_identity": control.identity,
        "expected_attempts": {
            "qualification": 6,
            "train": 72,
            "validation": 160,
        },
        "benchmark_attempt_ceiling": 238,
        "api_fallback_ceiling": 25,
        "train_theorems": pilot_train(),
        "replicates": 2,
        "alpha": 0.10,
        "confidence": 0.90,
        "primary_clusters": "theorem",
        "sensitivity_clusters": "proof_method_family",
        "selection": "cost reduction >=10% with no lost qualified solves, or positive coverage at <=110% control cost; rank by extra solves, total cost, fixed arm name",
        "validation_policy": "one frozen finalist; no tuning, extra seeds or replacement after looking",
        "closed_partitions": ["testX", "ACE challenge"],
        "default_promoted": False,
    }
    save(path, record)
    return record


def pilot(folder: Path, *, through: str = "qualification") -> dict[str, Any]:
    registration = json.loads((folder / "study.json").read_text())
    control_dir = folder / "qualification"
    control = load(control_dir)
    if control.identity != registration["qualification_identity"]:
        raise Halt("Pilot control registration changed")
    execute(control_dir, control)
    qualification = qualify(control_dir, control)
    if through == "qualification":
        return qualification
    source = control_dir / "snapshots/control"
    if source_manifest(source) != control.source_manifest:
        raise Halt("Pilot source changed after qualification")
    candidates: dict[str, Path] = {}
    for index, hint in enumerate(registration["hints"]):
        name = f"candidate_{index + 1}"
        dest = folder / "candidates" / name
        if not (dest / "candidate.json").exists():
            propose(
                source,
                dest,
                control,
                hint,
                model=registration["research_model"],
                effort=registration["research_effort"],
            )
        research_state = Journal(dest / "journal.sqlite3").read()
        if (
            not research_state["exists"]
            or any(
                a["state"] != "complete" for a in research_state["attempts"]
            )
            or any(q["cost"] is None for q in research_state["requests"])
        ):
            raise Halt(
                "Retained patch has an incomplete research journal; reconcile before benchmarking"
            )
        candidates[name] = dest
    if through == "research":
        return {"retained": sorted(candidates), "default_promoted": False}
    train_dir = folder / "train"
    if not (train_dir / "registration.json").exists():
        register(
            train_dir,
            backend=control.backend,
            stage="train",
            candidates=candidates,
        )
    train = load(train_dir)
    execute(train_dir, train)
    reports = {
        name: evaluate(train, results(train_dir), "control", name)
        for name in candidates
    }
    save(folder / "selection-evidence.json", reports)
    if any(not report["complete"] for report in reports.values()):
        raise Halt("Selection panel is incomplete")
    promising = [
        name
        for name, report in reports.items()
        if report["practical_cost_gain"]
        or (
            report["solved_b"] > report["solved_a"]
            and report["cost_ratio"] is not None
            and report["cost_ratio"] <= 1.10
        )
    ]
    finalist = (
        min(
            promising,
            key=lambda name: (
                -(reports[name]["solved_b"] - reports[name]["solved_a"]),
                reports[name]["cost_b"],
                name,
            ),
        )
        if promising
        else None
    )
    selection = {
        "finalist": finalist,
        "train_registration": train.identity,
        "evidence_digest": digest(reports),
        "default_promoted": False,
    }
    save(folder / "selection.json", selection)
    if through == "train" or finalist is None:
        return selection
    validation_dir = folder / "validation"
    if not (validation_dir / "registration.json").exists():
        register(
            validation_dir,
            backend=control.backend,
            stage="validation",
            candidates={finalist: candidates[finalist]},
        )
    validation = load(validation_dir)
    execute(validation_dir, validation)
    report = evaluate(validation, results(validation_dir), "control", finalist)
    report.update(
        selection=selection,
        exploratory_only=True,
        testX_opened=False,
        research_overhead_separate=True,
    )
    save(folder / "pilot-report.json", report)
    return report
