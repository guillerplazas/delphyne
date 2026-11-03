"""Rebuild the night study from journals; no inference during reporting."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
import csv
import json
from pathlib import Path
import time
from typing import Any, cast
from unittest.mock import patch

from runtime.paths import OMPHALOS_ROOT

from .actions import provider_payload
from .artifacts import digest, save
from .concurrent import ConcurrentBudget
from .contracts import ConcurrentTrialSpec
from .inference import Broker
from .journal import Journal
from .registration import load
from .runner import replay_cell
from .task_contracts import holm


def read(path: Path) -> Any:
    return json.loads(path.read_text()) if path.exists() else None


def exposure(
    folder: Path, spec: ConcurrentTrialSpec, arm: str, params: dict[str, Any]
) -> dict[str, Any]:
    from tools.reports.ladon_mechanism_exposure import audit_attempt

    cells = {c.key: c for c in spec.cells}
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for a in Journal(folder / "journal.sqlite3").read()["attempts"]:
        cell = cells[a["cell"]]
        if cell.arm != arm or a["state"] != "complete":
            continue
        try:
            item = audit_attempt(
                folder,
                a["id"],
                asdict(cell),
                spec.max_decisions,
                spec.normalized_stop,
                True,
                require_submission=True,
                history_limit=params["history_limit"],
                tool_streak=params["tool_streak"],
            )
            rows.append(item)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            failures.append({"attempt": a["id"], "error": str(exc)})
    exposed = {
        r["problem"]
        for r in rows
        if any(d.get("mechanism_exposed") for d in r["rows"])
    }
    value = {
        "audited_complete_attempts": len(rows),
        "exposed_theorems": len(exposed),
        "exposed_theorem_names": sorted(exposed),
        "exposed_decisions": sum(
            bool(d.get("mechanism_exposed")) for r in rows for d in r["rows"]
        ),
        "decisions": sum(len(r["rows"]) for r in rows),
        "audit_errors": failures,
        "fresh_inference": 0,
    }
    save(
        folder / "mechanisms" / (arm + ".json"),
        {**value, "attempts": rows},
        immutable=False,
    )
    return value


def audit(
    root: Path,
    *,
    phases: tuple[str, ...] = ("qualification", "train", "validation"),
) -> dict[str, Any]:
    record = read(root / "study.json")
    report_deadline = record["report_deadline"]
    if (root / "execution-extension.json").exists():
        from .concurrent import execution_window

        report_deadline = execution_window(root, record)["report_deadline"]
    rows: list[dict[str, Any]] = []
    jobs: list[tuple[Path, ConcurrentTrialSpec, dict[str, Any]]] = []
    for phase in phases:
        folder = root / phase
        if not (folder / "registration.json").exists():
            continue
        spec = cast(ConcurrentTrialSpec, load(folder))
        for attempt in Journal(folder / "journal.sqlite3").read()["attempts"]:
            if attempt["state"] == "complete":
                jobs.append((folder, spec, attempt))

    def replay(
        job: tuple[Path, ConcurrentTrialSpec, dict[str, Any]],
    ) -> dict[str, Any]:
        folder, spec, attempt = job
        evidence = folder / "attempts" / attempt["id"]
        cell = next(c for c in spec.cells if c.key == attempt["cell"])
        existing = read(evidence / "replay.json")
        if existing is not None:
            outcome: dict[str, Any] = {
                **existing,
                **cast(
                    dict[str, Any], read(evidence / "replay-error.json") or {}
                ),
            }
        elif time.time() + spec.cell_seconds > report_deadline:
            outcome = {
                "passed": False,
                "not_run": True,
                "reason": "report_deadline_reserve",
                "fresh_inference": 0,
            }
        else:
            try:
                outcome = replay_cell(
                    folder,
                    folder / "snapshots" / cell.arm,
                    spec,
                    attempt["id"],
                    diagnostics=evidence / "replay-diagnostics",
                )
            except Exception as exc:
                failure = {
                    "passed": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "fresh_inference": 0,
                }
                # replay_cell may save a failed comparison before raising.
                # Preserve that immutable measurement and record its error
                # separately, so one mismatch cannot abort the whole audit.
                saved = read(evidence / "replay.json")
                if saved is None:
                    save(evidence / "replay.json", failure)
                    outcome = failure
                else:
                    save(evidence / "replay-error.json", failure)
                    outcome = {**saved, **failure}
        return {
            "phase": folder.name,
            "attempt": attempt["id"],
            "cell": asdict(cell),
            **outcome,
        }

    def forbidden(*_: Any, **__: Any) -> Any:
        raise AssertionError("Offline replay attempted provider dispatch")

    started = time.time()

    def checkpoint(status: str) -> None:
        save(
            root / "audit-status.json",
            {
                "status": status,
                "started_at": started,
                "updated_at": time.time(),
                "phases": list(phases),
                "expected": len(jobs),
                "checked": len(rows),
                "passed": sum(r["passed"] for r in rows),
                "failed": sum(
                    not r["passed"] and not r.get("not_run") for r in rows
                ),
                "fresh_inference": 0,
            },
            immutable=False,
        )

    checkpoint("running")
    with (
        patch.object(Broker, "_ready_login", forbidden),
        patch.object(Broker, "_api", forbidden),
        ThreadPoolExecutor(max_workers=4) as pool,
    ):
        futures = [pool.submit(replay, job) for job in jobs]
        for future in as_completed(futures):
            rows.append(future.result())
            checkpoint("running")
    rows.sort(key=lambda r: (r["phase"], r["attempt"]))
    value = {
        "passed": bool(rows) and all(r["passed"] for r in rows),
        "passed_trajectories": sum(r["passed"] for r in rows),
        "failed_trajectories": sum(
            not r["passed"] and not r.get("not_run") for r in rows
        ),
        "not_run": sum(bool(r.get("not_run")) for r in rows),
        "completed_trajectories": len(rows),
        "rows": rows,
        "fresh_inference": 0,
    }
    save(root / "replay-audit.json", value, immutable=False)
    checkpoint("finished")
    return value


def supported_primary(report: dict[str, Any], adjusted_p: float) -> bool:
    """Statistical support requires a favorable registered primary effect."""
    if not report.get("complete") or not report.get("exposure_eligible"):
        return False
    favorable = (
        report["cost_b"] < report["cost_a"]
        if report.get("primary_endpoint") == "cost"
        else report["solved_b"] > report["solved_a"]
        if report.get("primary_endpoint") == "coverage"
        else False
    )
    return bool(favorable and adjusted_p < 0.10)


def summarize(root: Path) -> dict[str, Any]:
    record = read(root / "study.json")
    budget = ConcurrentBudget(root, digest(record)).read()
    stages: dict[str, Any] = {}
    attempts: list[dict[str, Any]] = []
    first_requests: list[dict[str, Any]] = []
    for name in record["stages"]:
        folder = root / name
        state = Journal(folder / "journal.sqlite3").read()
        if not state["exists"]:
            continue
        spec = load(folder)
        cells = {c.key: c for c in spec.cells}
        initial: dict[tuple[str, int], dict[str, dict[str, Any]]] = {}
        for a in state["attempts"]:
            cell = cells[a["cell"]]
            result: dict[str, Any] = (
                json.loads(a["result"]) if a["result"] else {}
            )
            calls = [q for q in state["requests"] if q["attempt"] == a["id"]]
            known = all(q["cost"] is not None for q in calls)
            cost = sum(q["cost"] for q in calls) if known else None
            qualified = bool(
                result.get("solved")
                and result.get("certificate", {}).get("passed")
                and cost is not None
                and cost <= spec.normalized_stop
            )
            attempts.append(
                {
                    "stage": name,
                    "attempt": a["id"],
                    **asdict(cell),
                    "state": a["state"],
                    "qualified": qualified,
                    "known_cost": cost,
                    "known_cost_lower_bound": sum(
                        q["cost"] or 0 for q in calls
                    ),
                    "unknown_receipts": sum(q["cost"] is None for q in calls),
                    "requests": len(calls),
                    "elapsed_seconds": result.get("elapsed_seconds"),
                    "prover_seconds": result.get("prover_seconds"),
                    "termination": result.get("termination"),
                    "error_type": result.get("error_type"),
                }
            )
            first = read(folder / "attempts" / a["id"] / "call-0000.json")
            if first and spec.role == "solver":
                initial.setdefault((cell.problem, cell.replicate), {})[
                    cell.arm
                ] = provider_payload(
                    first["request"], contract="typed-actions-3"
                )
        for (problem, draw), arms in initial.items():
            if "control" not in arms:
                continue
            for arm, payload in arms.items():
                if arm != "control":
                    first_requests.append(
                        {
                            "phase": name,
                            "problem": problem,
                            "draw": draw,
                            "arm": arm,
                            "equal": payload == arms["control"],
                            "control_sha256": digest(arms["control"]),
                            "candidate_sha256": digest(payload),
                        }
                    )
        stages[name] = {
            "registered": len(spec.cells),
            "consumed": len(state["attempts"]),
            "complete": sum(
                a["state"] == "complete" for a in state["attempts"]
            ),
            "failed": sum(a["state"] == "failed" for a in state["attempts"]),
            "censored": sum(
                a["state"] not in ("complete", "failed", "running")
                for a in state["attempts"]
            ),
            "unstarted": len(spec.cells) - len(state["attempts"]),
            "timing": read(folder / "timing.json"),
        }
    comparisons: dict[str, dict[str, Any]] = (
        read(root / "validation/comparisons.json") or {}
    )
    selection: dict[str, Any] = read(root / "selection.json") or {}
    endpoint_arms: dict[str, str | None] = {
        "history": "h109_existing",
        "submission": "h127_existing",
        "fresh": selection.get("finalist"),
    }
    pvalues: dict[str, float] = {}
    for slot, arm in endpoint_arms.items():
        r = comparisons.get(arm, {}) if arm is not None else {}
        endpoint = r.get("primary_endpoint")
        pvalues[slot] = (
            r.get(
                "p_cost_two_sided" if endpoint == "cost" else "p_two_sided",
                1.0,
            )
            if r.get("complete")
            else 1.0
        )
    adjusted = holm(pvalues)
    for slot, arm in endpoint_arms.items():
        if arm is not None and arm in comparisons:
            comparisons[arm]["primary_p_holm"] = adjusted[slot]
            comparisons[arm]["statistical_support"] = supported_primary(
                comparisons[arm], adjusted[slot]
            )
    terminal = read(root / "finished.json") or read(root / "stopped.json")
    start = read(root / "live-window.json")
    elapsed = (
        max(
            0,
            (
                terminal.get("ended_at", terminal.get("at"))
                if terminal
                else time.time()
            )
            - start["started_at"],
        )
        if start
        else 0
    )
    receipts = budget["requests"]
    paired: dict[tuple[str, str, int], set[str]] = {}
    for a in attempts:
        if (
            a["stage"] in ("train", "validation")
            and a["state"] in ("complete", "failed")
            and a["known_cost"] is not None
        ):
            paired.setdefault(
                (a["stage"], a["problem"], a["replicate"]), set()
            ).add(a["arm"])
    pairs = sum(len(arms) - 1 for arms in paired.values() if "control" in arms)
    return {
        "campaign": root.name,
        "protocol": record["protocol"],
        "generated_at": time.time(),
        "status": "finished"
        if (root / "finished.json").exists()
        else "stopped"
        if terminal
        else "running"
        if start
        else "prepared",
        "terminal": terminal,
        "elapsed_live_seconds": elapsed,
        "complete_matched_pairs": pairs,
        "matched_pairs_per_hour": pairs * 3600 / elapsed if elapsed else None,
        "solver_attempts": sum(
            a["role"] == "solver" for a in budget["attempts"]
        ),
        "research_requests": sum(q["role"] == "researcher" for q in receipts),
        "admissions": len(receipts),
        "known_cost_lower_bound": sum(q["cost"] or 0 for q in receipts),
        "unknown_receipts": sum(
            q["receipt"] is not None and q["cost"] is None for q in receipts
        ),
        "pending_receipts": sum(q["receipt"] is None for q in receipts),
        "api_charges": 0,
        "quota": read(root / "quota-state.json"),
        "stages": stages,
        "attempts": attempts,
        "training_comparisons": read(root / "train/comparisons.json"),
        "validation_comparisons": comparisons,
        "selection": selection,
        "validation_schedule": read(root / "validation-schedule.json"),
        "first_requests": first_requests,
        "replays": read(root / "replay-audit.json"),
        "audit_status": read(root / "audit-status.json"),
        "capacity_events": read(root / "capacity-events.json") or [],
        "default_promoted": False,
        "generalization_established": False,
    }


def export(root: Path) -> dict[str, Any]:
    value = summarize(root)
    out = OMPHALOS_ROOT / "report/ladon_v2" / root.name
    save(out / "summary.json", value, immutable=False)
    if value["attempts"]:
        with (out / "attempts.csv").open("w") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(value["attempts"][0])
            )
            writer.writeheader()
            writer.writerows(value["attempts"])
    lines = [
        "# Ladon: October 1 night campaign",
        "",
        f"Status: **{value['status']}**. Solver attempts: {value['solver_attempts']}/380; research requests: {value['research_requests']}/2.",
        "",
        f"Admissions: {value['admissions']}; terminal unknown receipts: {value['unknown_receipts']}; pending: {value['pending_receipts']}. Known normalized usage: ${value['known_cost_lower_bound']:.8f}; API charges: zero.",
        "",
        "Subscription percentage is shared account telemetry. Normalized dollars are not subscription charges. ValidationX is reused development data; no generalization or default promotion is claimed.",
        "",
        "## Stage denominators",
        "",
        "| Stage | Registered | Consumed | Complete | Censored | Unstarted |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, s in value["stages"].items():
        lines.append(
            f"| {name} | {s['registered']} | {s['consumed']} | {s['complete']} | {s['censored']} | {s['unstarted']} |"
        )
    lines += [
        "",
        "## Candidate evidence",
        "",
        "| Phase / candidate | Complete | Proofs candidate/control | Cost ratio | Exposed theorems | Decision |",
        "|---|---|---|---|---:|---|",
    ]
    for phase, reports in (
        ("train", value["training_comparisons"]),
        ("validation", value["validation_comparisons"]),
    ):
        phase_reports: dict[str, dict[str, Any]] = reports or {}
        for name, r in phase_reports.items():
            lines.append(
                f"| {phase} / {name} | {r.get('complete', False)} | {r.get('solved_b', 'unknown')}/{r.get('solved_a', 'unknown')} | {r.get('cost_ratio', 'unknown')} | {r['mechanism']['exposed_theorems']} | {r['practical']['decision']} |"
            )
    lines += [
        "",
        "Actual exposure is required for attribution. A practical screen is separate from statistical support; unexposed, missing-cost and incomplete comparisons cannot establish economic benefit.",
        "",
        "## Robustness and timing",
        "",
        f"Live elapsed hours: {value['elapsed_live_seconds'] / 3600:.3f}; complete matched comparisons: {value['complete_matched_pairs']}; observed capacity events: {len(value['capacity_events'])}.",
    ]
    replay = value["replays"]
    if replay:
        lines.append(
            f"Strict replay: {replay['passed_trajectories']} pass, {replay['failed_trajectories']} fail, {replay['not_run']} not run. Each failure remains a failed check; diagnostic logs are retained."
        )
    lines += [
        "",
        "See summary.json for paired intervals, corrected primary tests, quota observations, first-request equivalence and every attempt. Historical campaigns are separate evidence. Code-assistant supervision is outside instrumented model-request costs.",
        "",
    ]
    (out / "README.md").write_text("\n".join(lines))
    return {
        "report": str(out),
        "status": value["status"],
        "solver_attempts": value["solver_attempts"],
        "unknown_receipts": value["unknown_receipts"],
    }
