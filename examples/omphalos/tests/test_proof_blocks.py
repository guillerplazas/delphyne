"""
Checks of the proof-block reader (`runtime/proof_blocks.py`). No model
call, no prover call.
"""

# pyright: strict

import delphyne as dp
from delphyne.stdlib.queries import extract_final_block

from runtime import proof_blocks as pb


def _answer(text: str) -> dp.Answer:
    return dp.Answer(None, text)


def test_last_complete_block_is_the_proof() -> None:
    text = "First try:\n```rocq\nintros.\n```\nBetter:\n```rocq\nnra.\n```\n"
    assert pb.scan(text) == pb.Blocks(("intros.\n", "nra.\n"), False)
    assert pb.final_block(text) == "nra.\n"
    assert pb.final_block(text) == extract_final_block(text)


def test_a_reply_cut_off_in_its_last_block_is_reported_as_cut_off() -> None:
    text = (
        "```rocq\nintros.\n```\nNow the real proof:\n```rocq\nintros x.\nnra"
    )
    # Delphyne's extractor returns the prose between the two blocks.
    assert extract_final_block(text) == "Now the real proof:\n"
    blocks = pb.scan(text)
    assert blocks.cut_off and blocks.last is None
    error = pb.final_block(text)
    assert isinstance(error, dp.ParseError)
    assert error.description == pb.CUT_OFF


def test_a_single_unclosed_block_is_cut_off_not_missing() -> None:
    error = pb.final_block("Here it is:\n```rocq\nintros.\nlia")
    assert isinstance(error, dp.ParseError)
    assert error.description == pb.CUT_OFF


def test_messages_joined_without_a_line_break_keep_their_last_block() -> None:
    # The provider returned two messages; they reach the parser joined.
    text = "```rocq\nintros.\nadmit.\n``````rocq\nintros.\nlia.\n```"
    assert pb.final_block(text) == "intros.\nlia.\n"
    text = "```rocq\nA.\n``` yr```rocq\nB.\n```"
    assert pb.final_block(text) == "B.\n"


def test_coq_and_case_variants_open_a_block() -> None:
    assert pb.final_block("```coq\nlia.\n```") == "lia.\n"
    assert pb.final_block("```Coq \nlia.\n```") == "lia.\n"


def test_plain_fences_are_read_as_before() -> None:
    text = "Proof:\n```\nintros.\nlia.\n```\n"
    assert (
        pb.final_block(text) == extract_final_block(text) == "intros.\nlia.\n"
    )


def test_no_block_is_reported_as_before() -> None:
    error = pb.final_block("I could not find a proof.")
    assert isinstance(error, dp.ParseError)
    assert error.description == pb.NO_BLOCK


def test_empty_block_is_an_empty_proof() -> None:
    # An empty script is a free look at the goal; the checker handles it.
    assert pb.final_block("```rocq\n```") == ""


def test_parser_wraps_errors_and_keeps_the_formatting_metadata() -> None:
    parser = pb.proof_block.wrap_errors
    assert parser.parse(_answer("```rocq\nlia.\n```")) == "lia.\n"
    wrapped = parser.parse(_answer("```rocq\nlia"))
    assert isinstance(wrapped, dp.WrappedParseError)
    assert wrapped.error.description == pb.CUT_OFF
    assert pb.proof_block.formatting == dp.last_code_block.formatting


#####
##### Bridge parity: a script the proof-safety guard now refuses
#####


def test_parity_tells_a_refused_script_from_a_regression() -> None:
    from tools.analysis.bridge_parity import (
        _classify,  # pyright: ignore[reportPrivateUsage]
    )

    ran = "success: false\nfailing_index: 4\nfailing_tactic: 'admit.'\n"
    refused = (
        "success: false\nfailing_index: null\nfailing_tactic: null\n"
        "error_message: 'Failed to start session: Forbidden proof command: "
        "admit'\n"
    )
    assert _classify(ran, refused, False)[0] == "refused"
    # A script the archive accepted and the guard refuses stays an alarm.
    assert _classify("success: true\n", refused, False)[0] == "other"
    assert _classify(ran, ran, False)[0] == "identical"
    assert (
        _classify(ran, ran.replace("index: 4", "index: 5"), False)[0]
        == "other"
    )
