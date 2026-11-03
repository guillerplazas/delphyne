"""Pilot reuse, reporting and admission regressions; no model calls."""

from contextlib import nullcontext
from dataclasses import asdict, replace
import json
import math
from pathlib import Path
from typing import Any

import pytest

from ladon.v2 import registration, study, summary
from ladon.v2.artifacts import canonical, file_sha, save
from ladon.v2.candidates import (
    research_context,
    retain,
    retain_reused,
    reuse_origin,
)
from ladon.v2.codex import AppServer, quota_ok, quota_snapshot
from ladon.v2.contracts import Cell, Tariff, TrialSpec, Usage
from ladon.v2.journal import Halt, Journal
from ladon.v2.registration import register
from ladon.v2.guidance_gate import TEMPLATE, check as guidance_check


def fixture_spec() -> TrialSpec:
    return TrialSpec(
        "fixture",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "qualification"),),
        {},
        {"target": "target"},
        Tariff("test", "2026-09-28", 1, 0.1, 2),
    )


def research_record(
    source: Path, destination: Path, control: TrialSpec, hint: int
) -> dict[str, Any]:
    name = "prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja"
    original = (source / name).read_text()
    proposal: dict[str, Any] = {
        "title": "fixture",
        "hypothesis": "test provenance",
        "risk": "none",
        "edits": [{"path": name, "old": original, "new": original + "\n"}],
    }
    spec = replace(
        control,
        role="researcher",
        max_decisions=1,
        cells=(Cell("research", 0, "candidate", "qualification"),),
        families={"research": "research"},
    )
    save(destination / "registration.json", asdict(spec))
    save(destination / "prompt.json", {"hint": hint, "prompt": "fixture"})
    save(destination / "proposal.json", proposal)
    journal = Journal(destination / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    request = journal.admit(attempt, {}, spec)
    journal.settle(request, Usage(100, 20, 30, 10), spec, {})
    record = retain(source, destination, proposal)
    journal.finish(attempt, {"retained": True})
    return record


def test_pilot_reuses_one_slot_and_never_requeries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = tmp_path / "old_control"
    control = register(original)
    old = tmp_path / "old_candidate"
    research_record(original / "snapshots/control", old, control, 64)
    campaign = tmp_path / "pilot"
    prepared = study.prepare(
        campaign,
        backend="codex_chatgpt",
        hints=(64, 79),
        reuse_candidates={64: old},
    )
    assert prepared["new_research_request_ceiling"] == 1

    def execute(*_: Any) -> None:
        pass

    def qualify(*_: Any) -> dict[str, bool]:
        return {"qualified": True}

    def observe(*_: Any) -> nullcontext[None]:
        return nullcontext()

    monkeypatch.setattr(study, "execute", execute)
    monkeypatch.setattr(study, "qualify", qualify)
    monkeypatch.setattr(study, "stage_observation", observe)
    calls: list[int] = []

    def proposal(
        source: Path, dest: Path, spec: TrialSpec, hint: int, **_: Any
    ) -> dict[str, Any]:
        calls.append(hint)
        return research_record(source, dest, spec, hint)

    monkeypatch.setattr(study, "propose", proposal)
    for _ in range(2):
        assert study.pilot(campaign, through="research")["retained"] == [
            "candidate_1",
            "candidate_2",
        ]
    assert calls == [79]
    assert not (campaign / "candidates/candidate_1/journal.sqlite3").exists()
    report = summary.summarize(campaign)
    assert report["new_research"]["requests"] == 1
    assert report["historical_research_reused"]["requests"] == 1
    assert report["new_consumption"]["cost"] == report["new_research"]["cost"]
    assert report["proposal_yield"]["fresh_retained"] == 1
    assert not report["finished"]
    assert report["panels"]["qualification"]["states"] == {"not_started": 6}
    with pytest.raises(Halt, match="different settings"):
        study.prepare(campaign, backend="codex_chatgpt", hints=(64, 79))
    # The historical receipt is immutable input to this study.
    (old / "prompt.json").write_text(
        canonical({"hint": 64, "prompt": "changed"})
    )
    with pytest.raises(Halt, match="provenance"):
        study.pilot(campaign, through="research")
    assert calls == [79]


def test_reuse_rejects_unknown_usage_before_retention(tmp_path: Path) -> None:
    origin = tmp_path / "source"
    control = register(origin)
    old = tmp_path / "candidate"
    research_record(origin / "snapshots/control", old, control, 64)
    provenance = reuse_origin(old, 64)
    journal = Journal(old / "journal.sqlite3")
    with journal.transaction() as db:
        db.execute("UPDATE requests SET cost=NULL")
    with pytest.raises(Halt, match="accounted"):
        retain_reused(
            origin / "snapshots/control", tmp_path / "reused", provenance
        )
    assert not (tmp_path / "reused").exists()


def test_unknown_and_reconciled_bills_are_explicit(tmp_path: Path) -> None:
    spec = fixture_spec()
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    first = journal.admit(attempt, {"n": 1}, spec)
    journal.settle(first, Usage(100, 20, 30, 10), spec, {"elapsed_seconds": 2})
    second = journal.admit(attempt, {"n": 2}, spec)
    journal.settle(second, None, spec, {"elapsed_seconds": 3})
    report = summary.accounting(journal.read())
    assert report["cost"] is None and report["tokens"] is None
    assert math.isclose(report["recorded_cost_lower_bound"], 0.000142)
    assert report["recorded_request_seconds"] == 5
    assert report["unknown_cost_requests"] == 1
    journal.reconcile(second, Usage(40, 0, 5), spec, evidence_sha="receipt")
    recovered = summary.accounting(journal.read())
    assert recovered["unknown_cost_requests"] == 0
    assert recovered["tokens"]["input_tokens"] == 140
    assert math.isclose(recovered["cost"], 0.000192)
    assert journal.read()["attempts"][0]["state"] == "censored"
    with pytest.raises(Halt):
        journal.begin(spec.cells[0], spec)


def test_quota_telemetry_redacts_identity_and_halts() -> None:
    raw: dict[str, Any] = {
        "accountId": "never archive this",
        "ordinaryUsageAllowed": True,
        "rateLimits": {
            "limitId": "codex",
            "primary": {
                "usedPercent": 89,
                "windowDurationMins": 60,
                "resetsAt": 123,
            },
            "credits": {"secret": "hidden"},
        },
    }
    clean = quota_snapshot(raw)
    assert clean["quota_ok"]
    assert "archive" not in canonical(clean) and "secret" not in canonical(
        clean
    )
    emitted: list[dict[str, Any]] = []
    server = AppServer(events=emitted.append)
    raw["rateLimits"]["primary"]["usedPercent"] = 90
    with pytest.raises(Halt, match="Quota"):
        server._event({"method": "account/rateLimits/updated", "params": raw})  # pyright: ignore[reportPrivateUsage]
    assert emitted[0]["method"] == "ladon/quota"
    assert not emitted[0]["params"]["quota_ok"]
    assert not quota_ok({"rateLimits": {"primary": {"usedPercent": True}}})


def test_failed_panel_stays_in_denominator_and_export_is_repeatable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    campaign = tmp_path / "pilot"
    study.prepare(campaign, backend="codex_chatgpt")
    folder = campaign / "qualification"
    spec = study.load(folder)
    journal = Journal(folder / "journal.sqlite3")
    attempt = journal.begin(spec.cells[0], spec)
    request = journal.admit(attempt, {}, spec)
    journal.settle(request, Usage(100, 0, 10), spec, {})
    journal.finish(attempt, {"solved": False}, state="failed")
    report = summary.summarize(campaign)
    assert report["registered_cells"] == 6 and report["attempted_cells"] == 1
    assert not report["finished"]
    cells = report["panels"]["qualification"]["cells"]
    assert len(cells) == 6 and cells[0]["state"] == "failed"
    assert all(c["cost"] is None for c in cells[1:])
    monkeypatch.setattr(summary, "OMPHALOS_ROOT", tmp_path)
    dest = summary.export(report, tmp_path / "report")
    first = (dest / "manifest.json").read_bytes()
    assert summary.export(report, tmp_path / "report") == dest
    assert (dest / "manifest.json").read_bytes() == first
    assert len((dest / "cells.csv").read_text().splitlines()) == 7
    (dest / "summary.md").write_text("tampered")
    with pytest.raises(ValueError, match="modified"):
        summary.export(report, tmp_path / "report")


def test_execute_skips_terminal_cells_and_blocks_unresolved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = fixture_spec()
    save(tmp_path / "problems.json", {"target": "synthetic.v"})
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(spec.cells[0], spec)
    journal.finish(attempt, {"solved": False}, state="failed")

    def unexpected(*_: Any) -> None:
        pytest.fail("A terminal cell was dispatched again")

    monkeypatch.setattr(study, "run_cell", unexpected)
    study.execute(tmp_path, spec)
    with journal.transaction() as db:
        db.execute("UPDATE attempts SET state='usage_unknown'")
    with pytest.raises(Halt, match="Interrupted"):
        study.execute(tmp_path, spec)


def test_guidance_mechanism_before_benchmark_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    control = tmp_path / "control"
    register(control)
    source = control / "snapshots/control"
    context = research_context(source)
    assert (
        ".framework/delphyne/core/chats.py" in context["read_only_framework"]
    )
    assert (
        "FeedbackMessage"
        in context["read_only_framework"][
            ".framework/delphyne/stdlib/search/interactive.py"
        ]
    )
    template = (source / TEMPLATE).read_text()
    wrapped = template.replace(
        "## Pitfalls that burn turns",
        "{% if query.show_pitfalls() %}\n## Pitfalls that burn turns",
    ).replace("\n## Budget", "\n{% endif %}\n## Budget")
    anchor = "    prefix: dp.AnswerPrefix = ()\n"
    method = """
    def show_pitfalls(self) -> bool:
        return any(
            isinstance(message, dp.Error)
            and message.label in {"feedback", "incomplete"}
            and isinstance(message.meta, pt.Feedback)
            and not message.meta.success
            for message in self.prefix
        )
"""
    proposal: dict[str, Any] = {
        "title": "Delayed pitfalls regression",
        "hypothesis": "Guidance appears after proof verification feedback",
        "risk": "Checking Error misses FeedbackMessage in the prefix",
        "edits": [
            {"path": TEMPLATE, "old": template, "new": wrapped},
            {
                "path": "prove_agentic.py",
                "old": anchor,
                "new": anchor + method,
            },
        ],
    }
    candidate = tmp_path / "candidate"
    retain(source, candidate, proposal)
    save(candidate / "prompt.json", {"hint": 79})

    # Other correctness tests are independent; exercise the real mechanism
    # gate and registration admission here without rerunning all Rocq cases.
    def synthetic_pass(_: Path) -> dict[str, Any]:
        return {"passed": True}

    monkeypatch.setattr(registration, "candidate_check", synthetic_pass)
    train = tmp_path / "train"
    with pytest.raises(ValueError, match="synthetic correctness"):
        register(train, stage="train", candidates={"delayed": candidate})
    gate = json.loads((train / "candidate-gates/delayed.json").read_text())
    cases = {r["case"]: r for r in gate["mechanism"]["scenarios"]}
    assert cases["initial"]["prompt_matches"]
    assert not cases["failed_proof"]["prompt_matches"]
    assert not cases["incomplete_proof"]["prompt_matches"]
    assert not (train / "registration.json").exists()
    assert not (train / "journal.sqlite3").exists()

    # A corrected fixture succeeds in isolation. This does not repair or
    # replace any archived research proposal or consume another research slot.
    fixed = tmp_path / "fixed"
    proposal["edits"][1]["new"] = anchor + method.replace(
        "dp.Error", "dp.FeedbackMessage"
    )
    retain(source, fixed, proposal)
    result = guidance_check(fixed / "repo", source)
    assert result["passed"], result
    assert len(result["scenarios"]) == 8
    assert result["fresh_inference"] == result["benchmark_attempts"] == 0
    # Actual verification emits these labels only on rejection. Successful
    # verification returns the proof; it cannot reach another query prefix.
    label_only = tmp_path / "label_only"
    proposal["edits"][1]["new"] = anchor + method.replace(
        "dp.Error", "dp.FeedbackMessage"
    ).replace(
        "            and isinstance(message.meta, pt.Feedback)\n"
        "            and not message.meta.success\n",
        "",
    )
    retain(source, label_only, proposal)
    assert guidance_check(label_only / "repo", source)["passed"]
    prompt = fixed / "repo" / TEMPLATE
    prompt.write_text(
        prompt.read_text().replace("## Budget", "## Altered budget")
    )
    assert not guidance_check(fixed / "repo", source)["passed"]


def test_stop_record_and_audit_preserve_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    campaign = tmp_path / "pilot"
    study.prepare(campaign, backend="codex_chatgpt")
    source = campaign / "qualification/snapshots/control"
    spec = study.load(campaign / "qualification")
    candidate = campaign / "candidates/candidate_2"
    research_record(source, candidate, spec, 79)
    save(campaign / "train/candidate-gates/candidate_2.json", {"passed": True})
    save(
        campaign / "diagnostics/feedback.json",
        {
            "candidate": "candidate_2",
            "candidate_sha": file_sha(candidate / "candidate.json"),
            "passed": False,
            "kind": "post-registration audit",
        },
    )
    save(
        campaign / "stopped.json",
        {"reason": "mechanism failed", "action": "stop"},
    )
    report = summary.summarize(campaign)
    assert report["status"] == "stopped" and not report["finished"]
    assert report["proposal_yield"]["fresh_gates_passed"] == 0
    assert report["proposal_yield"]["fresh_mechanism_failures"] == 1
    assert report["candidates"][1]["synthetic_gate"] is True
    assert "mechanism failed" in summary.markdown(report)

    def unexpected(*_: Any) -> None:
        pytest.fail("A permanently stopped pilot reached inference")

    monkeypatch.setattr(study, "execute", unexpected)
    with pytest.raises(Halt, match="stopped permanently"):
        study.pilot(campaign)
    (candidate / "candidate.json").write_text("{}")
    with pytest.raises(ValueError, match="another candidate"):
        summary.summarize(campaign)
