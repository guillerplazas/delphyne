"""
The conversation loop of the solver, with one change to Delphyne's.

Delphyne's `interact` treats a reply as either tool calls or an answer.
When a reply holds both, it runs the tools and continues: the answer is
dropped without a word. For the prover this means that a proof sent in
the same message as a tool call is never checked, and the model is not
told. In the recorded baseline attempts on trainX and validationX this
happened 137 times in 160 attempts
(`report/experiment_proposal/trace_facts.md`). Checked afterwards, 6 of
those proofs were correct and 118 failed on a tactic whose error the
model never saw (2026-11-23, prover only).

`interact_checked` is the same loop except for that case:

- If the reply carries tool calls and a proposal, the proposal is
  processed first. If it is accepted, the loop returns it and the tools
  are not run: there is nothing left to look up.
- If it is rejected, the tools run as usual and the rejection is appended
  to the result of the last tool call. It cannot be a feedback message of
  its own: a provider requires every tool call to be answered before
  anything else, and Delphyne's Responses translation only accepts
  feedback right after an assistant message without tool calls.

Everything else follows `delphyne.stdlib.search.interactive.interact`
(no feedback nodes: the solver's policies do not use them). The loop is
meant to be inlined in a strategy, like the original.

A second, optional difference: `halt`. A program variant that ends an
attempt early (a stop rule; `experiments/fresh/programs.py`) passes a
function that is asked before each request, with the conversation so
far. When it answers yes the attempt fails there, without the request.
The baseline passes none, and the loop is then the one described above.
"""

# pyright: strict

import json
from collections.abc import Callable, Mapping
from typing import Any

import delphyne as dp
from delphyne.stdlib import models as md

REJECTED_WITH_TOOLS = (
    "Your message also contained a proof. It was checked, and rejected:"
)
"""Heading under which a rejection is appended to a tool result."""


def interact_checked[P, A, B, T: md.AbstractTool[Any]](
    step: Callable[
        [dp.AnswerPrefix, dp.InteractStats],
        dp.Opaque[P, dp.Response[A | dp.WrappedParseError, T]],
    ],
    *,
    process: Callable[[A, dp.InteractStats], dp.Opaque[P, B | dp.Error]],
    tools: Mapping[type[T], Callable[[Any], dp.Opaque[P, Any]]],
    proposal: Callable[[dp.Answer], A | None],
    describe: Callable[[dp.Error], str],
    halt: Callable[[dp.AnswerPrefix, dp.InteractStats], bool] | None = None,
) -> dp.Strategy[dp.Branch | dp.Fail, P, B]:
    """
    Parameters:
        step: As in `interact`: the query for the next reply, given the
            conversation so far.
        process: As in `interact`: checks a proposal and returns the
            final value or an `Error` to send back.
        tools: Tool interfaces and their implementations.
        proposal: Extracts the proposal from a reply that also carries
            tool calls, or returns `None` when there is none to check.
        describe: Renders a rejection as the text appended to the last
            tool result.
        halt: Asked before each request with the conversation so far;
            `True` ends the attempt without a result. `None` never does.
    """
    prefix: dp.AnswerPrefix = []
    stats = dp.InteractStats(num_rejected=0, num_tool_call_rounds=0)

    while True:
        if halt is not None and halt(prefix, stats):
            yield from dp.fail("halted", message="Stopped by the program.")
        resp = yield from dp.branch(step(prefix, stats))
        prefix.append(dp.OracleMessage("oracle", resp.answer))

        if isinstance(resp.parsed, dp.ToolRequests):
            rejection: str | None = None
            candidate = proposal(resp.answer)
            if candidate is not None:
                checked = yield from dp.run(process(candidate, stats))
                if not isinstance(checked, dp.Error):
                    return checked
                stats.num_rejected += 1
                rejection = describe(checked)
            calls = resp.parsed.tool_calls
            for i, call in enumerate(calls):
                result = yield from dp.run(tools[type(call)](call))
                rendered = call.render_result(result)
                if rejection is not None and i == len(calls) - 1:
                    rendered = _with_rejection(rendered, rejection)
                prefix.append(
                    dp.ToolResult("tool", resp.answer.tool_calls[i], rendered)
                )
            stats.num_tool_call_rounds += 1
            continue

        answer = resp.parsed.final
        if isinstance(answer, dp.WrappedParseError):
            prefix.append(
                dp.FeedbackMessage(
                    kind="feedback",
                    label=answer.error.label,
                    description=answer.error.description,
                    meta=answer.error.meta,
                )
            )
            stats.num_rejected += 1
            continue

        result = yield from dp.run(process(answer, stats))
        if isinstance(result, dp.Error):
            prefix.append(
                dp.FeedbackMessage(
                    kind="feedback",
                    label=result.label,
                    description=result.description,
                    meta=result.meta,
                )
            )
            stats.num_rejected += 1
            continue
        return result


def _with_rejection(rendered: str | dp.Structured, rejection: str) -> str:
    """A tool result followed by the verdict on the proof sent with it."""
    text = (
        rendered
        if isinstance(rendered, str)
        else json.dumps(rendered.structured, indent=2, default=str)
    )
    return f"{text.rstrip()}\n\n---\n\n{REJECTED_WITH_TOOLS}\n\n{rejection}"
