"""
Tests for the experiment-proposal evidence pack (pure Python: no LLM, no
Rocq): the pooled noise estimate on hand-built panels and against the
hand check on the recorded audit cells, the stop-rule replay semantics
on synthetic attempts and a synthetic cache, the classification of
unknown names on a hand-built reference, and the shape of the rule audit
and budget. Part of `make test-unit`.
"""

# pyright: strict

import csv
import io
import json
import math
import tempfile
from pathlib import Path

import pytest
import yaml

import runtime.pytanque_utils as pt
import runtime.stall as stall
import tools.analysis.arm_names as an
import tools.analysis.audit_cells as ac
import tools.analysis.family_coverage as fc
import tools.analysis.name_origin as no
import tools.analysis.noise_floor as nf
import tools.analysis.rule_use as ru
import tools.analysis.savings as sv
import tools.analysis.stop_rule_replay as sr
import tools.analysis.trace_facts as tf
import tools.reports.experiment_proposal as ep

recorded = pytest.mark.skipif(
    not nf.CELLS.exists(), reason="audit cell export not in this tree"
)


def _panel(pairs: list[tuple[bool, bool]]) -> nf.Panel:
    return {
        f"p{i}": (nf.Draw(a, 0.01), nf.Draw(b, 0.03))
        for i, (a, b) in enumerate(pairs)
    }


def test_pooled_variance() -> None:
    # Two arms of four problems; three of the eight pairs disagree.
    panels = {
        ("validation", "X"): _panel([(True, True), (True, False)] * 2),
        ("validation", "Y"): _panel([(False, False)] * 3 + [(False, True)]),
    }
    result = nf.analyse(panels, contrasts=[("validation", "X", "Y")])
    assert result["draw_pairs"] == 8
    assert result["solved_variance"] == round(3 / 16, 5)
    # Every pair of costs differs by 0.02: variance 0.02^2 / 2.
    assert result["cost_sd_per_attempt"] == round(0.02 / math.sqrt(2), 5)
    assert result["mean_cost_per_attempt"] == 0.02
    row = result["contrasts"][0]
    assert row["proofs"] == "6 vs 1" and row["proof_difference"] == 5
    assert row["cost_change"] == 0.0 and not row["cost_outside_band"]


def test_difference_sd_scales() -> None:
    base = nf.coverage_sd(0.04, 40, 2)
    assert base == pytest.approx(math.sqrt(0.001))  # pyright: ignore[reportUnknownMemberType]
    assert nf.coverage_sd(0.04, 160, 2) == pytest.approx(base / 2)  # pyright: ignore[reportUnknownMemberType]
    assert nf.cost_sd(0.0004, 0.02, 40, 2) == pytest.approx(  # pyright: ignore[reportUnknownMemberType]
        math.sqrt(0.00001) / 0.02
    )


@recorded
def test_recorded_panels_match_hand_check() -> None:
    result = nf.analyse(nf.load_panels())
    # All 19 frozen panels of the audit, three of them (B1, B2 and P1 on
    # trainX) absent from the October brief's export.
    assert result["panels"] == 19 and result["problems_per_panel"] == 40
    # 61 disagreeing pairs of 760; squared panel differences sum to 63.
    assert result["solved_variance"] == round(61 / 1520, 5)
    assert result["solved_variance_from_panel_totals"] == round(63 / 1520, 5)
    assert 3.9 < result["band90"]["proofs"] < 4.3
    by_name = {
        (c["stage"], c["treatment"], c["control"]): c
        for c in result["contrasts"]
    }
    assert by_name[("validation", "A0", "B0")]["proofs_outside_band"]
    assert not by_name[("validation", "O1", "A0")]["proofs_outside_band"]
    assert not by_name[("validation", "O1", "A0")]["cost_outside_band"]


def _step(
    price: float, verdict: str = "none", inp: int = 1000, idx: int = 0
) -> sr.Step:
    view = (
        stall.VerdictView("ring-failure", 1, "g", idx, idx)
        if verdict == "rejected"
        else None
    )
    return sr.Step(price, inp, 10, verdict, view)


def _attempt(steps: list[sr.Step], solved: bool, stage: str) -> sr.Attempt:
    return sr.Attempt("c", stage, "A0", "t", 0, tuple(steps), solved)


def test_replay_semantics() -> None:
    won = _attempt(
        [_step(0.02), _step(0.02, "rejected"), _step(0.02, "accepted")],
        True,
        "train",
    )
    assert sr.replay(won, sr.never()) == sr.Outcome(
        pytest.approx(0.06),  # pyright: ignore[reportUnknownMemberType, reportArgumentType]
        True,
        3,
    )
    # The request that crosses the allowance is still paid for.
    crossed = sr.replay(won, sr.allowance(0.03))
    assert crossed.requests == 2 and not crossed.solved
    assert crossed.cost == pytest.approx(0.04)  # pyright: ignore[reportUnknownMemberType]
    assert sr.replay(won, sr.allowance(0.05)).solved
    assert sr.replay(won, sr.request_cap(2)).requests == 2
    assert sr.replay(won, sr.request_cap(3)).solved
    flood = _attempt(
        [_step(0.01), _step(0.05, inp=90_000), _step(0.2)], False, "train"
    )
    guarded = sr.replay(flood, sr.input_guard(50_000))
    assert guarded.requests == 2
    assert guarded.cost == pytest.approx(0.06)  # pyright: ignore[reportUnknownMemberType]
    stuck = _attempt([_step(0.01, "rejected")] * 6, False, "train")
    # noadvance: the first rejection sets the best index, the next three
    # do not exceed it, so the search stops after four proposals.
    assert sr.replay(stuck, sr.stall("noadvance", 3)).requests == 4


def test_selection_keeps_proofs() -> None:
    cheap = _attempt([_step(0.01), _step(0.01, "accepted")], True, "train")
    late = _attempt(
        [_step(0.01)] * 9 + [_step(0.01, "accepted")], True, "train"
    )
    lost = _attempt([_step(0.01)] * 20, False, "train")
    attempts = [cheap] * 60 + [late] + [lost] * 5
    # A cap of 1 loses every proof. A cap of 4 loses only the late one
    # (1 of 61, inside the 2% allowance) and is cheaper than a cap of 12.
    rule = sr.select(attempts, [sr.request_cap(n) for n in (1, 4, 12)])
    assert rule is not None and rule.name == "4 requests"
    assert sr.score(attempts, rule).lost == 1
    assert sr.select([cheap], [sr.request_cap(1), sr.request_cap(2)]) is None


def test_steps_of_cache() -> None:
    def billed(price: float, tokens: int) -> dict[str, object]:
        return dict(
            input=dict(request=dict(chat=[dict(role="user", content="x")])),
            output=dict(
                outputs=[dict(content="```rocq\nlia.\n```")],
                budget=dict(
                    values=dict(
                        price=price, input_tokens=tokens, output_tokens=5
                    )
                ),
            ),
        )

    def check(content: str) -> dict[str, object]:
        return dict(
            input=dict(
                request=dict(
                    chat=[dict(role="user", content="fun: checked\nargs: {}")]
                )
            ),
            output=dict(outputs=[dict(content=content)]),
        )

    entries = [
        billed(0.01, 100),
        dict(
            input=dict(
                request=dict(
                    chat=[dict(role="user", content="fun: query\nargs: {}")]
                )
            ),
            output=dict(outputs=[dict(content="Nat.add_comm")]),
        ),
        billed(0.02, 200),
        check(
            "success: false\nfailing_index: 0\nfailing_tactic: lia.\n"
            "error_message: boom\nremaining_goals: ['|- True']\n"
        ),
        billed(0.03, 300),
        check("success: true\n"),
    ]
    with tempfile.TemporaryDirectory() as directory:
        cache = Path(directory) / "cache.yaml"
        cache.write_text(yaml.safe_dump(entries))
        steps = sr.steps_of_cache(cache)
    assert [s.verdict for s in steps] == ["none", "rejected", "accepted"]
    assert [s.price for s in steps] == [0.01, 0.02, 0.03]
    assert steps[1].view is not None and steps[1].view.n_goals == 1
    assert steps[2].view is None and steps[2].input_tokens == 300


def test_trace_derived_rules() -> None:
    def proposal(text: str, crashed: bool = False) -> sr.Step:
        return sr.Step(0.01, 1000, 10, "rejected", None, text, 0, crashed)

    tool = sr.Step(0.01, 1000, 10, "none", None, "", 2)
    same = _attempt(
        [proposal("lia."), tool, proposal("lia."), proposal("lia.")] * 2,
        False,
        "train",
    )
    # Tool rounds do not break a run of identical proofs.
    assert sr.replay(same, sr.repeat_guard(3)).requests == 4
    quit_ = _attempt(
        [proposal("nia."), proposal("admit."), proposal("nia.")],
        False,
        "train",
    )
    assert sr.replay(quit_, sr.give_up_guard(1)).requests == 2
    assert sr.replay(quit_, sr.give_up_guard(2)).requests == 3
    crash = _attempt(
        [proposal("a.", True), proposal("b.", True), proposal("c.")],
        False,
        "train",
    )
    assert sr.replay(crash, sr.crash_guard(2)).requests == 2
    both = sr.any_of(sr.repeat_guard(3), sr.give_up_guard(1))
    assert sr.replay(quit_, both).requests == 2
    assert (
        sr.proposal_of("text\n```rocq\nintros.\n  lia.\n```\n")
        == "intros. lia."
    )
    assert sr.proposal_of("no code") == ""


def test_trace_facts_counts() -> None:
    lean = sr.Step(0.01, 1000, 10, "rejected", None, "norm_num.", 0)
    again = sr.Step(0.01, 1000, 10, "rejected", None, "norm_num.", 0)
    dropped = sr.Step(0.01, 60_000, 10, "none", None, "lia.", 1)
    won = sr.Step(0.01, 1000, 10, "accepted", None, "lia.", 0)
    attempts = [
        _attempt([lean, again, dropped], False, "validation"),
        _attempt([won], True, "validation"),
    ]
    f = tf.facts(attempts)
    assert f["solved"] == 1 and f["proposals"] == 4
    assert f["repeated_share"] == 0.25
    assert f["repeated_share_in_failed"] == round(1 / 3, 3)
    assert f["unchecked_proofs"] == 1
    assert f["attempts_with_missing_tactics"] == 1
    assert f["first_proposals_with_missing_tactics"] == 1
    assert f["first_proposals_accepted"] == 1
    assert f["attempts_with_large_input"] == 1
    assert f["solved_within"][0]["2"] == 1
    assert f["input_by_request"][0] == dict(
        request=1, attempts=2, median_input_tokens=1000
    )
    assert f["proofs_finished_by_checker"] == 0


def test_checker_completion_and_reset_trigger() -> None:
    finished = pt.Feedback(
        success=True,
        proof_so_far=["intros.", "split.", "2: lia.", "1: easy."],
        finished=True,
        auto_finished=True,
    )
    # Appended last goal first; reported in goal order.
    assert sr.closers_of(finished) == ("easy.", "lia.")
    single = pt.Feedback(
        success=True, proof_so_far=["intros.", "nra."], auto_finished=True
    )
    assert sr.closers_of(single) == ("nra.",)
    assert (
        sr.closers_of(pt.Feedback(success=True, proof_so_far=["lia."])) == ()
    )

    small = sr.Step(0.01, 5_000, 10, "rejected", None, "a.", 0)
    hint = sr.Step(0.01, 5_000, 10, "rejected", None, "b.", 0, hinted=True)
    big = sr.Step(0.02, 12_000, 10, "rejected", None, "c.", 0)
    by_checker = sr.Step(
        0.01, 5_000, 10, "accepted", None, "d.", 0, closers=("lia.", "lia.")
    )
    by_model = sr.Step(0.01, 5_000, 10, "accepted", None, "e.", 0)
    attempts = [
        _attempt([small] * 7 + [big, big], False, "validation"),
        _attempt([big, small], False, "validation"),
        _attempt([small, by_checker], True, "validation"),
        _attempt([hint, by_model], True, "validation"),
    ]
    f = tf.facts(attempts)
    assert f["proofs_finished_by_checker"] == 1
    assert f["proofs_written_after_hint"] == 1
    assert f["closing_tactics"] == {"lia.": 1}
    # Only the long attempt reaches request 8 with a request of 10k tokens;
    # the reset would fire there, with two of its nine requests still to pay.
    trigger = tf.reset_trigger(attempts, 10_000)
    assert (trigger["failed_attempts"], trigger["solved_attempts"]) == (1, 0)
    assert trigger["median_request"] == 8
    spent = sum(a.cost for a in attempts)
    assert trigger["spend_after_share"] == round(0.04 / spent, 3)


def test_savings_against_the_baseline() -> None:
    def panel(outcomes: list[tuple[bool, float]]) -> nf.Panel:
        return {
            f"p{i}": (nf.Draw(solved, cost), nf.Draw(solved, cost))
            for i, (solved, cost) in enumerate(outcomes)
        }

    panels = {
        (stage, arm): panel(outcomes)
        for stage in sv.STAGES
        for arm, outcomes in (
            ("B0", [(True, 0.01), (False, 0.04)]),
            ("A0", [(True, 0.01), (True, 0.02)]),
        )
    }
    assert sv.cell(panels[("train", "B0")]) == dict(
        attempts=4,
        cost=0.1,
        proofs=2,
        failed_cost_share=0.8,
        cost_per_proof=0.05,
    )
    stops = dict(
        A0=dict(
            recorded=dict(validation=dict(proofs=4)),
            selected=[
                dict(family="input", rule="x"),
                dict(
                    family=sv.COMBINED,
                    rule="stop",
                    train_saving=0.2,
                    validation_saving=0.25,
                    validation=dict(proofs=4),
                ),
            ],
        )
    )
    economics = dict(
        amortization={
            "validation/O1": dict(
                baseline="A0",
                preparation_cost=23.46,
                inference_saving_per_problem=0.001,
                break_even_problems=23551,
            )
        }
    )
    band = dict(proofs=1.5, cost_relative=0.3, attempts_per_arm=4)
    result = sv.analyse(panels, band, stops, economics)
    row = next(
        c
        for c in result["comparisons"]
        if (c["stage"], c["configuration"]) == ("validation", "A0")
    )
    # Completion: 0.06 against 0.10, two more proofs.
    assert row["cost_change"] == -0.4 and row["cost_outside_band"]
    assert row["proof_change"] == 2 and row["proofs_outside_band"]
    assert result["stop_rules"][0]["validation_saving"] == 0.25
    text = sv.render(result)
    # One theorem differs in proofs and in cost: no test can support it.
    assert (row["cost_p"], row["proofs_p"]) == (1.0, 1.0)
    assert (
        "| A0 | 0.06 | -40.0% (outside) | 1.000 | 4 | +2 (outside) | 1.000 |"
        in text
    )
    assert "| validationX | O1 | A0 | 23.46 | +0.00100 | 23551 |" in text


def test_allowances_by_replay() -> None:
    cheap = sr.Step(0.02, 1000, 10, "accepted", None, "lia.", 0)
    dear = sr.Step(0.04, 1000, 10, "rejected", None, "nia.", 0)

    def run(arm: str, steps: list[sr.Step], solved: bool) -> sr.Attempt:
        return sr.Attempt("c", "validation", arm, "p", 0, tuple(steps), solved)

    rows = sv.allowances(
        dict(
            B0=[run("B0", [dear, dear, dear, cheap], True)],
            A0=[run("A0", [dear, cheap], True)],
        )
    )
    cell = {(r["configuration"], r["allowance"]): r for r in rows}
    # The baseline spends 0.14; at 0.05 it stops after two requests, unsolved.
    assert (cell[("B0", 0.05)]["cost"], cell[("B0", 0.05)]["proofs"]) == (
        0.08,
        0,
    )
    assert cell[("A0", 0.05)]["proofs"] == 1
    lower = cell[("A0", 0.05)]
    assert lower["against_baseline_full"]["cost_change"] == round(
        0.06 / 0.14 - 1, 4
    )
    assert lower["against_baseline_same"]["cost_change"] == -0.25
    assert lower["against_baseline_same"]["proof_change"] == 1


@recorded
def test_audit_basis() -> None:
    rows = ac.paid_rows()
    assert len(rows) == 19 * 80
    assert ac.inexact_panels() == {("train", "B1")}
    panels = nf.load_panels()
    # Panel totals as the audit states them (budget_replay_results.json).
    stated = {
        ("train", "B1"): 65,
        ("train", "B2"): 66,
        ("train", "P1"): 59,
        ("validation", "B0"): 49,
        ("validation", "A0"): 56,
        ("validation", "O1"): 56,
    }
    for key, proofs in stated.items():
        assert sv.cell(panels[key])["proofs"] == proofs
    # The paired test reproduces the audit's published cost p-values
    # (writing_brief_v2/sources.md: 0.690446, 0.069039, 0.838243).
    for arm, published in (("A0", 0.690), ("B1", 0.069), ("B2", 0.838)):
        got = sv.tests(
            panels[("validation", arm)], panels[("validation", "B0")]
        )
        assert abs(got["cost_p"] - published) < 0.01
    # The October headline, to the cent, in the generated table: O1 at
    # $0.05 against B0 at $0.10; and the same at an equal allowance.
    saved = json.loads((ep.OUT / "savings.json").read_text())
    cells = {
        (r["stage"], r["configuration"], r["allowance"]): r
        for r in saved["allowances"]
    }
    headline = cells[("validation", "O1", 0.05)]
    assert (headline["proofs"], round(headline["cost"], 3)) == (55, 1.479)
    assert headline["against_baseline_full"]["cost_change"] == -0.206
    assert headline["against_baseline_same"]["cost_change"] == -0.0583
    assert cells[("validation", "B0", 0.05)]["proofs"] == 48
    train = cells[("train", "O1", 0.05)]
    assert train["against_baseline_full"]["cost_change"] == -0.2733


def test_names_and_parents() -> None:
    assert an.name("B0") == "baseline agent"
    assert "baseline" not in an.name("A0")
    assert an.lineage("O1") == ["B0", "A0", "O1"]
    assert an.lineage("B2") == ["B0", "B2"]
    assert all(an.lineage(code)[0] == an.BASELINE for code in an.ARMS)
    assert an.legend(["B0", "A0"]).startswith("B0: baseline agent. A0: ")


def test_modification_against_parent() -> None:
    quick = sr.Step(0.01, 1000, 10, "accepted", None, "lia.", 0)
    slow = sr.Step(0.01, 1000, 10, "rejected", None, "nia.", 0)

    def run(arm: str, steps: list[sr.Step]) -> sr.Attempt:
        return sr.Attempt("c", "validation", arm, "p", 0, tuple(steps), True)

    result = tf.analyse(
        {"B0": [run("B0", [slow, quick])], "A0": [run("A0", [quick])]}
    )
    pair = result["against_parent"]
    assert [(j["configuration"], j["parent"]) for j in pair] == [("A0", "B0")]
    assert (pair[0]["fewer_requests"], pair[0]["requests_parent"]) == (1, 2)
    assert "train" not in result["configurations"]["A0"]
    assert "agent with automatic completion" in tf.render(result)


def test_automatic_signatures() -> None:
    text = (
        "WHEN `m mod m` appears, DO rewrite with `Nat.mod_same m`, then "
        "`reflexivity.`; open `R_scope`; try `field_simplify_eq; nra.`"
    )
    assert ru.automatic_signatures(text) == (
        "Nat.mod_same",
        "field_simplify_eq",
    )
    rules = [
        dict(id="rocq-00001", content=text),
        dict(id="rocq-00002", content="plain"),
    ]
    assert ru.automatic(rules) == {1: ("Nat.mod_same", "field_simplify_eq")}


def test_families() -> None:
    text = (
        "(* informal: uses sin and prime *)\nRequire Import Reals.\n"
        "Theorem t (r : R) : Int_part r = 3%Z -> INR 2 <= sqrt r.\n"
    )
    assert fc.families_of(text) == [
        "floor",
        "square roots",
        "real-integer casts",
    ]
    statements = {
        "train": {"a": "Theorem a : prime 7.", "b": "Theorem b : sqrt 4 = 2."},
        "validation": {
            "c": "Theorem c : prime 11.",
            "d": "Theorem d : 1 = 1.",
        },
        "pool": {"e": "Theorem e : prime 13."},
    }
    solved = {
        "B0": {"train": {"a": 1, "b": 2}, "validation": {"c": 0, "d": 2}},
        "A0": {"train": {"a": 0, "b": 2}, "validation": {"c": 1, "d": 2}},
    }
    result = fc.analyse(statements, solved)
    primes = next(r for r in result["families"] if r["family"] == "primes")
    assert (primes["train"], primes["pool"]) == (1, 1)
    assert primes["train_solved"] == {"B0": 1, "A0": 0}
    # Failures and siblings are those of the agent the books were added to.
    assert result["subject"] == "A0"
    failure = result["validation_failures"][0]
    assert failure["theorem"] == "c"
    assert failure["solved_of_2"] == {"B0": 0, "A0": 1}
    assert failure["solved_training_siblings"] == {"primes": 0}
    assert "solved by B0 / A0" in fc.render(result)


@recorded
def _entry(
    tactic: bool = False,
    declaration: bool = False,
    variant: str | None = None,
    rocq: str | None = None,
) -> dict[str, object]:
    return dict(
        lean_tactic=tactic,
        lean_declaration=declaration,
        lean_variant=variant,
        rocq=rocq,
    )


def test_name_origin_classes() -> None:
    assert no.names_in(
        "(-32003, 'Coq: The reference Nat.cast_succ was not found in the "
        "current\n  environment.') The variable sq_nonneg was not found"
    ) == ["Nat.cast_succ", "sq_nonneg"]
    assert no.lean_variants("Rdiv_pos") == ["Real.Rdiv_pos", "div_pos"]
    assert no.lean_variants("Z.even_iff")[-1] == "Int.even_iff"
    assert no.origin("norm_num", _entry(tactic=True)) == no.LEAN_TACTIC
    assert no.origin("sq_nonneg", _entry(declaration=True)) == no.LEAN_ONLY
    assert (
        no.origin("le_trans", _entry(declaration=True, rocq="Constant X"))
        == no.BOTH
    )
    assert no.origin("le_dec", _entry(rocq="Constant X")) == no.ROCQ_ONLY
    assert no.origin("Rdiv_pos", _entry(variant="div_pos")) == no.DRESSED
    assert no.origin("INR_S", _entry()) == no.NEITHER
    # A hypothesis or variable out of scope is not a library guess.
    assert no.origin("Hbounds", _entry()) == no.LOCAL_NAME
    assert no.origin("k'", _entry()) == no.LOCAL_NAME


def test_name_origin_counts() -> None:
    def seen(arm: str, theorem: str, name: str, solved: bool = False):
        return no.Occurrence(
            arm, "validation", theorem, 0, solved, "proof", name
        )

    reference = dict(
        lean="lean",
        mathlib="commit",
        lean_declarations=2,
        rocq="rocq",
        rocq_libraries=["Stdlib"],
        rocq_files_loaded=1,
        names=dict(
            norm_num=_entry(tactic=True),
            sq_nonneg=_entry(declaration=True),
            INR_S=_entry(),
        ),
    )
    occurrences = [
        seen("A0", "p1", "norm_num"),
        seen("A0", "p1", "sq_nonneg"),
        seen("A0", "p2", "norm_num", solved=True),
        seen("A0", "p3", "INR_S"),
        seen("O1", "p2", "norm_num", solved=True),
        seen("O1", "p3", "INR_S"),
        seen("O1", "p3", "INR_S"),
    ]
    attempts = {
        arm: dict(
            failed=dict(attempts=2, requests=40),
            solved=dict(attempts=1, requests=5),
        )
        for arm in no.ARMS
    }
    result = no.analyse(occurrences, attempts, reference)
    assert result["distinct_names"] == 3
    assert result["names_by_origin"][no.LEAN_TACTIC] == 1
    failed = next(
        c
        for c in result["by_outcome"]
        if (c["arm"], c["outcome"]) == ("A0", "failed")
    )
    assert (failed["attempts"], failed["requests"]) == (2, 40)
    # One Lean tactic report in the 40 requests of A0's failed attempts.
    assert "| Lean tactic | 0.0 | 0.0 | 2.5 |" in no.render(result)
    assert failed["reports"][no.LEAN_TACTIC] == 1
    assert failed["reports"][no.NEITHER] == 1
    # Pointing at Lean: p1 goes from 2 to 0, p2 stays at 1.
    pairs = {
        (c["configuration"], c["parent"], c["kind"]): c
        for c in result["against_parent"]
    }
    lean = pairs[("O1", "A0", "pointing at Lean")]
    assert (lean["reports_parent"], lean["reports"]) == (3, 1)
    assert (lean["problems_fewer"], lean["problems_more"]) == (1, 0)
    assert lean["p"] == 1.0
    assert pairs[("O1", "A0", "all reports")]["reports"] == 3
    # A book on the baseline is compared with the baseline, on the stages
    # both ran: here the baseline has no report at all.
    assert pairs[("B2", "B0", "all reports")]["reports_parent"] == 0
    limited = no.analyse(
        occurrences, attempts, reference, stages={"O1": ["train"]}
    )
    assert all(
        c["reports_parent"] == 0
        for c in limited["against_parent"]
        if c["configuration"] == "O1"
    )
    assert "norm_num" in no.render(result)
    with pytest.raises(AssertionError):
        no.analyse([seen("A0", "p1", "unknown")], attempts, reference)


def test_name_occurrences_of_cache() -> None:
    def reply(head: str, content: str) -> dict[str, object]:
        return dict(
            input=dict(request=dict(chat=[dict(role="user", content=head)])),
            output=dict(outputs=[dict(content=content)]),
        )

    billed = dict(
        input=dict(request=dict(chat=[dict(role="user", content="x")])),
        output=dict(outputs=[], budget=dict(values=dict(price=0.01))),
    )
    entries = [
        billed,
        reply(
            "fun: query\nargs: {}",
            yaml.safe_dump(
                "Rocq rejected the command: (-32003, 'Coq: The reference "
                "Nat.cast_mul was not found in the current environment.')"
            ),
        ),
        reply("fun: query\nargs: {}", yaml.safe_dump("mult_INR: forall n")),
        reply(
            "fun: checked\nargs: {}",
            yaml.safe_dump(
                dict(
                    success=False,
                    error_message="Coq: The reference norm_num was not "
                    "found in the current environment.",
                )
            ),
        ),
        reply("fun: checked\nargs: {}", "success: true\n"),
    ]
    with tempfile.TemporaryDirectory() as directory:
        cache = Path(directory) / "cache.yaml"
        cache.write_text(yaml.safe_dump(entries))
        assert no.read_cache(cache) == (
            [("lookup", "Nat.cast_mul"), ("proof", "norm_num")],
            1,
        )


@recorded
def test_generated_files_name_the_baseline_correctly() -> None:
    # "Baseline" is B0, the simplest agent; A0 adds automatic completion.
    for path in sorted(ep.OUT.glob("*.md")):
        text = path.read_text()
        for wrong in (
            "A0: baseline",
            "baseline agent (A0",
            "A0 the baseline",
            "A0 is the baseline agent",
        ):
            assert wrong not in text, f"{path.name}: {wrong!r}"


@recorded
def test_recorded_name_reference_is_complete() -> None:
    reference = json.loads(no.REFERENCE.read_text())
    assert set(reference["names"]) >= {"norm_num", "sq_nonneg", "le_gt_dec"}
    assert no.origin("norm_num", reference["names"]["norm_num"]) == (
        no.LEAN_TACTIC
    )
    assert reference["names"]["le_gt_dec"]["rocq"] is not None


def test_rule_signatures_are_named_by_their_rules() -> None:
    rules = ru.load_rules()
    assert len(rules) == 58
    assert all(1 <= n <= 58 for n in ru.SIGNATURES)


@recorded
def test_rule_audit_and_budget() -> None:
    use = {
        str(r["id"]): dict(signature="s", validation_with_book=1)
        for r in ru.load_rules()
    }
    assert len(ru.load_rules(ru.BASELINE_BOOK, signatures=None)) == 61
    rows = list(csv.DictReader(io.StringIO(ep.rule_audit(use))))
    assert len(rows) == 58
    assert len({r["source_theorem"] for r in rows}) == 39
    assert all(r[c] == "" for r in rows for c in ep.HAND_COLUMNS)
    assert all(r["edited_later"] == "0" for r in rows)
    assert all(r["signature"] == "s" for r in rows)
    assert len(ep.hard_validation_problems()) == 18
    lines = ep.budget_lines()
    assert [e for e in dict.fromkeys(x.experiment for x in lines)] == [
        "M1",
        "C1",
        "F1",
        "D1",
        "D2",
        "V1",
        "H1",
        "L1",
        "L2",
        "X1",
        "T1",
    ]
    assert all(line.dollars > 0 for line in lines)
    assert all(line.basis in ("measured", "estimate") for line in lines)
    with tempfile.TemporaryDirectory() as directory:
        sheet = Path(directory) / "rule_audit.csv"
        assert not ep.hand_filled(sheet)
        sheet.write_text("id,class,probe,notes\nr1,,,\n")
        assert not ep.hand_filled(sheet)
        sheet.write_text("id,class,probe,notes\nr1,generic,,\n")
        assert ep.hand_filled(sheet)
