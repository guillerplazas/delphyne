"""
Example of a variant that changes what the model reads.

**Change.** In the history sent with each request, the text of every
tool result but the two most recent is replaced by one line. The
conversation the solver keeps is unchanged; only what is sent is.

**Why it has no replay.** From the first shortened result on, the model
reads something the baseline's model did not, so a recorded attempt no
longer says what it would have answered. Only a live comparison measures
this variant. `fires` still counts, on a recorded baseline attempt, how
many requests would have carried a shortened history: zero would mean
there is nothing to measure.

**Cost.** Shortening an old message changes the start of the history, so
the provider's cache is lost from that point on at each new shortening.
This is why the judge reads the cost with the cache
(`ladon/v3/tariff.py`) and not the tokens.
"""

# pyright: strict

from collections.abc import Sequence
from dataclasses import replace

import delphyne as dp

import tools.analysis.stop_rule_replay as sr
from experiments.fresh import solver as fs
from experiments.fresh.programs import Program
from runtime.model_registry import OmphalosReasoningEffort

KEPT = 2
"""Most recent tool results sent in full."""
OMITTED = "[Result omitted to keep the history short. Call the tool again if you need it.]"


def sent(prefix: dp.AnswerPrefix) -> dp.AnswerPrefix:
    """The history with every tool result but the last `KEPT` replaced
    by `OMITTED`."""
    results = [i for i, m in enumerate(prefix) if isinstance(m, dp.ToolResult)]
    old = set(results[:-KEPT]) if len(results) > KEPT else set[int]()
    return [
        replace(m, result=OMITTED)
        if i in old and isinstance(m, dp.ToolResult)
        else m
        for i, m in enumerate(prefix)
    ]


def fires(steps: Sequence[sr.Step]) -> int:
    """Requests of a baseline attempt that would have carried at least
    one shortened result: those issued after more than `KEPT` tool
    calls."""
    calls = 0
    count = 0
    for step in steps:
        count += calls > KEPT
        calls += step.tool_calls
    return count


@dp.strategy
def old_tool_results_solver(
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
            sent=sent,
        )
    )


def search() -> dp.SearchPolicy[dp.Branch | dp.Fail]:
    return dp.dfs()


@dp.ensure_compatible(old_tool_results_solver)
def old_tool_results_policy(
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
    name="old_tool_results",
    idea="example",
    summary=(
        "Sends every tool result but the two most recent as one line "
        "saying it was omitted."
    ),
    kind="conversation",
    strategy="old_tool_results_solver",
    policy="old_tool_results_policy",
    search=search,
    fires=fires,
)
