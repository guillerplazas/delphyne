"""Continuation provenance, nonrenewable admissions and honest accounting."""

import json
from pathlib import Path
from typing import Any

import pytest

from ladon.v2 import continuation
from ladon.v2.artifacts import digest, manifest, save
from ladon.v2.contracts import Tariff, Usage
from ladon.v2.journal import Halt
from ladon.v2.study_budget import OUTPUT_CEILINGS, StudyBudget
from ladon.v2.summary import combine


def predecessor(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(continuation, "OMPHALOS_ROOT", root.parent)
    monkeypatch.setattr(continuation, "PREDECESSOR", root)

    def runtime() -> dict[str, str]:
        return {}

    monkeypatch.setattr(continuation, "identity", runtime)
    record = {"protocol": "ladon-study-2", "ceilings": OUTPUT_CEILINGS}
    save(root / "study.json", record)
    budget = StudyBudget(root, digest(record))
    budget.create()
    rates = Tariff("test", "2026-09-28", 1, 0, 2)
    for i in range(3):
        budget.admit_diagnostic(f"diagnostic:{i}")
        budget.settle_diagnostic(
            f"diagnostic:{i}", Usage(100, 0, 10) if i < 2 else None, rates
        )
        save(
            root / f"output-diagnostics/turns/{i:02}/result.json",
            {"passed": True}
            if i < 2
            else {
                "settlement": {
                    "params": {
                        "terminal": "interrupted",
                        "authoritative": False,
                    }
                }
            },
        )
    names = [
        "normal_solver",
        "normal_researcher",
        "interrupt_before_solver",
        "interrupt_during_researcher",
        "saved_context_old",
        "saved_context_typed",
        "escaping_old",
        "escaping_typed",
        "proof_old",
        "proof_typed",
        "batch_old",
        "batch_typed",
    ]
    save(
        root / "output-diagnostics/registration.json",
        {"runtime": {}, "rows": [{"name": n} for n in names]},
    )
    save(
        root / "readiness-smoke/result.json",
        {"passed": True, "completed": 32, "registered": 32, "checks": []},
    )
    save(
        root / "archive-manifest.json",
        {
            "files": manifest(
                root,
                [
                    str(p.relative_to(root))
                    for p in root.rglob("*")
                    if p.is_file()
                ],
            )
        },
    )


def test_unknown_cancel_carries_without_replenishment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = tmp_path / "old"
    predecessor(old, monkeypatch)
    prior = continuation.prior_evidence()
    assert prior["usage"]["cost"] is None
    assert prior["usage"]["unknown_cost_requests"] == 1
    limits = continuation.ceilings(prior)
    assert limits["diagnostic_requests"] == 4
    assert limits["all_requests"] + prior["consumed_requests"] == 16527
    new = tmp_path / "new"
    record = {
        "protocol": "ladon-study-2",
        "ceilings": limits,
        "prior_diagnostics": prior,
    }
    save(new / "study.json", record)
    budget = StudyBudget(new, digest(record))
    budget.create()
    budget.check()
    budget.admit_diagnostic("diagnostic:0")
    with pytest.raises(Halt, match="unresolved"):
        budget.admit_diagnostic("diagnostic:1")
    rates = Tariff("test", "2026-09-28", 1, 0, 2)
    budget.settle_diagnostic("diagnostic:0", Usage(100, 0, 10), rates)
    for i in range(1, 4):
        budget.admit_diagnostic(f"diagnostic:{i}")
        budget.settle_diagnostic(f"diagnostic:{i}", Usage(100, 0, 10), rates)
    with pytest.raises(Halt, match="allowance"):
        budget.admit_diagnostic("diagnostic:4")
    assert combine([prior["usage"]])["cost"] is None
    # No previous receipt or file is rewritten when the new ledger advances.
    assert continuation.prior_evidence() == prior


def test_changed_predecessor_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    predecessor(tmp_path, monkeypatch)
    (tmp_path / "readiness-smoke/result.json").write_text("{}")
    with pytest.raises(Halt, match="archive changed"):
        continuation.prior_evidence()


def test_known_preparation_cost_counts_toward_stop(tmp_path: Path) -> None:
    record = {
        "protocol": "ladon-study-2",
        "ceilings": OUTPUT_CEILINGS,
        "prior_diagnostics": {"usage": {"recorded_cost_lower_bound": 2.0}},
    }
    save(tmp_path / "study.json", record)
    budget = StudyBudget(tmp_path, digest(record))
    budget.create()
    with pytest.raises(Halt, match="allowance"):
        budget.admit_diagnostic("diagnostic:0")
    assert not budget.read()["requests"]


@pytest.mark.parametrize(
    "name,commands",
    [
        (
            "escaping_typed",
            ['SearchPattern (prime _ /\\ _ \\/ _). (* "quoted" λ *)'],
        ),
        ("batch_typed", ["Check nat.", "Check plus."]),
    ],
)
def test_fixture_checks_semantics(name: str, commands: list[str]) -> None:
    value: dict[str, Any] = {
        "content": "",
        "tool_calls": [
            {"name": "SearchRocq", "arguments": {"command": c}}
            for c in commands
        ],
    }
    continuation.check_fixture(name, value)
    broken = json.loads(json.dumps(value))
    broken["tool_calls"][0]["arguments"]["command"] += " changed"
    with pytest.raises(Halt, match="requested tool action"):
        continuation.check_fixture(name, broken)


def test_fixture_requires_requested_proof() -> None:
    with pytest.raises(Halt, match="requested proof"):
        continuation.check_fixture("proof_typed", {"content": "some proof"})


def test_continuation_advances_and_reports_unknown_preparation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ladon.v2 import output_diagnostics
    from ladon.v2.codex import ControlledCompletion
    from ladon.v2.study_report import markdown, summarize

    predecessor(tmp_path / "old", monkeypatch)
    values: list[dict[str, Any]] = [
        {"content": "```coq\nexact I.\n```", "tool_calls": []},
        {
            "content": "",
            "tool_calls": [
                {
                    "name": "SearchRocq",
                    "arguments": {
                        "command": 'SearchPattern (prime _ /\\ _ \\/ _). (* "quoted" λ *)'
                    },
                }
            ],
        },
        {
            "content": "```coq\nintros; split; assumption.\n```",
            "tool_calls": [],
        },
        {
            "content": "",
            "tool_calls": [
                {"name": "SearchRocq", "arguments": {"command": command}}
                for command in ("Check nat.", "Check plus.")
            ],
        },
    ]

    class Driver:
        def __init__(self, **_: Any) -> None:
            pass

        def __enter__(self) -> "Driver":
            return self

        def __exit__(self, *_: Any) -> None:
            pass

        def preflight(self, *_: Any) -> None:
            pass

        def complete(self, *_: Any, **__: Any) -> ControlledCompletion:
            return ControlledCompletion(
                values.pop(0),
                Usage(100, 0, 10),
                "gpt-5.6-luna",
                "thread",
                "turn",
                None,
            )

    advanced: list[str] = []

    def study(_folder: Path, through: str) -> dict[str, Any]:
        advanced.append(through)
        return {"advanced": True}

    def smoke(_folder: Path) -> None:
        raise AssertionError("The continuation must reuse readiness")

    monkeypatch.setattr(output_diagnostics, "AppServer", Driver)
    monkeypatch.setattr(output_diagnostics, "run_study", study)
    monkeypatch.setattr(output_diagnostics, "smoke", smoke)
    folder = tmp_path / continuation.CAMPAIGN
    assert output_diagnostics.run(folder, continuation=True) == {
        "advanced": True
    }
    assert advanced == ["validation"] and not values
    report = summarize(folder)
    assert report["new_total"]["requests"] == 4
    assert report["new_total"]["cost"] is not None
    assert report["cumulative_with_prior_diagnostics"]["requests"] == 7
    assert report["cumulative_with_prior_diagnostics"]["cost"] is None
    assert report["full_pipeline_break_even"] is None
    assert "cancelled diagnostic is still unknown" in markdown(report)
    with pytest.raises(Halt, match="never redispatch"):
        output_diagnostics.run(folder, continuation=True)
