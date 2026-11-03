"""Rebuild cycle metrics and the idea catalogue from development receipts."""

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any

from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, save
from .journal import Journal
from .contracts import ConcurrentTrialSpec
from .study_budget import StudyBudget
from .study_runner import primary_inference


def read(path: Path) -> Any:
    return json.loads(path.read_text()) if path.exists() else None


def mechanisms(
    folder: Path, spec: ConcurrentTrialSpec, hint: int
) -> dict[str, Any]:
    from tools.reports.ladon_mechanism_exposure import audit_attempt

    state = Journal(folder / "journal.sqlite3").read()
    records: list[dict[str, Any]] = []
    cells = {c["id"]: json.loads(c["value"]) for c in state["cells"]}
    for attempt in state["attempts"]:
        if attempt["state"] != "complete":
            continue
        cell = cells[attempt["cell"]]
        label = f"h{hint}_cycle" if cell["arm"] == "candidate" else "control"
        records.append(
            audit_attempt(
                folder,
                attempt["id"],
                {**cell, "arm": label},
                spec.max_decisions,
                spec.normalized_stop,
                True,
                require_submission=True,
            )
        )
    rows = [r for a in records if a["arm"] != "control" for r in a["rows"]]
    exposed = [r for r in rows if r.get("mechanism_exposed")]
    value = {
        "hint": hint,
        "completed_attempts_audited": len(records),
        "records": records,
        "candidate_actions": len(rows),
        "exposed_actions": len(exposed) if hint in (109, 127) else None,
        "nonempty_actions_after_trigger": sum(
            r["nonempty_action_content"] for r in exposed
        )
        if hint == 127
        else None,
        "empty_actions_after_trigger": sum(r["empty_action"] for r in exposed)
        if hint == 127
        else None,
        "invalid_candidate_actions": sum(not r["usable_action"] for r in rows),
        "fresh_inference": 0,
        "note": "Exposure is descriptive; benefit requires the matched comparison. Nonempty action content does not establish proof parsing or correctness. Parser differential exposure is unavailable, not zero. Incomplete attempts stay in the experiment denominator.",
    }
    save(folder / "mechanisms.json", value)
    return {k: v for k, v in value.items() if k != "records"}


def summarize(root: Path) -> dict[str, Any]:
    record = read(root / "study.json")
    budget = StudyBudget(root, digest(record)).read()
    window = read(root / "live-window.json")
    terminal = read(root / "finished.json") or read(root / "stopped.json")
    now = (
        terminal.get("ended_at", terminal.get("at"))
        if terminal
        else time.time()
    )
    elapsed = max(0, now - window["started_at"]) if window else 0
    stages: list[dict[str, Any]] = []
    attempts: list[dict[str, Any]] = []
    pairs = 0
    known_worker_seconds = 0.0
    known_request_seconds = 0.0
    for name in [
        "qualification-w1",
        "qualification-w4",
        *[
            f"cycle-{i}/{phase}"
            for i in range(1, 4)
            for phase in ("train", "validation")
        ],
    ]:
        state = Journal(root / name / "journal.sqlite3").read()
        if not state["exists"]:
            continue
        cells = {c["id"]: json.loads(c["value"]) for c in state["cells"]}
        finished: dict[tuple[str, int], set[str]] = {}
        counts: dict[str, int] = {}
        replay_counts = {"passed": 0, "failed": 0, "not_run": 0}
        for attempt in state["attempts"]:
            calls = [
                q for q in state["requests"] if q["attempt"] == attempt["id"]
            ]
            result: dict[str, Any] = (
                json.loads(attempt["result"]) if attempt["result"] else {}
            )
            cell = cells[attempt["cell"]]
            known = all(q["cost"] is not None for q in calls)
            cost = sum(q["cost"] for q in calls) if known else None
            counts[attempt["state"]] = counts.get(attempt["state"], 0) + 1
            if known and attempt["state"] in ("complete", "failed"):
                finished.setdefault(
                    (cell["problem"], cell["replicate"]), set()
                ).add(cell["arm"])
            replay = read(
                root / name / "attempts" / attempt["id"] / "replay.json"
            )
            replay_counts[
                "not_run"
                if replay is None
                else "passed"
                if replay.get("passed")
                else "failed"
            ] += 1
            request_seconds = sum(
                json.loads(q["receipt"])["metadata"].get("elapsed_seconds", 0)
                for q in calls
                if q["receipt"]
            )
            known_request_seconds += request_seconds
            known_worker_seconds += result.get("elapsed_seconds") or 0
            attempts.append(
                {
                    "stage": name,
                    **cell,
                    "attempt": attempt["id"],
                    "state": attempt["state"],
                    "certified": bool(
                        result.get("certificate", {}).get("passed")
                    )
                    if result.get("certificate")
                    else False,
                    "qualified_solve": bool(
                        result.get("solved")
                        and cost is not None
                        and cost <= 0.10
                    ),
                    "known_cost": cost,
                    "requests": len(calls),
                    "request_seconds": request_seconds,
                    "elapsed_seconds": result.get("elapsed_seconds"),
                    "prover_seconds": result.get("prover_seconds"),
                    "termination": result.get(
                        "termination",
                        "complete"
                        if attempt["state"] == "complete"
                        else attempt["state"],
                    ),
                }
            )
        stage_pairs = sum(
            arms == {"control", "candidate"} for arms in finished.values()
        )
        pairs += stage_pairs
        stages.append(
            {
                "stage": name,
                "registered": len(cells),
                "consumed": len(state["attempts"]),
                "unstarted": len(cells) - len(state["attempts"]),
                "states": counts,
                "complete_pairs": stage_pairs,
                "replays": replay_counts,
            }
        )
    ideas: list[dict[str, Any]] = []
    validation: dict[str, dict[str, Any]] = {}
    for cycle in record["cycles"]:
        folder = root / f"cycle-{cycle['id']}"
        proposal = read(folder / "candidate/candidate.json")
        outcome = read(folder / "candidate/outcome.json")
        training = read(folder / "train/comparison.json")
        evaluation = read(folder / "validation/comparison.json")
        name = f"cycle-{cycle['id']}"
        validation[name] = evaluation or {
            "complete": False,
            "primary_endpoint": cycle["task"]["primary"],
        }
        ideas.append(
            {
                "id": name,
                "hint": cycle["hint"],
                "title": proposal["proposal"]["title"]
                if proposal
                else cycle["task"]["title"],
                "origin": record["proposal_origin"],
                "patch_sha256": digest(proposal["changed"])
                if proposal
                else None,
                "gates": outcome,
                "train": training,
                "validation": evaluation,
                "disposition": evaluation["practical"]["decision"]
                if evaluation
                else training["practical"]["decision"]
                if training
                else outcome["disposition"]
                if outcome
                else "unstarted",
                "generalization_established": False,
                "default_promoted": False,
            }
        )
    primary_inference(validation)
    requests = budget["requests"]
    unknown = sum(
        q["receipt"] is not None and q["cost"] is None for q in requests
    )
    pending = sum(q["receipt"] is None for q in requests)
    return {
        "protocol": record["protocol"],
        "campaign": root.name,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": "finished"
        if (root / "finished.json").exists()
        else "stopped"
        if (root / "stopped.json").exists()
        else "active"
        if window
        else "prepared",
        "terminal": terminal,
        "ceilings": record["ceilings"],
        "elapsed_live_seconds": elapsed,
        "solver_attempts": sum(
            a["role"] == "solver" for a in budget["attempts"]
        ),
        "research_requests": sum(q["role"] == "researcher" for q in requests),
        "admissions": len(requests),
        "pending_receipts": pending,
        "terminal_unknown_receipts": unknown,
        "receipt_completeness": (len(requests) - pending - unknown)
        / len(requests)
        if requests
        else None,
        "normalized_cost_lower_bound": sum(q["cost"] or 0 for q in requests),
        "api_charges": 0,
        "cost_note": "Unknown costs remain unknown; normalization is not subscription billing.",
        "complete_pairs": pairs,
        "complete_pairs_per_hour": pairs * 3600 / elapsed if elapsed else None,
        "aggregate_worker_seconds": known_worker_seconds,
        "aggregate_request_seconds": known_request_seconds,
        "timing_note": "Worker and request seconds sum concurrent work and are not wall-clock durations.",
        "capacity_events": read(root / "capacity-events.json") or [],
        "scheduler": read(root / "scheduler-qualification.json"),
        "stages": stages,
        "attempts": attempts,
        "ideas": ideas,
        "validation_inference": validation,
        "historical_ideas": [
            {
                "id": "h109_p1",
                "origin": "R4 training, 24 attempts per arm",
                "solves": 18,
                "control_solves": 17,
                "cost_change_approx": -0.023,
                "disposition": "promising; validation cost incomplete",
            },
            {
                "id": "saved_64",
                "origin": "R4 training, 24 attempts per arm",
                "solves": 17,
                "control_solves": 17,
                "prover_time_change_approx": -0.324,
                "disposition": "uncertain; offline timing did not corroborate the live speedup",
            },
            {
                "id": "h146_p2",
                "origin": "R4 training, 24 attempts per arm",
                "solves": 18,
                "control_solves": 17,
                "cost_change_approx": 0.11,
                "disposition": "coverage/cost trade-off; no confirmed gain",
            },
        ],
        "default_promoted": False,
    }


def export(root: Path) -> dict[str, Any]:
    report = summarize(root)
    out = OMPHALOS_ROOT / "report/ladon_v2" / root.name
    out.mkdir(parents=True, exist_ok=True)
    save(out / "summary.json", report, immutable=False)
    save(
        out / "ideas.json",
        {"fresh": report["ideas"], "historical": report["historical_ideas"]},
        immutable=False,
    )
    attempts = report["attempts"]
    if attempts:
        with (out / "attempts.csv").open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(attempts[0]))
            writer.writeheader()
            writer.writerows(attempts)
    lines = [
        f"# Ladon: {root.name}",
        "",
        f"Status: **{report['status']}**.",
        "",
        f"{report['solver_attempts']}/120 solver attempts; {report['research_requests']}/3 research requests; {report['admissions']} admissions.",
        f"Known normalized cost: ${report['normalized_cost_lower_bound']:.8f}; {report['terminal_unknown_receipts']} terminal unknown and {report['pending_receipts']} pending receipts. API charges: $0.",
        "",
        f"Complete matched pairs: {report['complete_pairs']}. Live elapsed time: {report['elapsed_live_seconds'] / 3600:.2f} hours.",
        "",
        "## Execution profile",
        "",
        json.dumps(report["scheduler"], indent=2)
        if report["scheduler"]
        else "Qualification pending.",
        "",
        "## Ideas",
        "",
        "| Cycle | Hint | Disposition |",
        "|---|---:|---|",
    ]
    for idea in report["ideas"]:
        lines.append(
            f"| {idea['id']} | {idea['hint']} | {idea['disposition']} |"
        )
    lines += [
        "",
        "Small development panels support screening and review. They do not establish generalization. Validation outcomes are excluded from later researcher prompts. No default was promoted.",
        "",
        "See summary.json for denominators, missing usage, timing, gates and theorem-clustered 90% intervals. attempts.csv contains the per-attempt evidence; ideas.json preserves proposal origins and historical leads.",
        "",
    ]
    (out / "README.md").write_text("\n".join(lines))
    return report
