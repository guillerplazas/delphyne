"""Read-only study accounting, denominators and reproducible thesis exports."""

import csv
from collections import Counter
import json
import math
from pathlib import Path
from typing import Any

from .artifacts import digest, file_sha, save
from .journal import Journal
from .summary import accounting, combine
from .study_budget import StudyBudget
from .study_runner import read


def output_diagnostics(
    folder: Path, spec: dict[str, Any], budget: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    registration_path = folder / "output-diagnostics/registration.json"
    if (
        file_sha(registration_path)
        != spec["output_control_registration_sha256"]
    ):
        raise ValueError("Output diagnostic registration changed")
    registration = json.loads(registration_path.read_text())
    result_path = folder / "output-diagnostics/result.json"
    result = (
        json.loads(result_path.read_text()) if result_path.exists() else None
    )
    readiness_path = folder / "readiness-smoke/result.json"
    readiness: dict[str, Any] = (
        json.loads(readiness_path.read_text())
        if readiness_path.exists()
        else {"checks": [], "registered": 32, "passed": False}
    )
    rows: list[dict[str, Any]] = []
    for request in budget["requests"]:
        if request["role"] != "diagnostic":
            continue
        index = int(request["id"].split(":")[1])
        detail_path = (
            folder / "output-diagnostics/turns" / f"{index:02}" / "result.json"
        )
        detail: dict[str, Any] = (
            json.loads(detail_path.read_text()) if detail_path.exists() else {}
        )
        settlement: dict[str, Any] = detail.get("settlement") or {}
        rows.append(
            {
                **request,
                "receipt": json.dumps(
                    {
                        "usage": json.loads(request["receipt"] or "null"),
                        "metadata": {
                            "elapsed_seconds": settlement.get(
                                "params", {}
                            ).get("elapsed_seconds")
                        },
                    }
                ),
            }
        )
    bills = accounting({"requests": rows})
    requests: list[dict[str, Any]] = []
    for row in rows:
        index = int(row["id"].split(":")[1])
        requests.extend(
            request_rows(
                {"requests": [row]},
                "output_diagnostics",
                registration["rows"][index]["role"],
            )
        )
    return (
        bills,
        {
            "kind": "output_control",
            "registered": readiness["registered"],
            "checks": [
                dict(
                    r,
                    variant="per_request",
                    first_timeout=bool(r["failures"]),
                    error=None if r["passed"] else str(r.get("error")),
                )
                for r in readiness["checks"]
            ],
            "selected": None,
            "fixed_lifetime": "per_request",
            "readiness": readiness,
            "output": result,
            "registered_output_turns": len(registration["rows"]),
            "metrics": {},
        },
        requests,
    )


def summarize(folder: Path) -> dict[str, Any]:
    spec = read(folder)
    panels: list[dict[str, Any]] = []
    accounts: list[dict[str, Any]] = []
    cells: list[dict[str, Any]] = []
    requests: list[dict[str, Any]] = []
    replays: Counter[str] = Counter()
    for phase in ("qualification", "train", "validation"):
        path = folder / phase
        state = Journal(path / "journal.sqlite3").read()
        usage = accounting(state)
        accounts.append(usage)
        requests.extend(request_rows(state, phase, "solver"))
        panel = {
            "stage": phase,
            "ceiling": spec["ceilings"][phase],
            "registered": len(state.get("cells", [])),
            "attempted": len(state.get("attempts", [])),
            "usage": usage,
        }
        for cell in state.get("cells", []):
            attempts = [
                a for a in state["attempts"] if a["cell"] == cell["id"]
            ]
            attempt = attempts[-1] if attempts else None
            result: dict[str, Any] = (
                json.loads(attempt["result"])
                if attempt and attempt["result"]
                else {}
            )
            bills = [
                q
                for q in state["requests"]
                if attempt and q["attempt"] == attempt["id"]
            ]
            tools: Counter[str] = Counter()
            if attempt:
                evidence = path / "attempts" / attempt["id"]
                replay = evidence / "replay.json"
                replays[
                    "passed"
                    if replay.exists()
                    and json.loads(replay.read_text())["passed"]
                    else "not_passed"
                ] += 1
                for call in sorted(evidence.glob("call-*.json")):
                    data = json.loads(call.read_text())
                    for output in data["response"]["outputs"]:
                        tools.update(
                            t["name"] for t in output.get("tool_calls", [])
                        )
            bill = accounting(
                {"requests": bills, "events": state.get("events", [])}
            )
            cost = (
                sum(q["cost"] for q in bills)
                if all(q["cost"] is not None for q in bills)
                else None
            )
            cells.append(
                {
                    "stage": phase,
                    **json.loads(cell["value"]),
                    "state": attempt["state"] if attempt else "not_started",
                    "solved": result.get("solved", False),
                    "qualified_solve": bool(
                        result.get("solved")
                        and result.get("certificate", {}).get("passed")
                        and cost is not None
                        and cost <= spec["normalized_stop"]
                    ),
                    "cost": cost if attempt else None,
                    "requests": len(bills),
                    "termination": result.get("termination"),
                    "seconds": result.get("elapsed_seconds"),
                    "prover_seconds": result.get("prover_seconds"),
                    "prover_calls": result.get("prover_calls"),
                    "prover_timing_complete": result.get(
                        "prover_timing_complete"
                    ),
                    "overshoot": max(0, cost - spec["normalized_stop"])
                    if cost is not None and attempt
                    else None,
                    "tokens": bill["tokens"] if attempt else None,
                    "tools": dict(tools),
                }
            )
        panels.append(panel)
    opportunities: list[dict[str, Any]] = []
    research_accounts: list[dict[str, Any]] = []
    for slot in spec["slots"]:
        dest = folder / "candidates" / slot["name"]
        state = Journal(dest / "journal.sqlite3").read()
        usage = accounting(state)
        research_accounts.append(usage)
        requests.extend(request_rows(state, slot["name"], "researcher"))
        outcome_path = dest / "outcome.json"
        outcome: dict[str, Any] = (
            json.loads(outcome_path.read_text())
            if outcome_path.exists()
            else {}
        )
        opportunities.append(
            {
                "candidate": slot["name"],
                "hint": slot["hint"],
                "draw": slot["draw"],
                "issued": bool(state.get("requests")),
                "retained": outcome.get(
                    "retained", (dest / "candidate.json").exists()
                ),
                "mechanism_valid": outcome.get("mechanism_valid"),
                "decision": outcome.get(
                    "decision",
                    "unattempted"
                    if not state.get("requests")
                    else "incomplete",
                ),
                "usage": usage,
            }
        )
    new_research = combine(research_accounts)
    new_solver = combine(accounts)
    total = combine([new_research, new_solver])
    budget = StudyBudget(folder, digest(spec)).read()
    diagnostic_bills = accounting({})
    if spec["protocol"] == "ladon-study-2":
        diagnostic_bills, diagnostics, diagnostic_requests = (
            output_diagnostics(folder, spec, budget)
        )
        total = combine([total, diagnostic_bills])
        requests.extend(diagnostic_requests)
    else:
        diagnostics = json.loads(
            (folder / "login-diagnostics/result.json").read_text()
        )
        if (
            file_sha(folder / "login-diagnostics/result.json")
            != spec["diagnostics_sha256"]
        ):
            raise ValueError("Readiness evidence changed after registration")
    unknown_reservations = sum(q["cost"] is None for q in budget["requests"])
    if unknown_reservations > total["unknown_cost_requests"]:
        total.update(
            cost=None, tokens=None, unknown_cost_requests=unknown_reservations
        )
    stopped = folder / "stopped.json"
    finished = folder / "finished.json"
    selection = folder / "selection.json"
    chosen = json.loads(selection.read_text()) if selection.exists() else None
    final_outcome: dict[str, Any] | None = (
        json.loads(finished.read_text()) if finished.exists() else None
    )
    micro = folder / "microbenchmark/result.json"
    selection_path = folder / "research-selection.json"
    if (folder / "benchmark-selection.json").exists():
        selection_path = folder / "benchmark-selection.json"
    research_selection = (
        json.loads(selection_path.read_text())
        if selection_path.exists()
        else None
    )
    comparisons: dict[str, Any] = (
        final_outcome.get("reports", {}) if final_outcome else {}
    )
    issued = [o for o in opportunities if o["issued"]]
    kept = [
        name for name, r in comparisons.items() if r["practical"]["eligible"]
    ]
    issued_names = {o["candidate"] for o in issued}
    fresh_kept = sum(name in issued_names for name in kept)
    discovery = combine([new_research, *accounts[:2], diagnostic_bills])
    break_even: dict[str, Any] = {}
    for name in kept:
        r = comparisons[name]
        saving = (r["cost_a"] - r["cost_b"]) / r["cells"]
        break_even[name] = (
            math.ceil(discovery["cost"] / saving)
            if saving > 0 and discovery["cost"] is not None
            else None
        )
    return {
        "campaign": folder.name,
        "protocol": spec["protocol"],
        "study_identity": digest(spec),
        "status": "stopped"
        if stopped.exists()
        else "finished"
        if finished.exists()
        else "registered",
        "stop": json.loads(stopped.read_text()) if stopped.exists() else None,
        "outcome": final_outcome,
        "selection": chosen,
        "research_selection": research_selection,
        "microbenchmark": json.loads(micro.read_text())
        if micro.exists()
        else None,
        "ceilings": spec["ceilings"],
        "panels": panels,
        "cells": cells,
        "requests": requests,
        "replays": dict(replays),
        "productivity": {
            "registered_opportunities": 8,
            "issued": len(issued),
            "retained": sum(o["retained"] for o in issued),
            "mechanism_valid": sum(bool(o["mechanism_valid"]) for o in issued),
            "unique_benchmarked_arms": len(
                {
                    c["arm"]
                    for c in cells
                    if c["arm"] != "control" and c["state"] != "not_started"
                }
            ),
            "finalists": len(chosen["finalists"]) if chosen else 0,
            "validated_fresh": fresh_kept,
            "validated_reused": sum(
                name.startswith("saved_") for name in kept
            ),
            "issued_hint_groups": len({o["hint"] for o in issued}),
            "cost_per_validated_fresh": new_research["cost"] / fresh_kept
            if new_research["cost"] is not None and fresh_kept
            else None,
        },
        "discovery_usage": discovery,
        "break_even_attempts_new_discovery": break_even,
        "opportunities": opportunities,
        "fresh_hint_groups": 4,
        "new_research": new_research,
        "new_solver": new_solver,
        "new_total": total,
        **(
            {
                "operational_parent": spec["operational_parent"],
                "fresh_since_amendment": {
                    "requests": total["requests"]
                    - spec["operational_parent"]["carried_requests"],
                    "recorded_cost_lower_bound": total[
                        "recorded_cost_lower_bound"
                    ]
                    - spec["operational_parent"]["carried_cost"],
                    "unknown_cost_requests": total["unknown_cost_requests"]
                    - spec["operational_parent"].get(
                        "carried_unknown_requests", 0
                    ),
                },
            }
            if "operational_parent" in spec
            else {}
        ),
        **(
            {
                "prior_diagnostics": spec["prior_diagnostics"],
                "cumulative_with_prior_diagnostics": combine(
                    [total, spec["prior_diagnostics"]["usage"]]
                ),
                "cumulative_discovery_usage": combine(
                    [discovery, spec["prior_diagnostics"]["usage"]]
                ),
                "full_pipeline_break_even": None,
            }
            if "prior_diagnostics" in spec
            else {}
        ),
        **(
            {"new_diagnostics": diagnostic_bills}
            if spec["protocol"] == "ladon-study-2"
            else {}
        ),
        "api_charges": 0,
        "closed_research_receipts": spec.get("closed_research_receipts", []),
        "solver_censoring": spec.get("solver_censoring"),
        "historical_reused": spec["reused"],
        "historical_cost_additive_to_new_only": sum(
            r["historical_cost"] for r in spec["reused"].values()
        ),
        "shared_allowance": budget,
        "diagnostics": diagnostics,
        "default_promoted": False,
        "limitations": [
            *(
                [
                    "Confirmed interrupted solver cells remain consumed with unknown costs. Every registered cell stays in the denominator. Incomplete paired costs make an arm ineligible and inconclusive; they do not show an inferior candidate. Operational coverage and known cost lower bounds are descriptive only.",
                    "The continuation uses output-control-2 after archived output-control-1 observations. Completed trajectories passed replay and a retrospective guard audit; the host change is an operational intervention, not a randomized comparison.",
                    "Missing validation tests retain their place in the Holm family; unavailable p-values remain null.",
                ]
                if spec.get("solver_censoring")
                else []
            ),
            *(
                [
                    "This amendment carries its parent's cells, receipts and reservations forward without redispatch. new_total describes the logical study once; fresh_since_amendment identifies newly consumed inference. Never add the parent ledger to this ledger.",
                    "Completed qualification and proposals are carried forward. The closed research request remains consumed with unknown preparation cost; complete solver panels are required for comparison."
                    if spec.get("closed_research_receipts")
                    else "The interrupted qualification cell resumes its exact paid prefix under the original remaining decisions, cost and active time. Administrative downtime is excluded; replay/restart overhead counts toward active time.",
                ]
                if "operational_parent" in spec
                else []
            ),
            *(
                [
                    "The predecessor cancellation diagnostic retains unknown usage. Combined preparation cost and full-pipeline amortization are unknown; new_total covers this continuation only.",
                    "The 32 readiness checks and two normal-role diagnostics are reused evidence, not fresh successes. Four old-format fixtures and the second cancellation diagnostic were retired before continuation.",
                ]
                if "prior_diagnostics" in spec
                else []
            ),
            "The four task groups form a curated development cohort; sibling proposals are dependent.",
            "Only selected candidates reach evaluation; unselected candidates are not counted as failed validation.",
            "validationX is reused development data; no unseen generalization claim.",
            "The process lifetime was fixed; no lifecycle comparison was performed."
            if spec["protocol"] == "ladon-study-2"
            else "Readiness timings from an incomplete schedule cannot select a lifecycle.",
            "Break-even estimates amortize new diagnostics, proposals, qualification and training usage over the observed saving per future attempt; they assume that saving persists and do not establish equal proof coverage.",
        ],
    }


def request_rows(
    state: dict[str, Any], stage: str, role: str
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for request in state.get("requests", []):
        bill = accounting(
            {"requests": [request], "events": state.get("events", [])}
        )
        tokens = bill["tokens"]
        rows.append(
            {
                "stage": stage,
                "role": role,
                "request": request["id"],
                "cost": request["cost"],
                "input_tokens": tokens["input_tokens"] if tokens else None,
                "cached_input_tokens": tokens["cached_input_tokens"]
                if tokens
                else None,
                "output_tokens": tokens["output_tokens"] if tokens else None,
                "reasoning_tokens": tokens["reasoning_tokens"]
                if tokens
                else None,
                "cached_input_fraction": tokens["cached_input_tokens"]
                / tokens["input_tokens"]
                if tokens and tokens["input_tokens"]
                else None,
                "seconds": bill["recorded_request_seconds"]
                if bill["timed_requests"]
                else None,
            }
        )
    return rows


def markdown(report: dict[str, Any]) -> str:
    diagnostic = report["diagnostics"]
    usage = report["new_total"]
    issued = sum(o["issued"] for o in report["opportunities"])
    lines = [
        f"# Ladon study — {report['campaign']}",
        "",
        f"Status: **{report['status']}**. Default promotion: **no**.",
        "",
    ]
    if report["stop"]:
        lines += [
            f"Stopped during **{report['stop']['phase']}**: {report['stop']['reason']}.",
            "",
        ]
    lines += [
        "## Consumption and denominators",
        "",
        f"New model requests: **{usage['requests']}**. Known normalized usage: **${usage['recorded_cost_lower_bound']:.8f}**; unresolved receipts: **{usage['unknown_cost_requests']}**. API charges: **$0**.",
        "",
        f"Fresh research requests issued: **{issued}/8**, across four registered hint groups. Saved #64/#79 preparation is historical usage and is shown separately in JSON; it is not newly incurred.",
        "",
        "| Stage | Registered | Attempted | Ceiling |",
        "|---|---:|---:|---:|",
    ]
    for panel in report["panels"]:
        lines.append(
            f"| {panel['stage']} | {panel['registered']} | {panel['attempted']} | {panel['ceiling']} |"
        )
    lines += [
        "",
        "The solver ceiling is 516 attempts. Conditional, unregistered panels are not fabricated as observed cells. Failed or incomplete opportunities are never replaced.",
        "",
        "## Readiness and output diagnostics"
        if diagnostic.get("kind") == "output_control"
        else "## Readiness comparison",
        "",
        f"Completed read-only checks: **{len(diagnostic['checks'])}/{diagnostic['registered']}**. Fixed lifecycle: **per request**."
        if diagnostic.get("kind") == "output_control"
        else f"Completed checks: **{len(diagnostic['checks'])}/256**. Selected lifecycle: **{diagnostic['selected'] or 'none'}**.",
        "",
        *(
            []
            if diagnostic.get("kind") == "output_control"
            else [
                "| Lifetime | Checks | First timeouts | Exhausted retries | Other errors | p95 seconds |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        ),
    ]
    for variant, row in diagnostic["metrics"].items():
        p95 = (
            f"{row['p95_seconds']:.3f}"
            if row["p95_seconds"] is not None
            else "unavailable"
        )
        lines.append(
            f"| {variant} | {row['checks']} | {row['first_timeouts']} | {row['exhausted']} | {row['other_errors']} | {p95} |"
        )
    if diagnostic.get("kind") == "output_control":
        outcome: dict[str, Any] = diagnostic["output"] or {}
        lines += [
            "",
            f"Diagnostic opportunities attempted: **{outcome.get('completed', 0)}/{diagnostic['registered_output_turns']}**; passed: **{outcome.get('passed', False)}**. Full receipts: **{report['new_diagnostics']['requests'] - report['new_diagnostics']['unknown_cost_requests']}**. Unstarted: **{outcome.get('unstarted', diagnostic['registered_output_turns'])}**.",
        ]
    if "prior_diagnostics" in report:
        combined = report["cumulative_with_prior_diagnostics"]
        lines += [
            "",
            "The 32 readiness checks and two normal-role checks are reused from the sealed predecessor. They are not new measurements.",
            "",
            f"Including its three diagnostic admissions: **{combined['requests']} requests**, **${combined['recorded_cost_lower_bound']:.8f} known normalized usage**, **{combined['unknown_cost_requests']} unknown receipts**. The cancelled diagnostic is still unknown; full pipeline cost and amortization cannot be reported.",
        ]
    if "operational_parent" in report:
        fresh = report["fresh_since_amendment"]
        lines += [
            "",
            f"The study ledger includes **{report['operational_parent']['carried_requests']} inherited requests**. Fresh since this amendment: **{fresh['requests']} requests**, **${fresh['recorded_cost_lower_bound']:.8f} known usage**. Inherited receipts are counted once; do not add the parent campaign again.",
        ]
    errors = [r for r in diagnostic["checks"] if r["error"]]
    if errors:
        lines += [
            "",
            "Recorded terminal error: `"
            + errors[-1]["error"]
            + "`. Its underlying provider cause is not established.",
        ]
    lines += [
        "",
        "Readiness timings are descriptive. Diagnostic inference precedes solver qualification. Failed or unexercised diagnostic opportunities are never replaced."
        if diagnostic.get("kind") == "output_control"
        else "These timings are descriptive. An incomplete ABBAABBA schedule cannot establish a process-lifetime benefit. No inference is dispatched unless readiness and live qualification both pass.",
        "",
        "## Research and solver outcomes",
        "",
    ]
    if report["outcome"] and report["outcome"].get("reports"):
        for name, row in report["outcome"]["reports"].items():
            lines.append(
                f"- **{name}**: {row['practical']['decision']}; solves {row['solved_b']}/{row['cells']} versus {row['solved_a']}/{row['cells']}; cost ratio {row['cost_ratio']}; primary Holm-adjusted p={row['primary_p_holm']:.4g}."
            )
            lines.append(
                f"  90% theorem-clustered intervals: coverage difference {row['effect_ci90']}; cost ratio {row['cost_ratio_ci90']}. Method-family sensitivity and matched prover timing are retained in summary.json."
            )
    else:
        lines.append(
            "No complete development-evaluation comparison is available. Candidate usefulness remains unmeasured."
        )
    lines += [
        "",
        f"Research productivity: {report['productivity']['mechanism_valid']} mechanism-valid proposals / {issued} issued / 8 registered opportunities; {report['productivity']['validated_fresh']} fresh implementations and {report['productivity']['validated_reused']} reused implementations met the practical validation rules. Sibling proposals share a hint and are not independent observations.",
        "",
        "## Interpretation",
        "",
        *["- " + s for s in report["limitations"]],
        "",
        "Artifacts: summary.json, cells.csv, requests.csv, opportunities.csv, readiness.csv and readiness.pdf/svg/png. Consumption figures separate new research, solver work and historical preparation. Completed comparisons also export cost/coverage and effect figures. All source registrations, receipts, proposals and stop records remain in the campaign directory.",
        "",
    ]
    return "\n".join(lines)


def export(report: dict[str, Any], output: Path) -> Path:
    folder = output / digest(report)[:16]
    index = folder / "manifest.json"
    if index.exists():
        prior = json.loads(index.read_text())
        if any(file_sha(folder / name) != sha for name, sha in prior.items()):
            raise ValueError("Export was modified")
        return folder
    save(folder / "summary.json", report)
    (folder / "summary.md").write_text(markdown(report))
    for name, rows, fallback in (
        (
            "cells",
            report["cells"],
            ["stage", "problem", "replicate", "arm", "state", "cost"],
        ),
        (
            "opportunities",
            [
                {k: v for k, v in o.items() if k != "usage"}
                for o in report["opportunities"]
            ],
            ["candidate", "hint", "issued"],
        ),
        (
            "readiness",
            report["diagnostics"]["checks"],
            ["variant", "block", "cycle"],
        ),
        ("requests", report["requests"], ["stage", "role", "request", "cost"]),
    ):
        with (folder / f"{name}.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(rows[0]) if rows else fallback
            )
            writer.writeheader()
            writer.writerows(rows)
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plot: Any = plt  # Matplotlib's plotting keyword stubs are incomplete.
    plot.rcParams["svg.hashsalt"] = "ladon-study-1"
    fig, ax = plot.subplots(figsize=(9, 4.4), constrained_layout=True)
    rows = report["diagnostics"]["checks"]
    output_control = report["diagnostics"].get("kind") == "output_control"
    variants = [("per_request", "#2673a5")]
    if not output_control:
        variants.append(("per_attempt", "#d77722"))
    for variant, color in variants:
        selected = [
            (i + 1, r) for i, r in enumerate(rows) if r["variant"] == variant
        ]
        ax.scatter(
            [i for i, _ in selected],
            [r["elapsed_seconds"] for _, r in selected],
            s=15,
            color=color,
            label=variant.replace("_", " "),
        )
    timed = [
        (i + 1, r)
        for i, r in enumerate(rows)
        if r["first_timeout"] or r["error"]
    ]
    ax.scatter(
        [i for i, _ in timed],
        [r["elapsed_seconds"] for _, r in timed],
        marker="x",
        s=60,
        color="#a7252b",
        label="timeout or error",
    )
    ax.set_yscale("log")
    ax.set(
        xlabel="Registered readiness check (alternating roles)"
        if output_control
        else "Registered readiness check (ABBAABBA blocks)",
        ylabel="Wall time, seconds (log scale)",
        xlim=(
            0,
            report["diagnostics"]["registered"] + 1 if output_control else 257,
        ),
        title=f"Readiness: {len(rows)}/32 checks; fixed per-request lifetime"
        if output_control
        else f"Readiness: {len(rows)}/256 checks; selected lifecycle: {report['diagnostics']['selected'] or 'none'}",
    )
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(axis="y", alpha=0.25)
    for extension in ("pdf", "svg", "png"):
        metadata: dict[str, Any] = (
            {"CreationDate": None, "ModDate": None}
            if extension == "pdf"
            else {"Date": None}
            if extension == "svg"
            else {}
        )
        fig.savefig(
            folder / f"readiness.{extension}", dpi=180, metadata=metadata
        )
    plt.close(fig)

    def save_figure(fig: Any, name: str) -> None:
        for extension in ("pdf", "svg", "png"):
            metadata = (
                {"CreationDate": None, "ModDate": None}
                if extension == "pdf"
                else {"Date": None}
                if extension == "svg"
                else {}
            )
            fig.savefig(
                folder / f"{name}.{extension}", dpi=180, metadata=metadata
            )
        plot.close(fig)

    fig, ax = plot.subplots(figsize=(8, 4), constrained_layout=True)
    labels = [
        "New research",
        "Qualification",
        "Training",
        "Evaluation",
        "Historical preparation",
    ]
    costs = [
        report["new_research"]["recorded_cost_lower_bound"],
        *[p["usage"]["recorded_cost_lower_bound"] for p in report["panels"]],
        report["historical_cost_additive_to_new_only"],
    ]
    if output_control:
        labels.insert(0, "Output diagnostics")
        costs.insert(0, report["new_diagnostics"]["recorded_cost_lower_bound"])
    ax.barh(labels, costs, color=["#2673a5"] * (len(costs) - 1) + ["#888888"])
    for i, cost in enumerate(costs):
        ax.text(cost, i, f" ${cost:.4f}", va="center")
    ax.set(
        xlabel="Normalized API-equivalent usage, dollars (known lower bound)",
        title="New usage and previously paid preparation",
    )
    ax.set_xlim(right=max(costs, default=1) * 1.22 + 0.01)
    save_figure(fig, "consumption")
    completed: dict[str, Any] = (
        report["outcome"].get("reports", {}) if report["outcome"] else {}
    )
    if completed:
        fig, ax = plot.subplots(figsize=(7, 4.5), constrained_layout=True)
        first = next(iter(completed.values()))
        ax.scatter(
            [first["cost_a"]],
            [first["solved_a"] / first["cells"]],
            marker="s",
            label="control",
        )
        for name, row in completed.items():
            ax.scatter(
                [row["cost_b"]], [row["solved_b"] / row["cells"]], label=name
            )
        ax.set(
            xlabel="All-attempt normalized usage, dollars",
            ylabel="Qualified solve fraction",
            title="Contemporaneous development evaluation",
        )
        ax.legend(fontsize=8)
        save_figure(fig, "cost-coverage")
        fig, axes = plot.subplots(
            1, 2, figsize=(10, 4.5), constrained_layout=True
        )
        for i, (name, row) in enumerate(completed.items()):
            for ax, point, interval in (
                (axes[0], row["effect"], row["effect_ci90"]),
                (axes[1], row["cost_ratio"], row["cost_ratio_ci90"]),
            ):
                if point is not None and interval is not None:
                    ax.plot(interval, [i, i], color="#2673a5")
                    ax.scatter([point], [i], color="#2673a5")
        for ax, reference, label in (
            (axes[0], 0, "Coverage difference"),
            (axes[1], 1, "Cost ratio"),
        ):
            ax.axvline(reference, color="#777777", linestyle="--")
            ax.set(
                yticks=list(range(len(completed))),
                yticklabels=list(completed),
                xlabel=label,
            )
        fig.suptitle("90% theorem-clustered intervals")
        save_figure(fig, "effects")
    save(
        index,
        {p.name: file_sha(p) for p in sorted(folder.iterdir()) if p.is_file()},
    )
    return folder
