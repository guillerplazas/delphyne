"""
Example of a variant that only ends attempts earlier.

**Change.** Stop the attempt when the model has sent the same proof
twice in a row and the verifier rejected it both times.

**How it is built.** One function, `stop`, holds the rule. The exact
replay asks it with the requests of a recorded baseline attempt
(`PROGRAM.stop`). The live strategy asks it the same question before
each request, through `steps_of_prefix`, so there is no second copy of
the rule that could drift from the first.

**What it reads.** `proposal` and `verdict` only: these are the same
live and in the replay (`experiments/fresh/programs.py`,
`steps_of_prefix`).
"""

# pyright: strict

from collections.abc import Sequence

import delphyne as dp

import tools.analysis.stop_rule_replay as sr
from experiments.fresh import solver as fs
from experiments.fresh.programs import Program, steps_of_prefix
from runtime.model_registry import OmphalosReasoningEffort


def stop(steps: Sequence[sr.Step]) -> bool:
    """The last two proofs sent are the same and both were rejected."""
    sent = [s for s in steps if s.proposal]
    return (
        len(sent) >= 2
        and sent[-1].proposal == sent[-2].proposal
        and sent[-1].verdict == sent[-2].verdict == "rejected"
    )


def fires(steps: Sequence[sr.Step]) -> int:
    """1 if the rule would end this attempt before its last request."""
    return int(any(stop(steps[:i]) for i in range(len(steps))))


@dp.strategy
def resend_stop_solver(
    problem_file: str,
    theorem_name: str,
    assisted: bool = False,
    playbook: str = "",
    turn_budget: int = fs.NUM_REQUESTS,
) -> dp.Strategy[dp.Branch | dp.Fail, dp.PromptingPolicy, str]:
    return (
        yield from fs.solve(
            problem_file,
            theorem_name,
            assisted,
            playbook,
            turn_budget,
            halt=lambda prefix, _: stop(steps_of_prefix(prefix)),
        )
    )


def search() -> dp.SearchPolicy[dp.Branch | dp.Fail]:
    return dp.dfs()


@dp.ensure_compatible(resend_stop_solver)
def resend_stop_policy(
    model_name: str,
    reasoning_effort: OmphalosReasoningEffort | None,
    snapshots: str,
    num_requests: int = fs.NUM_REQUESTS,
    dollar_allowance: float | None = None,
    output_tokens: int = fs.OUTPUT_TOKENS,
    request_timeout: float = 600,
    parallel_tool_calls: bool | None = None,
    max_tool_calls: int | None = None,
    busy_retries: int = 0,
) -> dp.Policy[dp.Branch | dp.Fail, dp.PromptingPolicy]:
    return fs.fresh_policy(
        search(),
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


PROGRAM = Program(
    name="resend_stop",
    idea="example",
    summary=(
        "Ends the attempt when the same proof was sent twice in a row "
        "and rejected both times."
    ),
    kind="cut",
    strategy="resend_stop_solver",
    policy="resend_stop_policy",
    search=search,
    fires=fires,
    stop=stop,
)
