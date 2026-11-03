"""Positive and negative controls for eligibility gates, without inference.

These minimal test doubles are never research proposals or benchmark arms.
Each runs inside the same isolated snapshot as an actual proposed patch.
"""

from pathlib import Path

import pytest

from ladon.v2.sandbox import snapshot
from ladon.v2.task_gates import check
from ladon.v2.journal import Halt
from ladon.v2.process import ProcessResult


PATCHES = {
    127: r"""
from dataclasses import replace as _replace
_original_parser = ProposeProofScriptAgentic.parser
def _test_parser(self):
    parser = _original_parser(self)
    answers = [m for m in self.prefix if isinstance(m, dp.OracleMessage)]
    streak = 0
    for m in reversed(answers):
        if not m.answer.tool_calls or m.answer.content.strip():
            break
        streak += 1
    if streak >= 6 or len(answers) >= self.turn_budget - 1:
        parser = _replace(parser, settings=_replace(parser.settings,
            tools=dp.ToolSettings(tool_types=[], force_tool_call=False)))
    return parser
ProposeProofScriptAgentic.parser = _test_parser
""",
    109: r"""
import json as _json
from delphyne.utils.typing import pydantic_dump as _dump
def _test_prefix(self):
    prefix = list(self.prefix)
    def size():
        return len(_json.dumps(_dump(dp.AnswerPrefix, tuple(prefix)), ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    while len(prefix) > 4 and size() > 24000:
        del prefix[:2]
    return tuple(prefix)
ProposeProofScriptAgentic.query_prefix = _test_prefix
""",
    143: r"""
import dataclasses as _dc
import hashlib as _hashlib
import json as _json
def _test_prefix(self):
    shown = []
    for m in self.prefix:
        if isinstance(m, dp.FeedbackMessage) and isinstance(m.meta, pt.Feedback):
            raw = _json.dumps(_dc.asdict(m.meta), sort_keys=True, separators=(",", ":"))
            if len(raw) > 10000:
                notice = " [omitted; SHA-256 " + _hashlib.sha256(raw.encode()).hexdigest() + "]"
                meta = _dc.replace(m.meta, error_message=m.meta.error_message[:1000] + notice,
                    remaining_goals=[m.meta.remaining_goals[0][:2000] + notice],
                    proof_so_far=m.meta.proof_so_far[:1], probe=m.meta.probe[:1])
                m = _dc.replace(m, meta=meta)
        shown.append(m)
    return tuple(shown)
ProposeProofScriptAgentic.query_prefix = _test_prefix
""",
    146: r"""
from dataclasses import replace as _replace
def _test_extract(answer):
    opened, body, eligible, blocks = False, [], False, []
    for line in answer.content.splitlines():
        if not opened and line.strip().startswith("```"):
            opened, body = True, []
            eligible = line.strip()[3:] in ("", "coq", "rocq")
        elif opened and line.strip() == "```":
            if eligible and "\n".join(body).strip():
                blocks.append("\n".join(body))
            opened = False
        elif opened:
            body.append(line)
    if not blocks:
        raise dp.ParseError(description="No complete proof block")
    return blocks[-1]
def _test_parser(self):
    return _replace(dp.last_code_block, parse=_test_extract).wrap_errors.response_with(ReadSkill | SearchRocq)
ProposeProofScriptAgentic.parser = _test_parser
""",
}


@pytest.mark.parametrize("hint", [127, 109, 143, 146])
def test_task_gate_rejects_control_and_accepts_contract(
    tmp_path: Path, hint: int
) -> None:
    root = tmp_path / "source"
    snapshot(root)
    # A retained candidate or Git checkout contains files, not the empty
    # mount points created by snapshot(). Exercise that production shape.
    (root / ".rocq_cache").rmdir()
    (root / "experiments/logs").rmdir()
    negative = check(root, hint)
    assert not negative["passed"], negative
    assert negative["scenarios"], negative
    with (root / "prove_agentic.py").open("a") as stream:
        stream.write("\n" + PATCHES[hint])
    positive = check(root, hint)
    assert positive["passed"], positive
    assert all(row["passed"] for row in positive["scenarios"])


def test_history_gate_rejects_escaped_dataclass_threshold(
    tmp_path: Path,
) -> None:
    root = tmp_path / "source"
    snapshot(root)
    wrong = (
        PATCHES[109]
        .replace(
            "import json as _json",
            "import json as _json\nimport dataclasses as _dc",
        )
        .replace(
            "_dump(dp.AnswerPrefix, tuple(prefix)), ensure_ascii=False",
            "[_dc.asdict(m) for m in prefix]",
        )
    )
    with (root / "prove_agentic.py").open("a") as stream:
        stream.write("\n" + wrong)
    result = check(root, 109)
    assert not result["passed"], result
    cases = {r["case"]: r["passed"] for r in result["scenarios"]}
    assert cases["target_reached"]
    assert cases["old_rounds_omitted"]
    assert not cases["unicode_24000_boundary"]


def test_task_gate_accepts_feedback_render_override(tmp_path: Path) -> None:
    root = tmp_path / "source"
    snapshot(root)
    with (root / "prove_agentic.py").open("a") as stream:
        stream.write(r"""
import dataclasses as _dc
import hashlib as _hashlib
import json as _json
_original_prompt = ProposeProofScriptAgentic.generate_prompt
def _test_prompt(self, **kwargs):
    rendered = _original_prompt(self, **kwargs)
    if kwargs["kind"] != "feedback" or len(rendered) <= 16000:
        return rendered
    raw = kwargs["extra_args"]["feedback"].meta
    encoded = _json.dumps(_dc.asdict(raw), sort_keys=True, separators=(",", ":"))
    notice = "SHA-256=" + _hashlib.sha256(encoded.encode()).hexdigest()
    return raw.failing_tactic + "\n" + raw.remaining_goals[0][:2000] + "\n" + rendered[:10000] + "\n" + notice
ProposeProofScriptAgentic.generate_prompt = _test_prompt
""")
    result = check(root, 143)
    assert result["passed"], result


def test_task_sandbox_failure_is_a_host_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "source"
    snapshot(root)

    def failed_process(*args: object, **kwargs: object) -> ProcessResult:
        return ProcessResult(
            1, "", "bwrap: failed to create namespace", 0.01, False
        )

    monkeypatch.setattr(
        "ladon.v2.task_gates.run",
        failed_process,
    )
    with pytest.raises(Halt, match="Task sandbox failed to start"):
        check(root, 127)
