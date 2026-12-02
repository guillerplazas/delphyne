"""
Scripted conversations for the twin run of `old_tool_results`
(`ladon/v3/twin.py`): one with more tool results than the variant keeps,
one with fewer.
"""

# pyright: strict

import delphyne as dp

import runtime.pytanque_utils as pt
from ladon.v3.twin import Script, proof, reply

ACCEPTED = pt.Feedback(True, proof_so_far=["intros.", "lia."], finished=True)
SKILL = dp.ToolCall("ReadSkill", {"skill_name": "tactics"})

SCRIPTS = (
    Script(
        name="four tool rounds before the proof",
        answers=(
            reply("Let me read.", SKILL),
            reply("Again.", SKILL),
            reply("Once more.", SKILL),
            reply("And again.", SKILL),
            reply(proof("intros. lia.")),
        ),
        verdicts=(ACCEPTED,),
        fires=True,
    ),
    Script(
        name="one tool round before the proof",
        answers=(reply("Let me read.", SKILL), reply(proof("intros. lia."))),
        verdicts=(ACCEPTED,),
        fires=False,
    ),
)
