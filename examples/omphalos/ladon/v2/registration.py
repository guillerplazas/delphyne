"""Development-only registration, positive-list snapshots and pilot panels."""

from dataclasses import asdict
from datetime import date
from pathlib import Path
import re
import shutil

from delphyne.utils.typing import pydantic_load

from experiments.ace_sanitized.scope import partition
from experiments.ace_independent_audit.families import mapping
from runtime.model_registry import pricing_for
from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, save
from .contracts import Backend, Cell, Tariff, TrialSpec
from .journal import Journal
from .sandbox import snapshot, validate_changes
from .runtime_identity import identity
from .candidate_gate import check as candidate_check


def tariff(model: str) -> Tariff:
    today = date.today()
    rates = pricing_for(model, today)
    return Tariff(
        model,
        today.isoformat(),
        rates.dollars_per_input_token * 1e6,
        rates.dollars_per_cached_input_token * 1e6,
        rates.dollars_per_output_token * 1e6,
    )


def pilot_train() -> list[str]:
    """12 cases, six competition and six Mathd, fixed before outcomes."""
    names = partition("train")
    ordered = sorted(
        names, key=lambda n: digest(["ladon-v2-pilot-20260921", n])
    )
    return [n for n in ordered if not n.startswith("mathd_")][:6] + [
        n for n in ordered if n.startswith("mathd_")
    ][:6]


def register(
    folder: Path,
    *,
    backend: Backend = "codex_chatgpt",
    stage: str = "qualification",
    arms: tuple[str, ...] = ("control",),
    model: str = "gpt-5.6-luna",
    effort: str = "medium",
    seconds: float = 600,
    candidates: dict[str, Path] | None = None,
) -> TrialSpec:
    import json

    if (folder / "registration.json").exists():
        raise ValueError(
            "Already registered; use run/resume without changing identity"
        )
    candidates = candidates or {}
    if candidates:
        arms = ("control", *candidates)
    if len(set(arms)) != len(arms) or not arms or "control" not in arms:
        raise ValueError("Arms must be unique")
    if set(arms) != {"control", *candidates} or any(
        not re.fullmatch(r"[a-z][a-z0-9_]{0,40}", arm) for arm in arms
    ):
        raise ValueError("Every non-control arm requires a retained candidate")
    if stage == "qualification":
        names, draws, pool = (
            [
                "mathd_numbertheory_35",
                "mathd_algebra_37",
                "mathd_numbertheory_403",
            ],
            range(2),
            partition("train"),
        )
    elif stage == "smoke":
        names, draws, pool = (
            [
                "mathd_numbertheory_35",
                "mathd_algebra_37",
                "mathd_numbertheory_403",
            ],
            range(1),
            partition("train"),
        )
    elif stage == "train":
        names, draws, pool = pilot_train(), range(2), partition("train")
    elif stage == "validation":
        pool = partition("validation")
        names, draws = sorted(pool), range(2)
    else:
        raise ValueError("Only registered development stages are supported")
    # Balance chronology: rotate arm order by problem/draw deterministically.
    cells = tuple(
        Cell(name, draw, arm, stage)
        for draw in draws
        for i, name in enumerate(names)
        for arm in arms[(i + draw) % len(arms) :]
        + arms[: (i + draw) % len(arms)]
    )  # type: ignore[arg-type]
    paths = [pool[name] for name in names]
    files = snapshot(folder / "snapshots/control", extra=paths)
    arm_manifests = {"control": files}
    for arm, candidate in candidates.items():
        record = json.loads((candidate / "candidate.json").read_text())
        changes = validate_changes(record["baseline"], candidate / "repo")
        if changes != record["changed"]:
            raise ValueError("Retained candidate was modified after sealing")
        # Stage panels can differ. Code and evaluation machinery cannot.
        common = {
            p: h for p, h in files.items() if not p.startswith("miniF2F/")
        }
        prior = {
            p: h
            for p, h in record["baseline"].items()
            if not p.startswith("miniF2F/")
        }
        if common != prior:
            raise ValueError(
                "Candidate was authored against a different control"
            )
        dest = folder / "snapshots" / arm
        shutil.copytree(folder / "snapshots/control", dest)
        for path in changes:
            shutil.copyfile(candidate / "repo" / path, dest / path)
        arm_manifests[arm] = {**files, **changes}
        save(dest / "snapshot.json", arm_manifests[arm], immutable=False)
        gate = candidate_check(dest)
        save(folder / "candidate-gates" / (arm + ".json"), gate)
        if not gate["passed"]:
            raise ValueError(
                "Candidate failed synthetic correctness checks: " + arm
            )
    spec = TrialSpec(
        folder.name,
        backend,
        model,
        effort,
        cells,
        files,
        {n: mapping()[n] for n in names},
        tariff(model),
        arm_manifests=arm_manifests,
        runtime_identity=identity(),
        cell_seconds=seconds,
    )
    save(folder / "registration.json", asdict(spec))
    save(folder / "problems.json", {name: pool[name] for name in names})
    save(
        folder / "runtime.json",
        {
            "runtime": spec.runtime_identity,
            "registered_before_inference": True,
            "candidate_origins": {
                arm: str(path.relative_to(OMPHALOS_ROOT))
                if path.is_relative_to(OMPHALOS_ROOT)
                else str(path)
                for arm, path in candidates.items()
            },
        },
    )
    Journal(folder / "journal.sqlite3").create(spec)
    # Verify the exact serialization contract used by resume.
    if (
        pydantic_load(
            TrialSpec, json.loads((folder / "registration.json").read_text())
        )
        != spec
    ):
        raise ValueError("Registration round-trip mismatch")
    return spec


def load(folder: Path) -> TrialSpec:
    import json

    return pydantic_load(
        TrialSpec, json.loads((folder / "registration.json").read_text())
    )
