"""Live coverage demonstrations: part of `make test-final` only.

`obsolete.experiments.coverage_experiment` eagerly loads every X partition,
testX included, and the 2026-09-11 demonstration bank is a mixed-scope
artifact. Both stay closed until Guille opens testX for the final
experiments, so this check never runs in the routine `make test`.
"""

import json

from delphyne.stdlib.execution_contexts import load_execution_context
import pytest

import prove_coverage as pc
import prove_grounded as pg
from runtime.paths import OMPHALOS_ROOT as ROOT
from obsolete.experiments.coverage_experiment import context, DEMOS, BANK


def test_live_demo_navigation_and_family_exclusion() -> None:
    if not (ROOT / DEMOS).exists():
        pytest.skip("demonstrations not built yet")
    from delphyne.scripts.demonstrations import check_demo_file

    for demo in (DEMOS, "demos/exploration.demo.yaml"):
        result = check_demo_file(ROOT / demo, context("D"), ROOT)
        assert not result.errors, result.errors
    bank = json.loads((ROOT / BANK).read_text())
    policy = pc.coverage_examples(BANK)
    e = context("D").policy_env()
    for row in bank["examples"]:
        for example in e.examples.examples_for(row["query"]):
            q = example.query
            assert isinstance(q, pg.ProposeProofScriptGrounded)
            chosen = policy(e, q)
            assert all(
                pc.family(x.query.spec.theorem_name, bank["families"])
                != pc.family(q.spec.theorem_name, bank["families"])
                for x in chosen
                if isinstance(x.query, pg.ProposeProofScriptGrounded)
            )
    base = load_execution_context(ROOT).policy_env()
    assert not base.examples.examples_for("ChooseProofBridge")
    assert not base.examples.examples_for("ChooseProofStructure")
