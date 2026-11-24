"""
Checks of the matrix and sequence tools of the ensembling experiment.

The small cases are computed by hand. The last tests read the audit's
recorded trainX and validationX attempts and check that the matrix
reproduces the published totals of the baseline and of the completion
agent. No model call, no prover call.
"""

# pyright: strict

import math
from pathlib import Path

import pytest

from tools.analysis import cascade, matrix as mx
from tools.analysis.cascade import Stage
from tools.analysis.matrix import Cell, Matrix


def _cell(
    configuration: str,
    problem: str,
    draw: int,
    solved: bool,
    prices: tuple[float, ...],
    **extra: bool | None,
) -> Cell:
    return Cell(configuration, problem, draw, solved, prices, **extra)  # type: ignore[arg-type]


def _small() -> Matrix:
    return Matrix.of(
        [
            _cell("A", "p", 0, True, (1.0, 1.0)),
            _cell("A", "p", 1, False, (1.0, 1.0, 1.0, 1.0)),
            _cell("B", "p", 0, True, (5.0,)),
            _cell("B", "p", 1, True, (5.0, 5.0)),
        ]
    )


def test_cut_keeps_the_proof_only_if_its_request_survives() -> None:
    cell = _cell("A", "p", 0, True, (1.0, 2.0, 3.0))
    assert cell.cut(3) == mx.Cut(True, 6.0, 3)
    assert cell.cut(32) == mx.Cut(True, 6.0, 3)
    assert cell.cut(2) == mx.Cut(False, 3.0, 2)
    assert cell.cut(0) == mx.Cut(False, 0.0, 0)
    with pytest.raises(ValueError):
        cell.cut(-1)


def test_platform_failure_and_rejected_recheck_are_not_proofs() -> None:
    failed = _cell("A", "p", 0, True, (1.0,), platform_failed=True)
    rejected = _cell("A", "p", 1, True, (1.0,), verified=False)
    unchecked = _cell("A", "p", 2, True, (1.0,))
    passed = _cell("A", "p", 3, True, (1.0,), verified=True)
    assert not failed.proved and not failed.cut(32).solved
    assert not rejected.proved
    assert unchecked.proved and passed.proved
    row = mx.summary(Matrix.of([failed, rejected, unchecked, passed]))[0]
    assert row["proofs"] == 2
    assert row["platform_failures"] == 1
    assert row["rejected_by_recheck"] == 1
    assert row["cost_on_failures"] == 0.5


def test_duplicate_cells_and_missing_cells_are_reported() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        Matrix.of(
            [_cell("A", "p", 0, True, ()), _cell("A", "p", 0, False, ())]
        )
    assert _small().missing(["p", "q"], {"A": 2, "B": 3}) == [
        ("A", "q", 0),
        ("A", "q", 1),
        ("B", "p", 2),
        ("B", "q", 0),
        ("B", "q", 1),
        ("B", "q", 2),
    ]


def test_csv_round_trip_is_exact(tmp_path: Path) -> None:
    original = Matrix.of(
        [
            Cell(
                "A",
                "p",
                0,
                True,
                (0.1, 0.2, 1 / 3),
                verified=True,
                model="m",
                input_tokens=10,
                output_tokens=4,
                tariff_cost=0.7,
                wall_seconds=12.5,
            ),
            _cell("A", "q", 0, False, (), platform_failed=True),
        ]
    )
    path = tmp_path / "matrix.csv"
    mx.write_csv(original, path)
    assert mx.read_csv(path) == original


def test_expected_averages_over_draws_of_different_configurations() -> None:
    # A@4 then B@4. Four assignments of draws:
    #   A0 proves for 2            -> cost 2 (twice, for B0 and B1)
    #   A1 fails for 4, B0 proves  -> cost 9
    #   A1 fails for 4, B1 proves  -> cost 14
    e = cascade.expected(_small(), (Stage("A", 4), Stage("B", 4)), "p")
    assert math.isclose(e.cost, (2 + 2 + 9 + 14) / 4)
    assert e.proved == 1.0
    assert math.isclose(e.requests, (2 + 2 + 5 + 6) / 4)


def test_a_repeated_configuration_never_reuses_a_draw() -> None:
    # A@1 then A@4. Two assignments:
    #   A0 cut at 1 (cost 1), then A1 fails for 4 -> cost 5, no proof
    #   A1 cut at 1 (cost 1), then A0 proves for 2 -> cost 3, proof
    e = cascade.expected(_small(), (Stage("A", 1), Stage("A", 4)), "p")
    assert math.isclose(e.cost, 4.0)
    assert e.proved == 0.5
    with pytest.raises(ValueError, match="draws of A"):
        cascade.expected(
            _small(), (Stage("A", 1), Stage("A", 1), Stage("A", 4)), "p"
        )


def test_candidates_follow_price_order_and_the_number_of_draws() -> None:
    plans = cascade.candidates(
        {"cheap": 1.0, "dear": 2.0}, {"cheap": 2, "dear": 1}, cutoffs=(8, 32)
    )
    names = {cascade.name(p) for p in plans}
    assert "cheap@8 > dear@32" in names
    assert "cheap@8 > cheap@32" in names
    assert "cheap@8 > cheap@8 > dear@8" in names
    assert not any(n.startswith("dear") and "cheap" in n for n in names)
    assert not any(n.count("dear") > 1 for n in names)
    assert not any(n.count("cheap") > 2 for n in names)
    # 2 singles x 2 limits; (cc, cd) x 4; (ccd) x 8.
    assert len(plans) == 4 + 8 + 8
    assert len(set(plans)) == len(plans)


def test_equal_prices_allow_either_order() -> None:
    plans = cascade.candidates({"x": 0.0, "y": 0.0}, {"x": 1, "y": 1}, (32,))
    assert {cascade.name(p) for p in plans} == {
        "x@32",
        "y@32",
        "x@32 > y@32",
        "y@32 > x@32",
    }


def _two_configurations() -> tuple[Matrix, dict[str, str]]:
    """`weak` is cheap and proves the two easy problems of each category;
    `strong` costs ten times as much and proves everything."""
    cells: list[Cell] = []
    category: dict[str, str] = {}
    for group in ("a", "b"):
        for i in range(4):
            problem = f"{group}{i}"
            category[problem] = group
            easy = i < 2
            for draw in range(2):
                cells.append(
                    _cell(
                        "weak",
                        problem,
                        draw,
                        easy,
                        (1.0,) if easy else (1.0,) * 4,
                    )
                )
                cells.append(_cell("strong", problem, draw, True, (10.0,)))
    return Matrix.of(cells), category


def test_halves_balance_categories_and_are_deterministic() -> None:
    _, category = _two_configurations()
    problems = sorted(category)
    first, second = cascade.halves(problems, category)
    assert sorted(first + second) == problems
    assert [category[p] for p in first].count("a") == 2
    assert [category[p] for p in second].count("b") == 2
    assert cascade.halves(list(reversed(problems)), category) == (
        first,
        second,
    )


def test_choice_takes_the_cheapest_sequence_that_keeps_the_proofs() -> None:
    matrix, category = _two_configurations()
    result = cascade.report(
        matrix,
        {"weak": 1.0, "strong": 10.0},
        "strong",
        category,
        cutoffs=(1, 4),
    )
    # Trying `weak` for one request first costs 1 on every problem and
    # saves 10 on the easy half of them: 1 + 0.5 * 10 = 6 against 10.
    for fold in result["folds"]:
        assert fold["chosen"] == "weak@1 > strong@1"
        assert math.isclose(fold["held_out"]["cost_per_problem"], 6.0)
        assert fold["held_out"]["proof_rate"] == 1.0
    held = result["held_out"]
    assert math.isclose(held["cost_change"], -0.4)
    assert held["proof_rate_change"] == 0.0
    # Differences: -9 on four easy problems, +1 on four hard ones. The
    # flips at least as extreme give all four -9 one sign: 2 * 16 / 256.
    assert math.isclose(held["cost_p"], 0.125)
    assert held["proof_p"] == 1.0
    assert result["best_single"]["sequence"] == "strong@4"
    assert math.isclose(result["oracle"]["cost_per_problem"], 5.5)
    assert result["restart"]["sequence"] == "strong@4 > strong@4"
    assert "weak@1 > strong@1" in cascade.render(result)


def test_choice_refuses_a_sequence_that_loses_proofs() -> None:
    matrix, category = _two_configurations()
    problems = matrix.problems()
    reference = (Stage("strong", 4),)
    plans = cascade.candidates(
        {"weak": 1.0, "strong": 10.0}, {"weak": 2, "strong": 2}, (1, 4)
    )
    chosen = cascade.choose(matrix, plans, problems, reference, margin=0.0)
    assert chosen.proved == 1.0
    with pytest.raises(ValueError, match="no candidate"):
        cascade.choose(
            matrix, [(Stage("weak", 4),)], problems, reference, margin=0.0
        )
    assert category  # the panel's categories are not needed by `choose`


def test_report_rejects_a_configuration_without_cells() -> None:
    matrix, category = _two_configurations()
    with pytest.raises(ValueError, match="not in the matrix"):
        cascade.report(matrix, {"weak": 1.0, "ghost": 2.0}, "weak", category)


def test_categories_come_from_the_statement_paths(tmp_path: Path) -> None:
    listing = tmp_path / "panel.txt"
    listing.write_text(
        "# comment\n\n"
        "miniF2F/valid/imo/imo_1967_p3.v\n"
        "miniF2F/test/mathd/algebra/mathd_algebra_185.v\n"
    )
    assert cascade.read_categories([listing]) == {
        "imo_1967_p3": "imo",
        "mathd_algebra_185": "mathd/algebra",
    }


#####
##### Recorded attempts
#####


@pytest.fixture(scope="module")
def recorded() -> Matrix:
    return mx.from_audit(["B0", "A0"], ["train", "validation"])


def test_matrix_reproduces_the_published_validation_totals(
    recorded: Matrix,
) -> None:
    validation = cascade.read_categories(
        [Path(__file__).parents[1] / "benchmarks/validationX.txt"]
    )
    rows = {
        r["configuration"]: r
        for r in mx.summary(recorded.restrict(validation))
    }
    # `report/experiment_proposal/noise_floor.md`: B0 25 + 24 proofs for
    # $0.908 + $0.955; A0 28 + 28 proofs for $0.851 + $0.903.
    assert rows["B0"]["attempts"] == rows["A0"]["attempts"] == 80
    assert rows["B0"]["proofs"] == 49
    assert rows["A0"]["proofs"] == 56
    assert math.isclose(rows["B0"]["cost"], 1.863, abs_tol=0.002)
    assert math.isclose(rows["A0"]["cost"], 1.754, abs_tol=0.002)
    assert math.isclose(rows["B0"]["cost_on_failures"], 0.78, abs_tol=0.01)


def test_sequences_score_on_the_recorded_matrix(recorded: Matrix) -> None:
    """A check of the pipeline, not a result: B0 and A0 are two programs
    on one model, not two models."""
    root = Path(__file__).parents[1]
    category = cascade.read_categories(
        [root / "benchmarks/trainX.txt", root / "benchmarks/validationX.txt"]
    )
    assert recorded.problems() == sorted(category)
    assert not recorded.missing(sorted(category), {"B0": 2, "A0": 2})
    result = cascade.report(recorded, {"B0": 1.0, "A0": 1.0}, "B0", category)
    assert result["problems"] == 80
    singles = {s["sequence"]: s for s in result["singles"]}
    # 61 + 49 proofs of 160 attempts, $1.81 + $1.86 over 160 attempts.
    assert math.isclose(singles["B0@32"]["proof_rate"], 110 / 160)
    assert math.isclose(
        singles["B0@32"]["cost_per_problem"], 3.674 / 160, abs_tol=2e-4
    )
    assert result["restart"]["proof_rate"] >= singles["B0@32"]["proof_rate"]
    assert result["oracle"]["proof_rate"] >= max(
        s["proof_rate"] for s in result["singles"]
    )
    for fold in result["folds"]:
        assert (
            fold["fit"]["proof_rate"]
            >= fold["reference_fit"]["proof_rate"] - cascade.MARGIN - 1e-12
        )
