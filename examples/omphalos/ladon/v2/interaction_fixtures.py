"""Offline fixture program that runs the real Delphyne interaction loop.

Only branch/run execution is replaced with immediate, controlled answers.
History creation, parsing feedback, tool results and successful termination
are the framework's own implementation. Embed this in sandboxed gates so
even historical snapshots use the trusted current test program.
"""

PROGRAM = r"""
import importlib
from unittest.mock import patch
import delphyne as dp
from delphyne.core.refs import Answer, ToolCall
from prove_agentic import ReadSkill, SearchRocq
from runtime.pytanque_utils import Feedback

interaction = importlib.import_module("delphyne.stdlib.search.interactive")

def immediate(value, **kwargs):
    if False:
        yield None
    return (value, None) if kwargs.get("return_ref") else value

def histories(actions):
    recorded = []
    answers = iter([*actions, "success"])
    parser = dp.last_code_block.wrap_errors.response_with(ReadSkill | SearchRocq)
    def step(prefix, stats):
        recorded.append(tuple(prefix))
        action = next(answers)
        if action == "tool":
            answer = Answer(None, "", (ToolCall("SearchRocq", {"command": "Check nat."}),))
        elif action == "parse":
            answer = Answer(None, "no proof block")
        else:
            answer = Answer(None, "```rocq\n" + action + ".\n```")
        return parser.parse(answer)
    def process(proof, stats):
        if proof.strip() == "success.":
            return "finished"
        label = "incomplete" if proof.strip() == "incomplete." else "feedback"
        return dp.Error(label=label, meta=Feedback(success=False,
            failing_tactic="Qed." if label == "incomplete" else "fail.",
            error_message="fixture failure", remaining_goals=["True"]))
    with patch.object(interaction, "branch", immediate), patch.object(interaction, "run", immediate):
        gen = interaction.interact(step, process=process,
            tools={SearchRocq: lambda call: "nat : Set", ReadSkill: lambda call: "fixture skill"})
        try:
            next(gen)
            raise AssertionError("Fixture unexpectedly yielded an effect")
        except StopIteration as stop:
            assert stop.value == "finished"
    assert len(recorded) == len(actions) + 1, "Success must terminate without another query"
    return recorded

def guidance_histories():
    for name, actions, present in (
        ("initial", [], False),
        ("tool_only", ["tool"], False),
        ("parse_feedback", ["parse"], False),
        ("failed_proof", ["failed"], True),
        ("incomplete_proof", ["incomplete"], True),
        ("failure_then_tool", ["failed", "tool"], True),
        ("incomplete_then_tool", ["tool", "incomplete", "tool"], True),
        ("failure_then_parse", ["failed", "parse"], True),
    ):
        yield name, histories(actions)[-1], present
"""
