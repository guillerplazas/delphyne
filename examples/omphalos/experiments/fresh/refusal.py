"""
A cell that cannot be set up, recorded as a failed cell.

Delphyne's launcher builds a cell's arguments in the worker **before**
the block that catches the run's exceptions
(`src/delphyne/stdlib/experiments/experiment_launcher.py`,
`_run_config`). An exception raised there, a daily quota that is
reached, a frozen playbook that changed, leaves no `exception.txt`, and a
helper thread of the worker waits for ever for the message that the end
of the run would have sent: the launch never ends. On 2026-11-26 the
first real quota stop held a batch for two hours that way.

So `Job.instantiate` (`experiments/fresh/campaign.py`) never raises. When
the arguments cannot be built it returns the arguments of this module's
strategy and policy, and the policy raises inside the run, where the
launcher records it: the cell gets an `exception.txt` that holds the
original error, and the launch goes on. A cell stopped by its quota is
then found by `campaign.deferred`.

No model call and no prover call.
"""

# pyright: strict

import delphyne as dp


class CellRefused(RuntimeError):
    """The cell's arguments could not be built; the text is the original
    error with its traceback."""


@dp.strategy
def no_attempt() -> dp.Strategy[dp.Fail, object, None]:
    """Stands in for the solver in a refused cell. It is never run:
    `refuse` raises before any search starts."""
    yield from dp.fail("refused", message="The cell was refused.")


def refuse(reason: str) -> dp.Policy[dp.Fail, object]:
    """Raises `CellRefused` with the reason the cell could not be set
    up."""
    raise CellRefused(reason)


def arguments(reason: str) -> dp.RunStrategyArgs:
    """The run arguments of a refused cell."""
    return dp.RunStrategyArgs(
        strategy=no_attempt.__name__,
        args={},
        policy=refuse.__name__,
        policy_args={"reason": reason},
        budget={},
    )
