"""
Program variants: what a cell runs when it does not run the baseline.

The baseline is `fresh_solver` under `fresh_solver_policy`
(`experiments/fresh/solver.py`). A *program variant* is one change to
that program: another stopping rule, another way to send the history,
another answer to a rejected proof. It is what Ladon produces
(`ladon/AGENTS.md`). A change to the prompt, a playbook, is not a
program variant: it is ACE's, and a cell carries it as a frozen book.

A variant is a module `ladon/v3/candidates/<name>/program.py` with one
value, `PROGRAM`. A cell names it in `Job.program`
(`experiments/fresh/campaign.py`); the empty name is the baseline. The
variant's strategy and policy take the arguments of `fresh_solver` and
`fresh_solver_policy`, so a variant cell differs from the baseline cell
of its model in that one field.

A variant builds its policy with `fresh_policy`, to which it passes its
own search. Its budget, its ledger receipts and its snapshots are then
the baseline's, and only the search and the strategy are its own.
"""

# pyright: strict

import importlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any, Literal

import delphyne as dp

import runtime.pytanque_utils as pt
import tools.analysis.stop_rule_replay as sr
from runtime.interaction import REJECTED_WITH_TOOLS
from runtime.stall import view_of_feedback

PACKAGE = "ladon.v3.candidates"
"""Where the variants live: one folder per variant."""

_NAME = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")

Kind = Literal["cut", "conversation"]


@dataclass(frozen=True)
class Program:
    name: str
    """The switch: the folder's name and the value of `Job.program`."""
    idea: str
    """Row of `ladon/v3/ideas.tsv` this variant implements."""
    summary: str
    """What it changes, in one sentence."""
    kind: Kind
    """`cut`: it only ends attempts earlier, and everything before the
    cut is the baseline's attempt, so its effect on a recorded baseline
    attempt is exact (`stop`). `conversation`: it changes what the model
    reads, so only a live run measures it."""
    strategy: str
    """Name of its strategy in the module."""
    policy: str
    """Name of its policy in the module."""
    search: Callable[[], dp.SearchPolicy[Any]]
    """Its search policy, the one its policy passes to `fresh_policy`.
    The scripted twin run (`ladon/v3/twin.py`) uses it without a model."""
    fires: Callable[[Sequence[sr.Step]], int]
    """How many times its mechanism would act in a baseline attempt,
    given that attempt's requests. Zero on every recorded attempt means
    there is nothing to measure."""
    stop: Callable[[Sequence[sr.Step]], bool] | None = None
    """For a `cut` variant: asked before each request with the requests
    so far, as a stop rule of `tools/analysis/stop_rule_replay.py`."""

    def __post_init__(self) -> None:
        check_name(self.name)
        if (self.kind == "cut") != (self.stop is not None):
            raise ValueError(
                f"{self.name}: a cut variant has a stop rule, and only a "
                "cut variant has one"
            )

    @property
    def module(self) -> str:
        return module_of(self.name)

    def rule(self) -> sr.StopRule:
        """The variant as a stop rule, for the exact replay."""
        if self.stop is None:
            raise ValueError(f"{self.name} is not a cut variant")
        return sr.StopRule("ladon", self.name, self.stop)


def steps_of_prefix(prefix: Sequence[Any]) -> tuple[sr.Step, ...]:
    """The requests of a running attempt, from its conversation so far,
    in the form a stop rule reads (`tools/analysis/stop_rule_replay.py`).

    Why: a variant that ends attempts early is one function,
    `stop(steps)`. In the exact replay it is asked with the steps of a
    recorded attempt; live it must be asked the same question, or the
    replay figure describes another program. This function gives the
    live attempt as steps, so that the variant passes

        halt=lambda prefix, _: stop(steps_of_prefix(prefix))

    to `interact_checked` and has no second copy of its rule.

    What a live step carries: the proposal, whether the verifier
    rejected it, and the number of tool calls. It carries the rejection
    as a stall rule sees it (`view`) only when the rejection came back
    as a feedback message of the verifier; a rejection that travelled
    inside a tool result, and a refused proof, have none. Prices and
    tokens are zero: the strategy does not know them. A rule that must
    act live exactly as in the replay reads `proposal`, `verdict` and
    `tool_calls` only.
    """
    steps: list[sr.Step] = []
    for message in prefix:
        if isinstance(message, dp.OracleMessage):
            content = message.answer.content
            steps.append(
                sr.Step(
                    price=0.0,
                    input_tokens=0,
                    output_tokens=0,
                    verdict="none",
                    view=None,
                    proposal=sr.proposal_of(content)
                    if isinstance(content, str)
                    else "",
                    tool_calls=len(message.answer.tool_calls),
                )
            )
        elif not steps:
            continue
        elif isinstance(message, dp.FeedbackMessage):
            meta = message.meta
            if isinstance(meta, pt.Feedback):
                steps[-1] = replace(
                    steps[-1],
                    verdict="rejected",
                    view=view_of_feedback(meta),
                    crashed=str(meta.error_message or "").startswith(
                        sr.CRASH_PREFIX
                    ),
                )
            elif message.label == "refused":
                steps[-1] = replace(steps[-1], verdict="rejected")
        elif isinstance(message, dp.ToolResult):
            if isinstance(message.result, str) and (
                REJECTED_WITH_TOOLS in message.result
            ):
                steps[-1] = replace(steps[-1], verdict="rejected")
    return tuple(steps)


def check_name(name: str) -> None:
    if not _NAME.match(name):
        raise ValueError(
            f"Invalid program name {name!r}: lower-case words joined by "
            "single underscores"
        )


def module_of(name: str) -> str:
    """The module that holds variant `name`."""
    check_name(name)
    return f"{PACKAGE}.{name}.program"


def resolve(name: str) -> Program:
    """The variant called `name`. Raises if its module is missing or
    names itself differently."""
    module = importlib.import_module(module_of(name))
    program = getattr(module, "PROGRAM", None)
    if not isinstance(program, Program):
        raise ValueError(f"{module_of(name)} defines no PROGRAM")
    if program.name != name:
        raise ValueError(
            f"{module_of(name)} names its program {program.name!r}"
        )
    for attribute in (program.strategy, program.policy):
        if not hasattr(module, attribute):
            raise ValueError(f"{module_of(name)} has no {attribute!r}")
    return program
