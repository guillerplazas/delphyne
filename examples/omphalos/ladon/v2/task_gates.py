"""Sandboxed checks of the frozen research-task contracts; no inference."""

from dataclasses import asdict
from pathlib import Path
import json
import shutil
import sys
import tempfile
from typing import Any

from .interaction_fixtures import PROGRAM
from .journal import Halt
from .process import run
from .sandbox import command

CHECKS = r"""
import dataclasses
import hashlib
import json
from pathlib import Path
from delphyne.stdlib.environments import DataManager, TemplatesManager
from prove_agentic import ProposeProofScriptAgentic as Query
from delphyne.utils.typing import pydantic_dump

def encode(prefix):
    return json.dumps([dataclasses.asdict(m) for m in prefix], sort_keys=True, separators=(",", ":"))

def history_size(prefix):
    return len(json.dumps(pydantic_dump(dp.AnswerPrefix, tuple(prefix)), ensure_ascii=False, sort_keys=True, separators=(",", ":")))

def query(prefix):
    return Query(spec=None, available_skills={}, toolset="core", turn_budget=32, prefix=prefix)

rows = []
def check(name, passed):
    rows.append({"case": name, "passed": bool(passed)})

if hint == 127:
    for name, actions, tools in (
        ("initial", [], True), ("below_trigger", ["tool"]*(tool_streak-1), True),
        ("at_trigger", ["tool"]*tool_streak, False),
        ("failure_resets", ["tool"]*tool_streak + ["failed"], True),
        ("parse_resets", ["tool"]*tool_streak + ["parse"], True),
        ("last_decision", ["failed"]*31, False),
    ):
        p = histories(actions)[-1]
        check(name, bool(query(p).advertised_tools()) == tools)
    p = list(histories(["tool"])[-1])
    answer = p[0].answer
    p[0] = dp.OracleMessage("oracle", dataclasses.replace(answer, tool_calls=answer.tool_calls*7))
    check("count_decisions_not_calls", bool(query(tuple(p)).advertised_tools()))
elif hint == 109:
    small = histories(["tool", "failed"])[-1]
    check("small_unchanged", encode(query(small).query_prefix()) == encode(small))
    p = list(histories(["tool"]*12 + ["incomplete"])[-1])
    for i, m in enumerate(p):
        if isinstance(m, dp.ToolResult):
            p[i] = dataclasses.replace(m, result=("finding-" + str(i) + " ")*(history_limit//80))
    before = encode(p)
    displayed = query(p).query_prefix()
    check("target_reached", history_size(displayed) <= history_limit)
    check("raw_history_unchanged", encode(p) == before)
    check("recent_rounds_retained", encode(displayed[-4:]) == encode(p[-4:]))
    check("old_rounds_omitted", len(displayed) < len(p))
    # Unicode at the exact boundary catches ASCII escaping and
    # dataclass-field differences in the threshold convention.
    for target in (history_limit, history_limit+1):
        p = list(histories(["tool"]*8 + ["incomplete"])[-1])
        index = next(i for i, m in enumerate(p) if isinstance(m, dp.ToolResult))
        p[index] = dataclasses.replace(p[index], result="")
        p[index] = dataclasses.replace(p[index], result="é"*(target-history_size(p)))
        assert history_size(p) == target
        before = encode(p)
        displayed = query(p).query_prefix()
        label = "unicode_" + str(target)
        check(label + "_boundary", encode(displayed) == before if target == history_limit else len(displayed) < len(p) and history_size(displayed) <= history_limit)
        check(label + "_raw_preserved", encode(p) == before)
        check(label + "_recent_retained", encode(displayed[-4:]) == encode(p[-4:]))
elif hint == 143:
    env = TemplatesManager([Path(p) for p in ("prompts", "prompts/baselines/agentic", "prompts/baselines/standard")], DataManager([]))
    def render(q, feedback, *, original=False):
        # This is the call used by Delphyne's _instance_prompt. Rendering
        # the Jinja template directly bypasses legitimate query overrides.
        method = dp.Query.generate_prompt.__get__(q) if original else q.generate_prompt
        return method(kind="feedback", mode=None, params={}, extra_args={"feedback": feedback}, env=env)
    for label in ("feedback", "incomplete"):
        raw = Feedback(success=False, failing_index=1, failing_tactic="fail.",
            error_message="ERROR_START " + "error "*12000,
            remaining_goals=["FOCUSED_GOAL " + "goal "*10000, "other "*10000],
            proof_so_far=["intros n."]*3000, probe=[None]*2000)
        prefix = [dp.FeedbackMessage("feedback", label=label, meta=raw)]
        before = encode(prefix)
        q = query(prefix)
        shown = q.query_prefix()
        rendered = render(q, shown[0])
        check(label + "_bounded", len(rendered) <= 16000)
        check(label + "_focused_goal", "FOCUSED_GOAL" in rendered)
        check(label + "_failing_tactic", shown[0].meta.failing_tactic == raw.failing_tactic)
        check(label + "_raw_preserved", encode(prefix) == before)
        sha = hashlib.sha256(json.dumps(dataclasses.asdict(raw), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        check(label + "_hash", sha in rendered)
    small = histories(["failed"])[-1]
    q = query(small)
    shown = q.query_prefix()
    check("small_unchanged", encode(shown) == encode(small))
    check("small_render_unchanged", render(q, shown[-1]) == render(q, small[-1], original=True))
elif hint == 146:
    parser = query(()).parser()
    for name, text, expected in (
        ("coq", "```coq\nexact I.\n```", "exact I."),
        ("rocq", "```rocq\nintros.\nexact I.\n```", "intros.\nexact I."),
        ("untyped", "```\nexact I.\n```", "exact I."),
        ("other_language", "```rocq\nexact I.\n```\n```python\nprint(1)\n```", "exact I."),
        ("last_complete", "```coq\nfail.\n```\n```rocq\nexact I.\n```", "exact I."),
        ("truncated_tail", "```coq\nexact I.\n```\n```rocq\nincomplete", "exact I."),
        ("no_block", "no proof", None),
        ("only_incomplete", "```rocq\nexact I.", None),
        ("empty_block", "```rocq\n\n```", None),
    ):
        parsed = parser.parse(Answer(None, text)).parsed.final
        check(name, isinstance(parsed, dp.WrappedParseError) if expected is None else isinstance(parsed, str) and parsed.strip() == expected)
    parsed = parser.parse(Answer(None, "", (ToolCall("SearchRocq", {"command": "Check nat."}),)))
    check("tools_unchanged", isinstance(parsed.parsed, dp.ToolRequests))
else:
    raise ValueError("No task contract for hint")
print("ladon-task: " + json.dumps(rows))
assert rows and all(r["passed"] for r in rows), "Task mechanism mismatch"
print("task-gates-passed")
"""


def check(
    source: Path,
    hint: int,
    *,
    history_limit: int = 24000,
    tool_streak: int = 6,
) -> dict[str, Any]:
    if history_limit not in (16000, 24000) or tool_streak not in (3, 6):
        raise ValueError("Unregistered task gate parameters")
    script = (
        f"hint = {hint}\nhistory_limit = {history_limit}\n"
        f"tool_streak = {tool_streak}\n" + PROGRAM + CHECKS
    )
    with tempfile.TemporaryDirectory(prefix="ladon-task-gate-") as tmp:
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
    if result.stderr.startswith("bwrap:"):
        raise Halt("Task sandbox failed to start: " + result.stderr.strip())
    rows: list[dict[str, Any]] = next(
        (
            json.loads(line.removeprefix("ladon-task: "))
            for line in result.stdout.splitlines()
            if line.startswith("ladon-task: ")
        ),
        list[dict[str, Any]](),
    )
    return {
        "passed": result.returncode == 0
        and not result.timed_out
        and not result.output_limited
        and "task-gates-passed" in result.stdout,
        "scenarios": rows,
        "process": asdict(result),
        "fresh_inference": 0,
    }
