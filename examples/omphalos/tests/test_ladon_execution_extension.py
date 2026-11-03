"""An explicit extension changes concurrency/time, never the paid schedule."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
import json
from pathlib import Path
import threading
import time
from typing import Any

import pytest

from ladon.v2.artifacts import digest, file_sha, save
from ladon.v2.concurrent import ConcurrentBudget, Coordinator, execution_window
from ladon.v2.contracts import Cell, ConcurrentTrialSpec, Tariff, Usage
from ladon.v2.journal import Halt, Journal
from ladon.v2.night_quota import CEILINGS, POLICY


def setup(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    now = time.time()
    record: dict[str, Any] = {
        "protocol": "ladon-night-1",
        "max_workers": 4,
        "deadline": now + 60,
        "report_deadline": now + 3660,
        "ceilings": CEILINGS,
        "quota_policy": POLICY,
        "stages": ["validation"],
    }
    save(root / "study.json", record)
    save(root / "stopped.json", {"reason": "input limit"})
    save(root / "operational-revisions/03/revision.json", {"index": 3})
    save(root / "validation/registration.json", {"frozen_cells": 240})
    extension: dict[str, Any] = {
        "protocol": "ladon-night-execution-extension-1",
        "study_identity": digest(record),
        "authorized_by": "Guille",
        "authorization": "Continue with sixteen workers for three hours",
        "authorized_at": now,
        "original_deadline": record["deadline"],
        "deadline": now + 10800,
        "report_deadline": now + 14400,
        "max_workers": 16,
        "allowances_replenished": False,
        "fresh_proposals": 0,
        "ceilings_sha256": digest(record["ceilings"]),
        "quota_policy_sha256": digest(record["quota_policy"]),
        "previous_revision_sha256": file_sha(
            root / "operational-revisions/03/revision.json"
        ),
        "stopped_sha256": file_sha(root / "stopped.json"),
        "validation_registration_sha256": file_sha(
            root / "validation/registration.json"
        ),
    }
    return record, extension


def test_sixteen_requires_explicit_bound_extension(tmp_path: Path) -> None:
    record, extension = setup(tmp_path)
    assert execution_window(tmp_path, record)["max_workers"] == 4
    with pytest.raises(ValueError, match="amendment"):
        Coordinator(tmp_path, digest(record), workers=16, deadline=time.time())
    save(tmp_path / "execution-extension.json", extension)
    active = Coordinator(
        tmp_path, digest(record), workers=16, deadline=extension["deadline"]
    )
    assert active.workers == 16
    assert active.quota is not None
    assert active.quota.policy == POLICY
    with pytest.raises(Halt, match="exceed"):
        Coordinator(
            tmp_path,
            digest(record),
            workers=16,
            deadline=extension["deadline"] + 1,
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("max_workers", 32),
        ("allowances_replenished", True),
        ("quota_policy_sha256", "changed"),
        ("validation_registration_sha256", "changed"),
        ("deadline", float("inf")),
        ("fresh_proposals", 1),
        ("authorization", ""),
    ],
)
def test_changed_scope_is_rejected(
    tmp_path: Path, field: str, value: Any
) -> None:
    record, extension = setup(tmp_path)
    extension[field] = value
    # Deliberately malformed values are evidence-validation cases.
    (tmp_path / "execution-extension.json").write_text(json.dumps(extension))
    with pytest.raises(Halt):
        execution_window(tmp_path, record)


def test_sixteen_owned_admissions_settle_in_both_journals(
    tmp_path: Path,
) -> None:
    record, extension = setup(tmp_path)
    save(tmp_path / "execution-extension.json", extension)
    budget = ConcurrentBudget(tmp_path, digest(record))
    budget.create()
    spec = ConcurrentTrialSpec(
        "validation",
        "codex_chatgpt",
        "test",
        "medium",
        tuple(Cell(f"t{i}", 0, "control", "validation") for i in range(16)),
        {},
        {f"t{i}": f"t{i}" for i in range(16)},
        Tariff("test", "2026-10-01", 1, 0, 2),
        study_root=str(tmp_path),
        study_identity=digest(record),
    )
    spec = replace(spec, action_contract="typed-actions-3")
    journal = Journal(tmp_path / "validation/journal.sqlite3")
    journal.create(spec)
    active = Coordinator(
        tmp_path, digest(record), workers=16, deadline=extension["deadline"]
    )
    barrier = threading.Barrier(16)

    def job(index: int) -> None:
        attempt = journal.begin(spec.cells[index], spec)
        assert active.quota is not None
        active.quota.observe(
            {
                "observed_at": datetime.now(UTC).isoformat(),
                "ordinary_usage_allowed": True,
                "quota_ok": True,
                "quota_rejected": False,
                "buckets": {
                    "codex": {
                        "primary": {
                            "resetsAt": POLICY["resets_at"],
                            "usedPercent": 52,
                            "windowDurationMins": 10080,
                        }
                    }
                },
            },
            spec.identity + ":" + attempt,
        )
        request = journal.admit(attempt, {"i": index}, spec)
        barrier.wait(timeout=20)
        journal.settle(request, Usage(100, 0, 10), spec, {})
        journal.finish(attempt, {"solved": False})

    with active.running(), ThreadPoolExecutor(max_workers=16) as pool:
        futures = [
            pool.submit(active.work, lambda i=i: job(i)) for i in range(16)
        ]
        for future in futures:
            future.result(timeout=30)
        budget.check()
    assert len(budget.read()["requests"]) == 16
    assert all(a["state"] == "complete" for a in journal.read()["attempts"])
    assert all(q["cost"] is not None for q in budget.read()["requests"])
