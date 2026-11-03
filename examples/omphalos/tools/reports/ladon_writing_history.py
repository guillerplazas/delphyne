"""Read the earlier Ladon records used by the advisor brief.

Only explicit metadata archives are opened. No experiment package is imported.
Both harnesses use this through tools.reports.ladon_writing_brief.
"""

from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
from typing import Any

import yaml

type Row = dict[str, Any]

REPORT = "report/ladon_v2/"
IMPLEMENTATION = REPORT + "implementation-evidence.json"
QUALIFICATION = (
    "experiments/campaigns/ladon_v2/pilot-login-20260921-v2/"
    "qualification/journal-export.json"
)
PILOT = REPORT + "pilot-login-20260928/80f201df164f0a45/summary.json"
FOLLOWUPS = REPORT + "followup-20260928/6739937d8b28bf88/cohort.json"
READINESS = REPORT + "readiness-repair-20260928/summary.json"
DIAGNOSTICS = REPORT + "output-control-20260928/summary.json"
NIGHTS = (
    "2026-09-03",
    "2026-09-04",
    "2026-09-04b",
    "2026-09-04c",
    "2026-09-04d",
)
ARMS = (("2026-09-04b", 64), ("2026-09-04b", 17), ("2026-09-04d", 77))
HISTORY_SOURCES = (
    IMPLEMENTATION,
    QUALIFICATION,
    PILOT,
    FOLLOWUPS,
    READINESS,
    DIAGNOSTICS,
    *(f"ladon/nights/{night}/night.yaml" for night in NIGHTS),
    *(
        f"ladon/nights/{night}/hints/h{hint}/{name}"
        for night, hint in ARMS
        for name in ("arm.yaml", "verdict.json")
        if hint != 17 or name != "verdict.json"
    ),
    "ladon/v2/codex.py",
)


def read(root: Path, name: str) -> Any:
    if name not in HISTORY_SOURCES:
        raise ValueError("Historical source outside the explicit allowlist")
    text = (root / name).read_text()
    return yaml.safe_load(text) if name.endswith(".yaml") else json.loads(text)


def total(values: list[Any]) -> float:
    return float(sum((Decimal(str(v)) for v in values), Decimal(0)))


def close(a: float, b: float) -> None:
    if abs(a - b) > 1e-9:
        raise ValueError("Historical accounting does not reconcile")


def collect_history(root: Path) -> Row:
    nights = [
        read(root, f"ladon/nights/{night}/night.yaml") for night in NIGHTS
    ]
    if any(n["dry"] or n["state"] != "done" for n in nights):
        raise ValueError(
            "Only completed, non-dry historical nights belong here"
        )
    baselines = {n["baseline"]["dir"] for n in nights}
    if baselines != {"experiments/output/x_ladon_agentic"} or any(
        n["baseline"]["counts"] != "80 done, 0 failed, 0 todo" for n in nights
    ):
        raise ValueError("The historical baseline no longer deduplicates")
    legacy_arms: list[Row] = []
    for night, hint in ARMS:
        base = f"ladon/nights/{night}/hints/h{hint}/"
        arm = read(root, base + "arm.yaml")
        source = base + "verdict.json"
        if hint == 17:
            source = f"ladon/nights/{night}/night.yaml"
            verdict = read(root, source)["hints"][hint]["screen"]["numbers"]
        else:
            verdict = read(root, source)
        if arm["smoke"]["done"] != 3 or arm["smoke"]["failed"]:
            raise ValueError("Historical smoke denominator changed")
        if verdict["unpaired_a"] or verdict["unpaired_b"]:
            raise ValueError("Historical paired-panel count is incomplete")
        legacy_arms.append(
            dict(
                hint=hint,
                campaign=night,
                attempts=verdict["cells"],
                smoke_attempts=arm["smoke"]["done"],
                control_solved=verdict["a_solved"],
                candidate_solved=verdict["b_solved"],
                outcome=verdict["verdict"]["outcome"],
                source=source,
            )
        )
    if [r["attempts"] for r in legacy_arms] != [80, 40, 80]:
        raise ValueError("Historical candidate denominator changed")
    legacy = dict(
        nights=5,
        hint_outcomes=9,
        offline_analyses=6,
        benchmarked_candidates=3,
        unique_baseline_attempts=80,
        candidate_attempts=200,
        smoke_attempts=9,
        solver_attempts=289,
        arms=legacy_arms,
        evidence_level="Archived metadata; not recertified by this report",
    )

    implementation = read(root, IMPLEMENTATION)
    journal = read(root, QUALIFICATION)
    spec = {c["id"]: json.loads(c["value"]) for c in journal["cells"]}
    cells: list[Row] = []
    for a in journal["attempts"]:
        c = spec[a["cell"]]
        result = json.loads(a["result"])
        requests = [r for r in journal["requests"] if r["attempt"] == a["id"]]
        if a["state"] != "complete" or not result["solved"]:
            raise ValueError("Initial qualification outcome changed")
        cells.append(
            dict(
                study="initial_qualification",
                phase="qualification",
                arm=c["arm"],
                problem=c["problem"],
                replicate=c["replicate"],
                state=a["state"],
                qualified=result["solved"],
                cost=total([q["cost"] for q in requests]),
                requests=len(requests),
            )
        )
    if len(cells) != 6 or implementation["qualification"]["attempts"] != 6:
        raise ValueError("Initial qualification count differs")
    close(
        total([r["cost"] for r in cells]),
        implementation["qualification"]["recorded_cost"],
    )

    pilot = read(root, PILOT)
    cohort = read(root, FOLLOWUPS)
    if len(cohort["runs"]) != 4 or cohort["attempted_cells"] != 28:
        raise ValueError("The four-pilot cohort count changed")
    summaries: list[Row] = [pilot, *cohort["runs"]]
    for study in summaries:
        consumed = 0
        for phase, panel in study["panels"].items():
            for c in panel["cells"]:
                if not c["attempts"]:
                    continue
                if c["attempts"] != 1:
                    raise ValueError(
                        "Historical opportunity has multiple attempts"
                    )
                consumed += 1
                cells.append(
                    dict(
                        study=study["campaign"],
                        phase=phase,
                        arm=c["arm"],
                        problem=c["problem"],
                        replicate=c["replicate"],
                        state=c["state"],
                        qualified=c["qualified_solve"],
                        cost=c["cost"],
                        requests=None,
                    )
                )
        if consumed != study["attempted_cells"]:
            raise ValueError("Historical registered and consumed cells differ")
    if sum(s["attempted_cells"] for s in cohort["runs"]) != 28:
        raise ValueError("Cohort attempts were duplicated")
    close(
        total(
            [
                s["new_consumption"]["recorded_cost_lower_bound"]
                for s in cohort["runs"]
            ]
        ),
        cohort["new_consumption"]["recorded_cost_lower_bound"],
    )

    readiness = read(root, READINESS)
    for c in readiness["cells"]:
        if c["state"] == "unstarted":
            continue
        cells.append(
            dict(
                study="readiness_qualification",
                phase="qualification",
                arm="control",
                problem=c["problem"],
                replicate=c["replicate"],
                state=c["state"],
                qualified=c["solved"],
                cost=c["cost"],
                requests=c["requests"],
            )
        )
    keys = {
        tuple(r[k] for k in ("study", "phase", "arm", "problem", "replicate"))
        for r in cells
    }
    states = Counter(c["state"] for c in cells)
    if (
        len(cells) != 48
        or len(keys) != 48
        or states
        != {
            "complete": 43,
            "censored": 3,
            "usage_unknown": 2,
        }
    ):
        raise ValueError("Earlier login attempts failed reconciliation")
    research = (
        implementation["research"]["requests"]
        + pilot["new_research"]["requests"]
        + cohort["new_research"]["requests"]
    )
    if research != 6:
        raise ValueError("Reused research was counted again")
    components: list[Row] = [
        dict(
            label="Initial qualification",
            attempts=6,
            research=1,
            cost=total(
                [
                    implementation["qualification"]["recorded_cost"],
                    implementation["research"]["normalized_cost"],
                ]
            ),
            unknown=0,
            source=IMPLEMENTATION,
        ),
        dict(
            label="First optimization pilot",
            attempts=pilot["attempted_cells"],
            research=pilot["new_research"]["requests"],
            cost=pilot["new_consumption"]["recorded_cost_lower_bound"],
            unknown=pilot["new_consumption"]["unknown_cost_requests"],
            source=PILOT,
        ),
        dict(
            label="Four follow-up pilots",
            attempts=cohort["attempted_cells"],
            research=cohort["new_research"]["requests"],
            cost=cohort["new_consumption"]["recorded_cost_lower_bound"],
            unknown=cohort["new_consumption"]["unknown_cost_requests"],
            source=FOLLOWUPS,
        ),
        dict(
            label="Readiness qualification",
            attempts=readiness["qualification"]["attempts"],
            research=0,
            cost=readiness["qualification"]["known_normalized_cost"],
            unknown=readiness["qualification"]["unknown_usage"],
            source=READINESS,
        ),
    ]
    diagnostics = read(root, DIAGNOSTICS)
    return dict(
        legacy=legacy,
        cells=cells,
        states=dict(states),
        components=components,
        solver_attempts=48,
        research_requests=research,
        cost_lower_bound=total([r["cost"] for r in components]),
        unknown_receipts=sum(r["unknown"] for r in components),
        separate_diagnostics=dict(
            requests=diagnostics["discovery_usage"]["requests"],
            known_cost=diagnostics["discovery_usage"][
                "recorded_cost_lower_bound"
            ],
            unknown=diagnostics["discovery_usage"]["unknown_cost_requests"],
            source=DIAGNOSTICS,
        ),
    )
