"""October 1: two existing leads, two proposals, at most 380 attempts.

History's primary endpoint is all-attempt cost; submission's is qualified
coverage. Expansion uses practical(), actual training exposure on >=2
theorems, and a time-only schedule choice before validation. No replacement,
default promotion, API fallback or closed data. Both harnesses use the CLI.
"""

from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import time
from typing import Any, cast

from obsolete.experiments.ace_sanitized.scope import partition
from runtime.paths import OMPHALOS_ROOT

from .actions import provider_payload
from .artifacts import digest, file_sha, save
from .candidate_gate import check as correctness_check
from .candidates import propose, retain
from .codex import AppServer, CONCURRENT_CLIENT_VERSIONS
from .concurrent import (
    ConcurrentBudget,
    Coordinator,
    close_attempt,
    execute,
    execution_window,
)
from .contracts import ConcurrentTrialSpec, Tariff
from .cycle_repairs import current_manifest, revisions
from .evaluation import evaluate
from .inference import Broker
from .journal import Halt, Journal
from .night_quota import CEILINGS, POLICY
from .registration import load, register, tariff
from .runner import execute_worker
from .sandbox import snapshot
from .study import results
from .study_runner import code_identity, qualification_panel, qualify
from .task_contracts import TASKS, practical
from .task_gates import check as task_check

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
LIVE_DEADLINE = datetime.fromisoformat("2026-10-01T23:00:00+02:00").timestamp()
REPORT_DEADLINE = LIVE_DEADLINE + 3600
ARMS: dict[str, dict[str, Any]] = {
    "h109_existing": {"hint": 109, "history_limit": 24000, "tool_streak": 6},
    "h127_existing": {"hint": 127, "history_limit": 24000, "tool_streak": 6},
    "h109_earlier": {"hint": 109, "history_limit": 16000, "tool_streak": 6},
    "h127_earlier": {"hint": 127, "history_limit": 24000, "tool_streak": 3},
}
ORIGINS = {
    "h109_existing": BASE
    / "research-continuation-20260929-r4/candidates/h109_p1",
    "h127_existing": BASE / "cycles-20260930/cycle-2/candidate",
}


def read(path: Path) -> Any:
    return json.loads(path.read_text())


def training_panel() -> list[str]:
    names = sorted(
        partition("train"), key=lambda n: digest(["ladon-night-20261001", n])
    )
    groups = [
        [n for n in names if n.startswith("mathd_") == kind][:8]
        for kind in (False, True)
    ]
    return [g[i] for i in range(8) for g in groups]


def prepare(root: Path) -> dict[str, Any]:
    if (root / "study.json").exists():
        record = read(root / "study.json")
        if record.get("protocol") != "ladon-night-1":
            raise Halt("Folder belongs to another protocol")
        return record
    tasks = {
        name: dict(TASKS[ARMS[name]["hint"]])
        for name in ("h109_earlier", "h127_earlier")
    }
    tasks["h109_earlier"]["mechanism"] = tasks["h109_earlier"][
        "mechanism"
    ].replace("24000", "16000")
    tasks["h127_earlier"]["mechanism"] = tasks["h127_earlier"][
        "mechanism"
    ].replace("six consecutive", "three consecutive")
    for task in tasks.values():
        task["mechanism"] += (
            " Preserve byte-identical initial and ordinary untriggered prompts. "
            "Use only prove_agentic.py and, for submission wording when tools are absent, "
            "the existing system template. No other mechanism, checker or budget change. "
            "The host already requires nonempty proof content whenever tools are absent."
        )
    record: dict[str, Any] = {
        "protocol": "ladon-night-1",
        "campaign": root.name,
        "backend": "codex_chatgpt",
        "solver_model": "gpt-5.6-luna",
        "solver_effort": "medium",
        "research_model": "gpt-6-astra",
        "research_effort": "high",
        "solver_tariff": asdict(tariff("gpt-5.6-luna")),
        "research_tariff": asdict(tariff("gpt-6-astra")),
        "code_manifest": code_identity(),
        "ceilings": CEILINGS,
        "quota_policy": POLICY,
        "deadline": LIVE_DEADLINE,
        "report_deadline": REPORT_DEADLINE,
        "launch_reserve_seconds": 720,
        "max_workers": 4,
        "max_operational_revisions": 2,
        "action_contract": "typed-actions-3",
        "output_control": "output-control-3",
        "max_decisions": 32,
        "cell_seconds": 600,
        "normalized_stop": 0.10,
        "stages": [
            "qualification",
            "proposals/h109_earlier",
            "proposals/h127_earlier",
            "train",
            "validation",
        ],
        "panels": {
            "qualification": qualification_panel(),
            "train": training_panel(),
            "validation": sorted(partition("validation")),
        },
        "arms": ARMS,
        "tasks": tasks,
        "origins": {
            n: {
                "path": str(p.relative_to(OMPHALOS_ROOT)),
                "proposal_sha256": file_sha(p / "proposal.json"),
            }
            for n, p in ORIGINS.items()
        },
        "training_diagnostic": {
            "control_attempts": 24,
            "theorems": 12,
            "history_crossings_16000": 14,
            "history_crossings_24000": 5,
            "tool_streak_3": 16,
            "tool_streak_6": 11,
            "scope": "Historical R4 training control only; potential reach, not measured efficacy",
        },
        "selection": "Complete practical screen and actual exposure on >=2 training theorems; cost per qualified solve, then greater coverage, then candidate ID",
        "validation_schedule": "Largest fitting 4x2, 3x2, 3x1; rate=min(40, observed qualification+training attempts/hour); fourth arm requires eligible finalist; decide before validation",
        "primary_endpoints": {
            n: TASKS[v["hint"]]["primary"] for n, v in ARMS.items()
        },
        "multiplicity": "Holm over existing history, existing submission, selected fresh finalist; absent endpoints p=1",
        "alpha": 0.10,
        "confidence": 0.90,
        "proposal_origin": "Two human-supplied hypotheses; model-authored implementations",
        "validation_feedback_to_researcher": False,
        "default_promoted": False,
        "closed_partitions": ["testX", "ACE challenge"],
    }
    save(root / "study.json", record)
    paths = [
        p
        for phase in ("train", "validation")
        for p in partition(phase).values()
    ]
    snapshot(root / "frozen-control", extra=sorted(set(paths)))
    ConcurrentBudget(root, digest(record)).create()
    stage(root, record, "qualification", draws=2)
    control = root / "frozen-control"
    for name, origin in ORIGINS.items():
        proposal = read(origin / "proposal.json")
        if name == "h127_existing":
            # This prospective port removes the documented ordinary blank
            # line. The frozen old proposal and its result stay unchanged.
            for edit in proposal["edits"]:
                edit["new"] = edit["new"].replace(
                    "{% endif %}\n\n## Pitfalls", "{% endif %}\n## Pitfalls"
                )
        folder = root / "existing" / name
        retain(control, folder, proposal)
        save(folder / "proposal.json", proposal)
        save(
            folder / "port.json",
            {
                **record["origins"][name],
                "ordinary_whitespace_aligned": name == "h127_existing",
                "new_research_requests": 0,
            },
        )
    save(
        root / "prepared.json",
        {"study_identity": digest(record), "fresh_inference": 0},
    )
    return record


def stage(
    root: Path,
    record: dict[str, Any],
    phase: str,
    *,
    draws: int,
    candidates: dict[str, Path] | None = None,
) -> ConcurrentTrialSpec:
    folder = root / phase
    spec = (
        load(folder)
        if (folder / "registration.json").exists()
        else register(
            folder,
            stage=phase,
            panel=record["panels"][phase],
            replicates=draws,
            candidates=candidates,
            qualification_names=record["panels"]["qualification"],
            source_root=root / "frozen-control",
            frozen_tariff=Tariff(**record["solver_tariff"]),
            study_options={
                "protocol": "ladon-v2.4",
                "study_root": str(root.resolve()),
                "study_identity": digest(record),
                "action_contract": "typed-actions-3",
            },
        )
    )
    if not isinstance(
        spec, ConcurrentTrialSpec
    ) or spec.study_identity != digest(record):
        raise Halt("Night stage identity mismatch")
    return spec


class Captured(Exception):
    pass


class CaptureBroker(Broker):
    captured: dict[str, Any] | None = None

    def progress(self, value: dict[str, Any]) -> None:
        pass

    def request(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.captured = provider_payload(payload, contract="typed-actions-3")
        raise Captured()


def initial_payload(
    source: Path, spec: ConcurrentTrialSpec, folder: Path
) -> dict[str, Any]:
    folder.mkdir(parents=True, exist_ok=True)
    broker = CaptureBroker(
        Journal(folder / "unused.sqlite3"),
        spec,
        "capture",
        folder,
        time.monotonic() + 30,
    )
    name = "mathd_numbertheory_35"
    job = {
        "identity": "offline-capture",
        "backend": "codex_chatgpt",
        "problem_file": partition("train")[name],
        "theorem": name,
        "max_decisions": 32,
        "normalized_stop": 0.10,
        "stream_progress": True,
    }
    try:
        execute_worker(source, folder / "scratch", job, broker, seconds=30)
    except Captured:
        if broker.captured is not None:
            return broker.captured
    raise Halt("Offline initial request capture failed")


def gate(root: Path, name: str, folder: Path) -> dict[str, Any]:
    if (folder / "night-gates.json").exists():
        return read(folder / "night-gates.json")
    spec = cast(ConcurrentTrialSpec, load(root / "qualification"))
    params = ARMS[name]
    correctness = correctness_check(folder / "repo")
    mechanism = task_check(folder / "repo", **params)
    initial = initial_payload(folder / "repo", spec, folder / "initial-check")
    reference = read(root / "initial-control.json")
    changes = set(read(folder / "candidate.json")["changed"])
    allowed = {"prove_agentic.py"}
    if params["hint"] == 127:
        allowed.add(
            "prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja"
        )
    value = {
        "passed": correctness["passed"]
        and mechanism["passed"]
        and initial == reference
        and changes.issubset(allowed),
        "correctness": correctness,
        "mechanism": mechanism,
        "initial_provider_request_identical": initial == reference,
        "scope_valid": changes.issubset(allowed),
        "fresh_inference": 0,
    }
    save(folder / "initial-provider-request.json", initial)
    save(folder / "night-gates.json", value)
    return value


def check(root: Path) -> dict[str, Any]:
    record = prepare(root)
    if code_identity() != current_manifest(root, record):
        raise Halt("Night sources changed after registration")
    if (root / "offline-check.json").exists():
        return read(root / "offline-check.json")
    spec = cast(ConcurrentTrialSpec, load(root / "qualification"))
    save(
        root / "initial-control.json",
        initial_payload(
            root / "frozen-control", spec, root / "initial-control-check"
        ),
    )
    gates = {n: gate(root, n, root / "existing" / n) for n in ORIGINS}
    value = {
        "passed": all(g["passed"] for g in gates.values()),
        "gates": gates,
        "fresh_inference": 0,
        "code_manifest": code_identity(),
    }
    save(root / "offline-check.json", value)
    if not value["passed"]:
        raise Halt("Night candidate ports failed offline qualification")
    return value


def generate(
    root: Path, record: dict[str, Any], active: Coordinator, name: str
) -> bool:
    folder = root / "proposals" / name
    if (folder / "outcome.json").exists():
        return bool(read(folder / "outcome.json")["eligible"])
    baseline = cast(ConcurrentTrialSpec, load(root / "qualification"))
    if not folder.exists():

        def job() -> None:
            try:
                propose(
                    root / "qualification/snapshots/control",
                    folder,
                    baseline,
                    ARMS[name]["hint"],
                    task_contract={
                        **record["tasks"][name],
                        "training_diagnostic": record["training_diagnostic"],
                    },
                    frozen_tariff=Tariff(**record["research_tariff"]),
                )
            except Halt:
                spec = cast(ConcurrentTrialSpec, load(folder))
                state = Journal(folder / "journal.sqlite3").read()
                close_attempt(folder, spec, state["attempts"][0]["id"])
            except (ValueError, SyntaxError, TypeError):
                state = Journal(folder / "journal.sqlite3").read()
                if any(
                    a["state"] != "failed" for a in state["attempts"]
                ) or any(q["cost"] is None for q in state["requests"]):
                    raise

        active.work(job)
    ConcurrentBudget(root, digest(record)).check()
    retained = (folder / "candidate.json").exists()
    gates = gate(root, name, folder) if retained else {"passed": False}
    value = {
        "retained": retained,
        "eligible": gates["passed"],
        "gates": gates,
        "origin": record["proposal_origin"],
        "replacement": False,
    }
    save(folder / "outcome.json", value)
    return bool(value["eligible"])


def choose_schedule(
    finalist: str | None, *, now: float, observed_rate: float
) -> dict[str, Any]:
    rate = max(0.0, min(40.0, observed_rate))
    choices = [(4, 2), (3, 2), (3, 1)] if finalist else [(3, 2), (3, 1)]
    for count, draws in choices:
        attempts = 40 * count * draws
        if rate > 0 and attempts / rate * 3600 <= LIVE_DEADLINE - now:
            return {
                "arms": ["h109_existing", "h127_existing"]
                + ([finalist] if count == 4 else []),
                "draws": draws,
                "attempts": attempts,
                "selected_at": now,
                "planning_attempts_per_hour": rate,
                "fresh_finalist": finalist,
                "decision_uses_validation_outcomes": False,
            }
    return {
        "arms": [],
        "draws": 0,
        "attempts": 0,
        "selected_at": now,
        "planning_attempts_per_hour": rate,
        "reason": "insufficient_time",
        "fresh_finalist": finalist,
        "decision_uses_validation_outcomes": False,
    }


def comparisons(root: Path, phase: str) -> dict[str, Any]:
    from .night_report import exposure

    folder = root / phase
    spec = cast(ConcurrentTrialSpec, load(folder))
    records = results(folder)
    out: dict[str, Any] = {}
    for arm in sorted({c.arm for c in spec.cells} - {"control"}):
        report = evaluate(spec, records, "control", arm)
        report["mechanism"] = exposure(folder, spec, arm, ARMS[arm])
        report["practical"] = practical(report)
        report["primary_endpoint"] = TASKS[ARMS[arm]["hint"]]["primary"]
        report["exposure_eligible"] = (
            report["mechanism"]["exposed_theorems"] >= 2
            and not report["mechanism"]["audit_errors"]
        )
        report["eligible"] = (
            report["practical"]["eligible"] and report["exposure_eligible"]
        )
        out[arm] = report
    save(folder / "comparisons.json", out)
    return out


def run(root: Path) -> dict[str, Any]:
    from .night_report import export, audit

    record = prepare(root)
    if (root / "finished.json").exists():
        return read(root / "finished.json")
    if (root / "stopped.json").exists():
        raise Halt("Stopped night requires a tested host repair revision")
    checked = check(root)
    if not checked["passed"]:
        raise Halt("Night offline checks failed")
    revised = revisions(root)
    verification = read(
        root
        / "operational-revisions"
        / f"{len(revised):02}"
        / "verification.json"
        if revised
        else root / "verification.json"
    )
    if verification.get("passed") is not True or verification.get(
        "code_manifest"
    ) != current_manifest(root, record):
        raise Halt("Night lacks verification of the exact host sources")
    if not (root / "live-window.json").exists():
        save(
            root / "live-window.json",
            {"started_at": time.time(), "deadline": record["deadline"]},
        )
    window = execution_window(root, record)
    active = Coordinator(
        root,
        digest(record),
        workers=window["max_workers"],
        deadline=window["deadline"],
    )
    status: dict[str, Any] = {}
    try:
        with active.running():
            active.phase = "read-only-startup-check"
            for role in ("solver", "research"):
                with AppServer(
                    seconds=30, client_versions=CONCURRENT_CLIENT_VERSIONS
                ) as client:
                    ready = client.preflight(
                        record[role + "_model"], record[role + "_effort"]
                    )
                    assert active.quota is not None
                    active.quota.observe(ready["quota"], "startup")
                    active.quota.require("startup")
            active.phase = "qualification"
            spec = stage(root, record, "qualification", draws=2)
            timed_execute(root, "qualification", spec, active)
            audit(root, phases=("qualification",))
            if not qualify(root / "qualification", spec)["qualified"]:
                raise Halt("Typed-actions-3 live qualification failed")
            candidates: dict[str, Path] = {}
            for name in ("h109_earlier", "h127_earlier"):
                active.phase = "proposals/" + name
                if time.time() + 720 > active.deadline:
                    break
                if generate(root, record, active, name):
                    candidates[name] = root / "proposals" / name
                export(root)
            reports: dict[str, Any] = {}
            if candidates:
                active.phase = "train"
                spec = stage(
                    root, record, "train", draws=1, candidates=candidates
                )
                timed_execute(root, "train", spec, active)
                reports = comparisons(root, "train")
                export(root)
            eligible = [n for n, r in reports.items() if r["eligible"]]
            eligible.sort(
                key=lambda n: (
                    reports[n]["cost_b"] / reports[n]["solved_b"]
                    if reports[n]["solved_b"]
                    else float("inf"),
                    -reports[n]["solved_b"],
                    n,
                )
            )
            finalist = eligible[0] if eligible else None
            save(
                root / "selection.json",
                {"finalist": finalist, "reports": reports},
            )
            timing = [
                read(root / p / "timing.json")
                for p in ("qualification", "train")
                if (root / p / "timing.json").exists()
            ]
            seconds = sum(t["ended_at"] - t["started_at"] for t in timing)
            count = sum(t["consumed_attempts"] for t in timing)
            schedule_path = root / "validation-schedule.json"
            schedule = (
                read(schedule_path)
                if schedule_path.exists()
                else choose_schedule(
                    finalist,
                    now=time.time(),
                    observed_rate=count * 3600 / seconds if seconds else 0,
                )
            )
            save(schedule_path, schedule)
            if schedule["attempts"]:
                selected = {
                    n: root / "existing" / n
                    if n in ORIGINS
                    else root / "proposals" / n
                    for n in schedule["arms"]
                }
                active.phase = "validation"
                spec = stage(
                    root,
                    record,
                    "validation",
                    draws=schedule["draws"],
                    candidates=selected,
                )
                retry_canary(root, spec, active)
                timed_execute(root, "validation", spec, active)
                comparisons(root, "validation")
            status = {
                "ended_at": time.time(),
                "deadline": active.deadline,
                "reason": (
                    "live_window_exhausted"
                    if schedule.get("reason") == "insufficient_time"
                    or any(
                        read(root / phase / "timing.json").get("unstarted")
                        for phase in ("qualification", "train", "validation")
                        if (root / phase / "timing.json").exists()
                    )
                    else "finite_schedule_finished"
                ),
                "default_promoted": False,
            }
            save(root / "finished.json", status)
    except BaseException as exc:
        active.block(str(exc))
        status = {
            "at": time.time(),
            "phase": active.phase,
            "error_type": type(exc).__name__,
            "reason": str(exc),
            "remaining_allowance_replenished": False,
        }
        save(root / "stopped.json", status)
        raise
    finally:
        export(root)
    audit(root)
    export(root)
    return status


def retry_canary(
    root: Path, spec: ConcurrentTrialSpec, active: Coordinator
) -> None:
    """Check one original unstarted cell before reopening the same queue."""
    if not (root / "operational-extension-5.json").exists():
        return
    path = root / "retry-canary.json"
    if path.exists():
        if read(path).get("passed") is not True:
            raise Halt("Retry canary did not establish normal completion")
        return
    folder = root / "validation"
    state = Journal(folder / "journal.sqlite3").read()
    consumed = {a["cell"] for a in state["attempts"]}
    cell = next((c for c in spec.cells if c.key not in consumed), None)
    if cell is None:
        raise Halt("Retry canary has no original unstarted cell")
    started = time.time()
    execute(folder, spec, active, workers=1, cells=(cell,))
    state = Journal(folder / "journal.sqlite3").read()
    row = next((a for a in state["attempts"] if a["cell"] == cell.key), None)
    requests = [
        q for q in state["requests"] if q["attempt"] == cell.key + ":0"
    ]
    passed = bool(
        row
        and row["state"] == "complete"
        and requests
        and all(
            q["receipt"] is not None and q["cost"] is not None
            for q in requests
        )
    )
    save(
        path,
        {
            "cell": cell.key,
            "passed": passed,
            "workers": 1,
            "started_at": started,
            "ended_at": time.time(),
            "additional_attempts": 0,
            "replacement": False,
        },
    )
    if not passed:
        raise Halt("Retry canary did not establish normal completion")


def timed_execute(
    root: Path, phase: str, spec: ConcurrentTrialSpec, active: Coordinator
) -> None:
    path = root / phase / "timing.json"
    if path.exists():
        return
    start = root / phase / "timing-start.json"
    if not start.exists():
        save(start, {"at": time.time()})
    timing = execute(root / phase, spec, active, workers=active.workers)
    timing["started_at"] = read(start)["at"]
    timing["consumed_attempts"] = len(
        Journal(root / phase / "journal.sqlite3").read()["attempts"]
    )
    save(path, timing)
