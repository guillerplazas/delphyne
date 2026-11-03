"""Read-only pilot accounting and reproducible thesis exports.

Read only registered stages and candidate slots. Never scan benchmark
archives, infer a bill from missing data, or count reused research as new.
"""

from collections import Counter
import csv
from dataclasses import fields
import json
from pathlib import Path
from typing import Any

from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, file_sha, save
from .candidates import reuse_origin
from .contracts import Usage
from .evaluation import evaluate
from .journal import Journal
from .registration import load
from .study import results

TOKEN_FIELDS = tuple(f.name for f in fields(Usage))


def accounting(state: dict[str, Any]) -> dict[str, Any]:
    requests = state.get("requests", [])
    corrections = {
        event["id"].removeprefix("reconcile:"): json.loads(event["value"])
        for event in state.get("events", [])
        if event["id"].startswith("reconcile:")
    }
    tokens = dict.fromkeys(TOKEN_FIELDS, 0)
    unknown, unknown_tokens, seconds, timed = 0, 0, 0.0, 0
    known_cost = 0.0
    for request in requests:
        receipt: dict[str, Any] = (
            json.loads(request["receipt"]) if request["receipt"] else {}
        )
        usage = receipt.get("usage") or corrections.get(request["id"], {}).get(
            "usage"
        )
        if usage is None:
            unknown_tokens += 1
        else:
            checked = Usage(**usage)
            for name in TOKEN_FIELDS:
                tokens[name] += getattr(checked, name)
        if request["cost"] is None:
            unknown += 1
        else:
            known_cost += request["cost"]
        elapsed = receipt.get("metadata", {}).get("elapsed_seconds")
        if elapsed is not None:
            seconds += elapsed
            timed += 1
    return {
        "requests": len(requests),
        "unknown_cost_requests": unknown,
        "unknown_token_requests": unknown_tokens,
        "cost": known_cost if not unknown else None,
        "recorded_cost_lower_bound": known_cost,
        "tokens": tokens if not unknown_tokens else None,
        "recorded_tokens_lower_bound": tokens,
        "recorded_request_seconds": seconds,
        "timed_requests": timed,
    }


def combine(items: list[dict[str, Any]]) -> dict[str, Any]:
    unknown = sum(item["unknown_cost_requests"] for item in items)
    missing_tokens = sum(item["unknown_token_requests"] for item in items)
    cost = sum(item["recorded_cost_lower_bound"] for item in items)
    tokens = {
        name: sum(item["recorded_tokens_lower_bound"][name] for item in items)
        for name in TOKEN_FIELDS
    }
    return {
        "requests": sum(item["requests"] for item in items),
        "unknown_cost_requests": unknown,
        "unknown_token_requests": missing_tokens,
        "cost": cost if not unknown else None,
        "recorded_cost_lower_bound": cost,
        "tokens": tokens if not missing_tokens else None,
        "recorded_tokens_lower_bound": tokens,
        "recorded_request_seconds": sum(
            item["recorded_request_seconds"] for item in items
        ),
        "timed_requests": sum(item["timed_requests"] for item in items),
    }


def panel(folder: Path) -> dict[str, Any]:
    spec = load(folder)
    state = Journal(folder / "journal.sqlite3").read()
    if not state["exists"]:
        raise ValueError("Registered panel has no journal")
    rows = {row.cell.key: row for row in results(folder)}
    cells: list[dict[str, Any]] = []
    replay: Counter[str] = Counter()
    failure: Counter[str] = Counter()
    tools: Counter[str] = Counter()
    for cell in spec.cells:
        row = rows.get(cell.key)
        attempts = [a for a in state["attempts"] if a["cell"] == cell.key]
        result: dict[str, Any] = {}
        if attempts:
            attempt = attempts[-1]
            result = json.loads(attempt["result"]) if attempt["result"] else {}
            evidence = folder / "attempts" / attempt["id"]
            rp = evidence / "replay.json"
            replay[
                "passed"
                if rp.exists() and json.loads(rp.read_text())["passed"]
                else "failed"
                if rp.exists()
                else "not_checked"
            ] += 1
            fp = evidence / "failure.json"
            if fp.exists():
                detail = json.loads(fp.read_text())
                failure[detail["type"]] += 1
                result.setdefault(
                    "elapsed_seconds", detail.get("elapsed_seconds")
                )
            for call in sorted(evidence.glob("call-*.json")):
                data = json.loads(call.read_text())
                for output in data["response"]["outputs"]:
                    calls: list[dict[str, Any]] = (
                        output.get("tool_calls") or []
                    )
                    for tool in calls:
                        tools[tool["name"]] += 1
        certified = bool(
            row and row.certificate and row.certificate.get("passed")
        )
        cells.append(
            {
                "stage": cell.partition,
                "problem": cell.problem,
                "replicate": cell.replicate,
                "arm": cell.arm,
                "state": row.state if row else "not_started",
                "attempts": len(attempts),
                "solved": bool(row and row.solved and certified),
                "qualified_solve": bool(
                    row
                    and row.state == "complete"
                    and row.solved
                    and certified
                    and row.cost is not None
                    and row.cost <= spec.normalized_stop
                ),
                "cost": row.cost if row else None,
                "elapsed_seconds": result.get("elapsed_seconds"),
                "termination": result.get("termination"),
            }
        )
    comparisons: dict[str, Any] = {}
    for arm in sorted({c.arm for c in spec.cells} - {"control"}):
        try:
            comparisons[arm] = evaluate(
                spec, list(rows.values()), "control", arm
            )
        except ValueError as exc:
            comparisons[arm] = {
                "complete": False,
                "verdict": "invalid",
                "error": str(exc),
            }
    complete = all(
        c["state"] in ("complete", "failed") and c["cost"] is not None
        for c in cells
    ) and all(r["complete"] for r in comparisons.values())
    return {
        "registration": spec.identity,
        "journal_digest": digest(state),
        "backend": spec.backend,
        "complete": complete,
        "expected": len(spec.cells),
        "attempted": sum(bool(c["attempts"]) for c in cells),
        "states": dict(Counter(c["state"] for c in cells)),
        "accounting": accounting(state),
        "cells": cells,
        "comparisons": comparisons,
        "replay": dict(replay),
        "failures": dict(failure),
        "model_requested_tools": dict(tools),
    }


def summarize(folder: Path) -> dict[str, Any]:
    study = json.loads((folder / "study.json").read_text())
    stop_path = folder / "stopped.json"
    stopped = json.loads(stop_path.read_text()) if stop_path.exists() else None
    audits = [
        json.loads(path.read_text())
        for path in sorted((folder / "diagnostics").glob("*.json"))
    ]
    panels = {
        stage: panel(folder / stage)
        for stage in ("qualification", "train", "validation")
        if (folder / stage / "registration.json").exists()
    }
    candidates: list[dict[str, Any]] = []
    research: list[dict[str, Any]] = []
    historical: list[dict[str, Any]] = []
    for index, hint in enumerate(study["hints"]):
        name = f"candidate_{index + 1}"
        dest = folder / "candidates" / name
        reused = study.get("reused_candidates", {}).get(str(hint))
        candidate: dict[str, Any] = {
            "arm": name,
            "hint": hint,
            "source": "reused" if reused else "fresh",
            "retained": (dest / "candidate.json").exists(),
            "state": "not_started",
        }
        if reused:
            origin = OMPHALOS_ROOT / reused["origin"]
            if reuse_origin(origin, hint) != reused:
                raise ValueError("Historical research evidence changed")
            bill = accounting(Journal(origin / "journal.sqlite3").read())
            historical.append(bill)
            candidate.update(
                state="retained" if candidate["retained"] else "planned_reuse",
                origin=reused,
                historical_accounting=bill,
            )
        else:
            state = Journal(dest / "journal.sqlite3").read()
            bill = accounting(state)
            research.append(bill)
            candidate["new_accounting"] = bill
            if state["exists"]:
                candidate["journal_digest"] = digest(state)
                attempts = state["attempts"]
                candidate["state"] = (
                    attempts[-1]["state"] if attempts else "registered"
                )
        gate = folder / "train/candidate-gates" / (name + ".json")
        gate_record: dict[str, Any] = (
            json.loads(gate.read_text()) if gate.exists() else {}
        )
        candidate["synthetic_gate"] = gate_record.get("passed")
        mechanism = gate_record.get("mechanism", {}).get("passed")
        relevant = [a for a in audits if a.get("candidate") == name]
        for audit in relevant:
            if audit["candidate_sha"] != file_sha(dest / "candidate.json"):
                raise ValueError(
                    "Mechanism audit references another candidate"
                )
        candidate["mechanism_audits"] = relevant
        candidate["mechanism_passed"] = (
            all(a["passed"] for a in relevant) and mechanism is not False
            if relevant
            else mechanism
        )
        validation = (
            panels.get("validation", {}).get("comparisons", {}).get(name)
        )
        candidate["validation_practical_success"] = (
            bool(
                validation["practical_cost_gain"]
                or (
                    validation["solved_b"] > validation["solved_a"]
                    and validation["cost_ratio"] is not None
                    and validation["cost_ratio"] <= 1.10
                )
            )
            if validation and validation["complete"]
            else None
        )
        if candidate["retained"]:
            record = json.loads((dest / "candidate.json").read_text())
            candidate.update(
                title=record["proposal"]["title"],
                branch=record["branch"],
                changed_files=sorted(record["changed"]),
                candidate_sha=file_sha(dest / "candidate.json"),
            )
        candidates.append(candidate)
    selection_path = folder / "selection.json"
    selection = (
        json.loads(selection_path.read_text())
        if selection_path.exists()
        else None
    )
    qualified = (folder / "qualification/qualification.json").exists()
    finished = (
        not stopped
        and qualified
        and selection is not None
        and all(p["complete"] for p in panels.values())
        and (selection["finalist"] is None or "validation" in panels)
    )
    observations = sorted(
        (
            json.loads(p.read_text())
            for p in (folder / "telemetry").glob("*.json")
        ),
        key=lambda observation: observation.get(
            "ended_at", observation["started_at"]
        ),
    )
    totals = combine([p["accounting"] for p in panels.values()] + research)
    fresh = [c for c in candidates if c["source"] == "fresh"]
    status = "stopped" if stopped else "incomplete"
    if finished:
        assert selection is not None
        status = (
            "finished_without_finalist"
            if selection["finalist"] is None
            else "completed"
        )
    return {
        "schema_version": 2,
        "campaign": folder.name,
        "study_sha": file_sha(folder / "study.json"),
        "backend": study["backend"],
        "cost_basis": "normalized_api_tariff"
        if study["backend"] == "codex_chatgpt"
        else "api_tariff_liability",
        "api_charge": 0
        if study["backend"] == "codex_chatgpt"
        else totals["cost"],
        "finished": finished,
        "status": status,
        "stop_record": stopped,
        "benchmark_attempt_ceiling": study["benchmark_attempt_ceiling"],
        "expected_stage_maxima": study["expected_attempts"],
        "registered_cells": sum(p["expected"] for p in panels.values()),
        "attempted_cells": sum(p["attempted"] for p in panels.values()),
        "new_research_request_ceiling": study.get(
            "new_research_request_ceiling", 2
        ),
        "new_consumption": totals,
        "new_research": combine(research),
        "new_solver": combine([p["accounting"] for p in panels.values()]),
        "historical_research_reused": combine(historical),
        "proposal_yield": {
            "fresh_requests": sum(
                c["new_accounting"]["requests"] for c in fresh
            ),
            "fresh_retained": sum(c["retained"] for c in fresh),
            "fresh_gates_passed": sum(
                c["synthetic_gate"] is True
                and c["mechanism_passed"] is not False
                for c in fresh
            ),
            "fresh_synthetic_gates_passed": sum(
                c["synthetic_gate"] is True for c in fresh
            ),
            "fresh_mechanism_failures": sum(
                c["mechanism_passed"] is False for c in fresh
            ),
            "fresh_validated": sum(
                c["validation_practical_success"] is not None for c in fresh
            ),
            "fresh_validation_practical_successes": sum(
                c["validation_practical_success"] is True for c in fresh
            ),
            "reused_candidates": len(candidates) - len(fresh),
        },
        "selection": selection,
        "candidates": candidates,
        "panels": panels,
        "stage_observations": observations,
        "recorded_stage_seconds": sum(
            o.get("elapsed_seconds", 0) for o in observations
        ),
        "limitations": [
            "One exploratory campaign; validationX is reused development data.",
            "Replicates are repeated draws, not independent theorems.",
            "Subscription normalization is not a cash charge.",
            "Quota observations include other account activity and window resets.",
            "Tool counts describe model requests, not verified Rocq execution counts.",
            "No automatic promotion; campaign count follows the recorded user authorization.",
        ],
        "default_promoted": False,
    }


def _money(value: float | None) -> str:
    return "unknown" if value is None else f"${value:.8f}"


def markdown(report: dict[str, Any]) -> str:
    total = report["new_consumption"]
    lines = [
        f"# Ladon pilot: {report['campaign']}",
        "",
        f"Status: **{report['status']}**. "
        f"Benchmark attempts: {report['attempted_cells']}/"
        f"{report['registered_cells']} registered; "
        f"ceiling {report['benchmark_attempt_ceiling']}.",
        "",
        f"New usage: **{_money(total['cost'])}** ({report['cost_basis']}); "
        f"{total['requests']} requests; API charge {_money(report['api_charge'])}.",
        f"Recorded cost lower bound: {_money(total['recorded_cost_lower_bound'])}; "
        f"unknown-cost requests: {total['unknown_cost_requests']}.",
        f"Recorded stage wall time: {report['recorded_stage_seconds']:.1f} seconds.",
        "",
        "## Consumption",
        "",
        "| Component | Requests | Cost |",
        "|---|---:|---:|",
    ]
    for stage, p in report["panels"].items():
        a = p["accounting"]
        lines.append(f"| {stage} | {a['requests']} | {_money(a['cost'])} |")
    for label, key in (
        ("New research", "new_research"),
        ("Historical reused research", "historical_research_reused"),
    ):
        a = report[key]
        lines.append(f"| {label} | {a['requests']} | {_money(a['cost'])} |")
    lines += [
        "",
        f"New token counters: `{json.dumps(total['tokens'], sort_keys=True)}`.",
        "",
        "## Candidate lineage",
        "",
        "| Arm | Hint | Origin | Retained | Recorded synthetic gate | Mechanism audit |",
        "|---|---:|---|---|---|---|",
    ]
    for c in report["candidates"]:
        lines.append(
            f"| {c['arm']} | {c['hint']} | {c['source']} | {c['retained']} | {c['synthetic_gate']} | {c['mechanism_passed']} |"
        )
    if report["stop_record"]:
        lines += [
            "",
            "## Why the pilot stopped",
            "",
            report["stop_record"]["reason"],
            "",
            report["stop_record"]["action"],
            "",
            "Post-registration audits preserve the original gate results; "
            "they do not retroactively turn them into pre-run checks.",
        ]
    lines += ["", "## Solver comparisons", ""]
    for stage, p in report["panels"].items():
        for arm, result in p["comparisons"].items():
            if not result["complete"]:
                lines.append(
                    f"- {stage}/{arm}: incomplete; no improvement verdict."
                )
            else:
                lines.append(
                    f"- {stage}/{arm}: control {result['solved_a']}/{result['cells']}, "
                    f"candidate {result['solved_b']}/{result['cells']} qualified solves; "
                    f"cost ratio {result['cost_ratio']}; "
                    f"90% descriptive interval {result['cost_ratio_ci90']}; "
                    f"coverage difference {100 * result['effect']:.2f} percentage points."
                )
                lines.append(
                    f"  Cost p={result['p_cost_two_sided']:.6g}; coverage p={result['p_two_sided']:.6g}. "
                    f"Mean paired cost difference {_money(result['mean_cost_difference'])}, "
                    f"90% interval {result['mean_cost_difference_ci90']}. "
                    f"Method-family cost p={result['method_family_cost_p']:.6g}."
                )
    lines += ["", "## Reliability and quota", ""]
    for stage, p in report["panels"].items():
        lines.append(
            f"- {stage}: states `{json.dumps(p['states'])}`; replay `{json.dumps(p['replay'])}`; failures `{json.dumps(p['failures'])}`."
        )
    for observation in report["stage_observations"]:
        q = observation["quota"]
        lines.append(
            f"- {observation['stage']} {'end' if 'ended_at' in observation else 'start'}: `{json.dumps(q, sort_keys=True)}`."
        )
    lines += [
        "",
        "## Interpretation",
        "",
        *[f"- {s}" for s in report["limitations"]],
        "",
    ]
    return "\n".join(lines)


def export(report: dict[str, Any], destination: Path) -> Path:
    """Each report version gets a content-addressed directory."""
    root = destination.resolve() / digest(report)[:16]
    if not root.is_relative_to(OMPHALOS_ROOT):
        raise ValueError("Exports must stay inside Omphalos")
    receipt = root / "manifest.json"
    if receipt.exists():
        manifest = json.loads(receipt.read_text())
        if manifest["summary_digest"] != digest(report) or any(
            file_sha(root / name) != sha
            for name, sha in manifest["files"].items()
        ):
            raise ValueError("An existing report export was modified")
        return root
    save(root / "summary.json", report)
    (root / "summary.md").write_text(markdown(report))
    cells = [c for p in report["panels"].values() for c in p["cells"]]
    with (root / "cells.csv").open("w", newline="") as stream:
        writer: csv.DictWriter[str] = csv.DictWriter(
            stream,
            fieldnames=list(cells[0])
            if cells
            else ["stage", "problem", "replicate", "arm", "state"],
        )
        writer.writeheader()
        writer.writerows(cells)
    consumption: list[dict[str, Any]] = [
        {"component": name, **p["accounting"]}
        for name, p in report["panels"].items()
    ] + [
        {"component": key, **report[key]}
        for key in ("new_research", "historical_research_reused")
    ]
    with (root / "consumption.csv").open("w", newline="") as stream:
        names: tuple[str, ...] = (
            "component",
            "requests",
            "cost",
            "recorded_cost_lower_bound",
            "unknown_cost_requests",
            "recorded_request_seconds",
            "timed_requests",
        )
        writer = csv.DictWriter(
            stream, fieldnames=names, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(consumption)
    _figures(report, root, consumption)
    save(
        root / "manifest.json",
        {
            "summary_digest": digest(report),
            "files": {
                p.name: file_sha(p)
                for p in sorted(root.iterdir())
                if p.is_file() and p.name != "manifest.json"
            },
        },
    )
    return root


def _figures(
    report: dict[str, Any], root: Path, consumption: list[dict[str, Any]]
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plotting: Any = plt  # Matplotlib's array/artist stubs are incomplete.
    fig, ax = plotting.subplots(figsize=(7, 3.5), layout="constrained")
    ax.barh(
        [r["component"].replace("_", " ") for r in consumption],
        [r["recorded_cost_lower_bound"] for r in consumption],
    )
    ax.set_xlabel("API-equivalent dollars (recorded lower bound)")
    ax.set_title("Pilot consumption; historical reuse shown separately")
    for suffix in ("svg", "pdf", "png"):
        fig.savefig(root / f"consumption.{suffix}", dpi=160)
    plt.close(fig)
    stage = "validation" if "validation" in report["panels"] else "train"
    if stage not in report["panels"]:
        return
    p = report["panels"][stage]
    if not p["complete"]:
        return
    fig, ax = plotting.subplots(figsize=(6, 4), layout="constrained")
    for arm in sorted({c["arm"] for c in p["cells"]}):
        cells = [c for c in p["cells"] if c["arm"] == arm]
        x = sum(c["cost"] for c in cells)
        y = 100 * sum(c["qualified_solve"] for c in cells) / len(cells)
        ax.scatter([x], [y], label=arm)
    ax.set(
        xlabel="All-attempt API-equivalent dollars",
        ylabel="Qualified coverage (%)",
        title=f"{stage.capitalize()} development comparison",
    )
    ax.legend()
    for suffix in ("svg", "pdf", "png"):
        fig.savefig(root / f"cost-coverage.{suffix}", dpi=160)
    plt.close(fig)
    fig, ax = plotting.subplots(figsize=(6, 4), layout="constrained")
    for arm, result in p["comparisons"].items():
        ratio = result.get("cost_ratio")
        interval = result.get("cost_ratio_ci90")
        if ratio is None or interval is None:
            continue
        effect = 100 * result["effect"]
        coverage = [100 * v for v in result["effect_ci90"]]
        ax.errorbar(
            [ratio],
            [effect],
            fmt="o",
            capsize=4,
            label=arm,
            xerr=[
                [max(0, ratio - interval[0])],
                [max(0, interval[1] - ratio)],
            ],
            yerr=[
                [max(0, effect - coverage[0])],
                [max(0, coverage[1] - effect)],
            ],
        )
    ax.axvline(1, color="gray", linestyle="--", linewidth=1)
    ax.axhline(0, color="gray", linestyle="--", linewidth=1)
    ax.set(
        xlabel="Candidate / control all-attempt cost",
        ylabel="Coverage difference (percentage points)",
        title=f"{stage.capitalize()}: marginal descriptive 90% intervals",
    )
    ax.legend()
    for suffix in ("svg", "pdf", "png"):
        fig.savefig(root / f"paired-effects.{suffix}", dpi=160)
    plt.close(fig)
