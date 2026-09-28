"""Unpaid synthetic correctness checks before any candidate benchmark."""

from dataclasses import asdict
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
import prove_agentic
from runtime import pytanque_utils as pt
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
        "fresh_inference": 0,
        "benchmark_attempts": 0,
    }
