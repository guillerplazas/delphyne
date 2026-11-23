"""
Run-to-run noise of identical configurations, from recorded two-draw panels.

Why this exists: every audit panel is forty problems attempted twice with
the same configuration, and the provider samples afresh on each attempt
(no seed, default temperature). The two draws of one arm are therefore an
A/A comparison that was already paid for. Pooling them over all recorded
arms gives the variance of one attempt's outcome under an unchanged
configuration, without a model call. That variance decides how large a
difference between two arms must be before it can be told from noise,
and how many problems and draws a planned comparison needs.

Readout, fixed before running (2026-11-17):

- the variance of one problem-draw's solved indicator and cost, pooled
  over every (stage, arm, problem) pair of draws, with a 90% bootstrap
  interval that resamples whole theorems;
- the same variance estimated from panel totals, as a check that draws
  do not drift together;
- the 90% band for the difference between two panels of forty problems
  and two draws, and each audit contrast at the original allowance read
  against it;
- the minimum detectable difference (two-sided alpha 0.10, power 0.80)
  for a grid of problem counts and draws.

Limits. The pooled variance treats the arms as exchangeable, which is the
null hypothesis being planned for, not a finding. The band covers
sampling noise on a fixed problem set; it says nothing about how a
difference generalizes to other problems. Cost is heavy-tailed, so its
normal-theory band is a planning figure. None of this replaces a
theorem-clustered test (`tools/analysis/paired_evaluation.py`).

Usage:
    python -m tools.analysis.noise_floor                 # print JSON
    python -m tools.analysis.noise_floor --markdown out.md --json out.json
"""

from runtime.paths import OMPHALOS_ROOT

# pyright: strict

import argparse
import json
import math
import random
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import NormalDist
from typing import Any

import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.audit_cells as audit_cells  # noqa: E402

CELLS = (
    OMPHALOS_ROOT / "report/ace_independent_audit/writing_brief_v2/cells.csv"
)
PAID = "paid model run"
ALLOWANCE = "0.1"
DRAWS = 2
ALPHA = 0.10
POWER = 0.80
BOOTSTRAP_SAMPLES = 10000
BOOTSTRAP_SEED = 20261117
PROBLEM_GRID = (40, 80, 128, 294)
DRAW_GRID = (2, 4, 8)

CONTRASTS: tuple[tuple[str, str, str], ...] = (
    ("validation", "A0", "B0"),
    ("validation", "O1", "A0"),
    ("validation", "A2", "A0"),
    ("validation", "A1", "A0"),
    ("validation", "P1", "A0"),
    ("validation", "S1", "A0"),
    ("validation", "B1", "B0"),
    ("validation", "B2", "B0"),
    ("validation", "B2", "B1"),
    ("train", "A0", "B0"),
    ("train", "O1", "A0"),
    ("train", "A2", "A0"),
    ("train", "A1", "A0"),
    ("train", "S1", "A0"),
    ("train", "R1", "A0"),
    ("train", "P1", "A0"),
    ("train", "B1", "B0"),
    ("train", "B2", "B0"),
    ("train", "B2", "B1"),
)
"""(stage, treatment, control): every pair of arms the audit compares at
the original allowance and for which it holds both panels. Each
control is the treatment's parent (`tools/analysis/arm_names.py`), except
B2 against B1."""

STACKED: tuple[tuple[str, str, str], ...] = (
    ("validation", "O1", "B0"),
    ("train", "O1", "B0"),
)
"""Two modifications at once against the baseline: read beside the two
single steps, never credited to one of them."""


@dataclass(frozen=True)
class Draw:
    solved: bool
    cost: float


Panel = Mapping[str, tuple[Draw, Draw]]
"""theorem -> its two draws under one (stage, arm)."""


def load_panels(
    rows: Iterable[Mapping[str, str]] | None = None,
) -> dict[tuple[str, str], Panel]:
    """Complete two-draw panels of paid runs at the original allowance:
    by default all of the audit's (`audit_cells.paid_rows`)."""
    raw: dict[tuple[str, str], dict[str, dict[int, Draw]]] = {}
    for row in audit_cells.paid_rows() if rows is None else rows:
        if row["evidence"] != PAID or row["allowance"] != ALLOWANCE:
            continue
        draws = raw.setdefault((row["stage"], row["arm"]), {}).setdefault(
            row["theorem"], {}
        )
        replicate = int(row["replicate"])
        assert replicate not in draws, f"duplicate cell {row['cell']}"
        draws[replicate] = Draw(row["solved"] == "True", float(row["cost"]))
    panels: dict[tuple[str, str], Panel] = {}
    for key, theorems in raw.items():
        panel: dict[str, tuple[Draw, Draw]] = {}
        for theorem, draws in theorems.items():
            assert sorted(draws) == list(range(DRAWS)), (
                f"{key} {theorem}: expected draws 0..{DRAWS - 1}"
            )
            panel[theorem] = (draws[0], draws[1])
        panels[key] = panel
    assert panels, "no paid panels"
    return panels


def _pair_sums(
    panels: Mapping[tuple[str, str], Panel],
) -> dict[tuple[str, str], tuple[int, float, float, float]]:
    """Per (stage, theorem), over arms: pairs, sum of squared solved
    differences, sum of squared cost differences, sum of costs."""
    out: dict[tuple[str, str], tuple[int, float, float, float]] = {}
    for key, panel in panels.items():
        stage = key[0]
        for theorem, (a, b) in panel.items():
            n, ds, dc, c = out.get((stage, theorem), (0, 0.0, 0.0, 0.0))
            out[(stage, theorem)] = (
                n + 1,
                ds + (int(a.solved) - int(b.solved)) ** 2,
                dc + (a.cost - b.cost) ** 2,
                c + a.cost + b.cost,
            )
    return out


def _estimate(
    clusters: Sequence[tuple[int, float, float, float]],
) -> tuple[float, float, float]:
    """(solved variance, cost variance, mean cost) per problem-draw.

    Two draws x0, x1 of one distribution satisfy E[(x0-x1)^2] = 2 Var(x),
    so the pooled variance is the mean squared difference over two."""
    pairs = sum(c[0] for c in clusters)
    return (
        sum(c[1] for c in clusters) / (2 * pairs),
        sum(c[2] for c in clusters) / (2 * pairs),
        sum(c[3] for c in clusters) / (2 * pairs),
    )


def _interval(values: Sequence[float]) -> tuple[float, float]:
    ordered = sorted(values)
    lo = ordered[int(ALPHA / 2 * (len(ordered) - 1))]
    hi = ordered[int((1 - ALPHA / 2) * (len(ordered) - 1))]
    return lo, hi


def _z_two_sided() -> float:
    return NormalDist().inv_cdf(1 - ALPHA / 2)


def _mde_factor() -> float:
    return _z_two_sided() + NormalDist().inv_cdf(POWER)


def coverage_sd(variance: float, problems: int, draws: int) -> float:
    """SD of the coverage difference (a fraction) between two arms that
    each attempt `problems` problems `draws` times."""
    return math.sqrt(2 * variance / (problems * draws))


def cost_sd(variance: float, mean: float, problems: int, draws: int) -> float:
    """SD of the relative total-cost difference between two such arms."""
    return math.sqrt(2 * variance / (problems * draws)) / mean


def analyse(
    panels: Mapping[tuple[str, str], Panel],
    contrasts: Sequence[tuple[str, str, str]] = CONTRASTS,
) -> dict[str, Any]:
    sums = _pair_sums(panels)
    clusters = [sums[k] for k in sorted(sums)]
    v_solved, v_cost, mean_cost = _estimate(clusters)
    rng = random.Random(BOOTSTRAP_SEED)
    boot = [
        _estimate(rng.choices(clusters, k=len(clusters)))
        for _ in range(BOOTSTRAP_SAMPLES)
    ]
    problems = len(next(iter(panels.values())))
    assert all(len(p) == problems for p in panels.values()), (
        "panels differ in size"
    )
    per_panel: list[dict[str, Any]] = []
    total_sq = 0.0
    for (stage, arm), panel in sorted(panels.items()):
        proofs = [
            sum(d[i].solved for d in panel.values()) for i in range(DRAWS)
        ]
        costs = [sum(d[i].cost for d in panel.values()) for i in range(DRAWS)]
        total_sq += (proofs[0] - proofs[1]) ** 2
        per_panel.append(
            dict(
                stage=stage,
                arm=arm,
                proofs_by_draw=proofs,
                cost_by_draw=[round(c, 6) for c in costs],
                disagreeing_problems=sum(
                    a.solved != b.solved for a, b in panel.values()
                ),
                cost_gap_relative=round(
                    abs(costs[0] - costs[1]) / (sum(costs) / 2), 4
                ),
            )
        )
    v_solved_panel = total_sq / (2 * len(panels) * problems)
    z = _z_two_sided()
    attempts = problems * DRAWS
    sd_cov = coverage_sd(v_solved, problems, DRAWS)
    sd_cost = cost_sd(v_cost, mean_cost, problems, DRAWS)

    def row(stage: str, treatment: str, control: str) -> dict[str, Any]:
        a, b = panels[(stage, treatment)], panels[(stage, control)]
        assert set(a) == set(b), f"{stage} {treatment}/{control}: unmatched"
        proofs_a = sum(x.solved + y.solved for x, y in a.values())
        proofs_b = sum(x.solved + y.solved for x, y in b.values())
        cost_a = sum(x.cost + y.cost for x, y in a.values())
        cost_b = sum(x.cost + y.cost for x, y in b.values())
        z_proofs = (proofs_a - proofs_b) / (attempts * sd_cov)
        z_cost = (cost_a / cost_b - 1) / sd_cost
        return dict(
            stage=stage,
            treatment=treatment,
            control=control,
            proofs=f"{proofs_a} vs {proofs_b}",
            proof_difference=proofs_a - proofs_b,
            proof_z=round(z_proofs, 2),
            proofs_outside_band=abs(z_proofs) > z,
            cost_change=round(cost_a / cost_b - 1, 4),
            cost_z=round(z_cost, 2),
            cost_outside_band=abs(z_cost) > z,
        )

    rows = [row(*contrast) for contrast in contrasts]
    stacked = [
        row(*contrast)
        for contrast in STACKED
        if (contrast[0], contrast[1]) in panels
        and (contrast[0], contrast[2]) in panels
    ]
    power: list[dict[str, Any]] = []
    for n in PROBLEM_GRID:
        for k in DRAW_GRID:
            power.append(
                dict(
                    problems=n,
                    draws=k,
                    attempts_per_arm=n * k,
                    coverage_sd_points=round(
                        100 * coverage_sd(v_solved, n, k), 2
                    ),
                    coverage_mde_points=round(
                        100 * _mde_factor() * coverage_sd(v_solved, n, k), 1
                    ),
                    cost_sd_percent=round(
                        100 * cost_sd(v_cost, mean_cost, n, k), 1
                    ),
                    cost_mde_percent=round(
                        100 * _mde_factor() * cost_sd(v_cost, mean_cost, n, k),
                        1,
                    ),
                )
            )
    return dict(
        source=str(CELLS.relative_to(OMPHALOS_ROOT)),
        panels=len(panels),
        problems_per_panel=problems,
        draw_pairs=sum(c[0] for c in clusters),
        solved_variance=round(v_solved, 5),
        solved_variance_interval90=[
            round(x, 5) for x in _interval([b[0] for b in boot])
        ],
        solved_variance_from_panel_totals=round(v_solved_panel, 5),
        proofs_sd_per_draw=round(math.sqrt(problems * v_solved), 3),
        cost_sd_per_attempt=round(math.sqrt(v_cost), 5),
        cost_sd_per_attempt_interval90=[
            round(math.sqrt(x), 5) for x in _interval([b[1] for b in boot])
        ],
        mean_cost_per_attempt=round(mean_cost, 5),
        band90=dict(
            attempts_per_arm=attempts,
            proofs=round(z * attempts * sd_cov, 2),
            proofs_interval90=[
                round(z * attempts * coverage_sd(v, problems, DRAWS), 2)
                for v in _interval([b[0] for b in boot])
            ],
            cost_relative=round(z * sd_cost, 4),
        ),
        chance_outside=round(ALPHA * len(rows), 1),
        per_panel=per_panel,
        contrasts=rows,
        stacked=stacked,
        power=power,
    )


def table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("|" + "---|" * len(header))
    lines.extend("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    return "\n".join(lines)


def _contrast_table(rows: Sequence[Mapping[str, Any]]) -> str:
    return table(
        (
            "Stage",
            "Configuration",
            "Compared with",
            "Proofs",
            "z",
            "Outside",
            "Cost change",
            "z",
            "Outside",
        ),
        [
            (
                c["stage"],
                c["treatment"],
                c["control"],
                c["proofs"],
                c["proof_z"],
                "yes" if c["proofs_outside_band"] else "no",
                f"{100 * c['cost_change']:+.1f}%",
                c["cost_z"],
                "yes" if c["cost_outside_band"] else "no",
            )
            for c in rows
        ],
    )


def render(result: Mapping[str, Any]) -> str:
    band = result["band90"]
    codes = sorted(
        {p["arm"] for p in result["per_panel"]},
        key=lambda code: (len(arm_names.lineage(code)), code),
    )
    parts = [
        "# Noise floor from recorded two-draw panels",
        "",
        f"Source: `{result['source']}`; {result['panels']} panels of "
        f"{result['problems_per_panel']} problems, {result['draw_pairs']} "
        "pairs of draws. Paid runs at the original allowance only.",
        "",
        "Configurations: " + arm_names.legend(codes),
        "",
        "## Pooled noise of an unchanged configuration",
        "",
        table(
            ("Quantity", "Value", "90% interval"),
            (
                (
                    "Solved variance per problem-draw",
                    result["solved_variance"],
                    result["solved_variance_interval90"],
                ),
                (
                    "Same, from panel totals",
                    result["solved_variance_from_panel_totals"],
                    "",
                ),
                (
                    "SD of proofs in one 40-problem draw",
                    result["proofs_sd_per_draw"],
                    "",
                ),
                (
                    "SD of cost per attempt ($)",
                    result["cost_sd_per_attempt"],
                    result["cost_sd_per_attempt_interval90"],
                ),
                (
                    "Mean cost per attempt ($)",
                    result["mean_cost_per_attempt"],
                    "",
                ),
                (
                    f"90% band, proofs of {band['attempts_per_arm']} "
                    "(two arms)",
                    f"±{band['proofs']}",
                    band["proofs_interval90"],
                ),
                (
                    "90% band, relative cost (two arms)",
                    f"±{100 * band['cost_relative']:.1f}%",
                    "",
                ),
            ),
        ),
        "",
        "## The two draws of each recorded panel",
        "",
        table(
            (
                "Stage",
                "Arm",
                "Proofs by draw",
                "Cost by draw ($)",
                "Problems that disagree",
                "Cost gap",
            ),
            [
                (
                    p["stage"],
                    p["arm"],
                    " / ".join(str(x) for x in p["proofs_by_draw"]),
                    " / ".join(f"{x:.3f}" for x in p["cost_by_draw"]),
                    p["disagreeing_problems"],
                    f"{100 * p['cost_gap_relative']:.1f}%",
                )
                for p in result["per_panel"]
            ],
        ),
        "",
        "## Each configuration against the one it modifies",
        "",
        f"With {len(result['contrasts'])} comparisons, about "
        f"{result['chance_outside']} are expected outside a 90% band by "
        "chance alone.",
        "",
        _contrast_table(result["contrasts"]),
        "",
        "## Two modifications at once, against the baseline",
        "",
        "Automatic completion and the adaptive ACE book together. To be "
        "read beside the two single steps above, not credited to either.",
        "",
        _contrast_table(result["stacked"]),
        "",
        "## Minimum detectable difference between two arms",
        "",
        f"Two-sided alpha {ALPHA}, power {POWER}, sampling noise only.",
        "",
        table(
            (
                "Problems",
                "Draws",
                "Attempts per arm",
                "Coverage SD (points)",
                "Coverage MDE (points)",
                "Cost SD (%)",
                "Cost MDE (%)",
            ),
            [
                (
                    p["problems"],
                    p["draws"],
                    p["attempts_per_arm"],
                    p["coverage_sd_points"],
                    p["coverage_mde_points"],
                    p["cost_sd_percent"],
                    p["cost_mde_percent"],
                )
                for p in result["power"]
            ],
        ),
        "",
    ]
    return "\n".join(parts)


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Run-to-run noise from recorded two-draw panels."
    )
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    result = analyse(load_panels())
    text = json.dumps(result, indent=2) + "\n"
    if args.json:
        args.json.write_text(text)
    if args.markdown:
        args.markdown.write_text(render(result))
    if not args.json and not args.markdown:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
