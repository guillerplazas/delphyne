"""Complete-panel v2 inference. Legacy verdicts are never rewritten."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from tools.analysis.paired_evaluation import (
    Observation,
    compare,
    cost_cluster_p,
)

from .contracts import Cell, TrialSpec


@dataclass(frozen=True)
class Result:
    cell: Cell
    solved: bool
    cost: float | None
    state: str
    certificate: dict[str, Any] | None = None


def evaluate(
    spec: TrialSpec, rows: Sequence[Result], control: str, arm: str
) -> dict[str, Any]:
    seen: set[str] = set()
    observations: dict[str, dict[tuple[str, str], Observation]] = {
        control: {},
        arm: {},
    }
    expected: dict[str, set[tuple[str, str]]] = {control: set(), arm: set()}
    for c in spec.cells:
        if c.arm in expected:
            expected[c.arm].add((c.problem, str(c.replicate)))
    if not expected[control] or expected[control] != expected[arm]:
        raise ValueError("Treatment and control must register the same panel")
    registered = {c.key for c in spec.cells}
    incomplete: list[str] = []
    for row in rows:
        if row.cell.key in seen or row.cell.key not in registered:
            raise ValueError("Duplicate or unregistered result cell")
        seen.add(row.cell.key)
        if row.cell.arm not in observations:
            continue
        if row.state not in ("complete", "failed") or row.cost is None:
            incomplete.append(row.cell.key)
            continue
        if row.solved and not (
            row.certificate and row.certificate.get("passed") is True
        ):
            raise ValueError("Solve lacks a trusted kernel certificate")
        observations[row.cell.arm][
            (row.cell.problem, str(row.cell.replicate))
        ] = Observation(row.solved, row.cost, row.state == "failed")
    if incomplete:
        return {
            "complete": False,
            "verdict": "incomplete",
            "unresolved": incomplete,
        }
    a, b = observations[control], observations[arm]
    cells = sorted(expected[control])
    theorem_clusters = {name: name for name, _ in cells}
    report = compare(
        a,
        b,
        cells,
        families=theorem_clusters,
        cap_a=spec.normalized_stop,
        cap_b=spec.normalized_stop,
        alpha=spec.alpha,
    )
    report.update(
        protocol=spec.protocol,
        backend=spec.backend,
        cost_basis="normalized_api_tariff"
        if spec.backend == "codex_chatgpt"
        else "api_tariff_liability",
    )
    if not report["complete"]:
        return report
    p_cost = cost_cluster_p(a, b, cells, theorem_clusters)
    report["method_family_sensitivity"] = compare(
        a,
        b,
        cells,
        families=spec.families,
        cap_a=spec.normalized_stop,
        cap_b=spec.normalized_stop,
        alpha=spec.alpha,
    )
    report["method_family_cost_p"] = cost_cluster_p(a, b, cells, spec.families)
    delta = report["solved_b"] - report["solved_a"]
    ratio = report["cost_ratio"]
    practical = ratio is not None and ratio <= 0.90 and delta >= 0
    report.update(
        p_cost_two_sided=p_cost,
        practical_cost_gain=practical,
        statistical_cost_support=p_cost < spec.alpha
        and report["cost_b"] < report["cost_a"],
        statistical_coverage_support=report["p_two_sided"] < spec.alpha
        and delta > 0,
        cost_per_qualified_solve_a=report["cost_a"] / report["solved_a"]
        if report["solved_a"]
        else None,
        cost_per_qualified_solve_b=report["cost_b"] / report["solved_b"]
        if report["solved_b"]
        else None,
        default_promoted=False,
        verdict="review_candidate"
        if practical or delta > 0
        else "inconclusive",
        retention="preserve_patch_and_evidence",
    )
    return report
