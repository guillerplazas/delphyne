"""
The solver for fresh runs: the baseline and the completion agent.

One strategy, `fresh_solver`, with one switch:

- `assisted=False` is the **baseline**: the model proposes a proof or
  calls a tool (`ReadSkill`, `SearchRocq`); proofs are checked exactly as
  written; no playbook unless one is passed.
- `assisted=True` is the **completion agent**: the same, except that the
  checker closes routine remaining goals itself and says so in the
  prompt.

The prompts are the recorded ones. The baseline's system prompt is a
copy of the audit's `AuditPlainProof` template, which now lies in
`obsolete/`; the other templates include the shared ones of `prompts/`.
`tests/test_fresh_solver.py` renders both queries beside the recorded
ones and compares the text, so the baseline's system prompt is the text
B0 ran with.

What differs from the recorded programs, for both switches alike
(`docs/experiment_plan.md`, section 2):

1. A proof sent in the same reply as a tool call is checked
   (`runtime/interaction.py`). Before, it was dropped without a word.
2. The proof is the last *complete* block of the reply, and a reply cut
   off inside its last block is reported as cut off
   (`runtime/proof_blocks.py`). Before, text that was not the proof could
   be checked in its place.
3. The verifier's feedback is bounded in size (`bounded`). Before, one
   error message of 2.2 million characters was sent back to the model.
4. A failure of the prover's transport is reported as such and never
   counts as a proof, as in the audit's robust solver.
5. A proof refused for a forbidden command (`admit`, a new axiom, ...) is
   reported as that. Before, the model read "Failed to start session"
   with a failing tactic `None`.
6. A call to the tool that Delphyne's translation invents to carry
   feedback is dropped from a reply (`without_feedback_calls`). Before,
   a model that made that call itself crashed the attempt.
7. A reply cut off at the output limit while the model was still
   reasoning is a rejected turn, and the model is told
   (`runtime/campaign_budget.py`, `reasoning_only_cut_off`). Before, it
   ended the attempt without a word.

These are corrections of the harness, applied to every configuration, so
a comparison between configurations is not affected by them. They do
change the solver's behaviour against the recorded B0, which is why no
recorded attempt serves as a control for a fresh run.

The policy stops an attempt at a number of requests and, optionally, at a
dollar allowance. Every paid request goes through the campaign ledger
(`runtime/campaign_budget.py`): the policy refuses to build a model
without one.
"""

from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from functools import cache
from pathlib import Path

import delphyne as dp
import jinja2
from delphyne.stdlib import models as md
from delphyne.stdlib.openai_api import TOOL_CALL_NAME_FOR_USER_FEEDBACK

from prove_ace import ProposeProofScriptACE, _ace_examples  # pyright: ignore[reportPrivateUsage]
from prove_agentic import (
    ReadSkill,
    SearchRocq,
    _read_skill_handler,  # pyright: ignore[reportPrivateUsage]
    _search_rocq_handler,  # pyright: ignore[reportPrivateUsage]
)
from prove_standard import ProofScript
from runtime import pytanque_utils as pt, skills as sk
from runtime.campaign_budget import CampaignResponsesModel
from runtime.interaction import interact_checked
from runtime.model_registry import (
    OmphalosReasoningEffort,
    kit_gateway_tool_call_ids,
    make_model,
)
from runtime.paths import OMPHALOS_ROOT
from runtime.proof_blocks import proof_block, scan
from runtime.replay_admission import admission_observer, recorded_prompt
from runtime.rocq_server import TransportError

OUTPUT_TOKENS = 32768
"""Output limit of one reply, as in the recorded runs."""
NUM_REQUESTS = 32
"""Requests per attempt. The prompt announces this number of turns."""

FEEDBACK_LIMIT = 100_000
"""Characters of error text and goals sent back for one check.

Of the 13,196 checks recorded in the audit's trainX and validationX
attempts, 68 (0.5%) exceed this; the median is 329 and the largest 4.7
million (measured 2026-11-23). So the bound leaves ordinary feedback
untouched and only cuts feedback that is already tens of thousands of
tokens long. The goal caps of `pytanque_utils.GoalCaps` are a separate,
registered treatment and stay off."""
ERROR_SHARE = 4
"""The error text may use at most one part in this many of the limit."""

PROMPT_DIRS = (
    "experiments/fresh/templates",
    "prompts/baselines/agentic",
    "prompts/baselines/standard",
    "prompts/ace/generation",
)
"""Template folders the two queries need, relative to the project."""


#####
##### Queries
#####


def without_feedback_calls(answer: dp.Answer) -> dp.Answer:
    """`answer` without calls to the tool that does not exist.

    Delphyne's Responses translation sends a verifier's rejection to the
    model as the result of a tool call it invents for the purpose
    (`TOOL_CALL_NAME_FOR_USER_FEEDBACK`). The model sees that call in
    its own past replies. The Mistral model hosted at KIT then makes the
    call itself, beside its next proof, to ask for the verdict (platform
    check, 2026-11-25: the last reply of all five attempts). Delphyne
    reads such a reply as a plain answer, the proof is checked, and the
    rejection can then not be sent: the translation refuses feedback
    after a reply that carries a tool call, and the attempt crashes.

    The call asks for nothing the solver has, so it is dropped and the
    reply is read as what it is: a proof, or real tool calls.
    """
    kept = tuple(
        call
        for call in answer.tool_calls
        if call.name != TOOL_CALL_NAME_FOR_USER_FEEDBACK
    )
    if len(kept) == len(answer.tool_calls):
        return answer
    return replace(answer, tool_calls=kept)


type _Reply = dp.Response[
    ProofScript | dp.WrappedParseError, ReadSkill | SearchRocq
]


def _parser() -> dp.Parser[_Reply]:
    parser: dp.Parser[_Reply] = proof_block.wrap_errors.response_with(
        ReadSkill | SearchRocq
    )

    def parse(answer: dp.Answer) -> _Reply:
        return parser.parse(without_feedback_calls(answer))

    return replace(parser, parse=parse)


@dataclass
class FreshPlainProof(ProposeProofScriptACE):
    """The baseline's proposal query: the recorded `AuditPlainProof`
    prompt, read with the proof-block reader."""

    def parser(self):  # pyright: ignore[reportIncompatibleMethodOverride]
        return _parser()


@dataclass
class FreshAssistedProof(ProposeProofScriptACE):
    """The completion agent's proposal query: the recorded
    `ProposeProofScriptACE` prompt, read with the proof-block reader."""

    def parser(self):  # pyright: ignore[reportIncompatibleMethodOverride]
        return _parser()


#####
##### Checking
#####


def _cut(text: str, limit: int) -> str:
    """`text` if it fits, otherwise its start and end around a note of
    how much was left out. The end is kept because Rocq states what went
    wrong in the last lines of a long error."""
    if len(text) <= limit:
        return text
    head = limit * 3 // 4
    tail = limit - head
    return (
        f"{text[:head]}\n[... {len(text) - limit} characters omitted ...]\n"
        f"{text[-tail:]}"
    )


def bounded(feedback: pt.Feedback, limit: int = FEEDBACK_LIMIT) -> pt.Feedback:
    """`feedback` with its error text and goals cut to `limit` characters
    in total. Returned unchanged when it fits.

    The error text gets at most `limit / ERROR_SHARE` characters. Goals
    are kept in order while they fit; the first that does not is cut and
    the rest are replaced by one line saying how many were left out. That
    line starts with `... `, which the feedback template prints as plain
    text and not as a goal.
    """
    error = feedback.error_message or ""
    size = len(error) + sum(len(g) for g in feedback.remaining_goals)
    if size <= limit:
        return feedback
    error = _cut(error, limit // ERROR_SHARE)
    room = limit - len(error)
    goals: list[str] = []
    for i, goal in enumerate(feedback.remaining_goals):
        if len(goal) <= room:
            goals.append(goal)
            room -= len(goal)
            continue
        if room > 0:
            goals.append(_cut(goal, room))
        hidden = len(feedback.remaining_goals) - i - (room > 0)
        if hidden:
            goals.append(
                f"... {hidden} more goal(s) not shown: the goals are too "
                "large to send back. Prefer tactics that keep the goal "
                "state small."
            )
        break
    return replace(
        feedback,
        error_message=error if feedback.error_message is not None else None,
        remaining_goals=goals,
    )


def checked(
    file: str, theorem_name: str, tactics: list[str], assisted: bool
) -> pt.Feedback:
    """The verifier's verdict on `tactics`, bounded in size. A transport
    failure is a rejection that says so; it is never a proof."""
    try:
        feedback = pt.check(
            file, theorem_name, tactics, probe_automation=assisted
        )
    except TransportError as exc:
        return pt.Feedback(
            success=False,
            error_message=(
                f"Verifier transport failure ({type(exc).__name__}): {exc}. "
                "This is not a logical rejection; no proof was certified."
            ),
        )
    return bounded(feedback)


_REFUSED = "Failed to start session: Forbidden proof command: "
"""How `pt.check` reports a proof that `runtime/proof_safety.py` refused
before running it."""


def refused_commands(feedback: pt.Feedback) -> str | None:
    """The forbidden words of a proof that was refused without being run,
    or `None` for any other verdict."""
    message = feedback.error_message or ""
    if feedback.success or not message.startswith(_REFUSED):
        return None
    return message.removeprefix(_REFUSED)


@dp.strategy
def checked_script(
    file: str, theorem_name: str, script: str, assisted: bool
) -> dp.Strategy[dp.Compute, object, str | dp.Error]:
    tactics = yield from dp.compute(pt.split_into_tactics)(script)
    feedback = yield from dp.compute(checked)(
        file, theorem_name, tactics, assisted
    )
    refused = refused_commands(feedback)
    if refused is not None:
        return dp.Error(
            label="refused",
            description=(
                f"Your proof was not run: it contains `{refused}`, which a "
                "proof may not contain. A proof must be complete and made "
                "of tactics only: no `admit` or `Admitted`, no new axioms "
                "or definitions, no commands. Remove it and close every "
                "goal yourself."
            ),
        )
    if feedback.success:
        return (
            "\n".join(feedback.proof_so_far)
            if feedback.auto_finished
            else script
        )
    if feedback.failing_tactic == "Qed." and feedback.remaining_goals:
        return dp.Error(label="incomplete", meta=feedback)
    return dp.Error(label="feedback", meta=feedback)


@cache
def _templates() -> jinja2.Environment:
    """The feedback templates, loaded as Delphyne loads them."""
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(
            [str(OMPHALOS_ROOT / d) for d in PROMPT_DIRS]
        ),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=False,
        undefined=jinja2.StrictUndefined,
    )


def describe_rejection(error: dp.Error, assisted: bool) -> str:
    """The text the model would have received as feedback for `error`,
    rendered from the query's own feedback template. Used when the
    rejection has to travel inside a tool result."""
    query = FreshAssistedProof if assisted else FreshPlainProof
    message = dp.FeedbackMessage(
        kind="feedback",
        label=error.label,
        description=error.description,
        meta=error.meta,
    )
    template = _templates().get_template(f"{query.__name__}.feedback.jinja")
    return template.render(feedback=message).strip()


def proposal_of(answer: dp.Answer) -> ProofScript | None:
    """The proof in a reply that also calls a tool, if it holds a complete
    one. A reply without a block, or cut off in its last block, has
    nothing to check."""
    if not isinstance(answer.content, str):
        return None
    return scan(answer.content).last


#####
##### Strategy
#####


def solve(
    problem_file: str,
    theorem_name: str,
    assisted: bool = False,
    playbook: str = "",
    turn_budget: int = NUM_REQUESTS,
    *,
    halt: Callable[[dp.AnswerPrefix, dp.InteractStats], bool] | None = None,
    sent: Callable[[dp.AnswerPrefix], dp.AnswerPrefix] | None = None,
) -> dp.Strategy[dp.Branch | dp.Fail, dp.PromptingPolicy, str]:
    """The solver's conversation, to be inlined in a strategy with
    `yield from`. Without the two keyword arguments it is the baseline.

    They are what a program variant (`experiments/fresh/programs.py`)
    may change without copying the conversation:

    - `halt` is asked before each request with the conversation so far;
      `True` ends the attempt there (`runtime/interaction.py`).
    - `sent` maps the conversation so far to the history the next
      request carries. The conversation itself is kept whole; only what
      the model is shown changes.

    A variant that needs more than these writes its own conversation
    with `interact_checked`.
    """
    spec = pt.parse_problem(problem_file, True)
    available = sk.list_skills()
    query_type = FreshAssistedProof if assisted else FreshPlainProof
    return (
        yield from interact_checked(
            step=lambda prefix, _: query_type(
                spec,
                available,
                "core",
                turn_budget,
                prefix if sent is None else sent(prefix),
                playbook,
                2,
            ).using(dp.ambient_pp),
            process=lambda script, _: checked_script(
                problem_file, theorem_name, script, assisted
            ).using(dp.just_compute),
            tools={
                ReadSkill: lambda call: _read_skill_handler(
                    call.skill_name
                ).using(dp.just_compute),
                SearchRocq: lambda call: _search_rocq_handler(
                    problem_file, theorem_name, call.command
                ).using(dp.just_compute),
            },
            proposal=proposal_of,
            describe=lambda error: describe_rejection(error, assisted),
            halt=halt,
        )
    )


@dp.strategy
def fresh_solver(
    problem_file: str,
    theorem_name: str,
    assisted: bool = False,
    playbook: str = "",
    turn_budget: int = NUM_REQUESTS,
) -> dp.Strategy[dp.Branch | dp.Fail, dp.PromptingPolicy, str]:
    return (
        yield from solve(
            problem_file, theorem_name, assisted, playbook, turn_budget
        )
    )


#####
##### Policy
#####


def fresh_model(
    model_name: str,
    reasoning_effort: OmphalosReasoningEffort | None,
    output_tokens: int = OUTPUT_TOKENS,
    request_timeout: float = 600,
    parallel_tool_calls: bool | None = None,
    max_tool_calls: int | None = None,
) -> CampaignResponsesModel:
    """`model_name` on the Responses API, under the campaign ledger.

    Raises without a ledger (`OMPHALOS_CAMPAIGN_LEDGER`): a fresh run is
    paid, or draws on a rate-limited allowance, and every request has to
    leave a receipt. The last three arguments are for models that need
    them (`experiments/fresh/campaign.py`); the defaults send what the
    recorded runs sent.
    """
    original = make_model(
        model_name,
        for_tool_calls=True,
        api="responses",
        reasoning_effort=reasoning_effort,
    )
    if not isinstance(original, CampaignResponsesModel):
        raise ValueError(
            "A fresh run needs the campaign ledger: set "
            "OMPHALOS_CAMPAIGN_LEDGER (see experiments/fresh/campaign.py)."
        )
    values = {
        f.name: getattr(original, f.name) for f in fields(original) if f.init
    }
    values.update(
        output_limit=output_tokens,
        estimate_dollars=False,
        halt_on_billing_issue=True,
        request_timeout=request_timeout,
        parallel_tool_calls=parallel_tool_calls,
        max_tool_calls=max_tool_calls,
        tool_call_ids=kit_gateway_tool_call_ids(model_name),
    )
    return CampaignResponsesModel(**values)


def fresh_limits(
    num_requests: int = NUM_REQUESTS, dollar_allowance: float | None = None
) -> dict[str, float]:
    """The limits of one attempt: a number of requests and, if given, a
    dollar allowance."""
    limits: dict[str, float] = {dp.NUM_REQUESTS: float(num_requests)}
    if dollar_allowance is not None:
        limits[dp.DOLLAR_PRICE] = dollar_allowance
    return limits


def fresh_prompting(
    model_name: str,
    reasoning_effort: OmphalosReasoningEffort | None,
    snapshots: str,
    output_tokens: int = OUTPUT_TOKENS,
    request_timeout: float = 600,
    parallel_tool_calls: bool | None = None,
    max_tool_calls: int | None = None,
    busy_retries: int = 0,
) -> dp.PromptingPolicy:
    """How every fresh attempt asks the model: one request per query,
    under the campaign ledger, each settled response kept in `snapshots`.

    `busy_retries` repeats a request the provider refused as busy (a
    rate limit or a timeout), with waits of 5, 10, 20, ... seconds. Each
    try has its own receipt. It is for the models hosted at KIT, which
    are free and rate-limited; for a paid model it stays 0, because a
    request that timed out may have been charged.
    """
    model = fresh_model(
        model_name,
        reasoning_effort,
        output_tokens,
        request_timeout,
        parallel_tool_calls,
        max_tool_calls,
    )
    asked: md.LLM = (
        md.WithRetry(model, num_attempts=busy_retries, base_delay_seconds=5.0)
        if busy_retries > 0
        else model
    )
    normal = dp.few_shot(
        asked,
        max_requests=1,
        select_examples=_ace_examples(),
        tag_user_feedback_messages=True,
    )
    return recorded_prompt(normal, model, str(Path(snapshots)))


def fresh_policy[N: dp.Node](
    search: dp.SearchPolicy[N],
    model_name: str,
    reasoning_effort: OmphalosReasoningEffort | None,
    snapshots: str,
    num_requests: int = NUM_REQUESTS,
    dollar_allowance: float | None = None,
    output_tokens: int = OUTPUT_TOKENS,
    request_timeout: float = 600,
    parallel_tool_calls: bool | None = None,
    max_tool_calls: int | None = None,
    busy_retries: int = 0,
) -> dp.Policy[N, dp.PromptingPolicy]:
    """`search` under the limits, the ledger and the snapshots of every
    fresh attempt. The baseline's policy is this with depth-first
    search; a program variant (`experiments/fresh/programs.py`) passes
    its own search and nothing else, so its budget and its receipts are
    the baseline's.

    The attempt stops after `num_requests` requests and, if given, once
    `dollar_allowance` is spent. The allowance is a stopping threshold
    checked between requests, not a ceiling on the bill: the request
    that crosses it still runs.

    `snapshots` is the folder where each settled response is kept before
    Delphyne flushes its own cache, so that an interrupted attempt
    resumes from what was paid for (`runtime/replay_admission.py`).
    """
    limits = fresh_limits(num_requests, dollar_allowance)
    return (
        dp.with_budget(dp.BudgetLimit(limits))
        @ admission_observer(limits)
        @ (
            search
            & fresh_prompting(
                model_name,
                reasoning_effort,
                snapshots,
                output_tokens,
                request_timeout,
                parallel_tool_calls,
                max_tool_calls,
                busy_retries,
            )
        )
    )


@dp.ensure_compatible(fresh_solver)
def fresh_solver_policy(
    model_name: str,
    reasoning_effort: OmphalosReasoningEffort | None,
    snapshots: str,
    num_requests: int = NUM_REQUESTS,
    dollar_allowance: float | None = None,
    output_tokens: int = OUTPUT_TOKENS,
    request_timeout: float = 600,
    parallel_tool_calls: bool | None = None,
    max_tool_calls: int | None = None,
    busy_retries: int = 0,
) -> dp.Policy[dp.Branch | dp.Fail, dp.PromptingPolicy]:
    """The baseline's policy: depth-first search, one conversation
    (`fresh_policy`)."""
    return fresh_policy(
        dp.dfs(),
        model_name,
        reasoning_effort,
        snapshots,
        num_requests,
        dollar_allowance,
        output_tokens,
        request_timeout,
        parallel_tool_calls,
        max_tool_calls,
        busy_retries,
    )
