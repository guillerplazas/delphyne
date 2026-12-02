"""
Offline checks of Ladon v3 (`ladon/v3/`).

No model call, no prover call. What is checked: the panels are the deal
and the planner is refused the blind ones; the tariff's simulated cache
agrees with what KIT reported for the baseline's model; the judge gives
each outcome on data built to produce it, refuses incomplete data and
unregistered looks, and keeps its level on unchanged arms; a variant is
the baseline where its mechanism does not act; a cut variant's replay is
exact; the kept-ideas page is what the log produces.
"""

import math
import random
from collections.abc import Iterator, Sequence
from dataclasses import replace
from pathlib import Path

import pytest

import tools.analysis.stop_rule_replay as sr
from experiments.fresh import campaign as fc, models, panels as fp, programs
from ladon.v3 import (
    attempts as at,
    calibrate,
    gate,
    guard,
    kept,
    log,
    panels,
    registry,
    tariff as tf,
    twin,
    verdict as vd,
)
from runtime.paths import OMPHALOS_ROOT

EXAMPLES = "tests.ladon_v3_examples"


@pytest.fixture
def examples(monkeypatch: pytest.MonkeyPatch) -> None:
    """Resolve program names among the example variants."""
    monkeypatch.setattr(programs, "PACKAGE", EXAMPLES)


@pytest.fixture
def campaigns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Path]:
    monkeypatch.setattr(fc, "CAMPAIGNS", tmp_path)
    monkeypatch.setattr(log, "LOG", tmp_path / "log.tsv")
    yield tmp_path


#####
##### Panels
#####


def test_the_fit_halves_are_the_deal_and_share_nothing() -> None:
    panels.check()
    design, screen = fp.panel("fit_design"), fp.panel("fit_screen")
    assert len(design) == len(screen) == 100
    assert not design.keys() & screen.keys()
    check = fp.panel("check")
    assert not (design.keys() | screen.keys()) & check.keys()


def test_the_original_test_list_is_in_the_half_nobody_reads() -> None:
    original = {
        Path(line).stem
        for line in (OMPHALOS_ROOT / "benchmarks/test.txt")
        .read_text()
        .splitlines()
        if line and not line.startswith("#")
    }
    assert original <= fp.panel("fit_screen").keys()


def test_the_planner_reads_the_design_half_only(campaigns: Path) -> None:
    assert panels.may_read("fit_design")
    for blind in ("fit_screen", "check", "validationX", "ladonX", "matrix"):
        assert not panels.may_read(blind)
    # A panel nobody listed is refused too.
    assert not panels.may_read("trainX")
    with pytest.raises(PermissionError, match="fit_design only"):
        at.trace("c", "b", "fit_screen__mistral-small__p__draw0")
    with pytest.raises(PermissionError):
        at.trace("c", "b", "check__mistral-small__p__draw0")


#####
##### Tariff
#####


def _entry(
    chat: list[dict[str, str]], inp: int, out: int
) -> dict[str, object]:
    return {
        "input": {"request": {"chat": chat, "tools": []}},
        "output": {
            "outputs": [{"content": "", "tool_calls": []}],
            "budget": {
                "values": {
                    "price": 0.0,
                    "input_tokens": inp,
                    "output_tokens": out,
                }
            },
        },
    }


def _message(role: str, size: int, fill: str = "x") -> dict[str, str]:
    return {"role": role, "content": fill * size}


def test_a_resent_history_is_cached_and_a_rewritten_one_is_not() -> None:
    system = _message("system", 4000)
    first = [system, _message("user", 4000)]
    grown = [*first, _message("assistant", 1000), _message("user", 1000)]
    rewritten = [system, _message("user", 4000, "y"), *grown[2:]]
    kept_whole = tf.requests_of_entries(
        [_entry(first, 2000, 100), _entry(grown, 2500, 100)]
    )
    cut = tf.requests_of_entries(
        [_entry(first, 2000, 100), _entry(rewritten, 2500, 100)]
    )
    # The first request shares its system message with every attempt.
    assert 0.45 < kept_whole[0].shared < 0.55
    # The grown history starts with the whole first request.
    assert kept_whole[1].shared > 0.75
    # Rewriting the second message loses everything after the first.
    assert cut[1].shared < 0.45
    assert tf.price(cut) > tf.price(kept_whole)
    # Without a cache the two cost the same: same tokens.
    assert tf.price(cut, cache="none") == tf.price(kept_whole, cache="none")


def test_a_short_prefix_is_not_cached_and_the_rates_are_lunas() -> None:
    request = tf.Request(1000, 100, reported_cached=900, shared=0.9)
    assert request.cached(tf.REFERENCE, "simulated") == 0
    assert request.cached(tf.REFERENCE, "reported") == 0
    long = tf.Request(10_000, 1000, reported_cached=8000, shared=0.5)
    assert long.cached(tf.REFERENCE, "simulated") == 5000
    expected = (5000 * 0.022 + 5000 * 0.22 * 1.25 + 1000 * 1.32) / 1e6
    assert math.isclose(long.price(), expected)
    assert math.isclose(
        long.price(cache="none"), (10_000 * 0.22 + 1000 * 1.32) / 1e6
    )


def test_a_request_without_token_counts_is_not_priced() -> None:
    entry = _entry([_message("user", 10)], 1, 1)
    del entry["output"]["budget"]["values"]["input_tokens"]  # type: ignore[index]
    with pytest.raises(ValueError, match="no token counts"):
        tf.requests_of_entries([entry])


def test_the_simulated_cache_agrees_with_what_kit_reported() -> None:
    """The five attempts of the baseline's model through the gateway on
    2026-11-20 (109 requests). The cached share comes from the
    conversation alone and has to land near the provider's own count."""
    run = OMPHALOS_ROOT / "experiments/output/kit_gateway_smoke/configs"
    simulated = reported = 0.0
    requests = 0
    for directory in sorted(run.glob("*kit-azure.gpt-5.6-luna*")):
        cache = directory / "cache.yaml"
        if not cache.exists():
            continue
        found = tf.requests_of_entries(sr.entries_of_cache(cache))
        requests += len(found)
        simulated += tf.price(found)
        reported += tf.price(found, cache="reported")
    if not requests:
        pytest.skip("the gateway check of 2026-11-20 is not in this tree")
    assert requests == 109
    assert math.isclose(simulated, reported, rel_tol=0.05)


#####
##### The judge
#####

PROBLEMS = [f"p{i:02d}" for i in range(40)]


def _attempt(
    configuration: str,
    problem: str,
    draw: int,
    cost: float,
    proof: bool,
    *,
    verified: bool | None = True,
    failed: bool = False,
) -> at.Attempt:
    # One request whose price at the reference tariff is `cost`.
    tokens = round(cost / tf.REFERENCE.output)
    return at.Attempt(
        cell=f"fit_screen__{configuration}__{problem}__draw{draw}",
        panel="fit_screen",
        configuration=configuration,
        problem=problem,
        draw=draw,
        steps=(),
        requests=(tf.Request(0, tokens, 0, 0.0),),
        solved=proof,
        verified=verified if proof else None,
        platform_failed=failed,
    )


def _arms(
    factor: float,
    draws: int,
    *,
    noise: float = 0.3,
    lost: int = 0,
    seed: int = 1,
) -> list[at.Attempt]:
    """A control and a treatment whose cost is `factor` times the
    control's, problem by problem, with independent noise on each
    attempt. The first `lost` problems lose their proof under the
    treatment."""
    rng = random.Random(seed)
    made: list[at.Attempt] = []
    for i, problem in enumerate(PROBLEMS):
        base = 0.01 * (1 + i % 5)
        solved = i % 2 == 0
        for draw in range(draws):
            for name, scale, proof in (
                ("base", 1.0, solved),
                ("base.change", factor, solved and i >= 2 * lost),
            ):
                cost = base * scale * (1 + noise * rng.uniform(-1, 1))
                made.append(_attempt(name, problem, draw, cost, proof))
    return made


def _registration(
    looks: tuple[int, ...] = (2, 4), band: float = 0.05
) -> vd.Registration:
    return vd.Registration(
        name="g1-test",
        panel="fit_screen",
        control="base",
        treatment="base.change",
        looks=looks,
        min_saving=0.05,
        bands=tuple(band for _ in looks),
    )


@pytest.mark.parametrize(
    "factor, noise, lost, outcome",
    [
        (0.70, 0.3, 0, "supported"),
        (1.40, 0.3, 0, "harmful"),
        (1.00, 0.02, 0, "no effect shown"),
        # Cheaper, but four of forty problems lose their proof.
        (0.70, 0.3, 4, "harmful"),
    ],
)
def test_outcomes_on_data_built_to_produce_them(
    factor: float, noise: float, lost: int, outcome: str
) -> None:
    reading = vd.read(
        _registration(), _arms(factor, 2, noise=noise, lost=lost), PROBLEMS, 2
    )
    assert reading.outcome == outcome
    assert reading.problems == 40 and reading.units == 40
    assert (reading.relative < 0) == (factor < 1)


def test_inside_the_noise_asks_for_runs_and_never_discards() -> None:
    """A saving of 8% under heavy noise. At the first look the judge
    cannot tell; it must ask for the next look, not close the idea."""
    registration = _registration(looks=(1, 2, 4))
    first = vd.read(registration, _arms(0.92, 1, noise=0.9), PROBLEMS, 1)
    assert first.outcome in ("promising", "unclear")
    assert first.follows == "next look"
    assert first.interval[0] < 0 < first.interval[1]


@pytest.mark.parametrize(
    "outcome, look, follows",
    [
        ("supported", 0, "leaves Ladon"),
        ("promising", 0, "next look"),
        ("unclear", 1, "next look"),
        ("promising", 2, "leaves Ladon as promising"),
        ("unclear", 2, "parked"),
        ("no effect shown", 0, "parked"),
        ("harmful", 0, "closed"),
        ("unreadable", 1, "complete the data"),
    ],
)
def test_what_each_outcome_leads_to(
    outcome: vd.Outcome, look: int, follows: str
) -> None:
    assert vd.follows(outcome, look, 3) == follows


def test_classification_by_the_figures() -> None:
    def word(
        relative: float, low: float, high: float, p: float, loss: float = 0.0
    ) -> str:
        return vd.classify(relative, (low, high), p, 0.05, loss, 0.03, 0.05)

    assert word(-0.10, -0.15, -0.04, 0.01) == "supported"
    # The interval saves, the paired test does not agree: not supported.
    assert word(-0.10, -0.15, -0.04, 0.20) == "promising"
    assert word(-0.04, -0.12, 0.03, 0.30) == "promising"
    assert word(0.02, -0.09, 0.12, 0.60) == "unclear"
    assert word(-0.01, -0.03, 0.02, 0.50) == "no effect shown"
    assert word(0.10, 0.03, 0.18, 0.01) == "harmful"
    # A saving does not excuse proofs below the band.
    assert word(-0.20, -0.25, -0.15, 0.001, loss=0.05) == "harmful"
    assert word(-0.20, -0.25, -0.15, 0.001, loss=0.03) == "supported"


def test_missing_cells_and_unchecked_proofs_give_no_verdict() -> None:
    registration = _registration()
    arms = _arms(0.7, 2)
    reading = vd.read(registration, arms[:-1], PROBLEMS, 2)
    assert reading.outcome == "unreadable"
    assert reading.follows == "complete the data"
    assert reading.missing == ("base.change:p39:draw1",)
    unchecked = vd.read(
        registration, arms, PROBLEMS, 2, unchecked=[arms[0].cell]
    )
    assert unchecked.outcome == "unreadable"
    assert "no re-check" in unchecked.missing[0]
    assert "UNREADABLE" in vd.render(registration, unchecked)


def test_a_look_that_was_not_registered_is_refused() -> None:
    registration = _registration(looks=(2, 4))
    assert math.isclose(registration.level, 0.05)
    with pytest.raises(ValueError, match="not a registered look"):
        vd.read(registration, _arms(0.7, 3), PROBLEMS, 3)
    with pytest.raises(ValueError, match="increasing"):
        _registration(looks=(4, 2))
    with pytest.raises(ValueError, match="One band per look"):
        replace(_registration(), bands=(0.1,))


def test_an_unverified_proof_is_not_a_proof() -> None:
    assert _attempt("c", "p", 0, 0.01, True).proof
    assert not _attempt("c", "p", 0, 0.01, True, verified=False).proof
    assert not _attempt("c", "p", 0, 0.01, True, verified=None).proof
    assert not _attempt("c", "p", 0, 0.01, True, failed=True).proof


def test_platform_failures_stay_in_the_comparison() -> None:
    arms = _arms(0.7, 2)
    arms[1] = replace(arms[1], platform_failed=True, solved=False)
    reading = vd.read(_registration(), arms, PROBLEMS, 2)
    assert reading.outcome != "unreadable"
    assert reading.failures_treatment == 1
    assert "Platform failures" in vd.render(_registration(), reading)


def test_families_are_one_unit() -> None:
    families = {p: f"family{int(p[1:]) // 4}" for p in PROBLEMS}
    reading = vd.read(
        _registration(), _arms(0.7, 2), PROBLEMS, 2, families=families
    )
    assert reading.units == 10


def test_holm_and_the_family_reading() -> None:
    adjusted = vd.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    for name, expected in {"a": 0.03, "c": 0.06, "b": 0.06}.items():
        assert math.isclose(adjusted[name], expected)
    strong = vd.read(_registration(), _arms(0.5, 2), PROBLEMS, 2)
    assert strong.outcome == "supported"
    weak = replace(strong, p_cost=0.04)
    readings = vd.family({"strong": strong, "weak": weak, "third": weak})
    assert readings["strong"].outcome == "supported"
    # 0.04 passes alone at the look's level 0.05; in a family of three
    # it does not. The idea is not dropped: it moves on as promising.
    assert readings["weak"].outcome == "promising"
    assert readings["weak"].follows == "leaves Ladon as promising"


#####
##### Calibration
#####


def _baseline(draws: int, noise: float = 0.3) -> list[at.Attempt]:
    rng = random.Random(7)
    return [
        _attempt(
            "base",
            problem,
            draw,
            0.01 * (1 + i % 5) * (1 + noise * rng.uniform(-1, 1)),
            rng.random() < (0.1, 0.5, 0.9)[i % 3],
        )
        for i, problem in enumerate(PROBLEMS)
        for draw in range(draws)
    ]


def test_the_judge_keeps_its_level_on_unchanged_arms() -> None:
    calibration = calibrate.calibrate(
        _baseline(8), "base", "fit_screen", "base", PROBLEMS, (2, 4, 8), 0.05
    )
    assert calibrate.sound(calibration) == []
    two, four, eight = calibration.looks
    assert two.measured and four.measured and not eight.measured
    # More draws, less noise; the unmeasured look is scaled, and says so.
    assert four.cost_band < two.cost_band
    assert four.detectable < two.detectable
    assert math.isclose(eight.proof_band, four.proof_band / 2**0.5)
    assert two.false_supported + two.false_harmful <= 0.10
    assert "scaled" in calibrate.render(calibration)
    assert calibration.look(4) is four
    with pytest.raises(ValueError, match="No calibrated look"):
        calibration.look(3)


def test_a_calibration_needs_complete_records() -> None:
    with pytest.raises(ValueError, match="incomplete"):
        calibrate.calibrate(
            _baseline(4)[:-1], "base", "p", "base", PROBLEMS, (2,), 0.05
        )
    with pytest.raises(ValueError, match="needs 8 baseline draws"):
        calibrate.calibrate(
            _baseline(4), "base", "p", "base", PROBLEMS, (4,), 0.05
        )


def test_a_calibration_is_written_once(campaigns: Path) -> None:
    calibration = calibrate.calibrate(
        _baseline(4), "base", "fit_screen", "base", PROBLEMS, (2,), 0.05
    )
    calibrate.save(calibration)
    assert calibrate.load("base", "fit_screen") == calibration
    with pytest.raises(FileExistsError):
        calibrate.save(calibration)
    with pytest.raises(ValueError, match="No calibration"):
        calibrate.load("base", "check")


#####
##### Program variants and gate G0
#####


def test_a_variant_cell_differs_from_the_baseline_cell_in_one_field(
    examples: None, campaigns: Path
) -> None:
    fc.open_ledger("c", 1.0)
    fc.activate("c")
    row = models.candidate("mistral-small")
    problem = next(iter(fp.panel("fit_screen")))
    control = replace(row.job("c", "fit_screen"), problem=problem)
    treatment = replace(control, program="resend_stop")
    assert {
        name
        for name in control.__dataclass_fields__
        if getattr(control, name) != getattr(treatment, name)
    } == {"program"}
    a, b = control.instantiate(None), treatment.instantiate(None)
    assert (a.strategy, a.policy) == ("fresh_solver", "fresh_solver_policy")
    assert (b.strategy, b.policy) == (
        "resend_stop_solver",
        "resend_stop_policy",
    )
    assert (a.args, a.policy_args, a.budget) == (
        b.args,
        b.policy_args,
        b.budget,
    )
    assert (
        f"{EXAMPLES}.resend_stop.program"
        in fc.context(["resend_stop"]).modules
    )


def test_program_names_and_kinds_are_checked(examples: None) -> None:
    for bad in ("Resend", "a__b", "1st", "a.b", ""):
        with pytest.raises(ValueError, match="Invalid program name"):
            programs.module_of(bad)
    with pytest.raises(ModuleNotFoundError):
        programs.resolve("no_such_variant")
    cut = programs.resolve("resend_stop")
    with pytest.raises(ValueError, match="cut variant"):
        replace(cut, stop=None)
    with pytest.raises(ValueError, match="not a cut variant"):
        programs.resolve("old_tool_results").rule()


@pytest.mark.parametrize("name", ["resend_stop", "old_tool_results"])
def test_a_variant_is_the_baseline_where_its_mechanism_does_not_act(
    examples: None, name: str
) -> None:
    program = programs.resolve(name)
    scripts = twin.scripts_of(program)
    assert twin.check(program, scripts) == []
    for script in scripts:
        baseline, variant = twin.compare(program, script)
        assert twin.same(baseline, variant) != script.fires


def test_the_twin_run_catches_a_mechanism_that_does_not_act(
    examples: None,
) -> None:
    """A script that claims the mechanism acts, in a conversation where
    it cannot: the variant then does what the baseline does, and the
    twin run says so. This is the September fault of a guidance that
    never reached the model."""
    program = programs.resolve("resend_stop")
    honest = twin.scripts_of(program)
    wrong = [replace(s, fires=True) for s in honest if not s.fires]
    problems = twin.check(program, wrong)
    assert len(problems) == len(wrong) + 1
    assert all("should act" in p for p in problems[1:])
    acting = [replace(s, fires=False) for s in honest if s.fires]
    assert any(
        "departs from the baseline at request 3" in p
        for p in twin.check(program, acting)
    )
    assert twin.check(program, []) == [
        "No script in which the mechanism acts.",
        "No script in which the mechanism does not act.",
    ]


def test_the_cut_variant_stops_before_the_third_request(
    examples: None,
) -> None:
    program = programs.resolve("resend_stop")
    script = twin.scripts_of(program)[0]
    baseline, variant = twin.compare(program, script)
    assert baseline.requests == 4 and baseline.proofs
    assert variant.requests == 2 and not variant.proofs


def _step(proposal: str, verdict: str = "rejected", calls: int = 0) -> sr.Step:
    return sr.Step(0.0, 1000, 100, verdict, None, proposal, tool_calls=calls)


def _recorded(
    problem: str, draw: int, steps: Sequence[sr.Step], proof: bool
) -> at.Attempt:
    return at.Attempt(
        cell=f"fit_design__base__{problem}__draw{draw}",
        panel="fit_design",
        configuration="base",
        problem=problem,
        draw=draw,
        steps=tuple(steps),
        requests=tuple(tf.Request(0, 1000, 0, 0.0) for _ in steps),
        solved=proof,
        verified=True if proof else None,
    )


def _records() -> list[at.Attempt]:
    """Ten problems, two draws. In problems 0 to 3 the model resends one
    rejected proof for the rest of the attempt; in problem 4 it resends
    twice and then finds the proof; the others solve at once."""
    made: list[at.Attempt] = []
    for i in range(10):
        for draw in range(2):
            if i < 4:
                steps = [_step("a.")] * 6
                proof = False
            elif i == 4:
                steps = [_step("a."), _step("a."), _step("b.", "accepted")]
                proof = True
            else:
                steps = [_step("c.", "accepted")]
                proof = True
            made.append(_recorded(f"q{i}", draw, steps, proof))
    return made


def test_firing_counts_and_the_exact_replay(examples: None) -> None:
    program = programs.resolve("resend_stop")
    records = _records()
    count = gate.firing(program, records)
    assert (count.attempts, count.fired) == (20, 10)
    assert gate.issued(records[0].steps, program.rule().stop) == 2
    problems = [f"q{i}" for i in range(10)]
    registration, reading = gate.replay(
        "resend_stop",
        program.rule().stop,
        records,
        "base",
        "fit_design",
        problems,
        min_saving=0.05,
        tolerated_loss=0.10,
    )
    # Before: 8 attempts of 6 requests, 2 of 3, 10 of 1 = 64 requests.
    # After: the 10 resending attempts stop at 2 = 30 requests.
    assert math.isclose(reading.relative, 30 / 64 - 1)
    # The two attempts of problem 4 lose their proof: 2 of 20 attempts.
    assert reading.proofs_control - reading.proofs_treatment == 2
    assert registration.treatment == "base.resend_stop.replay"
    # With the plan's tolerance of 2% the same replay loses too much.
    _, strict = gate.replay(
        "resend_stop",
        program.rule().stop,
        records,
        "base",
        "fit_design",
        problems,
        min_saving=0.05,
    )
    assert strict.outcome == "harmful"


def test_a_cut_attempt_keeps_its_proof_only_if_nothing_was_cut() -> None:
    attempt = _recorded("q", 0, [_step("a."), _step("b.", "accepted")], True)
    assert attempt.cut(2) is attempt
    cut = attempt.cut(1)
    assert not cut.proof and len(cut.requests) == 1
    assert math.isclose(cut.cost(), attempt.cost() / 2)


def test_gate_g0(examples: None, campaigns: Path) -> None:
    guard.freeze("l1_search")
    problems = [f"q{i}" for i in range(10)]
    report = gate.g0(
        "l1_search",
        "resend_stop",
        _records(),
        "base",
        "fit_design",
        problems,
        min_saving=0.05,
    )
    assert report.kind == "cut" and report.replay is not None
    assert report.passed
    assert "PASSES" in gate.render(report)
    talk = gate.g0(
        "l1_search",
        "old_tool_results",
        _records(),
        "base",
        "fit_design",
        problems,
        min_saving=0.05,
    )
    # No recorded attempt calls a tool: the mechanism never acts, and
    # that stops the candidate before any request is spent on it.
    assert not talk.passed and talk.replay is None
    assert "nothing to measure" in talk.problems[0]
    with pytest.raises(ValueError, match="No recorded attempts"):
        gate.g0(
            "l1_search",
            "resend_stop",
            [],
            "base",
            "p",
            problems,
            min_saving=0.05,
        )


def test_live_steps_are_the_recorded_steps_for_what_a_rule_reads(
    examples: None,
) -> None:
    """The stop rule is asked live with `steps_of_prefix`. On the twin
    run it must see what the replay sees: the proposals and whether each
    was rejected."""
    import delphyne as dp

    from tests.ladon_v3_examples.resend_stop.scripts import REJECTED

    answer = twin.reply(twin.proof("intros. lia."))
    prefix = [
        dp.OracleMessage("oracle", answer),
        dp.FeedbackMessage("feedback", "feedback", meta=REJECTED),
        dp.OracleMessage("oracle", answer),
        dp.FeedbackMessage("feedback", "refused"),
        dp.OracleMessage("oracle", twin.reply("no proof here")),
    ]
    steps = programs.steps_of_prefix(prefix)
    assert [s.proposal for s in steps] == ["intros. lia.", "intros. lia.", ""]
    assert [s.verdict for s in steps] == ["rejected", "rejected", "none"]
    assert steps[0].view is not None and steps[1].view is None
    assert programs.resolve("resend_stop").rule().stop(steps)


#####
##### Freeze, registrations, log, kept ideas
#####


def test_a_changed_frozen_file_is_named(
    campaigns: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="not frozen"):
        guard.check("l1_search")
    guard.freeze("l1_search")
    guard.check("l1_search")
    with pytest.raises(FileExistsError):
        guard.freeze("l1_search")
    real = guard.manifest()
    name = "ladon/v3/verdict.py"
    monkeypatch.setattr(guard, "manifest", lambda: {**real, name: "changed"})
    assert guard.changed("l1_search") == [name]
    with pytest.raises(ValueError, match="starts a new campaign"):
        guard.check("l1_search")


def test_everything_that_measures_is_frozen() -> None:
    frozen = guard.manifest()
    for name in (
        "experiments/fresh/solver.py",
        "runtime/interaction.py",
        "ladon/v3/verdict.py",
        "ladon/v3/tariff.py",
        "ladon/v3/panels/fit_screen.txt",
        "experiments/fresh/templates/FreshPlainProof.system.jinja",
    ):
        assert name in frozen, name
    # The variants are what the planner writes: they are not frozen.
    assert not any(n.startswith("ladon/v3/candidates/") for n in frozen)


def _calibrated(model: str, panel: str) -> None:
    problems = list(fp.panel(panel))
    rng = random.Random(3)
    records = [
        replace(
            _attempt(
                model, p, d, 0.01 * rng.uniform(0.5, 1.5), rng.random() < 0.5
            ),
            panel=panel,
        )
        for p in problems
        for d in range(4)
    ]
    calibrate.save(
        calibrate.calibrate(
            records, model, panel, model, problems, (2, 4, 8), 0.05
        )
    )


def test_a_registration_fixes_the_comparison_before_launch(
    examples: None, campaigns: Path
) -> None:
    with pytest.raises(ValueError, match="No calibration"):
        registry.entry("G1", "mistral-small", "resend_stop")
    _calibrated("mistral-small", "fit_screen")
    item = registry.entry("G1", "mistral-small", "resend_stop")
    reg = item.registration
    assert (item.campaign, reg.panel) == ("l1_search", "fit_screen")
    assert reg.name == "g1-mistral-small-resend_stop"
    assert (reg.control, reg.treatment) == (
        "mistral-small",
        "mistral-small.resend_stop",
    )
    assert reg.looks == (2, 4, 8) and len(reg.bands) == 3
    registry.save(item)
    assert registry.load("l1_search", reg.name) == item
    with pytest.raises(FileExistsError):
        registry.save(item)
    with pytest.raises(ValueError, match="Only a merge"):
        registry.entry(
            "G1",
            "mistral-small",
            "resend_stop",
            control_program="old_tool_results",
        )


def test_the_cells_of_a_look_are_its_new_draws_of_both_arms(
    examples: None, campaigns: Path
) -> None:
    _calibrated("mistral-small", "fit_screen")
    item = registry.entry("G1", "mistral-small", "resend_stop")
    baseline = models.candidate("mistral-small").job("l1_search", "fit_screen")
    for look, draws in ((0, {0, 1}), (1, {2, 3}), (2, {4, 5, 6, 7})):
        cells = item.cells(look)
        assert len(cells) == 100 * len(draws) * 2
        assert {c.draw for c in cells} == draws
        # Control and treatment alternate, on the same problem and draw.
        for control, treatment in zip(cells[::2], cells[1::2]):
            assert (control.problem, control.draw) == (
                treatment.problem,
                treatment.draw,
            )
            assert control.program == "" and treatment.program == "resend_stop"
            # The control is the one baseline cell of the model.
            assert replace(control, problem="", draw=0) == baseline
            assert replace(treatment, program="") == replace(
                control, configuration=treatment.configuration
            )
    batches = registry.batches("l1_search")
    assert batches == {}
    registry.save(item)
    assert list(registry.batches("l1_search")) == [
        f"g1-mistral-small-resend_stop-look{n}" for n in (1, 2, 3)
    ]


def test_the_log_keeps_every_reading_once_and_draws_the_curve(
    examples: None, campaigns: Path
) -> None:
    registration = _registration(looks=(2, 4))
    strong = vd.read(registration, _arms(0.7, 2), PROBLEMS, 2)
    entry = log.line("resend_stop", "G1", "base", registration, strong)
    log.append(entry)
    log.append(entry)
    log.append(log.gate_line("old_tool_results", "base", False, "never acts"))
    lines = log.read()
    assert [e.candidate for e in lines] == ["resend_stop", "old_tool_results"]
    assert lines[0].look == 1 and lines[0].follows == "leaves Ladon"
    assert lines[1].outcome == "stopped at G0"
    curve = log.curve(lines)
    assert "| 1 | resend_stop | G1, base |" in curve
    assert (
        "| 2 | old_tool_results | G0, base | - | - | stopped at G0 |" in curve
    )
    assert log.curve([]) == "No candidate has been judged yet."


def test_the_kept_page_is_what_the_log_produces(
    examples: None, campaigns: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(kept, "PAGE", campaigns / "KEPT.md")
    assert "No idea has left Ladon yet." in kept.render()
    with pytest.raises(ValueError, match="kept --write"):
        kept.check()
    registration = _registration(looks=(2, 4))
    strong = vd.read(registration, _arms(0.7, 2), PROBLEMS, 2)
    log.append(log.line("resend_stop", "G1", "base", registration, strong))
    log.append(log.gate_line("old_tool_results", "base", False, "Never acts."))
    kept.write()
    kept.check()
    page = kept.PAGE.read_text()
    assert "## `resend_stop`: supported at G1" in page
    assert 'Job(program="resend_stop")' in page
    assert "ladon/v3/candidates/resend_stop/program.py" in page
    assert "`old_tool_results`: stopped at G0; closed. Never acts." in page
    # Every idea of the list without a candidate is still named.
    assert "- L09:" in page
    assert kept.left(log.read()) == ["resend_stop"]


def test_the_real_page_and_the_idea_list_are_consistent() -> None:
    kept.check()
    ideas = kept.ideas()
    assert len(ideas) >= 12 and all(
        row["idea"] and row["old_record"] for row in ideas.values()
    )
    # Every card names a switch that resolves.
    for name in kept.left(log.read()):
        programs.resolve(name)
