"""Three bounded development cycles after a 24-attempt scheduler comparison.

Primary scheduler endpoint: complete attempts/hour on counterbalanced draws,
requiring >=2x serial throughput, complete receipts and existing easy-proof
gates. Per candidate: 8 matched training pairs, then 8 validation pairs only
on the frozen practical rule. At most 120 solver attempts, 3 proposals, 3843
admissions and four live hours. No replacement, tuning from validation or
default promotion. Both harnesses use the same prepare-cycles/run-cycles CLI.
"""

from dataclasses import asdict
import json
from pathlib import Path
import shutil
import time
from typing import Any, cast
from unittest.mock import patch

from obsolete.experiments.ace_sanitized.scope import partition
from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, file_sha, save
from .candidates import propose
from .concurrent import (
    CEILINGS,
    LAUNCH_RESERVE,
    ConcurrentBudget,
    Coordinator,
    close_attempt,
    execute,
)
from .contracts import ConcurrentTrialSpec, Tariff
from .evaluation import evaluate
from .journal import Halt, Journal
from .registration import load, register, tariff
from .runner import replay_cell
from .sandbox import snapshot
from .study import results
from .study_runner import (
    code_identity,
    gate,
    qualification_panel,
    qualify,
)
from .task_contracts import TASKS, practical

PARENT = (
    OMPHALOS_ROOT
    / "experiments/campaigns/ladon_v2/research-continuation-20260929-r4"
)
FAILED = "ce98f664fe4e22b026ff34ff4c30486c9620b3628c1cf0748699f25ac79c5aa6:0"


def panel(stage: str) -> list[str]:
    pool = sorted(
        partition(stage),
        key=lambda n: digest(["ladon-cycles-20260930", stage, n]),
    )  # type: ignore[arg-type]
    groups = [
        [n for n in pool if n.startswith("mathd_") == mathd][:4]
        for mathd in (False, True)
    ]
    return [group[i] for i in range(4) for group in groups]


def prepare(
    root: Path, *, action_contract: str | None = None
) -> dict[str, Any]:
    if action_contract not in (None, "typed-actions-2", "typed-actions-3"):
        raise Halt("Unknown bounded-cycle request contract")
    path = root / "study.json"
    if path.exists():
        value = json.loads(path.read_text())
        if value.get("protocol") != "ladon-cycles-1":
            raise Halt("Existing folder belongs to another protocol")
        if (
            action_contract is not None
            and action_contract != value["action_contract"]
        ):
            raise Halt("Existing cycle request contract differs")
        return value
    tasks = {str(k): dict(TASKS[k]) for k in (109, 127, 146)}
    tasks["127"]["mechanism"] += (
        " The version 4 host requires nonempty content and explicit submission wording whenever tools are absent (hint #155). Within the allowed query/prompt surface, make the submission opportunity productive without weakening proof checks."
    )
    record: dict[str, Any] = {
        "protocol": "ladon-cycles-1",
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
        "panels": {
            "qualification": qualification_panel(),
            "train": panel("train"),
            "validation": panel("validation"),
        },
        "cycles": [
            {"id": i, "hint": hint, "task": tasks[str(hint)]}
            for i, hint in enumerate((109, 127, 146), 1)
        ],
        "max_decisions": 32,
        "cell_seconds": 600,
        "settlement_seconds": 60,
        "normalized_stop": 0.10,
        "live_seconds": 14400,
        "launch_reserve_seconds": LAUNCH_RESERVE,
        "max_workers": 4,
        "max_operational_revisions": 2,
        "profile": "owned-workers-1",
        "action_contract": action_contract or "typed-actions-2",
        "output_control": "output-control-3",
        "qualification_order": [
            {"draw": draw, "workers": workers}
            for draw, order in ((0, (1, 4)), (1, (4, 1)))
            for workers in order
        ],
        "qualification_rule": "Both profiles require twelve complete accounted attempts, all six easy proofs within cap and exact replay; concurrency additionally requires at least twice serial throughput. Otherwise use qualified serial profile without replacement qualification.",
        "capacity_policy": "Confirmed serverOverloaded terminal consumes attempt, cost stays unknown; 60/120/240 second launch cooldown; three within 900 seconds stop new inference. Other unconfirmed failures halt admission.",
        "screen_rule": "Existing practical() rules: <=0.90 cost ratio without coverage loss; <=0.80 with <=5pp coverage loss and <=0.90 cost/solve ratio; or positive coverage at <=1.10 cost ratio.",
        "alpha": 0.10,
        "confidence": 0.90,
        "primary_clusters": "theorem",
        "multiplicity": "Holm across all three preregistered candidate endpoints; unavailable endpoints occupy p=1 slots and cannot support a claim",
        "proposal_origin": "Model-generated implementation of a supplied research direction; one proposal per cycle",
        "validation_feedback_to_researcher": False,
        "default_promoted": False,
        "closed_partitions": ["testX", "ACE challenge"],
    }
    save(path, record)
    paths = [
        partition("train" if phase == "qualification" else phase)[name]
        for phase, names in record["panels"].items()
        for name in names
    ]
    snapshot(root / "frozen-control", extra=sorted(set(paths)))
    ConcurrentBudget(root, digest(record)).create()
    for workers in (1, 4):
        stage(root, record, f"qualification-w{workers}", "qualification")
    save(
        root / "prepared.json",
        {"study_identity": digest(record), "inference": 0},
    )
    return record


def options(root: Path, record: dict[str, Any]) -> dict[str, Any]:
    return {
        "protocol": "ladon-v2.4",
        "study_root": str(root.resolve()),
        "study_identity": digest(record),
        "action_contract": record["action_contract"],
    }


def stage(
    root: Path,
    record: dict[str, Any],
    name: str,
    phase: str,
    candidate: Path | None = None,
) -> ConcurrentTrialSpec:
    folder = root / name
    spec = (
        load(folder)
        if (folder / "registration.json").exists()
        else register(
            folder,
            stage=phase,
            study_options=options(root, record),
            panel=record["panels"][phase],
            replicates=2 if phase == "qualification" else 1,
            qualification_names=record["panels"]["qualification"],
            frozen_tariff=Tariff(**record["solver_tariff"]),
            candidates={"candidate": candidate} if candidate else None,
            source_root=root / "frozen-control",
        )
    )
    if not isinstance(
        spec, ConcurrentTrialSpec
    ) or spec.study_identity != digest(record):
        raise Halt("Cycle stage identity mismatch")
    return spec


def offline(root: Path) -> dict[str, Any]:
    """Replay copies of saved trajectories; the closed parent is read-only."""
    from . import inference
    from .failure_evidence import capacity

    path = root / "offline-qualification.json"
    if path.exists():
        return json.loads(path.read_text())

    def forbidden(*_: Any, **__: Any) -> Any:
        raise AssertionError("Offline qualification attempted inference")

    evidence = PARENT / "validation/attempts" / FAILED / "events-5.jsonl"
    failed = capacity(evidence, FAILED + ":5", historical=True)
    source = PARENT / "qualification"
    spec = load(source)
    state = Journal(source / "journal.sqlite3").read()
    copied = root / "offline-replays"
    copied.mkdir(exist_ok=True)
    shutil.copyfile(source / "journal.sqlite3", copied / "journal.sqlite3")
    replays: list[dict[str, Any]] = []
    with (
        patch.object(inference.Broker, "_ready_login", forbidden),
        patch.object(inference.Broker, "_api", forbidden),
    ):
        for attempt in state["attempts"]:
            dest = copied / "attempts" / attempt["id"]
            dest.mkdir(parents=True, exist_ok=True)
            for item in (source / "attempts" / attempt["id"]).iterdir():
                if (
                    item.is_file()
                    and item.suffix in (".json", ".jsonl")
                    and item.name != "replay.json"
                ):
                    shutil.copyfile(item, dest / item.name)
            replay = replay_cell(
                copied, source / "snapshots/control", spec, attempt["id"]
            )
            replays.append({"attempt": attempt["id"], **replay})
    value = {
        "passed": len(replays) == 12 and all(r["passed"] for r in replays),
        "replays": replays,
        "fresh_inference": 0,
        "historical_capacity": {
            "kind": failed["failure_kind"],
            "cost": None,
            "native_sha256": file_sha(evidence),
        },
        "parent_journal_sha256": file_sha(source / "journal.sqlite3"),
    }
    save(path, value)
    if not value["passed"]:
        raise Halt("Offline trajectory qualification failed")
    return value


def qualification(
    root: Path, record: dict[str, Any], active: Coordinator
) -> dict[str, Any]:
    outcome_path = root / "scheduler-qualification.json"
    if outcome_path.exists():
        return json.loads(outcome_path.read_text())
    seconds: dict[int, float] = {1: 0.0, 4: 0.0}
    wall_seconds: dict[int, float] = {1: 0.0, 4: 0.0}
    for index, block in enumerate(record["qualification_order"]):
        workers, draw = block["workers"], block["draw"]
        name = f"qualification-w{workers}"
        active.phase = name + f"-draw{draw}"
        spec = stage(root, record, name, "qualification")
        timing_path = root / "qualification-blocks" / f"{index}.json"
        if timing_path.exists():
            timing = json.loads(timing_path.read_text())
        else:
            start_path = timing_path.with_suffix(".start.json")
            if not start_path.exists():
                save(
                    start_path,
                    {"at": time.time(), "workers": workers, "draw": draw},
                )
            from .cycle_repairs import revisions

            for revision in revisions(root):
                stopped = json.loads(
                    (
                        root
                        / "operational-revisions"
                        / f"{revision['index']:02}"
                        / "stopped.json"
                    ).read_text()
                )
                pause_path = timing_path.with_suffix(
                    f".pause-{revision['index']}.json"
                )
                if (
                    stopped["phase"] == active.phase
                    and not pause_path.exists()
                ):
                    save(
                        pause_path,
                        {
                            "from": stopped["at"],
                            "to": time.time(),
                            "reason": "operational_repair",
                        },
                    )
            timing = execute(
                root / name,
                spec,
                active,
                workers=workers,
                cells=tuple(c for c in spec.cells if c.replicate == draw),
            )
            timing["started_at"] = json.loads(start_path.read_text())["at"]
            timing["wall_seconds"] = timing["ended_at"] - timing["started_at"]
            pauses = [
                json.loads(p.read_text())
                for p in timing_path.parent.glob(f"{index}.pause-*.json")
            ]
            timing["repair_downtime_seconds"] = sum(
                p["to"] - p["from"] for p in pauses
            )
            timing["active_wall_seconds"] = (
                timing["wall_seconds"] - timing["repair_downtime_seconds"]
            )
            save(timing_path, timing)
        seconds[workers] += timing["active_wall_seconds"]
        wall_seconds[workers] += timing["wall_seconds"]
    profiles = {
        str(w): qualify(
            root / f"qualification-w{w}",
            cast(ConcurrentTrialSpec, load(root / f"qualification-w{w}")),
        )
        for w in (1, 4)
    }
    speedup = seconds[1] / seconds[4] if seconds[4] else None
    concurrent_ok = (
        all(p["qualified"] for p in profiles.values())
        and speedup is not None
        and speedup >= 2
    )
    value = {
        "profiles": profiles,
        "seconds": seconds,
        "wall_seconds_including_repairs": wall_seconds,
        "timing_basis": "Active block wall time; separately recorded repair downtime remains inside the four-hour batch deadline",
        "speedup": speedup,
        "selected_workers": 4
        if concurrent_ok
        else 1
        if profiles["1"]["qualified"]
        else None,
        "concurrency_retained": concurrent_ok,
        "fresh_attempt_ceiling": 24,
    }
    save(outcome_path, value)
    return value


def proposal(
    root: Path,
    record: dict[str, Any],
    active: Coordinator,
    cycle: dict[str, Any],
) -> bool:
    folder = root / f"cycle-{cycle['id']}" / "candidate"
    outcome = folder / "outcome.json"
    if outcome.exists():
        return bool(json.loads(outcome.read_text())["eligible"])
    baseline = cast(ConcurrentTrialSpec, load(root / "qualification-w1"))
    control = root / "qualification-w1/snapshots/control"
    if not folder.exists():

        def generate() -> None:
            try:
                propose(
                    control,
                    folder,
                    baseline,
                    cycle["hint"],
                    task_contract=cycle["task"],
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

        active.work(generate)
    ConcurrentBudget(root, digest(record)).check()
    retained = (folder / "candidate.json").exists()
    gates = (
        gate(folder, control, cycle["hint"]) if retained else {"passed": False}
    )
    value = {
        "hint": cycle["hint"],
        "retained": retained,
        "eligible": retained and gates["passed"],
        "origin": record["proposal_origin"],
        "gates": gates,
        "disposition": "benchmark"
        if gates["passed"]
        else "discard_implementation",
    }
    save(outcome, value)
    return bool(value["eligible"])


def compare(
    root: Path, folder: Path, spec: ConcurrentTrialSpec, hint: int
) -> dict[str, Any]:
    report = evaluate(spec, results(folder), "control", "candidate")
    report.update(
        practical=practical(report),
        primary_endpoint=TASKS[hint]["primary"],
        hint=hint,
    )
    from .cycle_report import mechanisms

    report["mechanisms"] = mechanisms(folder, spec, hint)
    save(folder / "comparison.json", report)
    from .cycle_report import export

    export(root)
    return report


def run(root: Path) -> dict[str, Any]:
    record = prepare(root)
    if (root / "finished.json").exists():
        return json.loads((root / "finished.json").read_text())
    if (root / "stopped.json").exists():
        raise Halt(
            "Stopped batch requires an explicit bounded repair revision"
        )
    from .cycle_repairs import current_manifest

    if code_identity() != current_manifest(root, record):
        raise Halt("Frozen cycle host changed before execution")
    offline(root)
    start_path = root / "live-window.json"
    if not start_path.exists():
        now = time.time()
        save(
            start_path,
            {"started_at": now, "deadline": now + record["live_seconds"]},
        )
    window = json.loads(start_path.read_text())
    active = Coordinator(
        root, digest(record), workers=4, deadline=window["deadline"]
    )
    status: dict[str, Any] = {}
    try:
        with active.running():
            from .codex import AppServer, CONCURRENT_CLIENT_VERSIONS

            active.phase = "read-only-startup-check"
            startup: list[dict[str, Any]] = []
            for role in ("solver", "research"):
                with AppServer(
                    seconds=30, client_versions=CONCURRENT_CLIENT_VERSIONS
                ) as client:
                    startup.append(
                        client.preflight(
                            record[role + "_model"], record[role + "_effort"]
                        )
                    )
            save(root / "startup-check.json", startup, immutable=False)
            selected = qualification(root, record, active)
            workers = selected["selected_workers"]
            if workers is None:
                raise Halt("Neither execution profile qualified")
            for cycle in record["cycles"]:
                if time.time() + LAUNCH_RESERVE > active.deadline:
                    break
                active.phase = f"cycle-{cycle['id']}/research"
                while time.time() < active.cooldown_until:
                    if time.time() + LAUNCH_RESERVE > active.deadline:
                        break
                    active.admissible()
                    active.stop_heartbeat.wait(
                        min(5, active.cooldown_until - time.time())
                    )
                if time.time() + LAUNCH_RESERVE > active.deadline:
                    break
                if not proposal(root, record, active, cycle):
                    continue
                for phase in ("train", "validation"):
                    name = f"cycle-{cycle['id']}/{phase}"
                    active.phase = name
                    folder = root / name
                    spec = stage(
                        root,
                        record,
                        name,
                        phase,
                        root / f"cycle-{cycle['id']}/candidate",
                    )
                    execute(folder, spec, active, workers=workers)
                    report = compare(root, folder, spec, cycle["hint"])
                    if not report["practical"]["eligible"]:
                        break
            status = {
                "ended_at": time.time(),
                "deadline": active.deadline,
                "reason": "live_window_exhausted"
                if time.time() + LAUNCH_RESERVE > active.deadline
                else "bounded_schedule_finished",
                "selected_workers": workers,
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
        from .cycle_report import export

        export(root)
    return status
