"""
Savings first: what each recorded configuration costs against the baseline.

The thesis asks which changes make the prover cheaper, with coverage as the
second question (Guille, 2026-11-18). The other tables of the evidence pack
are organised by mechanism; this one puts the money in front. For every
recorded configuration it gives, per partition and beside each other:

- total cost of the 80 attempts and its change against the baseline (B0),
  read against the run-to-run band of `noise_floor`;
- proofs and their change, read against the same band;
- the share of the cost spent on attempts that fail, and cost per proof.

Two further tables hold what totals hide. A learned playbook has to be
written before it saves anything: the audit's amortization gives its
preparation cost and after how many problems the recorded saving pays it
back. A stop rule is scored by exact replay, so its saving has no sampling
noise; it is shown for the baseline and for the agent with automatic
completion.

Every modification is compared with the baseline, the one common control.
Recorded playbooks were learned with different recipes on the two agents,
so the four cells "plain or completion, with or without a book" are not
yet a clean factorial.

Statistics. The band is a planning figure of this pack and treats the two
sides as unpaired. The project's rule is the paired test: an exact
sign-flip test over theorems, both draws of a theorem flipped together
(`tools/analysis/paired_evaluation.py`), two-sided, alpha 0.10. Its
p-values are given for cost and for proofs beside every comparison; for
the pairs the audit published they reproduce its values.

The dollar allowance. The October brief's headline compared the
completion agent with the adaptive book at a $0.05 allowance against the
baseline at $0.10 (20.6% cheaper on validationX). That bundles three
changes at unequal allowances. `allowances` recomputes every cell at equal
allowances by exact replay, so the bundle can be split: what halving the
allowance does alone, then completion, then the book.

Reads the audit's cells and amortization only. No model call.

Usage: part of `python -m tools.reports.experiment_proposal`; or
    python -m tools.analysis.savings --markdown out.md --json out.json
"""

from runtime.paths import OBSOLETE_ROOT

# pyright: strict

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.audit_cells as audit_cells  # noqa: E402
import tools.analysis.paired_evaluation as paired  # noqa: E402
import tools.analysis.noise_floor as noise_floor  # noqa: E402
import tools.analysis.stop_rule_replay as stop_rule_replay  # noqa: E402

ECONOMICS = OBSOLETE_ROOT / "report/ace_independent_audit/final_economics.json"
STAGES = ("validation", "train")
COMBINED = "combined"
"""The stop-rule family read here: the best rule of each trace-derived
family, joined."""
ALLOWANCES = (0.05, 0.075, 0.10)
FULL = 0.10
"""The allowance of the recorded runs; lower ones are replays."""
LADDER = ("B0", "A0", "B2", "O1")
"""Baseline, completion alone, a book alone, completion with a book."""


def tests(
    treatment: noise_floor.Panel, control: noise_floor.Panel
) -> dict[str, float]:
    """Paired p-values, theorem-clustered: cost and proofs."""

    def cells(
        panel: noise_floor.Panel,
    ) -> dict[paired.Cell, paired.Observation]:
        return {
            (theorem, str(i)): paired.Observation(d.solved, d.cost)
            for theorem, pair in panel.items()
            for i, d in enumerate(pair)
        }

    a, b = cells(control), cells(treatment)
    assert a.keys() == b.keys(), "unmatched panels"
    deltas = [
        sum(d.solved for d in treatment[t]) - sum(d.solved for d in control[t])
        for t in sorted(control)
    ]
    return dict(
        cost_p=round(paired.cost_cluster_p(a, b, sorted(a), {}), 4),
        proofs_p=round(paired.exact_cluster_p(deltas), 4),
    )


def allowances(
    attempts: Mapping[str, Sequence[stop_rule_replay.Attempt]],
) -> list[dict[str, Any]]:
    """Cost and proofs of each configuration at each allowance, by exact
    replay of its recorded attempts, with the change against the baseline
    at the full allowance and at the same allowance."""
    cells: dict[tuple[str, str, float], stop_rule_replay.Score] = {}
    for arm, rows in attempts.items():
        for stage in STAGES:
            staged = [a for a in rows if a.stage == stage]
            if not staged:
                continue
            for cap in ALLOWANCES:
                rule = (
                    stop_rule_replay.never()
                    if cap >= FULL
                    else stop_rule_replay.allowance(cap)
                )
                cells[(stage, arm, cap)] = stop_rule_replay.score(staged, rule)
    base = arm_names.BASELINE
    out: list[dict[str, Any]] = []
    for (stage, arm, cap), got in cells.items():
        full, same = cells[(stage, base, FULL)], cells[(stage, base, cap)]
        out.append(
            dict(
                stage=stage,
                configuration=arm,
                allowance=cap,
                cost=round(got.cost, 4),
                proofs=got.proofs,
                against_baseline_full=dict(
                    cost_change=round(got.cost / full.cost - 1, 4),
                    proof_change=got.proofs - full.proofs,
                ),
                against_baseline_same=dict(
                    cost_change=round(got.cost / same.cost - 1, 4),
                    proof_change=got.proofs - same.proofs,
                ),
            )
        )
    return sorted(
        out,
        key=lambda r: (
            STAGES.index(r["stage"]),
            r["allowance"],
            LADDER.index(r["configuration"]),
        ),
    )


def cell(panel: noise_floor.Panel) -> dict[str, Any]:
    """Cost and proofs of one 80-attempt panel."""
    draws = [d for pair in panel.values() for d in pair]
    cost = sum(d.cost for d in draws)
    proofs = sum(d.solved for d in draws)
    failed = sum(d.cost for d in draws if not d.solved)
    return dict(
        attempts=len(draws),
        cost=round(cost, 4),
        proofs=proofs,
        failed_cost_share=round(failed / cost, 3),
        cost_per_proof=round(cost / proofs, 4) if proofs else None,
    )


def analyse(
    panels: Mapping[tuple[str, str], noise_floor.Panel],
    band: Mapping[str, Any],
    stops: Mapping[str, Mapping[str, Any]],
    economics: Mapping[str, Any],
    attempts: Mapping[str, Sequence[stop_rule_replay.Attempt]] | None = None,
    inexact: frozenset[tuple[str, str]] = frozenset(),
) -> dict[str, Any]:
    """`band` is `noise_floor`'s `band90`; `stops[agent]` a result of
    `stop_rule_replay.analyse`; `economics` the audit's amortization;
    `attempts` the recorded attempts of the `LADDER` configurations, for
    the equal-allowance table; `inexact` the panels whose cost is an upper
    bound."""
    base = arm_names.BASELINE
    comparisons: list[dict[str, Any]] = []
    for stage in STAGES:
        control = cell(panels[(stage, base)])
        arms = sorted(
            (arm for st, arm in panels if st == stage),
            key=lambda code: (len(arm_names.lineage(code)), code),
        )
        for arm in arms:
            row = cell(panels[(stage, arm)])
            change = row["cost"] / control["cost"] - 1
            gained = row["proofs"] - control["proofs"]
            comparisons.append(
                dict(
                    stage=stage,
                    configuration=arm,
                    **row,
                    cost_change=round(change, 4),
                    cost_outside_band=abs(change) > band["cost_relative"],
                    proof_change=gained,
                    proofs_outside_band=abs(gained) > band["proofs"],
                    cost_is_upper_bound=(stage, arm) in inexact,
                    **(
                        tests(panels[(stage, arm)], panels[(stage, base)])
                        if arm != base
                        else dict(cost_p=None, proofs_p=None)
                    ),
                )
            )
    amortization = cast(
        Mapping[str, Mapping[str, Any]], economics["amortization"]
    )
    books = [
        dict(
            stage=key.split("/")[0],
            configuration=key.split("/")[1],
            compared_with=entry["baseline"],
            preparation_cost=round(float(entry["preparation_cost"]), 2),
            saving_per_problem=round(
                float(entry["inference_saving_per_problem"]), 5
            ),
            pays_back_after=entry["break_even_problems"],
        )
        for key, entry in amortization.items()
    ]
    rules = [
        dict(
            agent=agent,
            rule=selected["rule"],
            train_saving=selected["train_saving"],
            validation_saving=selected["validation_saving"],
            validation_proofs=selected["validation"]["proofs"],
            recorded_validation_proofs=result["recorded"]["validation"][
                "proofs"
            ],
        )
        for agent, result in stops.items()
        for selected in cast(Sequence[Mapping[str, Any]], result["selected"])
        if selected["family"] == COMBINED and selected["rule"] is not None
    ]
    return dict(
        baseline=base,
        band=dict(
            proofs=band["proofs"],
            cost_relative=band["cost_relative"],
            attempts_per_arm=band["attempts_per_arm"],
        ),
        comparisons=comparisons,
        allowances=allowances(attempts) if attempts else [],
        books=sorted(
            books,
            key=lambda b: (STAGES.index(b["stage"]), b["configuration"]),
        ),
        stop_rules=rules,
    )


def _percent(value: float) -> str:
    return f"{100 * value:+.1f}%"


def render(result: Mapping[str, Any]) -> str:
    band = cast(Mapping[str, Any], result["band"])
    comparisons = cast(Sequence[Mapping[str, Any]], result["comparisons"])
    books = cast(Sequence[Mapping[str, Any]], result["books"])
    rules = cast(Sequence[Mapping[str, Any]], result["stop_rules"])
    codes = list(dict.fromkeys(c["configuration"] for c in comparisons))

    def mark(outside: bool) -> str:
        return " (outside)" if outside else ""

    parts = [
        "# Savings: every recorded configuration against the baseline",
        "",
        f"80 attempts per configuration and partition. The band is what two "
        f"identical runs differ by in 90% of cases: ±{band['proofs']} proofs "
        f"and ±{100 * band['cost_relative']:.0f}% of cost. A change marked "
        '"outside" exceeds it. Costs include failed attempts and exclude '
        "the cost of writing a playbook, which a later table gives. The "
        "p-values are the project's paired test: exact sign-flip over "
        "theorems, two-sided; below 0.10 counts as support.",
        "",
        "Evidence: every row is a panel of paid runs of the independent "
        f"audit at the \\$0.10 allowance ({len(comparisons)} panels, "
        f"{sum(c['attempts'] for c in comparisons):,} attempts). "
        "Lower allowances and stop rules are exact replays of those runs.",
        "",
        arm_names.legend(codes),
        "",
    ]
    for stage in STAGES:
        rows = [c for c in comparisons if c["stage"] == stage]
        parts += [
            f"## {stage}X",
            "",
            noise_floor.table(
                (
                    "Configuration",
                    "Cost ($)",
                    "Against the baseline",
                    "p",
                    "Proofs",
                    "Against the baseline",
                    "p",
                    "Spent on failed attempts",
                    "Cost per proof ($)",
                ),
                [
                    (
                        c["configuration"],
                        f"{c['cost']:.2f}"
                        + (
                            " (upper bound)"
                            if c["cost_is_upper_bound"]
                            else ""
                        ),
                        ""
                        if c["configuration"] == result["baseline"]
                        else _percent(c["cost_change"])
                        + mark(c["cost_outside_band"]),
                        "" if c["cost_p"] is None else f"{c['cost_p']:.3f}",
                        c["proofs"],
                        ""
                        if c["configuration"] == result["baseline"]
                        else f"{c['proof_change']:+d}"
                        + mark(c["proofs_outside_band"]),
                        ""
                        if c["proofs_p"] is None
                        else f"{c['proofs_p']:.3f}",
                        f"{100 * c['failed_cost_share']:.0f}%",
                        f"{c['cost_per_proof']:.4f}",
                    )
                    for c in rows
                ],
            ),
            "",
        ]
    replayed = cast(Sequence[Mapping[str, Any]], result["allowances"])
    if replayed:
        parts += [
            "## The same configurations at equal dollar allowances",
            "",
            "By exact replay of the recorded attempts. "
            + arm_names.legend(LADDER)
            + " The October brief's headline (20.6% cheaper on validationX, "
            "27.3% on trainX) is O1 at \\$0.05 against B0 at \\$0.10: "
            "the first column of changes. The second column holds the "
            "allowance equal on both sides.",
            "",
            noise_floor.table(
                (
                    "Partition",
                    "Allowance ($)",
                    "Configuration",
                    "Cost ($)",
                    "Proofs",
                    "Against B0 at $0.10",
                    "Against B0 at the same allowance",
                ),
                [
                    (
                        r["stage"] + "X",
                        f"{r['allowance']:.3f}".rstrip("0"),
                        r["configuration"],
                        f"{r['cost']:.3f}",
                        r["proofs"],
                        f"{_percent(r['against_baseline_full']['cost_change'])}"
                        f", {r['against_baseline_full']['proof_change']:+d}",
                        f"{_percent(r['against_baseline_same']['cost_change'])}"
                        f", {r['against_baseline_same']['proof_change']:+d}",
                    )
                    for r in replayed
                ],
            ),
            "",
        ]
    parts += [
        "## What a playbook costs to write, and when it pays back",
        "",
        "From the audit's amortization. The saving is per problem attempted, "
        "against the same agent without the book; a negative saving never "
        "pays back.",
        "",
        noise_floor.table(
            (
                "Partition",
                "Configuration",
                "Compared with",
                "Preparation ($)",
                "Saving per problem ($)",
                "Pays back after (problems)",
            ),
            [
                (
                    b["stage"] + "X",
                    b["configuration"],
                    b["compared_with"],
                    f"{b['preparation_cost']:.2f}",
                    f"{b['saving_per_problem']:+.5f}",
                    b["pays_back_after"]
                    if b["pays_back_after"] is not None
                    else "never",
                )
                for b in books
            ],
        ),
        "",
        "## Stop rules, by exact replay",
        "",
        "Selected on trainX attempts, then read on validationX attempts. "
        "Replay has no sampling noise: the stopped attempt is a prefix of "
        "the recorded one.",
        "",
        noise_floor.table(
            (
                "Agent",
                "Rule",
                "Saved on trainX",
                "Saved on validationX",
                "validationX proofs kept",
            ),
            [
                (
                    r["agent"],
                    r["rule"],
                    f"{100 * r['train_saving']:.1f}%",
                    f"{100 * r['validation_saving']:.1f}%",
                    f"{r['validation_proofs']} of "
                    f"{r['recorded_validation_proofs']}",
                )
                for r in rules
            ],
        ),
        "",
    ]
    return "\n".join(parts)


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Recorded configurations against the baseline, cost first."
    )
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    panels = noise_floor.load_panels()
    attempts = {
        arm: stop_rule_replay.load_attempts(arm, workers=args.workers)
        for arm in LADDER
    }
    result = analyse(
        panels,
        noise_floor.analyse(panels)["band90"],
        {
            arm: stop_rule_replay.analyse(attempts[arm])
            for arm in (arm_names.BASELINE, arm_names.COMPLETION)
        },
        json.loads(ECONOMICS.read_text()),
        attempts,
        frozenset(audit_cells.inexact_panels()),
    )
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
