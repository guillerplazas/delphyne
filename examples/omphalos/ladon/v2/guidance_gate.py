"""Unpaid mechanism checks for hint #79, using real chat-history types."""

from dataclasses import asdict
import json
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any

from .process import run
from .sandbox import command
from .interaction_fixtures import PROGRAM

TEMPLATE = "prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja"


def check(source: Path, control: Path) -> dict[str, Any]:
    """Require unchanged guidance after rejection and omission before it.

    Candidate code runs only in the existing isolated, offline sandbox.
    Compare the whole prompt, allowing only empty-line formatting changes.
    Only reachable verification histories are eligibility checks: success
    returns the proof and never appends a successful FeedbackMessage.
    No theorem data or model inference is needed.
    """
    script = "reference = " + repr((control / TEMPLATE).read_text()) + "\n"
    script += (
        PROGRAM
        + r"""
import json
from pathlib import Path
from jinja2 import Environment, StrictUndefined
from delphyne.core.chats import FeedbackMessage, ToolResult
from delphyne.core.refs import ToolCall
from prove_agentic import ProposeProofScriptAgentic
from runtime.pytanque_utils import Feedback

env = Environment(undefined=StrictUndefined)
template = env.from_string(Path("prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja").read_text())
baseline = env.from_string(reference)
heading = "## Pitfalls that burn turns"
tool = ToolResult("tool", ToolCall("SearchRocq", {"command": "Check nat."}), "nat : Set")
failed = FeedbackMessage("feedback", label="feedback", meta=Feedback(success=False))
incomplete = FeedbackMessage("feedback", label="incomplete", meta=Feedback(success=False))
parse = FeedbackMessage("feedback", label="parse_error", description="invalid format")

def lines(text):
    return [line for line in text.splitlines() if line.strip()]

rows = []
for case, prefix, present in guidance_histories():
    query = ProposeProofScriptAgentic(spec=None, available_skills={}, toolset="core", turn_budget=32)
    query.prefix = prefix
    original = baseline.render(query=query)
    start = original.index(heading)
    end = original.index("\n## ", start)
    expected = original if present else original[:start] + original[end:]
    actual = template.render(query=query)
    rows.append({"case": case, "expected_guidance": present,
                 "actual_guidance": heading in actual,
                 "prompt_matches": lines(actual) == lines(expected)})
print("ladon-guidance: " + json.dumps(rows))
assert all(row["prompt_matches"] for row in rows), "guidance mechanism mismatch"
print("guidance-gates-passed")
"""
    )
    with tempfile.TemporaryDirectory(prefix="ladon-guidance-gate-") as tmp:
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
            seconds=30,
        )
    return {
        "passed": result.returncode == 0
        and not result.timed_out
        and not result.output_limited
        and "guidance-gates-passed" in result.stdout,
        "process": asdict(result),
        "scenarios": next(
            (
                json.loads(line.removeprefix("ladon-guidance: "))
                for line in result.stdout.splitlines()
                if line.startswith("ladon-guidance: ")
            ),
            list[dict[str, Any]](),
        ),
        "fresh_inference": 0,
        "benchmark_attempts": 0,
    }
