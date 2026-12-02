"""
Scripted conversations for the twin run of `resend_stop`
(`ladon/v3/twin.py`): one in which the rule acts, two in which it does
not.
"""

# pyright: strict

import runtime.pytanque_utils as pt
from ladon.v3.twin import Script, proof, reply

REJECTED = pt.Feedback(
    False,
    1,
    "lia.",
    "Cannot find witness.",
    ["n : nat\n|- n = 0"],
    ["intros."],
)
ACCEPTED = pt.Feedback(True, proof_so_far=["intros.", "lia."], finished=True)

SCRIPTS = (
    Script(
        name="the same rejected proof three times",
        answers=(
            reply(proof("intros. lia.")),
            reply(proof("intros. lia.")),
            reply(proof("intros. lia.")),
            reply(proof("intros. nia.")),
        ),
        verdicts=(REJECTED, REJECTED, REJECTED, ACCEPTED),
        fires=True,
    ),
    Script(
        name="a different proof after each rejection",
        answers=(
            reply(proof("intros. lia.")),
            reply(proof("intros. nia.")),
            reply(proof("intros. auto.")),
        ),
        verdicts=(REJECTED, REJECTED, ACCEPTED),
        fires=False,
    ),
    Script(
        name="accepted at once",
        answers=(reply(proof("intros. lia.")),),
        verdicts=(ACCEPTED,),
        fires=False,
    ),
)
