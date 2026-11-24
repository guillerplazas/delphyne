"""Finite, preregistered research study, gated by transport qualification.

Eight proposals, twelve qualification attempts, at most 264 training and
240 development-evaluation attempts. No replenishment or automatic promotion.
"""

import json
from pathlib import Path
from typing import Any

from runtime.paths import OMPHALOS_ROOT
from obsolete.experiments.ace_sanitized.scope import partition

from .artifacts import digest, file_sha, manifest, save
from .candidate_gate import check as correctness_check
from .candidates import propose, retain_reused, reuse_origin
from .contracts import StudyTrialSpec, Tariff, TrialSpec
from .evaluation import evaluate
from .guidance_gate import check as guidance_check
from .journal import Halt, Journal
from .registration import load, pilot_train, register
from .runner import replay_cell
from .sandbox import source_paths
from .study import execute, results
from .study_budget import StudyBudget
from .task_contracts import TASKS, finalists, holm, practical
from .task_gates import check as task_check

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
EASY = ("mathd_numbertheory_35", "mathd_algebra_37", "mathd_numbertheory_403")
ORIGINS = {
    64: BASE / "pilot-login-20260921-v2/candidates/candidate_1",
    79: BASE / "pilot-login-20260928-followup-4/candidates/candidate_2",
}
HOST_ONLY_SOURCES = ("tools/reports/ladon_mechanism_exposure.py",)


def worker_manifest(host: dict[str, str]) -> dict[str, str]:
    """Project a recorded host identity onto the unchanged worker files."""
    return {
        name: sha
        for name, sha in host.items()
        if name not in HOST_ONLY_SOURCES
    }


def code_identity() -> dict[str, str]:
    # Host reporting is imported during cycle comparison and must
    # share the source freeze, without expanding worker snapshots.
    files = manifest(
        OMPHALOS_ROOT,
        [*source_paths(), *HOST_ONLY_SOURCES],
    )
    framework = OMPHALOS_ROOT.parents[1] / "src/delphyne"
    for path in sorted(framework.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            files[
                ".framework/delphyne/" + str(path.relative_to(framework))
            ] = file_sha(path)
    return files


def qualification_panel() -> list[str]:
    """Fixed development-only panel, also used for transport qualification."""
    train = pilot_train()
    hard = ["amc12b_2002_p11"] + sorted(
        (
            n
            for n in train
            if not n.startswith("mathd_") and n != "amc12b_2002_p11"
        ),
        key=lambda n: digest(["ladon-study-hard-20260928", n]),
    )[:2]
    if not set(hard).issubset(partition("train")):
        raise Halt("Qualification escaped training data")
    return [*EASY, *hard]


def prepare(
    folder: Path,
    *,
    output_control: bool = False,
    prior_diagnostics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    path = folder / "study.json"
    if path.exists():
        return read(folder)
    diagnostics_path = folder / "login-diagnostics/result.json"
    diagnostics = (
        {"selected": "per_request"}
        if output_control
        else json.loads(diagnostics_path.read_text())
    )
    train = pilot_train()
    record = {
        "protocol": "ladon-study-2" if output_control else "ladon-study-1",
        "campaign": folder.name,
        "backend": "codex_chatgpt",
        "solver_model": "gpt-5.6-luna",
        "solver_effort": "medium",
        "research_model": "gpt-6-astra",
        "research_effort": "high",
        "max_decisions": 32,
        "cell_seconds": 600,
        "settlement_grace_seconds": 60,
        "normalized_stop": 0.10,
        "alpha": 0.10,
        "confidence": 0.90,
        "primary_endpoints": {
            "64": "prover_time",
            "79": "cost",
            **{str(hint): task["primary"] for hint, task in TASKS.items()},
        },
        "primary_multiplicity": "Holm across the at-most-two validation finalists; alpha=0.10, two-sided",
        "process_lifetime": diagnostics["selected"],
        "diagnostics_sha256": None
        if output_control
        else file_sha(diagnostics_path),
        "code_manifest": code_identity(),
        "panels": {
            "qualification": qualification_panel(),
            "train": train,
            "validation": sorted(partition("validation")),
        },
        "replicates": 2,
        "slots": [
            {
                "name": f"h{hint}_p{draw}",
                "hint": hint,
                "draw": draw,
                "task": task,
            }
            for hint, task in TASKS.items()
            for draw in (1, 2)
        ],
        "reused": {
            str(hint): reuse_origin(origin, hint)
            for hint, origin in ORIGINS.items()
        },
        "ceilings": {
            "qualification": 12,
            "train": 264,
            "validation": 240,
            "solver_attempts": 516,
            "research_requests": 8,
            "all_requests": 16520,
        },
        "selection": "at most two distinct hints; eligible practical outcomes ordered by cost per qualified solve, coverage, candidate ID; zero-solve control ordered by coverage",
        "practical_rules": {
            "cost_ratio": 0.90,
            "tradeoff_cost_ratio": 0.80,
            "coverage_loss_max": 0.05,
            "tradeoff_cost_per_solve_ratio": 0.90,
            "coverage_cost_ratio_max": 1.10,
            "runtime_ratio": 0.90,
            "runtime_cost_ratio_max": 1.05,
        },
        "no_replacements": True,
        "default_promoted": False,
        "closed_partitions": ["testX", "ACE challenge"],
    }
    if output_control:
        from .study_budget import OUTPUT_CEILINGS

        record["ceilings"] = OUTPUT_CEILINGS
        record["output_control_registration_sha256"] = file_sha(
            folder / "output-diagnostics/registration.json"
        )
        record["authorization_sha256"] = file_sha(
            folder / "authorization.json"
        )
        if prior_diagnostics is not None:
            from .continuation import ceilings

            record["prior_diagnostics"] = prior_diagnostics
            record["ceilings"] = ceilings(prior_diagnostics)
    save(path, record)
    StudyBudget(folder, digest(record)).create()
    if record["process_lifetime"] is None:
        save(
            folder / "stopped.json",
            {
                "phase": "readiness",
                "reason": "Registered readiness comparison did not qualify a lifecycle",
                "diagnostics_sha256": record["diagnostics_sha256"],
                "inference_requests": 0,
                "permanently_closed": True,
            },
        )
    return record


def read(folder: Path) -> dict[str, Any]:
    value = json.loads((folder / "study.json").read_text())
    if value.get("protocol") not in ("ladon-study-1", "ladon-study-2"):
        raise Halt("Unknown study protocol")
    return value


def options(folder: Path, record: dict[str, Any]) -> dict[str, Any]:
    return {
        "study_root": str(folder.resolve()),
        "study_identity": digest(record),
        "process_lifetime": record["process_lifetime"],
        **(
            {
                "protocol": "ladon-v2.3",
                "output_control": record.get(
                    "output_control", "output-control-1"
                ),
            }
            if record["protocol"] == "ladon-study-2"
            else {}
        ),
    }


def stage(
    folder: Path,
    record: dict[str, Any],
    name: str,
    candidates: dict[str, Path] | None = None,
) -> StudyTrialSpec:
    path = folder / name
    spec = (
        load(path)
        if (path / "registration.json").exists()
        else register(
            path,
            stage=name,
            study_options=options(folder, record),
            qualification_names=record["panels"]["qualification"],
            candidates=candidates,
            frozen_tariff=Tariff(**record["solver_tariff"])
            if "solver_tariff" in record
            else None,
        )
    )
    if not isinstance(spec, StudyTrialSpec) or spec.study_identity != digest(
        record
    ):
        raise Halt("Stage belongs to a different study")
    common = {
        p: h
        for p, h in spec.source_manifest.items()
        if not p.startswith("miniF2F/")
    }
    if (
        common != worker_manifest(record["code_manifest"])
        or code_identity() != record["code_manifest"]
    ):
        raise Halt("Stage control changed after study registration")
    return spec


def qualify(folder: Path, spec: StudyTrialSpec) -> dict[str, Any]:
    path = folder / "qualification.json"
    if path.exists():
        return json.loads(path.read_text())
    state = Journal(folder / "journal.sqlite3").read()
    rows = results(folder)
    complete = len(rows) == 12 and all(
        r.state == "complete" and r.cost is not None for r in rows
    )
    easy = [r for r in rows if r.cell.problem in EASY]
    proofs = len(easy) == 6 and all(
        r.solved
        and r.certificate
        and r.certificate.get("passed")
        and r.cost is not None
        and r.cost <= spec.normalized_stop
        for r in easy
    )
    if not complete or not proofs:
        value = {
            "qualified": False,
            "complete": complete,
            "easy_proofs": proofs,
            "replays": 0,
        }
    else:
        for attempt in state["attempts"]:
            replay_path = folder / "attempts" / attempt["id"] / "replay.json"
            replay = (
                json.loads(replay_path.read_text())
                if replay_path.exists()
                else replay_cell(
                    folder, folder / "snapshots/control", spec, attempt["id"]
                )
            )
            if not replay["passed"]:
                raise Halt("Qualification replay mismatch")
        value = {
            "qualified": True,
            "complete": True,
            "easy_proofs": 6,
            "replays": 12,
            "decision_counts": [
                sum(q["attempt"] == a["id"] for q in state["requests"])
                for a in state["attempts"]
            ],
        }
    save(path, value)
    return value


def gate(candidate: Path, control: Path, hint: int) -> dict[str, Any]:
    path = candidate / "gates.json"
    if path.exists():
        return json.loads(path.read_text())
    correctness = correctness_check(candidate / "repo")
    mechanism = (
        guidance_check(candidate / "repo", control)
        if hint == 79
        else task_check(candidate / "repo", hint)
        if hint in TASKS
        else {
            "passed": True,
            "kind": "automation_checked_by_correctness_and_microbenchmark",
        }
    )
    value = {
        "passed": correctness["passed"] and mechanism["passed"],
        "correctness": correctness,
        "mechanism": mechanism,
    }
    save(path, value)
    return value


def research(
    folder: Path, record: dict[str, Any], baseline: StudyTrialSpec
) -> tuple[dict[str, Path], dict[str, int]]:
    control = folder / "qualification/snapshots/control"
    candidates: dict[str, Path] = {}
    hints: dict[str, int] = {}
    for hint_text, origin in record["reused"].items():
        hint = int(hint_text)
        name = f"saved_{hint}"
        dest = folder / "candidates" / name
        if not (dest / "candidate.json").exists():
            retain_reused(control, dest, origin)
        if gate(dest, control, hint)["passed"]:
            candidates[name], hints[name] = dest, hint
    for slot in record["slots"]:
        name, hint = slot["name"], slot["hint"]
        dest = folder / "candidates" / name
        outcome_path = dest / "outcome.json"
        if outcome_path.exists():
            outcome = json.loads(outcome_path.read_text())
        else:
            if not dest.exists():
                try:
                    propose(
                        control,
                        dest,
                        baseline,
                        hint,
                        task_contract=slot["task"],
                    )
                except (ValueError, SyntaxError, TypeError):
                    state = Journal(dest / "journal.sqlite3").read()
                    if (
                        not state.get("exists")
                        or any(q["cost"] is None for q in state["requests"])
                        or any(
                            a["state"] != "failed" for a in state["attempts"]
                        )
                    ):
                        raise
            state = Journal(dest / "journal.sqlite3").read()
            if any(q["cost"] is None for q in state["requests"]) or any(
                a["state"] not in ("complete", "failed")
                for a in state["attempts"]
            ):
                raise Halt("Interrupted research slot; no redispatch")
            retained = (dest / "candidate.json").exists()
            passed = retained and gate(dest, control, hint)["passed"]
            outcome = {
                "hint": hint,
                "retained": retained,
                "mechanism_valid": passed,
                "decision": "benchmark"
                if passed
                else "discard_implementation",
                "new_requests": len(state["requests"]),
            }
            save(outcome_path, outcome)
        if outcome["mechanism_valid"]:
            candidates[name], hints[name] = dest, hint
    # Share an arm only for an exact resulting code identity, never because
    # two proposals merely sound similar. Both research receipts survive.
    seen: dict[str, str] = {}
    duplicates: dict[str, str] = {}
    for name, dest in list(candidates.items()):
        sha = digest(
            json.loads((dest / "candidate.json").read_text())["changed"]
        )
        if sha in seen:
            duplicates[name] = seen[sha]
            del candidates[name]
            del hints[name]
        else:
            seen[sha] = name
    save(
        folder / "research-selection.json",
        {
            "candidates": list(candidates),
            "hints": hints,
            "duplicates": duplicates,
        },
    )
    return candidates, hints


def compare_stage(
    folder: Path,
    spec: TrialSpec,
    candidates: dict[str, Path],
    hints: dict[str, int],
    runtime_parity: bool,
) -> dict[str, dict[str, Any]]:
    from .study_statistics import runtime_comparison

    reports: dict[str, dict[str, Any]] = {}
    for name in candidates:
        report = evaluate(spec, results(folder), "control", name)
        runtime = (
            runtime_comparison(folder, spec, name)
            if hints[name] == 64 and report["complete"]
            else None
        )
        report["runtime"] = runtime
        report["practical"] = practical(
            report,
            runtime_ratio=runtime.get("ratio") if runtime else None,
            runtime_parity=runtime_parity and hints[name] == 64,
        )
        report["primary_endpoint"] = (
            "prover_time"
            if hints[name] == 64
            else "cost"
            if hints[name] == 79
            else TASKS[hints[name]]["primary"]
        )
        reports[name] = report
    return reports


def filter_runtime_candidate(
    candidates: dict[str, Path], hints: dict[str, int], micro: dict[str, Any]
) -> dict[str, str]:
    """Correctness parity precedes every economic or runtime route."""
    excluded: dict[str, str] = {}
    for name in list(candidates):
        if hints[name] == 64 and not micro["parity"]:
            excluded[name] = "discard_implementation: offline parity failed"
            del candidates[name]
            del hints[name]
    return excluded


def require_closed_panel(
    folder: Path, spec: StudyTrialSpec, record: dict[str, Any]
) -> None:
    """Allow missing costs only when every cell was consumed and closed."""
    from .solver_censoring import enabled
    from .study_budget import for_spec

    if not enabled(record):
        raise Halt("Incomplete panel without a solver accounting amendment")
    budget = for_spec(spec)
    budget.check()
    closed = budget.closed_solver(spec)
    state = Journal(folder / "journal.sqlite3").read()
    if (
        not closed
        or len(state["attempts"]) != len(spec.cells)
        or {a["cell"] for a in state["attempts"]}
        != {c.key for c in spec.cells}
        or any(
            a["state"] not in ("complete", "failed")
            and not (a["state"] == "censored" and a["id"] in closed.values())
            for a in state["attempts"]
        )
        or any(
            q["cost"] is None and q["id"] not in closed
            for q in state["requests"]
        )
    ):
        raise Halt("Incomplete panel includes unconsumed or unconfirmed cells")


def primary_inference(reports: dict[str, dict[str, Any]]) -> None:
    """Preserve the selected family when a finalist lacks usable costs.

    A missing test occupies a p=1 slot for correction of other tests only;
    its reported p-value remains unavailable and cannot establish support.
    """
    pvalues: dict[str, float] = {}
    for name, report in reports.items():
        endpoint = report["primary_endpoint"]
        pvalues[name] = (
            1.0
            if not report["complete"]
            else report["p_cost_two_sided"]
            if endpoint == "cost"
            else report["p_two_sided"]
            if endpoint == "coverage"
            else report["runtime"].get("p_two_sided", 1.0)
        )
    adjusted = holm(pvalues)
    for name, report in reports.items():
        report["primary_family_size"] = len(reports)
        if not report["complete"]:
            report["primary_p_holm"] = None
            report["primary_statistical_support"] = False
            continue
        report["primary_p_holm"] = adjusted[name]
        endpoint = report["primary_endpoint"]
        if endpoint == "cost":
            direction = (
                report["cost_ratio"] is not None and report["cost_ratio"] < 1
            )
        elif endpoint == "coverage":
            direction = report["solved_b"] > report["solved_a"]
        else:
            ratio = report["runtime"].get("ratio")
            direction = ratio is not None and ratio < 1
        report["primary_statistical_support"] = (
            adjusted[name] < 0.10 and direction
        )


def run(folder: Path, through: str = "validation") -> dict[str, Any]:
    record = read(folder)
    if (folder / "stopped.json").exists():
        return {
            "stopped": json.loads((folder / "stopped.json").read_text()),
            "fresh_dispatch": False,
        }
    if (folder / "finished.json").exists():
        return json.loads((folder / "finished.json").read_text())
    phase = "qualification"
    try:
        if code_identity() != record["code_manifest"]:
            raise Halt("Live controller changed after study registration")
        budget = StudyBudget(folder, digest(record))
        budget.check()
        if record["protocol"] == "ladon-study-2":
            from .output_diagnostics import require_pass

            require_pass(folder, record)
        spec = stage(folder, record, phase)
        execute(folder / phase, spec)
        qualification = qualify(folder / phase, spec)
        if not qualification["qualified"]:
            raise Halt("Live qualification failed")
        if through == phase:
            return qualification
        phase = "research"
        candidates, hints = research(folder, record, spec)
        from .microbenchmark import benchmark

        micro = (
            benchmark(folder, candidates.get("saved_64"))
            if "saved_64" in candidates
            else {"parity": False}
        )
        runtime_eligible = micro["parity"] and micro.get(
            "mechanism_exercised", False
        )
        excluded = filter_runtime_candidate(candidates, hints, micro)
        save(
            folder / "benchmark-selection.json",
            {
                "candidates": list(candidates),
                "hints": hints,
                "excluded_after_microbenchmark": excluded,
            },
        )
        if through == phase:
            return {"candidates": list(candidates), "microbenchmark": micro}
        if not candidates:
            result = {
                "finished": True,
                "reason": "no_valid_candidate",
                "default_promoted": False,
            }
            save(folder / "finished.json", result)
            return result
        phase = "train"
        training = stage(folder, record, phase, candidates)
        execute(folder / phase, training)
        reports = compare_stage(
            folder / phase, training, candidates, hints, runtime_eligible
        )
        if any(not r["complete"] for r in reports.values()):
            require_closed_panel(folder / phase, training, record)
        chosen = finalists(reports, hints)
        save(
            folder / "selection.json",
            {
                "finalists": chosen,
                "reports": reports,
                "default_promoted": False,
            },
        )
        if through == phase:
            return {"finalists": chosen}
        if not chosen:
            result = {
                "finished": True,
                "reason": "no_eligible_finalist",
                "default_promoted": False,
            }
            save(folder / "finished.json", result)
            return result
        phase = "validation"
        contenders = {name: candidates[name] for name in chosen}
        validation = stage(folder, record, phase, contenders)
        execute(folder / phase, validation)
        reports = compare_stage(
            folder / phase, validation, contenders, hints, runtime_eligible
        )
        if any(not r["complete"] for r in reports.values()):
            require_closed_panel(folder / phase, validation, record)
        primary_inference(reports)
        result = {
            "finished": True,
            "reports": reports,
            "default_promoted": False,
        }
        save(folder / "finished.json", result)
        return result
    except BaseException as exc:
        save(
            folder / "stopped.json",
            {
                "phase": phase,
                "error_type": type(exc).__name__,
                "reason": str(exc),
                "permanently_closed": True,
            },
        )
        raise
