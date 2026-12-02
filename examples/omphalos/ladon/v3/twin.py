"""
The scripted twin run: a program variant beside the baseline, on the
same replies, without a model and without the prover.

Why it exists. In September a candidate checked the wrong field and its
guidance never reached the model; the screen measured nothing and nobody
saw it. A variant is one change. Where its mechanism does not act, it
must ask the model exactly what the baseline asks; where it acts, it
must ask something else or stop. Both can be checked for free, before
any request.

A *script* is a conversation fixed in advance: the model's replies in
order and the verifier's verdicts in order. `compare` runs the baseline
(`fresh_solver`) and the variant on it and returns the queries each
sent. A variant ships scripts of both kinds
(`ladon/v3/candidates/<name>/scripts.py`, `SCRIPTS`):

- `fires=False`: the two runs must be the same, query by query, with the
  same proofs checked and the same result;
- `fires=True`: the two runs must differ.

`check` returns what is wrong, as sentences; an empty list passes.

Limits. A script calls no tool but `ReadSkill`, whose text is replaced
by a fixed string: the prover is not started. This run shows that the
variant is the baseline where it should be, on the scripts written for
it. It does not show how often the mechanism acts on real attempts:
that is the firing count on recorded attempts (`ladon/v3/gate.py`).
"""

# pyright: strict

import importlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import patch

import delphyne as dp
from delphyne.stdlib.mock import fixed_oracle

import runtime.pytanque_utils as pt
import runtime.skills as sk
from experiments.fresh import programs, solver as fs
from experiments.fresh.panels import panel

REQUESTS = fs.NUM_REQUESTS


@dataclass(frozen=True)
class Script:
    name: str
    answers: tuple[dp.Answer, ...]
    """The model's replies, in order."""
    verdicts: tuple[pt.Feedback, ...]
    """The verifier's verdicts, in the order proofs are checked."""
    fires: bool
    """Whether the variant's mechanism acts in this conversation."""


@dataclass
class Trace:
    queries: list[Any] = field(default_factory=list[Any])
    """The queries sent to the model, in order."""
    checks: list[list[str]] = field(default_factory=list[list[str]])
    """The proofs given to the verifier, in order."""
    proofs: list[str] = field(default_factory=list[str])
    requests: int = 0


def reply(text: str, *calls: dp.ToolCall) -> dp.Answer:
    """A reply of the model: text and, optionally, tool calls."""
    return dp.Answer(None, text, tool_calls=tuple(calls))


def proof(body: str) -> str:
    """A reply's text that proposes `body` as the proof."""
    return f"Here is the proof.\n```rocq\n{body}\n```"


def _problem() -> tuple[str, str]:
    first = next(iter(panel("fit_design").values()))
    return first.file, first.name


def run(
    strategy: Any,
    search: dp.SearchPolicy[Any],
    script: Script,
    requests: int = REQUESTS,
) -> Trace:
    """`strategy` under `search` on the scripted conversation. A script
    that runs out of replies ends the attempt without a proof; one that
    runs out of verdicts is an error of the script."""
    trace = Trace()
    remaining = list(script.answers)
    file, theorem = _problem()

    def oracle(query: dp.AbstractQuery[Any]) -> Iterable[dp.Answer]:
        if not remaining:
            return
        trace.queries.append(query)
        yield remaining.pop(0)

    def check(
        file: str, theorem: str, tactics: list[str], **_: Any
    ) -> pt.Feedback:
        trace.checks.append(tactics)
        if len(trace.checks) > len(script.verdicts):
            raise ValueError(f"{script.name}: the script has too few verdicts")
        return script.verdicts[len(trace.checks) - 1]

    def read_skill(name: str) -> str:
        return "SKILL TEXT"

    env = dp.PolicyEnv(
        object_loader=dp.ObjectLoader.trivial(),
        prompt_dirs=(),
        demonstration_files=(),
        data_dirs=(),
    )
    with (
        patch.object(pt, "check", side_effect=check),
        patch.object(sk, "read_skill", read_skill),
    ):
        stream = strategy(
            file,
            theorem,
            assisted=False,
            playbook="",
            turn_budget=fs.NUM_REQUESTS,
        ).run_toplevel(env, search & fixed_oracle(oracle))
        values, spent = stream.collect(
            budget=dp.BudgetLimit({dp.NUM_REQUESTS: requests}), num_generated=1
        )
    trace.proofs = [v.tracked.value for v in values]
    trace.requests = int(spent[dp.NUM_REQUESTS])
    return trace


def compare(program: programs.Program, script: Script) -> tuple[Trace, Trace]:
    """The baseline's and the variant's run on `script`."""
    module = importlib.import_module(program.module)
    return (
        run(fs.fresh_solver, dp.dfs(), script),
        run(getattr(module, program.strategy), program.search(), script),
    )


def same(a: Trace, b: Trace) -> bool:
    return (
        a.queries == b.queries
        and a.checks == b.checks
        and a.proofs == b.proofs
        and a.requests == b.requests
    )


def scripts_of(program: programs.Program) -> Sequence[Script]:
    """The scripts a variant ships beside its program."""
    name = str(Path(program.module.replace(".", "/")).parent).replace("/", ".")
    module = importlib.import_module(f"{name}.scripts")
    found: Any = getattr(module, "SCRIPTS", None)
    if not isinstance(found, (list, tuple)) or not all(
        isinstance(s, Script)
        for s in found  # pyright: ignore[reportUnknownVariableType]
    ):
        raise ValueError(f"{name}.scripts defines no SCRIPTS")
    return tuple(found)  # pyright: ignore[reportUnknownArgumentType, reportUnknownVariableType]


def check(program: programs.Program, scripts: Sequence[Script]) -> list[str]:
    """What the twin run finds wrong with `program`; empty if nothing."""
    problems: list[str] = []
    if not any(s.fires for s in scripts):
        problems.append("No script in which the mechanism acts.")
    if not any(not s.fires for s in scripts):
        problems.append("No script in which the mechanism does not act.")
    for script in scripts:
        baseline, variant = compare(program, script)
        if script.fires and same(baseline, variant):
            problems.append(
                f"{script.name}: the mechanism should act, and the variant "
                "did exactly what the baseline does."
            )
        if not script.fires and not same(baseline, variant):
            first = next(
                (
                    i
                    for i, (x, y) in enumerate(
                        zip(baseline.queries, variant.queries)
                    )
                    if x != y
                ),
                min(len(baseline.queries), len(variant.queries)),
            )
            problems.append(
                f"{script.name}: the mechanism should not act, and the "
                f"variant departs from the baseline at request {first + 1}."
            )
    return problems
