"""
Finding the proof in a model's reply.

The solver asks the model to end its message with one fenced code block
holding the proof. Delphyne's `last_code_block` finds that block with a
regular expression that lets a *closing* fence start a new match. On a
well-formed reply this makes no difference. On a reply that the output
limit cut off inside its final block, the text between the previous
block's closing fence and the unfinished block's opening fence is taken
as "the last block": the checker then receives prose, or an empty string,
as if it were a proof, and the model is told its "proof" failed. The
independent audit found 23 of 27 capped replies parsed to an empty string
(`obsolete/report/ace_independent_audit/long_report.md`, *Output repetition*).

This module reads the blocks in order instead, so a closing fence is
never an opener, and it tells a cut-off reply apart from a reply without
a block.

Rules:

- A proof block opens with three backticks and the word `rocq` or `coq`,
  as the prompt's example does, and runs to the next three backticks.
  The opener may sit anywhere in a line: replies that the provider
  returned as several messages reach the parser joined without a line
  break, so one block's closing fence can be followed on the same line by
  the next block's opener.
- Because a closing fence carries no word, it cannot open a block. The
  proof is the last block that has both fences. If a later opener has no
  closing fence, the reply was cut off and nothing is returned: the
  earlier block is a draft the model had already moved past.
- A reply without any `rocq` or `coq` opener is read by Delphyne's
  extractor, unchanged, so plain fences keep working.
- A reply that was cut off before any answer (`NO_ANSWER`) is told so
  (`REASONING_CUT_OFF`). Before 2026-11-25 such a reply ended the attempt
  without a word: two of five GLM attempts of the platform check ended
  after one request, 32,768 output tokens of reasoning and nothing else.

Measured on the 14,235 recorded replies of the audit's trainX and
validationX attempts (2026-11-23): the two readings agree on 14,175. The
other 60 are 59 replies cut off inside their final block, where
Delphyne's extractor returned text that was not the proof, and one reply
where it returned an empty string and this module finds the proof.

`proof_block` is a Delphyne parser for use in a query's `parser` method.
"""

# pyright: strict

import re
from dataclasses import dataclass, replace

import delphyne as dp
from delphyne.stdlib.queries import extract_final_block

_OPEN = re.compile(r"```[ \t]*(?:rocq|coq)[ \t]*\r?\n", re.IGNORECASE)
_CLOSE = "```"

NO_BLOCK = "No code block found."
CUT_OFF = (
    "The last code block of your message is not closed: the message was "
    "cut off, most likely at the output limit, so nothing was checked. "
    "Reply with a shorter message that ends with the complete proof in "
    "one fenced code block."
)


NO_ANSWER = (
    "[No answer: this reply was cut off at the output limit before "
    "anything but reasoning was written.]"
)
"""What stands in the conversation for a reply that the output limit cut
off while the model was still reasoning, so that it holds no text and no
tool call. The transport puts it there (`runtime/campaign_budget.py`,
`reasoning_only_cut_off`); `final_block` answers it with
`REASONING_CUT_OFF`."""
REASONING_CUT_OFF = (
    "Your last reply was cut off at the output limit before you wrote "
    "any answer: all of it went into reasoning, so nothing was checked. "
    "Think more briefly, and end your message with the complete proof in "
    "one fenced code block."
)


@dataclass(frozen=True)
class Blocks:
    """Proof blocks of a reply, in order."""

    complete: tuple[str, ...]
    """Bodies of the blocks that have both fences."""
    cut_off: bool
    """An opener after the last complete block has no closing fence."""

    @property
    def last(self) -> str | None:
        """The proof to check, or `None` when there is none to check."""
        if self.cut_off or not self.complete:
            return None
        return self.complete[-1]


def scan(text: str) -> Blocks:
    """The blocks of `text`. Without any `rocq`/`coq` opener the result
    is whatever Delphyne's extractor finds, as a single complete block."""
    if _OPEN.search(text) is None:
        legacy = extract_final_block(text)
        return Blocks(() if legacy is None else (legacy,), cut_off=False)
    complete: list[str] = []
    position = 0
    while True:
        opening = _OPEN.search(text, position)
        if opening is None:
            return Blocks(tuple(complete), cut_off=False)
        closing = text.find(_CLOSE, opening.end())
        if closing < 0:
            return Blocks(tuple(complete), cut_off=True)
        complete.append(text[opening.end() : closing])
        position = closing + len(_CLOSE)


def final_block(text: str) -> str | dp.ParseError:
    """The last complete block, or the reason there is none."""
    if text.strip() == NO_ANSWER:
        return dp.ParseError(
            description=REASONING_CUT_OFF, meta={"source": text}
        )
    blocks = scan(text)
    if blocks.last is not None:
        return blocks.last
    return dp.ParseError(
        description=CUT_OFF if blocks.cut_off else NO_BLOCK,
        meta={"source": text},
    )


proof_block: dp.Parser[str] = dp.get_text.map(final_block).update_formatting(
    lambda f: replace(f, where="last_code_block")
)
"""Parser that returns the proof of a reply: its last complete fenced
block. Same formatting metadata as Delphyne's `last_code_block`, so the
prompt is unchanged."""
