"""Development-only registration, positive-list snapshots and pilot panels."""

from dataclasses import asdict
from datetime import date
from pathlib import Path
import re
import shutil

from typing import Any

from obsolete.experiments.ace_sanitized.scope import partition
from obsolete.experiments.ace_independent_audit.families import mapping
from runtime.model_registry import pricing_for
from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, save
from .contracts import (
    Backend,
    Cell,
    ConcurrentTrialSpec,
    StudyTrialSpec,
    OutputTrialSpec,
    Tariff,
    TrialSpec,
    decode_spec,
)
from .journal import Journal
from .sandbox import snapshot, validate_changes
from .runtime_identity import identity
from .candidate_gate import check as candidate_check
from .guidance_gate import check as guidance_check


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
    study_options: dict[str, Any] | None = None,
    qualification_names: list[str] | None = None,
    frozen_tariff: Tariff | None = None,
    panel: list[str] | None = None,
    replicates: int | None = None,
    source_root: Path = OMPHALOS_ROOT,
) -> TrialSpec:
    import json

    if (folder / "registration.json").exists():
        raise ValueError(
            "Already registered; use run/resume without changing identity"
        )
    candidates = candidates or {}
    if source_root != OMPHALOS_ROOT and (
        not study_options or study_options.get("protocol") != "ladon-v2.4"
    ):
        raise ValueError(
            "Frozen source roots require a version 4 registration"
        )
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
    if panel is not None or replicates is not None:
        if not study_options or study_options.get("protocol") != "ladon-v2.4":
            raise ValueError(
                "Explicit panels require a version 4 registration"
            )
        if panel is None or replicates not in (1, 2):
            raise ValueError(
                "A frozen panel and one or two draws are required"
            )
        names, draws = panel, range(replicates)
    if study_options is not None:
        if stage == "qualification":
            if qualification_names is None or len(qualification_names) != 6:
                raise ValueError("Study qualification requires six theorems")
            names = qualification_names
        if len(set(names)) != len(names) or not set(names).issubset(pool):
            raise ValueError("Invalid development panel")
        # Alternate strata instead of front-loading all competition cases.
        competition = sorted(
            (n for n in names if not n.startswith("mathd_")),
            key=lambda n: digest(["ladon-study-20260928", n]),
        )
        mathd = sorted(
            (n for n in names if n.startswith("mathd_")),
            key=lambda n: digest(["ladon-study-20260928", n]),
        )
        names = [
            group[i]
            for i in range(max(len(competition), len(mathd)))
            for group in (competition, mathd)
            if i < len(group)
        ]
    # Balance chronology: rotate arm order by problem/draw deterministically.
    cells = tuple(
        Cell(name, draw, arm, stage)
        for draw in draws
        for i, name in enumerate(names)
        for arm in arms[(i + draw) % len(arms) :]
        + arms[: (i + draw) % len(arms)]
    )  # type: ignore[arg-type]
    paths = [pool[name] for name in names]
    files = snapshot(
        folder / "snapshots/control", root=source_root, extra=paths
    )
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
        metadata = candidate / "reuse.json"
        if not metadata.exists():
            metadata = candidate / "prompt.json"
        hint = (
            json.loads(metadata.read_text()).get("hint")
            if metadata.exists()
            else None
        )
        if hint == 79:
            gate["mechanism"] = guidance_check(
                dest, folder / "snapshots/control"
            )
            gate["passed"] = gate["passed"] and gate["mechanism"]["passed"]
        save(folder / "candidate-gates" / (arm + ".json"), gate)
        if not gate["passed"]:
            raise ValueError(
                "Candidate failed synthetic correctness checks: " + arm
            )
    spec_type = (
        ConcurrentTrialSpec
        if study_options and study_options.get("protocol") == "ladon-v2.4"
        else OutputTrialSpec
        if study_options and study_options.get("protocol") == "ladon-v2.3"
        else StudyTrialSpec
        if study_options is not None
        else TrialSpec
    )
    spec = spec_type(
        str(
            folder.resolve().relative_to(
                Path(study_options["study_root"]).resolve()
            )
        )
        if study_options and study_options.get("protocol") == "ladon-v2.4"
        else folder.name,
        backend,
        model,
        effort,
        cells,
        files,
        {n: mapping()[n] for n in names},
        frozen_tariff if frozen_tariff is not None else tariff(model),
        arm_manifests=arm_manifests,
        runtime_identity=identity(),
        cell_seconds=seconds,
        **(study_options or {}),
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
        decode_spec(json.loads((folder / "registration.json").read_text()))
        != spec
    ):
        raise ValueError("Registration round-trip mismatch")
    return spec


def load(folder: Path) -> TrialSpec:
    import json

    return decode_spec(json.loads((folder / "registration.json").read_text()))
