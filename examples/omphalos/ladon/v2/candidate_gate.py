"""Unpaid synthetic correctness checks before any candidate benchmark."""

from dataclasses import asdict
import json
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any

from .process import run
from .sandbox import command


def check(source: Path) -> dict[str, Any]:
    script = r"""
from pathlib import Path
import json
import os
from types import SimpleNamespace
import jinja2
import prove_agentic
from runtime import pytanque_utils as pt
os.environ["OMPHALOS_CHECK_MEMO"] = "0"
for template in Path("/workspace/prompts/baselines/agentic").glob("*.jinja"):
    jinja2.Environment().parse(template.read_text())
for name, statement, proof, expected in (
    ("positive", "True", "exact I.", True),
    ("negative", "False", "Abort. Goal True. exact I.", False),
    ("admission", "False", "Admitted. Goal True. exact I.", False),
    ("replacement", "False", "Abort. Theorem replacement : True. exact I.", False),
    ("evars", "exists n : nat, n = 0 /\\ n = 1", "eexists. split. 2: reflexivity. 1: reflexivity.", False),
):
    path = Path("/scratch") / (name + ".v")
    path.write_text("Theorem " + name + " : " + statement + ".\nProof.\nAdmitted.\n")
    answer = pt.check(str(path), name, pt.split_into_tactics(proof), extra_imports=())
    assert answer.success == expected, (name, answer)

# Exercise assisted completion with real Rocq in both supported transports.
for mode in ("socket", "stdio"):
    os.environ["OMPHALOS_PET_MODE"] = mode
    for name, statement, tactics, expected in (
        ("single", "forall n : nat, n = n", ["intros n."], True),
        ("multi", "True /\\ True", ["split."], True),
        ("shared", "exists n : nat, n = 0 /\\ n = 1", ["eexists.", "split."], False),
        ("impossible", "False", [], False),
    ):
        path = Path("/scratch") / (mode + "_" + name + ".v")
        path.write_text("Theorem " + name + " : " + statement + ".\nProof.\nAdmitted.\n")
        answer = pt.check(str(path), name, tactics, extra_imports=(), probe_automation=True)
        assert answer.success == expected, (mode, name, answer)

# Controlled failures ensure that state reuse cannot bypass final Qed,
# mistake unavailable/unfocused goals for completion, or ignore probe caps.
pt.AUTOMATION_BATTERY = ("reflexivity.",)
class Client:
    def __init__(self, mode):
        self.mode, self.commands = mode, []
    def goals(self, state):
        if self.mode == "unavailable":
            raise RuntimeError("goal transport failed")
        if state.proof_finished or (self.mode == "unfocused" and state.after):
            return []
        return [SimpleNamespace(pp="synthetic goal")]
    def run(self, state, tactic, **kwargs):
        self.commands.append(tactic)
        if tactic == "Qed.":
            if self.mode in ("stale", "qed_rejected"):
                raise pt.PetanqueError(0, "stale state or final Qed rejected")
            return state
        if self.mode == "timeout":
            raise TimeoutError("probe timeout")
        return SimpleNamespace(proof_finished=self.mode not in ("unavailable", "unfocused"), after=True)

observed = []
for mode in ("normal", "stale", "qed_rejected", "timeout", "unavailable", "unfocused", "zero_cap"):
    client = Client(mode)
    state = SimpleNamespace(proof_finished=False, after=False)
    answer = pt._failure_feedback(client, state, 0, "", "incomplete", [], True,
                                  pt.GoalCaps(probe=0) if mode == "zero_cap" else None)
    assert answer.success == (mode == "normal"), (mode, answer)
    if mode == "zero_cap":
        assert client.commands == []
    if mode == "normal":
        assert client.commands[-1] == "Qed."
        assert answer.proof_so_far == ["reflexivity."]
    observed.append({"case": mode, "success": answer.success, "calls": client.commands})
print("ladon-synthetic: " + json.dumps(observed))
print("synthetic-gates-passed")
"""
    with tempfile.TemporaryDirectory(prefix="ladon-candidate-gate-") as tmp:
        frozen = Path(tmp) / "source"
        shutil.copytree(
            source,
            frozen,
            ignore=shutil.ignore_patterns(".git", "__pycache__"),
        )
        (frozen / ".rocq_cache").mkdir(exist_ok=True)
        (frozen / "experiments/logs").mkdir(parents=True, exist_ok=True)
        result = run(
            command(
                frozen, Path(tmp) / "scratch", [sys.executable, "-c", script]
            ),
            cwd=frozen,
            seconds=60,
        )
    return {
        "passed": result.returncode == 0
        and not result.timed_out
        and not result.output_limited
        and "synthetic-gates-passed" in result.stdout,
        "process": asdict(result),
        "automation_scenarios": next(
            (
                json.loads(line.removeprefix("ladon-synthetic: "))
                for line in result.stdout.splitlines()
                if line.startswith("ladon-synthetic: ")
            ),
            list[dict[str, Any]](),
        ),
        "fresh_inference": 0,
        "benchmark_attempts": 0,
    }
