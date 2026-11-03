"""Frozen tasks and practical decisions for the eight-proposal study."""

from typing import Any

TASKS: dict[int, dict[str, Any]] = {
    127: {
        "title": "Guarantee submission opportunities",
        "primary": "coverage",
        "mechanism": "In ProposeProofScriptAgentic.parser, advertise no tools after six consecutive tool-only OracleMessage decisions, and on the final available decision (31 previous oracle messages for turn_budget=32). Reset the streak after a non-tool answer. Count decisions, not individual tool calls. Preserve parsing feedback, tools on other turns, and every outer budget. Do not add a nested search or any model request.",
    },
    109: {
        "title": "Bound stale rendered conversation",
        "primary": "cost",
        "mechanism": "Override query_prefix on ProposeProofScriptAgentic. Measure prefix characters as len(json.dumps(pydantic_dump(dp.AnswerPrefix, prefix), ensure_ascii=False, sort_keys=True, separators=(',', ':'))), using delphyne.utils.typing.pydantic_dump. When this size exceeds 24000 characters, omit oldest complete oracle/feedback/tool rounds until within the target, keeping at least the two latest complete rounds and the current round, including their verified proof and tool evidence. Do not change or mutate self.prefix, raw feedback, proof checking, first-request text, or budgets. If the protected recent rounds alone exceed the target, retain them intact. Use a copy for rendering; no generated summaries or extra calls.",
    },
    143: {
        "title": "Bound rendered feedback including errors",
        "primary": "cost",
        "mechanism": "Override query_prefix on ProposeProofScriptAgentic to create display-only copies of failed/incomplete FeedbackMessage records. Bound each rendered feedback to 16000 characters, including error_message, all goals, probes and proof_so_far. Keep the failing tactic, the start of the focused goal, and an omission notice plus SHA-256 of json.dumps(dataclasses.asdict(original_feedback), sort_keys=True, separators=(',', ':')).encode() when truncation occurs. Keep small feedback byte-identical. Preserve the complete original self.prefix and Feedback objects; the host archives that raw evidence. Do not alter Rocq checking, automation, budgets, or unrelated prompt sections.",
    },
    146: {
        "title": "Parse complete typed proof blocks",
        "primary": "coverage",
        "mechanism": "Replace only local proof-block extraction in ProposeProofScriptAgentic.parser. Select the last complete rocq/coq/untyped fenced block, preserving its full body; ignore other languages and incomplete trailing blocks. A closing fence must never become a new opener. Return normal wrapped parse feedback when no eligible complete nonempty block exists. Keep tool parsing and independent proof checks unchanged. Do not edit framework code.",
    },
}


def practical(
    report: dict[str, Any],
    *,
    runtime_ratio: float | None = None,
    runtime_parity: bool = False,
) -> dict[str, Any]:
    if not report.get("complete"):
        return {
            "decision": "inconclusive",
            "eligible": False,
            "reason": "incomplete_panel",
        }
    a, b = report["solved_a"], report["solved_b"]
    ratio = report.get("cost_ratio")
    n = report["cells"]
    cps_a = report["cost_a"] / a if a else None
    cps_b = report["cost_b"] / b if b else None
    cps_ratio = cps_b / cps_a if cps_a and cps_b is not None else None
    routes: list[str] = []
    if ratio is not None and a > 0:
        if ratio <= 0.90 + 1e-12 and b >= a:
            routes.append("efficiency")
        if (
            ratio <= 0.80 + 1e-12
            and a - b <= 0.05 * n + 1e-12
            and cps_ratio is not None
            and cps_ratio <= 0.90 + 1e-12
        ):
            routes.append("accepted_tradeoff")
    if b > a and ratio is not None and ratio <= 1.10 + 1e-12:
        routes.append("coverage")
    if (
        runtime_parity
        and runtime_ratio is not None
        and runtime_ratio <= 0.90
        and b >= a
        and ratio is not None
        and ratio <= 1.05
    ):
        routes.append("prover_runtime")
    # Only evidence excluding a useful direction establishes harmfulness.
    coverage_ci = report.get("effect_ci90") or [-1, 1]
    cost_ci = report.get("cost_ratio_ci90") or [0, float("inf")]
    harmful = not routes and (
        (coverage_ci[1] < -0.05 and cost_ci[0] >= 0.80)
        or (
            report.get("effect_upper90_conservative", 1) <= 0
            and cost_ci[0] > 1.10
        )
    )
    return {
        "decision": "keep_for_review"
        if routes
        else "discard_implementation"
        if harmful
        else "inconclusive",
        "eligible": bool(routes),
        "routes": routes,
        "cost_per_solve_a": cps_a,
        "cost_per_solve_b": cps_b,
        "cost_per_solve_ratio": cps_ratio,
        "default_promoted": False,
    }


def finalists(
    reports: dict[str, dict[str, Any]], hints: dict[str, int]
) -> list[str]:
    eligible = [
        name
        for name, report in reports.items()
        if report.get("practical", {}).get("eligible")
    ]

    def key(name: str) -> tuple[float, int, str]:
        r = reports[name]
        if not r["solved_a"]:
            return (-float(r["solved_b"]), 0, name)
        return (
            r["cost_b"] / r["solved_b"] if r["solved_b"] else float("inf"),
            -r["solved_b"],
            name,
        )

    chosen: list[str] = []
    for name in sorted(eligible, key=key):
        if hints[name] not in {hints[c] for c in chosen}:
            chosen.append(name)
        if len(chosen) == 2:
            break
    return chosen


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    ordered = sorted(pvalues, key=lambda k: (pvalues[k], k))
    out: dict[str, float] = {}
    previous = 0.0
    for i, key in enumerate(ordered):
        previous = max(previous, min(1.0, (len(ordered) - i) * pvalues[key]))
        out[key] = previous
    return out
