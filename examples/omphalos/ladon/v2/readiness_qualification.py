"""Twelve fixed qualification cells after the separate readiness smoke.

This allocates no proposals, optimization or validation cells. A failed or
interrupted qualification is retained and never replaced. Sources, panel and
ceilings are sealed before the first request. Both harnesses use the CLI.
"""

import json
from pathlib import Path
from typing import Any

from .artifacts import digest, file_sha, save
from .contracts import StudyTrialSpec
from .journal import Halt, Journal
from .login_errors import failure_evidence
from .registration import register
from .runtime_identity import identity
from .study import execute
from .study_budget import StudyBudget
from .study_runner import (
    code_identity,
    qualification_panel,
    qualify,
    worker_manifest,
)


def run(folder: Path) -> dict[str, Any]:
    outcome_path = folder / "qualification-result.json"
    if outcome_path.exists():
        return json.loads(outcome_path.read_text())
    if (folder / "study.json").exists():
        raise Halt("Interrupted repair qualification cannot be redispatched")
    diagnostic = folder / "readiness-smoke"
    result_path = diagnostic / "result.json"
    readiness = json.loads(result_path.read_text())
    if (
        readiness.get("protocol") != "ladon-readiness-smoke-1"
        or readiness.get("passed") is not True
        or readiness.get("registered") != 32
        or readiness.get("completed") != 32
        or readiness.get("terminal_failures") != 0
    ):
        raise Halt(
            "Repair qualification requires complete successful readiness"
        )
    registration = json.loads((diagnostic / "registration.json").read_text())
    if registration["runtime"] != identity():
        raise Halt("Readiness runtime changed before qualification")
    for name, sha in registration["source_manifest"].items():
        if file_sha(Path(__file__).with_name(name)) != sha:
            raise Halt("Readiness sources changed before qualification")
    record: dict[str, Any] = {
        "protocol": "ladon-login-repair-1",
        "campaign": folder.name,
        "backend": "codex_chatgpt",
        "model": "gpt-5.6-luna",
        "effort": "medium",
        "readiness_sha256": file_sha(result_path),
        "code_manifest": code_identity(),
        "qualification_panel": qualification_panel(),
        "replicates": 2,
        "max_decisions": 32,
        "cell_seconds": 600,
        "settlement_grace_seconds": 60,
        "normalized_stop": 0.10,
        "process_lifetime": "per_request",
        "ceilings": {
            "qualification": 12,
            "train": 0,
            "validation": 0,
            "solver_attempts": 12,
            "research_requests": 0,
            "all_requests": 384,
        },
        "pass_rule": "12 complete known-usage cells and exact replays; six easy kernel-certified proofs within normalized stop",
        "no_replacements": True,
        "default_promoted": False,
    }
    save(folder / "study.json", record)
    StudyBudget(folder, digest(record)).create()
    trial = folder / "qualification"
    spec = register(
        trial,
        stage="qualification",
        study_options={
            "study_root": str(folder.resolve()),
            "study_identity": digest(record),
            "process_lifetime": "per_request",
        },
        qualification_names=record["qualification_panel"],
    )
    assert isinstance(spec, StudyTrialSpec)
    common = {
        p: h
        for p, h in spec.source_manifest.items()
        if not p.startswith("miniF2F/")
    }
    if (
        common != worker_manifest(record["code_manifest"])
        or code_identity() != record["code_manifest"]
    ):
        raise Halt("Qualification sources changed after registration")
    outcome: dict[str, Any]
    try:
        execute(trial, spec)
        outcome = qualify(trial, spec)
    except Exception as exc:
        outcome = {"qualified": False, "error": failure_evidence(exc)}
    except BaseException:
        save(folder / "qualification-interrupted.json", {"closed": True})
        raise
    state = Journal(trial / "journal.sqlite3").read()
    outcome.update(
        expected_cells=12,
        attempts=len(state["attempts"]),
        unstarted=12 - len(state["attempts"]),
        inference_requests=len(state["requests"]),
        unknown_usage=sum(r["cost"] is None for r in state["requests"]),
        known_normalized_cost=sum(r["cost"] or 0 for r in state["requests"]),
        api_charges=0,
        permanently_closed=True,
        default_promoted=False,
    )
    save(outcome_path, outcome)
    return outcome
