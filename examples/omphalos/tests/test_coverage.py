"""Coverage mechanisms: offline streams and prompt isolation.

Runs inside the testX-free `make test` under the development-only guard,
so it never imports `obsolete.experiments.coverage_experiment` (which eagerly
loads every X partition). The live demonstration check, which reads the
mixed-scope 2026-09-11 coverage bank, lives in `test_coverage_final.py`.
"""

from dataclasses import replace
from typing import Any
from unittest.mock import patch

import delphyne as dp
from delphyne.stdlib.mock import fixed_oracle
from delphyne.stdlib.models import LLMRequest
from delphyne.stdlib.openai_api import translate_chat_for_responses
from delphyne.stdlib.policies import prompting_policy
from delphyne.stdlib.queries import create_prompt
from delphyne.stdlib.streams import SpendingDeclined, spend_on
import pytest

import ace.ace_grounded as ag
import prove_coverage as pc
import prove_grounded as pg
import runtime.pytanque_utils as pt
from runtime.paths import OMPHALOS_ROOT as ROOT
from runtime.tool_budget import ToolLimits
import experiments.common.miniF2F_bench as mf


def original() -> ag.Checked:
    return ag.Checked(
        pt.Feedback(
            False,
            failing_tactic="fail.",
            error_message="failed",
            proof_so_far=["intros."],
            remaining_goals=["H : True |- True"],
        ),
        "rejected",
        0.1,
        1,
        "failed at True",
    )


def context() -> dp.ExecutionContext:
    """`obsolete.experiments.coverage_experiment.context()` for the plain arm."""
    ctx = dp.workspace_execution_context(ROOT)
    return replace(ctx, modules=(*ctx.modules, "prove_coverage"))


def trainx() -> dict[str, tuple[str, str]]:
    """trainX only: read lazily, never through the eager X loader."""
    return dict(mf.load_partition("benchmarks/trainX.txt"))


def env() -> dp.PolicyEnv:
    return context().policy_env()


def test_usable_requires_checked_complete_scope() -> None:
    o = original()
    assert not pc.usable(o, replace(o, outcome="unknown"))
    assert not pc.usable(o, replace(o, outcome="resource_exhausted"))
    assert not pc.usable(o, replace(o, outcome="incomplete"))
    changed = replace(
        o,
        outcome="incomplete",
        feedback=replace(
            o.feedback,
            failing_tactic="Qed.",
            proof_so_far=["intros.", "idtac."],
        ),
    )
    assert pc.usable(o, changed)
    assert not changed.feedback.success
    assert not pc.usable(changed, changed)


@pytest.mark.parametrize(
    "cap,price,expected",
    [
        (0, 0.01, 0),
        (0.011, 0.01, 1),
        (0.021, 0.01, 2),
        (0.025, 0.01, 2),
        (0.025, 0.001, 6),
    ],
)
def test_nested_budget_and_nofail(
    cap: float, price: float, expected: int
) -> None:
    calls: list[str] = []

    @prompting_policy
    def paid[T](
        query: dp.AttachedQuery[T], env: dp.PolicyEnv
    ) -> dp.StreamGen[T]:
        def invoke() -> tuple[bool, dp.Budget]:
            assert isinstance(query.query, pc.ExploreProof)
            calls.append(query.query.mode)
            return True, dp.Budget({"price": price, "num_requests": 1})

        decision = yield from spend_on(
            invoke, dp.Budget({"price": price, "num_requests": 1})
        )
        if not isinstance(decision, SpendingDeclined):
            parsed = query.parse_answer(
                dp.Answer(
                    None, dp.Structured({"mode": "suffix", "script": "fail."})
                )
            )
            assert not isinstance(parsed, dp.ParseError)
            yield dp.Solution(parsed)

    @dp.strategy
    def wrapper() -> dp.Strategy[dp.Branch, dp.PromptingPolicy, Any]:
        return (
            yield from dp.branch(
                pc.exploration_space(
                    "miniF2F/valid/mathd_algebra/mathd_algebra_190.v",
                    "mathd_algebra_190",
                    original(),
                    "",
                    ToolLimits(seconds=1),
                )
            )
        )

    # A real training file makes query parsing independent of path guesses.
    file = next(iter(trainx().values()))[0]

    def rejected(*args: Any, **kwargs: Any) -> ag.Checked:
        return original()

    with (
        patch.object(pt, "parse_problem", return_value=pt.parse_problem(file)),
        patch.object(ag, "checked_proof", new=rejected),
    ):
        values, spent = (
            wrapper()
            .run_toplevel(env(), pg.grounded_search() & paid())
            .collect(
                budget=dp.BudgetLimit(
                    {"price": cap, "num_requests": 64, "rocq_seconds": 300}
                )
            )
        )
    assert len(values) == 1 and values[0].tracked.value is None
    assert len(calls) == expected
    assert spent["num_requests"] == expected
    assert abs(spent["price"] - expected * price) < 1e-10
    if expected == 6:
        assert calls == ["suffix"] * 3 + ["replace"] * 3


def test_exploration_response_rendering() -> None:
    spec = pt.parse_problem(next(iter(trainx().values()))[0], True)
    for mode in ("suffix", "replace"):
        q = pc.ExploreProof(
            spec,
            {},
            mode=mode,
            verified_prefix="intros.",
            decision="failed state",
        )
        chat = create_prompt(
            q, (), {}, None, env().templates, tag_user_feedback_messages=True
        )
        translate_chat_for_responses(
            LLMRequest(chat=chat, options={}), None, True
        )
        parsed = q.parse_answer(
            dp.Answer(None, dp.Structured({"mode": mode, "script": "lia."}))
        )
        assert not isinstance(parsed, dp.ParseError)


def test_disabled_strategy_query_parity() -> None:
    theorem, (file, _) = next(iter(trainx().items()))
    seen: list[dict[str, Any]] = []
    from dataclasses import asdict

    def oracle(q: dp.AbstractQuery[Any]) -> list[dp.Answer]:
        assert isinstance(q, pg.ProposeProofScriptGrounded)
        seen.append(asdict(q))
        return [dp.Answer(None, "```rocq\nintros.\n```")]

    success = ag.Checked(
        pt.Feedback(True, proof_so_far=["intros."]),
        "accepted",
        0.01,
        1,
        "done",
    )

    def accepted(*args: Any, **kwargs: Any) -> ag.Checked:
        return success

    with patch.object(ag, "checked_proof", new=accepted):
        variants: list[dict[str, Any]] = [{}, {"bounded_exploration": False}]
        for kwargs in variants:
            pg.prove_theorem_grounded(
                file, theorem, admission=False, restart=False, **kwargs
            ).run_toplevel(
                env(), pg.grounded_search() & fixed_oracle(oracle)
            ).collect()
    assert seen[0] == seen[1]


def test_stall_exploration_reenters_main_with_valid_feedback() -> None:
    theorem, (file, _) = next(iter(trainx().items()))
    modes: list[str] = []
    calls: list[list[str]] = []
    o = original()
    changed = replace(
        o,
        outcome="incomplete",
        feedback=replace(
            o.feedback,
            failing_tactic="Qed.",
            proof_so_far=["intros.", "idtac."],
        ),
    )

    def check(
        file: str,
        theorem: str,
        tactics: list[str],
        limits: ToolLimits,
        assisted: bool = True,
    ) -> ag.Checked:
        calls.append(tactics)
        if not assisted:
            return changed
        if len(calls) > 5:
            return ag.Checked(
                pt.Feedback(True, proof_so_far=["intros.", "exact I."]),
                "accepted",
                0.1,
                1,
                "done",
            )
        return o

    def oracle(q: dp.AbstractQuery[Any]) -> list[dp.Answer]:
        chat = create_prompt(
            q, (), {}, None, env().templates, tag_user_feedback_messages=True
        )
        translate_chat_for_responses(
            LLMRequest(chat=chat, options={}), None, True
        )
        if isinstance(q, pc.ExploreProof):
            modes.append(q.mode)
            return [
                dp.Answer(
                    None, dp.Structured(dict(mode=q.mode, script="idtac."))
                )
            ]
        return [dp.Answer(None, "```rocq\nintros.\n```")]

    with patch.object(ag, "checked_proof", new=check):
        values, _ = (
            pg.prove_theorem_grounded(
                file,
                theorem,
                admission=False,
                restart=False,
                bounded_exploration=True,
            )
            .run_toplevel(env(), pg.grounded_search() & fixed_oracle(oracle))
            .collect(budget=dp.BudgetLimit({"rocq_seconds": 300}))
        )
    assert values and modes == ["suffix"]
    assert len(calls) == 7
