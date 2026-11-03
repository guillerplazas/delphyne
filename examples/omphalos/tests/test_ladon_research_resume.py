"""The explicit historical exception never releases a slot or prices a bill."""

from dataclasses import replace
from pathlib import Path

import pytest

from ladon.v2.artifacts import digest, save
from ladon.v2.contracts import Cell, StudyTrialSpec, Tariff, Usage
from ladon.v2.journal import Halt
from ladon.v2.study_budget import MAX_CEILINGS, StudyBudget


def amended(root: Path) -> tuple[StudyBudget, StudyTrialSpec, StudyTrialSpec]:
    old = StudyTrialSpec(
        "fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("research", 0, "candidate", "qualification"),),
        {},
        {"research": "research"},
        Tariff("test", "2026-09-28", 1, 0.1, 2),
        role="researcher",
        max_decisions=1,
        study_root=str(root),
        study_identity="old",
    )
    attempt = old.identity + ":closed"
    record = {
        "protocol": "fixture-study",
        "ceilings": {**MAX_CEILINGS, "research_requests": 2},
        "closed_research_receipts": [
            {
                "request": attempt + ":0",
                "attempt": attempt,
                "parent_archive_sha256": "a" * 64,
                "evidence_sha256": "b" * 64,
            }
        ],
    }
    save(root / "study.json", record)
    budget = StudyBudget(root, digest(record))
    budget.create()
    with budget.connect() as db:
        db.execute(
            "INSERT INTO attempts VALUES (?, 'researcher', 'qualification', 'censored')",
            (attempt,),
        )
        db.execute(
            "INSERT INTO requests VALUES (?, 'researcher', 'null', NULL)",
            (attempt + ":0",),
        )
    return budget, replace(old, study_identity=digest(record)), old


def test_exception_keeps_bill_unknown_and_consumes_original_allowance(
    tmp_path: Path,
) -> None:
    budget, spec, _ = amended(tmp_path)
    budget.check()
    budget.begin(spec, spec.cells[0], "next")
    budget.admit(spec, "next:0")
    budget.settle(spec, "next:0", Usage(100, 0, 10))
    budget.finish(spec, "next", "complete")
    budget.check()
    with pytest.raises(Halt, match="attempt allowance"):
        budget.begin(spec, spec.cells[0], "extra")
    with pytest.raises(Halt, match="request allowance"):
        budget.admit(spec, "extra:0")
    state = budget.read()
    assert len(state["requests"]) == 2
    assert len(state["attempts"]) == 2
    assert sum(q["cost"] is None for q in state["requests"]) == 1
    assert sum(q["receipt"] == "null" for q in state["requests"]) == 1
    assert not state["corrections"]


def test_closed_slot_cannot_resume(tmp_path: Path) -> None:
    budget, _, old = amended(tmp_path)
    with pytest.raises(Halt, match="cannot be retried"):
        budget.resume(old, "closed")
    with pytest.raises(Halt, match="cannot be retried"):
        budget.admit(old, "closed:1")


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE requests SET role='solver'",
        "UPDATE attempts SET role='solver'",
        "UPDATE requests SET receipt=NULL",
        "UPDATE requests SET cost=0",
        "UPDATE attempts SET state='running'",
        "UPDATE requests SET id='different-request'",
    ],
)
def test_exception_requires_exact_closed_research_evidence(
    tmp_path: Path, change: str
) -> None:
    budget, _, _ = amended(tmp_path)
    with budget.connect() as db:
        db.execute(change)
    with pytest.raises(Halt, match="does not match evidence"):
        budget.check()


def test_new_unknown_still_blocks_every_new_admission(tmp_path: Path) -> None:
    budget, spec, _ = amended(tmp_path)
    budget.begin(spec, spec.cells[0], "next")
    budget.admit(spec, "next:0")
    budget.settle(spec, "next:0", None)
    budget.finish(spec, "next", "censored")
    with pytest.raises(Halt, match="unresolved usage"):
        budget.check()
    with pytest.raises(Halt, match="unresolved usage"):
        budget.begin(spec, spec.cells[0], "extra")
    with pytest.raises(Halt, match="unresolved usage"):
        budget.admit(spec, "extra:0")
    with pytest.raises(Halt, match="unresolved usage"):
        budget.resume(spec, "next")


def test_unlisted_censored_solver_still_blocks(tmp_path: Path) -> None:
    budget, spec, _ = amended(tmp_path)
    solver = replace(spec, role="solver")
    budget.begin(solver, solver.cells[0], "solver")
    budget.finish(solver, "solver", "censored")
    with pytest.raises(Halt, match="censored attempt"):
        budget.check()
    with pytest.raises(Halt, match="censored attempt"):
        budget.begin(spec, spec.cells[0], "extra")
