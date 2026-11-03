"""Offline contracts, security regressions and real isolated Rocq smoke."""

from dataclasses import asdict, replace
import json
import math
import sys
import tempfile
from pathlib import Path
from typing import Any, cast

import pytest
import delphyne as dp
from delphyne.stdlib.models import LLMOutput, LLMResponse
from delphyne.utils.typing import pydantic_dump, pydantic_load

from ladon.v2.artifacts import file_sha, save
from ladon.v2.codex import AppServer, quota_ok
from ladon.v2.contracts import Cell, Tariff, TrialSpec, Usage
from ladon.v2.evaluation import Result, evaluate
from ladon.v2.inference import Broker
from ladon.v2.journal import Halt, Journal
from ladon.v2.runner import execute_worker
from ladon.v2.sandbox import command, probe, snapshot, validate_changes
from ladon.v2.verifier import compilation_source, verify
from ladon.v2.candidates import retain, source_manifest
from ladon.v2.process import run
from ladon.v2.recovery import native_usage
from ladon.v2.registration import load, register
from runtime.proof_safety import UnsafeProof, proof_body


def spec() -> TrialSpec:
    return TrialSpec(
        "test",
        "codex_chatgpt",
        "test",
        "medium",
        (Cell("target", 0, "control", "qualification"),),
        {"source": "hash"},
        {"target": "target"},
        Tariff("test", "2026-09-21", 1, 0.1, 2),
    )


@pytest.mark.parametrize(
    "proof",
    [
        "Abort. Goal True. exact I.",
        "Admitted. Goal True. exact I.",
        "Abort. Theorem target : True. exact I.",
        "(* nested (* comment *) *) Admitted.",
        "Unset Guard Checking. exact I.",
        "exact_no_check I.",
        "exact I.\nAdmitted.",
    ],
)
def test_escape_rejected(proof: str) -> None:
    with pytest.raises(UnsafeProof):
        proof_body(proof)


def test_comment_and_string_lexing() -> None:
    assert proof_body(
        'Proof. (* Abort. (* inner *) *) idtac "Admitted.". exact I. Qed.'
    )
    with pytest.raises(UnsafeProof):
        proof_body("exact I. (* open")
    assert proof_body("Ltac finish := exact I. finish.")
    with pytest.raises(UnsafeProof):
        proof_body("Ltac finish := admit. finish.")


def test_original_statement_preserved() -> None:
    source = "Theorem target : False. Proof. Admitted."
    result = compilation_source(source, "target", "exact I.")
    assert "Theorem target : False." in result
    with pytest.raises(ValueError):
        compilation_source(source, "different", "exact I.")


def test_usage() -> None:
    t = spec().tariff
    assert math.isclose(t.price(Usage(100, 20, 30, 15)), 0.000142)
    with pytest.raises(ValueError):
        Usage(1, 2, 0)
    with pytest.raises(ValueError):
        Usage(1, 0, 1, 2)


def test_journal_idempotence_and_unknown(tmp_path: Path) -> None:
    s = spec()
    j = Journal(tmp_path / "journal.sqlite3")
    assert j.read() == {"exists": False}
    assert not j.path.exists()
    j.create(s)
    j.create(s)
    assert (
        pydantic_load(TrialSpec, json.loads(json.dumps(asdict(s)))).identity
        == s.identity
    )
    with pytest.raises(Halt):
        j.create(replace(s, max_decisions=3))
    a = j.begin(s.cells[0], s)
    r = j.admit(a, {"hello": "world"}, s)
    with pytest.raises(Halt):
        j.admit(a, {}, s)
    usage = Usage(100, 20, 30)
    j.settle(r, usage, s, {})
    j.settle(r, usage, s, {})
    with pytest.raises(Halt):
        j.settle(r, Usage(1, 0, 0), s, {})
    r2 = j.admit(a, {"round": 2}, s)
    j.settle(r2, None, s, {"exception": "timeout"})
    with pytest.raises(Halt):
        j.finish(a, {"solved": False})
    with pytest.raises(Halt):
        j.begin(s.cells[0], s)
    assert len(j.read()["requests"]) == 2


def test_api_reservation(tmp_path: Path) -> None:
    s = replace(spec(), backend="responses_api", api_ceiling=0.01)
    j = Journal(tmp_path / "j.sqlite")
    j.create(s)
    a = j.begin(s.cells[0], s)
    with pytest.raises(Halt):
        j.admit(a, {}, s)
    with pytest.raises(Halt):
        j.admit(a, {}, s, reservation=0.02)
    r = j.admit(a, {}, s, reservation=0.001)
    with pytest.raises(Halt):
        j.settle(r, Usage(10000, 0, 0), s, {})
    assert j.read()["requests"][0]["cost"] == 0.01


def test_grouping_missing_cells_and_all_costs() -> None:
    cells = tuple(
        Cell(f"p{p}", r, arm, "train")
        for p in range(3)
        for r in range(2)
        for arm in ("control", "arm")
    )
    s = replace(
        spec(),
        cells=cells,
        families={f"p{p}": f"p{p}" for p in range(3)},
        normalized_stop=2,
    )
    rows = [
        Result(c, c.arm == "arm", 0.1, "complete", {"passed": True})
        for c in cells
    ]
    report = evaluate(s, rows, "control", "arm")
    assert report["p_two_sided"] == 0.25
    assert not report["default_promoted"]
    assert not evaluate(s, rows[2:], "control", "arm")["complete"]
    with pytest.raises(ValueError):
        evaluate(s, rows + [rows[0]], "control", "arm")
    changed = [
        replace(row, cost=1 if not row.solved else 0.01) for row in rows
    ]
    assert evaluate(s, changed, "control", "arm")["cost_a"] == 6


def test_large_hash_and_snapshot_tampering(tmp_path: Path) -> None:
    file = tmp_path / "large"
    file.write_bytes(b"a" * (5 * 1024 * 1024))
    before = file_sha(file)
    with file.open("r+b") as stream:
        stream.write(b"b")
    assert file_sha(file) != before
    snap = tmp_path / "snapshot"
    baseline = snapshot(snap)
    (snap / "runtime/new.py").write_text("pass")
    with pytest.raises(ValueError):
        validate_changes(baseline, snap)


def test_artifact_conflict(tmp_path: Path) -> None:
    target = tmp_path / "artifact.json"
    save(target, {"a": 1})
    save(target, {"a": 1})
    with pytest.raises(ValueError):
        save(target, {"a": 2})


def test_quota() -> None:
    assert not quota_ok({})
    assert quota_ok({"rateLimits": {"primary": {"usedPercent": 89}}})
    assert not quota_ok({"rateLimits": {"primary": {"usedPercent": 90}}})
    assert not quota_ok(
        {
            "rateLimitsByLimitId": {
                "one": {"primary": {"usedPercent": 10}},
                "two": {"secondary": {"usedPercent": 100}},
            }
        }
    )


def test_live_kernel_and_isolation(tmp_path: Path) -> None:
    assert verify(
        "Theorem target : True. Proof. Admitted.", "target", "exact I."
    )["passed"]
    assert not verify(
        "Theorem target : False. Proof. Admitted.", "target", "exact I."
    )["passed"]
    snap = tmp_path / "source"
    snapshot(snap)
    assert all(probe(snap, tmp_path / "scratch").values())


def test_live_worker_without_model(tmp_path: Path) -> None:
    snap = tmp_path / "source"
    snapshot(snap)
    (snap / "target.v").write_text(
        "Theorem target : True.\nProof.\nAdmitted.\n"
    )

    class FakeBroker:
        replay = None
        resume_request = None

        def request(self, _: dict[str, Any]) -> dict[str, Any]:
            response = LLMResponse(
                [LLMOutput("```coq\nexact I.\n```")],
                dp.Budget({"num_requests": 1, "price": 0.001}),
            )
            return cast(dict[str, Any], pydantic_dump(LLMResponse, response))

    job = dict(
        identity="fake",
        backend="codex_chatgpt",
        problem_file="target.v",
        theorem="target",
        max_decisions=2,
        normalized_stop=0.1,
    )
    result = execute_worker(
        snap, tmp_path / "scratch", job, cast(Broker, FakeBroker()), seconds=40
    )
    assert result["success"]
    assert "exact I" in json.dumps(result["values"])


def test_online_theorem_escape(tmp_path: Path) -> None:
    from runtime import pytanque_utils as pt

    path = tmp_path / "target.v"
    path.write_text("Theorem target : False.\nProof.\nAdmitted.\n")
    for attack in (
        "Abort. Goal True. exact I.",
        "Admitted. Goal True. exact I.",
        "Abort. Theorem target : True. exact I.",
    ):
        feedback = pt.check(
            str(path),
            "target",
            pt.split_into_tactics(attack),
            extra_imports=(),
        )
        assert not feedback.success
        assert "Forbidden" in str(feedback.error_message)


def test_unknown_goals_are_not_closers() -> None:
    from pytanque import Pytanque, State
    from runtime import pytanque_utils as pt

    class FailedQuery:
        def run(self, *_: Any, **__: Any) -> Any:
            return state

        def goals(self, *_: Any) -> Any:
            raise RuntimeError("transport disconnected")

    class Unfinished:
        proof_finished = False

    state = cast(State, Unfinished())
    client = cast(Pytanque, FailedQuery())
    assert pt._probe_goals(client, state, 1, 1) == [None]  # pyright: ignore[reportPrivateUsage]
    assert pt._safe_goals(client, state) != []  # pyright: ignore[reportPrivateUsage]


def test_early_native_notifications() -> None:
    class FakeServer(AppServer):
        def send(self, value: dict[str, Any]) -> None:
            if value["method"] == "thread/start":
                result = {"model": "test", "thread": {"id": "thread"}}
            else:
                for event in (
                    {
                        "method": "item/completed",
                        "params": {
                            "item": {
                                "type": "agentMessage",
                                "text": '{"ok":true}',
                                "phase": "final_answer",
                            }
                        },
                    },
                    {
                        "method": "thread/tokenUsage/updated",
                        "params": {
                            "threadId": "thread",
                            "tokenUsage": {
                                "total": {
                                    "inputTokens": 10,
                                    "cachedInputTokens": 2,
                                    "outputTokens": 5,
                                    "reasoningOutputTokens": 1,
                                    "totalTokens": 15,
                                }
                            },
                        },
                    },
                    {
                        "method": "turn/completed",
                        "params": {
                            "turn": {"id": "turn", "status": "completed"}
                        },
                    },
                ):
                    self.pending.put(event)
                result = {"turn": {"id": "turn"}}
            self.pending.put({"id": value["id"], "result": result})

    driver = FakeServer(seconds=2)
    with tempfile.TemporaryDirectory() as tmp:
        driver.temp = cast(Any, type("Temp", (), {"name": tmp})())
        answer = driver.complete("hello", {}, model="test", effort="medium")
    assert answer.value == {"ok": True}
    assert answer.usage == Usage(10, 2, 5, 1)


def test_candidate_isolation_and_registration(tmp_path: Path) -> None:
    source = tmp_path / "source"
    baseline = snapshot(source)
    name = "prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja"
    old = (source / name).read_text()
    proposal = {
        "title": "test",
        "hypothesis": "remove repetition",
        "risk": "lost guidance",
        "edits": [
            {"path": name, "old": old, "new": old + "\nTest candidate.\n"}
        ],
    }
    record = retain(source, tmp_path / "candidate", proposal)
    assert source_manifest(source) == baseline
    assert not record["promoted"]
    assert set(record["changed"]) == {name}
    mounted = run(
        command(
            tmp_path / "candidate/repo",
            tmp_path / "scratch",
            [sys.executable, "-c", "print('retained-sandbox-ready')"],
        ),
        cwd=tmp_path,
        seconds=10,
    )
    assert mounted.returncode == 0, mounted
    assert mounted.stdout.strip() == "retained-sandbox-ready"
    with pytest.raises(Halt):
        retain(source, tmp_path / "candidate", proposal)
    (tmp_path / "candidate/repo/runtime/pytanque_utils.py").unlink()
    with pytest.raises(ValueError):
        validate_changes(baseline, tmp_path / "candidate/repo")


def test_subprocess_stderr_and_timeout(tmp_path: Path) -> None:
    result = run(
        [
            sys.executable,
            "-c",
            "import sys,time;sys.stderr.write('x'*100000);sys.stderr.flush();time.sleep(20)",
        ],
        cwd=tmp_path,
        seconds=0.2,
    )
    assert result.timed_out
    assert len(result.stderr) == 100000
    assert result.elapsed < 5
    large = run(
        [sys.executable, "-c", "print('x'*2000000)"], cwd=tmp_path, seconds=5
    )
    assert large.output_limited and len(large.stdout) == 1024 * 1024


def test_recovery_preserves_unknown_receipt(tmp_path: Path) -> None:
    s = spec()
    journal = Journal(tmp_path / "journal.sqlite3")
    journal.create(s)
    attempt = journal.begin(s.cells[0], s)
    request = journal.admit(attempt, {}, s)
    journal.settle(request, None, s, {"reason": "host stopped"})
    prior = journal.read()["requests"][0]["receipt"]
    journal.reconcile(request, Usage(10, 2, 5), s, evidence_sha="test")
    row = journal.read()["requests"][0]
    assert row["receipt"] == prior and row["cost"] > 0
    assert journal.read()["attempts"][0]["state"] == "censored"
    with pytest.raises(Halt):
        journal.begin(s.cells[0], s)
    missing = tmp_path / "events.jsonl"
    missing.write_text(
        '{"method":"turn/completed","params":{"turn":{"id":"x","status":"completed"}}}\n'
    )
    with pytest.raises(Halt):
        native_usage(missing)


def test_full_candidate_registration_without_inference(tmp_path: Path) -> None:
    control = tmp_path / "control"
    baseline = register(control)
    assert baseline.identity == load(control).identity
    source = control / "snapshots/control"
    name = "prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja"
    original = (source / name).read_text()
    candidate = tmp_path / "candidate"
    retain(
        source,
        candidate,
        {
            "title": "serialization fixture",
            "hypothesis": "neutral newline",
            "risk": "prompt changes",
            "edits": [{"path": name, "old": original, "new": original + "\n"}],
        },
    )
    train = register(
        tmp_path / "train", stage="train", candidates={"arm": candidate}
    )
    assert len(train.cells) == 48  # 12 theorems x 2 draws x 2 arms
    assert (
        train.arm_manifests["arm"][name]
        != train.arm_manifests["control"][name]
    )
    assert json.loads(
        (tmp_path / "train/candidate-gates/arm.json").read_text()
    )["passed"]
    assert Journal(tmp_path / "train/journal.sqlite3").read()["requests"] == []
