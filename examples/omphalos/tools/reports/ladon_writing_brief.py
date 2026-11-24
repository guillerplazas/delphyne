"""Rebuild the four-section Ladon brief from existing development evidence.

Both harnesses: python -m tools.reports.ladon_writing_brief [--check].
No solver, prover, provider, benchmark loader or experiment driver is imported.
The narrative is editable Markdown; only marked tables are regenerated.
"""

import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as _pyplot
import matplotlib.patches as _patches

from .ladon_writing_history import HISTORY_SOURCES, collect_history

plt: Any = _pyplot
patches: Any = _patches
type Row = dict[str, Any]

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "report/ladon_v2/writing_brief"
LADON = "report/ladon_v2/"
ACE = "obsolete/report/ace_independent_audit/"
CAMPAIGN = "experiments/campaigns/ladon_v2/"
REFERENCE = ACE + "writing_brief_v2/"
CHECKPOINT = LADON + "writing_brief/checkpoints/initial/"
INK = "#3F3F3F"
GRAY = "#7A8795"
TEAL = "#137D82"
GOLD = "#BB792D"
RUST = "#B65543"
SOURCES = (
    "ladon/ledger.tsv",
    LADON + "research-continuation-20260929-r4/development-summary.json",
    LADON + "validation-continuation-20260930/summary.json",
    LADON + "validation-continuation-20260930/accounting-and-performance.json",
    LADON + "validation-continuation-20260930/audited-attempts.csv",
    LADON + "cycles-20260930/summary.json",
    LADON + "cycles-20260930/scheduler-analysis.json",
    LADON + "cycles-20260930/postrun-replays.json",
    LADON + "cycles-20260930/control-variation.json",
    LADON + "night-20261001/summary.json",
    LADON + "night-20261001/validation-yield.json",
    LADON + "night-20261001/operational-repairs.json",
    LADON + "night-20261001/request-timing.json",
    LADON + "night-20261001/provider-retry-repair/live-retry-receipts.json",
    ACE + "fresh_cells.json",
    ACE + "study_certification.json",
    CHECKPOINT + "figure_data.json",
    REFERENCE + "ACE-V2-evidence-review-2026-10-02.pdf",
    REFERENCE + "style.tex",
    REFERENCE + "layout.lua",
    CAMPAIGN + "cycles-20260930/study.json",
    CAMPAIGN + "night-20261001/study.json",
    CAMPAIGN + "research-continuation-20260929-r4/study.json",
    "docs/ladon_v2_audit.md",
    "docs/ladon_cycles.md",
    "docs/ladon_night_20261001.md",
    "ladon/v2/candidates.py",
    "ladon/v2/contracts.py",
    "ladon/v2/sandbox.py",
    "ladon/v2/verifier.py",
    "ladon/v2/worker.py",
    "ladon/v2/journal.py",
    *HISTORY_SOURCES,
)


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(name: str) -> Any:
    if name not in SOURCES:
        raise ValueError(
            f"Source is outside the explicit evidence list: {name}"
        )
    return json.loads((ROOT / name).read_text())


def equal(actual: float, expected: float, label: str) -> None:
    if not math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-9):
        raise ValueError(f"Evidence does not reconcile: {label}")


def total(values: list[Any]) -> float:
    return float(sum((Decimal(str(x)) for x in values), Decimal(0)))


def panel(rows: list[Row], expected: int) -> Row:
    keys = {(r["problem"], int(r["replicate"])) for r in rows}
    if len(rows) != expected or len(keys) != expected:
        raise ValueError("Incomplete or duplicated panel")
    exact = all(
        r["state"] == "complete" and r["cost"] is not None for r in rows
    )
    return {
        "n": expected,
        "solves": sum(bool(r["qualified"]) for r in rows),
        "cost": total([r["cost"] for r in rows]) if exact else None,
        "states": dict(Counter(r["state"] for r in rows)),
    }


def comparison_panels(raw: Row) -> Row:
    if not raw["complete"]:
        raise ValueError("A cost comparison needs complete receipts")
    return {
        "control": {
            "n": raw["cells"],
            "solves": raw["solved_a"],
            "cost": raw["cost_a"],
        },
        "candidate": {
            "n": raw["cells"],
            "solves": raw["solved_b"],
            "cost": raw["cost_b"],
        },
        "ratio": raw["cost_ratio"],
        "ci90": raw["cost_ratio_ci90"],
        "decision": raw["practical"]["decision"],
        "coverage_p": raw["p_two_sided"],
        "cost_p": raw["p_cost_two_sided"],
    }


def collect() -> Row:
    """Reconcile the displayed results and preserve nonoverlapping units."""
    legacy = list(csv.DictReader((ROOT / SOURCES[0]).open(), delimiter="\t"))
    if len(legacy) != 9 or len({r["night"] for r in legacy}) != 5:
        raise ValueError("The fixed legacy census changed")
    if Counter(r["outcome"] for r in legacy) != {"INSPECT": 7, "DISCARD": 2}:
        raise ValueError("Legacy outcomes changed")
    if sum(r["rule"] == "analysis" for r in legacy) != 6:
        raise ValueError("Legacy analysis count changed")

    original = read(SOURCES[1])
    continuation = read(SOURCES[2])
    accounting = read(SOURCES[3])
    with (ROOT / SOURCES[4]).open() as stream:
        original_validation = list(csv.DictReader(stream))
    cycles = read(SOURCES[5])
    scheduler = read(SOURCES[6])
    cycle_replays = read(SOURCES[7])
    night = read(SOURCES[9])
    night_yield = read(SOURCES[10])
    repairs = read(SOURCES[11])
    retries = read(SOURCES[13])
    cells: list[Row] = []
    for r in original["cells"]:
        if r["stage"] == "validation":
            continue  # Replaced by the final 240-row continuation export.
        cells.append(
            dict(
                study="original",
                phase=r["stage"],
                arm=r["arm"],
                problem=r["problem"],
                replicate=r["replicate"],
                state=r["state"],
                qualified=r["qualified_solve"],
                cost=r["cost"],
                requests=r["requests"],
            )
        )
    for r in original_validation:
        cells.append(
            dict(
                study="original",
                phase="validation",
                arm=r["arm"],
                problem=r["problem"],
                replicate=int(r["replicate"]),
                state=r["state"],
                qualified=r["qualified_solve"] == "True",
                cost=float(r["cost"]) if r["cost"] else None,
                requests=int(r["requests"]),
            )
        )
    for study, rows, qualified in (
        ("cycles", cycles["attempts"], "qualified_solve"),
        ("night", night["attempts"], "qualified"),
    ):
        for r in rows:
            if r["stage"].startswith("proposals/"):
                continue
            cells.append(
                dict(
                    study=study,
                    phase=r["stage"],
                    arm=r["arm"],
                    problem=r["problem"],
                    replicate=r["replicate"],
                    state=r["state"],
                    qualified=r[qualified],
                    cost=r["known_cost"],
                    requests=r["requests"],
                )
            )
    keys = {
        tuple(r[k] for k in ("study", "phase", "arm", "problem", "replicate"))
        for r in cells
    }
    if len(cells) != 896 or len(keys) != 896:
        raise ValueError(
            "Solver census has duplicate or missing opportunities"
        )
    if Counter(r["study"] for r in cells) != {
        "original": 492,
        "cycles": 104,
        "night": 300,
    }:
        raise ValueError("Study denominators differ")
    if Counter(r["state"] for r in cells) != {
        "complete": 879,
        "censored": 15,
        "failed": 2,
    }:
        raise ValueError("Consumed failures were lost")
    equal(
        original["new_total"]["recorded_cost_lower_bound"]
        + accounting["fresh_known_cost_lower_bound"],
        continuation["normalized_cost_lower_bound"],
        "inherited costs counted once",
    )
    if (
        original["new_total"]["requests"] + accounting["fresh_requests"]
        != 7592
    ):
        raise ValueError("Request inheritance changed")
    if original["new_research"]["requests"] != 8:
        raise ValueError("Original research denominator changed")
    if original["productivity"]["mechanism_valid"] != 7:
        raise ValueError("Original retained proposal count changed")
    if not all(i["gates"]["eligible"] for i in cycles["ideas"]):
        raise ValueError("A cycle proposal failed its gates")
    if cycles["research_requests"] != 3 or night["research_requests"] != 2:
        raise ValueError("Fresh proposal counts changed")
    if any(
        not night["training_comparisons"][k]["exposure_eligible"]
        for k in ("h109_earlier", "h127_earlier")
    ):
        raise ValueError("Night training mechanism exposure changed")

    census = [
        dict(
            study="Broad candidate study",
            phases=[12, 240, 240],
            attempts=492,
            research=8,
            cost=continuation["normalized_cost_lower_bound"],
            unknown=continuation["unknown_cost_requests"],
            admissions=continuation["logical_study_admissions"],
        ),
        dict(
            study="Focused research cycles",
            phases=[24, 48, 32],
            attempts=cycles["solver_attempts"],
            research=cycles["research_requests"],
            cost=cycles["normalized_cost_lower_bound"],
            unknown=cycles["terminal_unknown_receipts"],
            admissions=cycles["admissions"],
        ),
        dict(
            study="Scaled validation study",
            phases=[12, 48, 240],
            attempts=night["solver_attempts"],
            research=night["research_requests"],
            cost=night["known_cost_lower_bound"],
            unknown=night["unknown_receipts"],
            admissions=night["admissions"],
        ),
    ]
    validation: list[Row] = []
    for arm, label in (
        ("control", "Control"),
        ("h109_p1", "History removal"),
        ("saved_64", "Single-goal closer reuse"),
    ):
        p = panel(
            [
                r
                for r in cells
                if r["study"] == "original"
                and r["phase"] == "validation"
                and r["arm"] == arm
            ],
            80,
        )
        recorded = accounting["by_arm"][arm]
        if p["solves"] != recorded["qualified_solves"]:
            raise ValueError("Original validation proof count differs")
        validation.append(
            dict(
                panel="Broad study",
                arm=label,
                **p,
                lower_bound=recorded["known_cost_lower_bound"],
                unknown=recorded["unknown_requests"],
            )
        )
    for arm, label in (
        ("control", "Control"),
        ("h109_existing", "Existing history removal"),
        ("h127_existing", "Existing submission rule"),
    ):
        p = panel(
            [
                r
                for r in cells
                if r["study"] == "night"
                and r["phase"] == "validation"
                and r["arm"] == arm
            ],
            80,
        )
        rows = [
            r
            for r in night["attempts"]
            if r["stage"] == "validation" and r["arm"] == arm
        ]
        validation.append(
            dict(
                panel="Scaled study",
                arm=label,
                **p,
                lower_bound=total([r["known_cost_lower_bound"] for r in rows]),
                unknown=sum(r["unknown_receipts"] for r in rows),
            )
        )
    if sum(p["solves"] for p in validation[3:]) != 127:
        raise ValueError("Night validation yield differs")
    if len(night_yield["rows"]) != 3:
        raise ValueError("Night validation export changed")
    for computed, recorded in zip(
        validation[3:], night_yield["rows"], strict=True
    ):
        equal(
            computed["lower_bound"],
            recorded["known_cost_lower_bound"],
            "night validation cost",
        )
        if (
            computed["solves"] != recorded["qualified_proofs"]
            or computed["unknown"] != recorded["unknown_cost_cells"]
            or any(
                computed["states"].get(state, 0) != recorded[state]
                for state in ("complete", "censored", "failed")
            )
        ):
            raise ValueError("Night validation state or proof export differs")

    cycle_submission = next(i for i in cycles["ideas"] if i["hint"] == 127)
    candidates = {
        "submission_six": comparison_panels(cycle_submission["validation"]),
        "submission_three": comparison_panels(
            night["training_comparisons"]["h127_earlier"]
        ),
        "history_earlier": comparison_panels(
            night["training_comparisons"]["h109_earlier"]
        ),
    }
    for arm in ("control", "candidate"):
        p = panel(
            [
                r
                for r in cells
                if r["study"] == "cycles"
                and r["phase"] == "cycle-2/validation"
                and r["arm"] == arm
            ],
            8,
        )
        q = candidates["submission_six"][arm]
        equal(p["cost"], q["cost"], f"cycle submission cost {arm}")
        if p["solves"] != q["solves"]:
            raise ValueError("Cycle submission proofs differ")
    for arm, key in (
        ("h109_earlier", "history_earlier"),
        ("h127_earlier", "submission_three"),
    ):
        for name, arm_id in (("control", "control"), ("candidate", arm)):
            p = panel(
                [
                    r
                    for r in cells
                    if r["study"] == "night"
                    and r["phase"] == "train"
                    and r["arm"] == arm_id
                ],
                16,
            )
            q = candidates[key][name]
            equal(p["cost"], q["cost"], f"training cost {arm_id}")
            if p["solves"] != q["solves"]:
                raise ValueError("Training proofs differ")

    fresh = read(ACE + "fresh_cells.json")
    ace_rows = [
        r
        for r in fresh
        if r["stage"] == "validation" and r["arm"] in ("B0", "A0")
    ]
    certification = read(ACE + "study_certification.json")
    proof_cells = {
        cell
        for c in certification["independent_kernel_checks"]
        if c["passed"]
        for cell in c["cells"]
    }
    if not certification["passed"] or len(ace_rows) != 160:
        raise ValueError("ACE certification or baseline scope differs")
    completion: Row = {}
    for arm, label in (
        ("B0", "Plain checking"),
        ("A0", "Automatic completion"),
    ):
        rows = [r for r in ace_rows if r["arm"] == arm]
        keys = {(r["theorem"], r["seed"]) for r in rows}
        theorems = {r["theorem"] for r in rows}
        if (
            len(rows) != 80
            or len(theorems) != 40
            or keys != {(t, seed) for t in theorems for seed in (0, 1)}
        ):
            raise ValueError("ACE panel is incomplete")
        if any(
            not r["exact_cost"]
            or (r["solved"] and r["cell"] not in proof_cells)
            for r in rows
        ):
            raise ValueError("Uncertified proof or unknown ACE cost")
        for r in rows:
            equal(r["costs"]["price"], r["ledger"]["cost"], "ACE ledger cost")
            cells.append(
                dict(
                    study="completion_audit",
                    phase="validation",
                    arm=arm,
                    problem=r["theorem"],
                    replicate=r["seed"],
                    state="complete",
                    qualified=r["solved"],
                    cost=r["costs"]["price"],
                    requests=r["counts"]["requests"],
                )
            )
        completion[arm] = dict(
            label=label,
            n=80,
            solves=sum(r["solved"] for r in rows),
            cost=total([r["costs"]["price"] for r in rows]),
            replicates=[
                sum(r["solved"] for r in rows if r["seed"] == seed)
                for seed in (0, 1)
            ],
        )
    reference = read(CHECKPOINT + "figure_data.json")
    for arm in ("B0", "A0"):
        ref = reference["completion"][arm]
        equal(completion[arm]["cost"], ref["cost"], "reference baseline cost")
        if completion[arm]["solves"] != ref["solves"]:
            raise ValueError("Reference proof count differs")
    completion["uncertainty"] = reference["completion"]["uncertainty"]
    if (
        cycle_replays["passed_trajectories"] != 339
        or cycle_replays["trajectories"] != 340
    ):
        raise ValueError("Cycle/validation replay audit changed")
    if (
        night["replays"]["passed_trajectories"] != 286
        or night["replays"]["not_run"]
    ):
        raise ValueError("Night replay audit changed")
    if (
        not retries["all_authoritative"]
        or retries["requests_with_retry_notices"] != 39
    ):
        raise ValueError("Retry evidence differs")
    repair_hours = (
        total([r["seconds_until_continuation"] for r in repairs["repairs"]])
        / 3600
    )
    for workers in ("1", "4"):
        profile = scheduler["profiles"][workers]
        equal(
            profile["attempts_per_active_hour"],
            profile["attempts"] / profile["active_wall_seconds"] * 3600,
            "qualification throughput",
        )
    equal(
        scheduler["speedup"],
        scheduler["profiles"]["4"]["attempts_per_active_hour"]
        / scheduler["profiles"]["1"]["attempts_per_active_hour"],
        "qualification throughput ratio",
    )
    for name in (
        "cycles-20260930",
        "night-20261001",
        "research-continuation-20260929-r4",
    ):
        spec = read(CAMPAIGN + name + "/study.json")
        if (
            spec["solver_model"],
            spec["solver_effort"],
            spec["research_model"],
            spec["research_effort"],
        ) != ("gpt-5.6-luna", "medium", "gpt-6-astra", "high"):
            raise ValueError("Registered models differ")
    history = collect_history(ROOT)
    old_cells = list(csv.DictReader((ROOT / CHECKPOINT / "cells.csv").open()))
    if list(csv.DictReader(io.StringIO(cell_export(cells)))) != old_cells:
        raise ValueError("An existing solver measurement changed")
    if (
        candidates != reference["candidates"]
        or completion != reference["completion"]
    ):
        raise ValueError("A prior comparison changed during the revision")
    cells.extend(history.pop("cells"))
    login_attempts = sum(r["study"] != "completion_audit" for r in cells)
    recorded_attempts = login_attempts + history["legacy"]["solver_attempts"]
    login_proposals = 13 + history["research_requests"]
    final_keys = {
        tuple(r[k] for k in ("study", "phase", "arm", "problem", "replicate"))
        for r in cells
    }
    if (
        login_attempts,
        recorded_attempts,
        login_proposals,
        len(final_keys),
    ) != (944, 1233, 19, 1104):
        raise ValueError("Expanded activity totals or cell identities differ")
    return dict(
        fresh_model_calls=0,
        fresh_prover_calls=0,
        scope="Ladon's informal origins, historical nights, pilots and comparative studies; development evidence only",
        legacy=dict(
            nights=5,
            entries=9,
            analyses=6,
            benchmarks=3,
            outcomes={"INSPECT": 7, "DISCARD": 2},
        ),
        census=census,
        historical=history,
        solver_attempts=recorded_attempts,
        login_solver_attempts=login_attempts,
        login_research_requests=login_proposals,
        comparative_solver_attempts=896,
        comparative_research_requests=13,
        comparative_valid_implementations=12,
        cells=cells,
        validation=validation,
        candidates=candidates,
        completion=completion,
        scheduler=scheduler["profiles"],
        speedup=scheduler["speedup"],
        night_wall_hours=night["elapsed_live_seconds"] / 3600,
        night_repair_hours=repair_hours,
        night_repairs=len(repairs["repairs"]),
        retries={
            k: retries[k]
            for k in (
                "requests_with_retry_notices",
                "retry_notices",
                "all_authoritative",
            )
        },
        replays=[
            dict(label="September 30 cycles", passed=104, failed=0, total=104),
            dict(
                label="Original study: validation",
                passed=235,
                failed=1,
                total=236,
            ),
            dict(label="October 1 night", passed=286, failed=3, total=289),
        ],
        microbenchmark=original["microbenchmark"],
        input_hashes={name: sha(ROOT / name) for name in SOURCES},
    )


def table(headers: list[str], rows: list[list[str]]) -> str:
    return "\n".join(
        "| " + " | ".join(row) + " |"
        for row in [headers, ["---"] * len(headers), *rows]
    )


def tables(data: Row) -> dict[str, str]:
    census = table(
        ["Research stage", "Solver attempts", "Research record"],
        [
            [
                "Informal AutoResearch",
                "Not fully recorded",
                "Automatic completion idea",
            ],
            [
                "Early automated research",
                str(data["historical"]["legacy"]["solver_attempts"]),
                "5 nights; 9 hint outcomes",
            ],
            [
                "Qualification and pilots",
                str(data["historical"]["solver_attempts"]),
                "6 implementation requests",
            ],
            *[
                [
                    r["study"],
                    str(r["attempts"]),
                    f"{r['research']} implementation requests",
                ]
                for r in data["census"]
            ],
        ],
    )
    validation = table(
        ["Panel", "Method", "Proofs / 80 (%)", "Known $", "Unknown"],
        [
            [
                r["panel"],
                r["arm"],
                f"{r['solves']}/80 ({100 * r['solves'] / 80:.1f}%)",
                ("≥" if r["unknown"] else "") + f"{r['lower_bound']:.3f}",
                str(r["unknown"]),
            ]
            for r in data["validation"]
        ],
    )
    b = data["completion"]["B0"]
    completion = table(
        [
            "Setting",
            "Proofs (%)",
            "Cost ($)",
            "$ / proof",
            "Coverage Δ (%)",
            "Saved (%)",
        ],
        [
            [
                p["label"],
                f"{p['solves']}/80 ({100 * p['solves'] / 80:.1f}%)",
                f"{p['cost']:.3f}",
                f"{p['cost'] / p['solves']:.4f}",
                f"{100 * (p['solves'] / b['solves'] - 1):+.1f}",
                f"{100 * (1 - p['cost'] / b['cost']):+.1f}",
            ]
            for p in [b, data["completion"]["A0"]]
        ],
    )
    rows: list[list[str]] = []
    for key, label, decision in (
        ("submission_six", "Six-tool submission · validation", "Inconclusive"),
        (
            "submission_three",
            "Three-tool submission · training",
            "Keep for review",
        ),
        (
            "history_earlier",
            "Earlier history removal · training",
            "Inconclusive",
        ),
    ):
        p = data["candidates"][key]
        a, b = p["control"], p["candidate"]
        rows.append(
            [
                label,
                f"{a['solves']} → {b['solves']} / {a['n']}",
                f"{p['ratio']:.3f} [{p['ci90'][0]:.3f}, {p['ci90'][1]:.3f}]",
                decision,
            ]
        )
    return dict(
        census=census,
        validation=validation,
        completion=completion,
        candidates=table(
            [
                "Candidate and panel",
                "Proofs: control → candidate",
                "Cost ratio (90% CI)",
                "Practical decision",
            ],
            rows,
        ),
    )


def refresh_tables(data: Row, check: bool) -> None:
    path = DEST / "report.md"
    original = path.read_text()
    result = original
    for name, body in tables(data).items():
        pattern = rf"<!-- report-table: {re.escape(name)} -->.*?<!-- /report-table -->"
        replacement = f"<!-- report-table: {name} -->\n\n{body}\n\n<!-- /report-table -->"
        result, count = re.subn(
            pattern, lambda _: replacement, result, flags=re.S
        )
        if count != 1:
            raise ValueError(f"Expected one table marker: {name}")
    if len(re.findall(r"^# [1-4] ", result, re.M)) != 4:
        raise ValueError("The brief must have exactly four main sections")
    if re.findall(r"!\[\]\(figures/([^)]+)\)", result) != [
        "research_flow.png",
        "completion.png",
        "candidates.png",
    ]:
        raise ValueError("The brief must contain the three selected figures")
    if re.search(r"Ladon v2|October 1|Sep 28|Oct 1|September 30", result):
        raise ValueError("Internal version or date-based study labels remain")
    if check and result != original:
        raise ValueError("Generated tables need refreshing")
    if not check:
        path.write_text(result)


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "Caladea",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.titlecolor": "#000000",
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": "#D5DCE1",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "text.parse_math": False,
        }
    )


def export(fig: Any, name: str) -> None:
    for extension in ("png", "svg", "pdf"):
        path = DEST / "figures" / f"{name}.{extension}"
        fig.savefig(path, dpi=220, facecolor="white", bbox_inches="tight")
        if extension == "svg":
            path.write_text(
                "\n".join(
                    line.rstrip() for line in path.read_text().splitlines()
                )
                + "\n"
            )
    plt.close(fig)


def box(
    ax: Any,
    x: float,
    y: float,
    title: str,
    body: str,
    accent: bool = False,
    width: float = 0.25,
    height: float = 0.22,
) -> None:
    ax.add_patch(
        patches.FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.006,rounding_size=0.012",
            facecolor="#EDF5F5" if accent else "#F5F5F5",
            edgecolor=TEAL if accent else "#939393",
            linewidth=0.8,
        )
    )
    ax.text(
        x + width / 2,
        y + height * 0.72,
        title,
        ha="center",
        va="center",
        weight="bold",
        fontsize=10,
        color="black",
    )
    ax.text(
        x + width / 2,
        y + height * 0.28,
        body,
        ha="center",
        va="center",
        fontsize=9,
        linespacing=1.15,
    )


def flow_arrow(ax: Any, points: list[tuple[float, float]]) -> None:
    if len(points) > 2:
        ax.plot(
            [p[0] for p in points[:-1]],
            [p[1] for p in points[:-1]],
            color=GRAY,
            linewidth=1.15,
        )
    ax.annotate(
        "",
        xy=points[-1],
        xytext=points[-2],
        arrowprops=dict(arrowstyle="->", color=GRAY, linewidth=1.15),
    )


def research_flow() -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.6))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    box(ax, 0.01, 0.49, "Frozen baseline", "Code and resources", width=0.205)
    box(ax, 0.325, 0.73, "Unchanged control", "Reference solver")
    ax.add_patch(
        patches.FancyBboxPatch(
            (0.30, 0.06),
            0.30,
            0.49,
            boxstyle="round,pad=0.008,rounding_size=0.012",
            facecolor="none",
            edgecolor=TEAL,
            linewidth=0.8,
            linestyle="--",
        )
    )
    ax.text(
        0.45,
        0.495,
        "Separate repository",
        ha="center",
        fontsize=10,
        color=TEAL,
        weight="bold",
    )
    box(ax, 0.325, 0.25, "Candidate copy", "Apply the proposed edit", True)
    ax.text(0.45, 0.13, "Hint → Researcher", ha="center", fontsize=9)
    flow_arrow(ax, [(0.45, 0.17), (0.45, 0.24)])
    box(
        ax, 0.73, 0.64, "Matched trials", "Same tasks and budgets", width=0.255
    )
    box(
        ax,
        0.73,
        0.17,
        "Independent review",
        "Proofs · cost · uncertainty",
        width=0.255,
    )
    flow_arrow(ax, [(0.221, 0.60), (0.26, 0.60), (0.26, 0.84), (0.315, 0.84)])
    flow_arrow(ax, [(0.26, 0.60), (0.26, 0.36), (0.315, 0.36)])
    flow_arrow(ax, [(0.581, 0.84), (0.72, 0.78)])
    flow_arrow(ax, [(0.607, 0.36), (0.66, 0.36), (0.66, 0.72), (0.72, 0.72)])
    flow_arrow(ax, [(0.858, 0.63), (0.858, 0.40)])
    ax.text(
        0.5,
        -0.025,
        "Candidate execution is isolated; evaluation stays outside the candidate repository.",
        ha="center",
        fontsize=9,
    )
    export(fig, "research_flow")


def dot(
    ax: Any,
    p: Row,
    label: str,
    color: str,
    offset: tuple[float, float],
    marker: str = "o",
) -> None:
    x, y = p["cost"], 100 * p["solves"] / p["n"]
    ax.plot(
        x, y, marker, color=color, markersize=7, linestyle="none", zorder=4
    )
    ax.annotate(
        label,
        (x, y),
        xytext=offset,
        textcoords="offset points",
        fontsize=8.5,
        color=color,
        ha="right" if offset[0] < 0 else "left",
        va="top" if offset[1] < 0 else "bottom",
    )


def cost_arrow(ax: Any, a: Row, b: Row, color: str) -> None:
    ax.annotate(
        "",
        xy=(b["cost"], 100 * b["solves"] / b["n"]),
        xytext=(a["cost"], 100 * a["solves"] / a["n"]),
        arrowprops=dict(
            arrowstyle="->", color=color, linewidth=1.3, shrinkA=7, shrinkB=7
        ),
    )


def completion_figure(data: Row) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.2))
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.24, top=0.81)
    ax.set_title(
        "Validation · both agents are non-ACE",
        loc="left",
        weight="bold",
        fontsize=11,
    )
    ax.set(
        xlim=(1.64, 2.03),
        ylim=(57, 76),
        xlabel="Total API inference cost ($)",
        ylabel="Proofs (% of 80 attempts)",
    )
    ax.grid(alpha=0.15)
    ax.tick_params(axis="y", length=0)
    b, a = data["completion"]["B0"], data["completion"]["A0"]
    dot(ax, b, "Plain checking", GRAY, (9, 7), "s")
    dot(ax, a, "Automatic completion", TEAL, (9, 7))
    cost_arrow(ax, b, a, GRAY)
    ax.text(
        1.68, 59, "More proofs, lower observed cost", color=TEAL, fontsize=9
    )
    export(fig, "completion")


def candidate_figure(data: Row) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.4))
    fig.subplots_adjust(
        left=0.09, right=0.98, bottom=0.25, top=0.80, wspace=0.40
    )
    ax = axes[0]
    p = data["candidates"]["submission_six"]
    ax.set_title(
        "Six-tool rule · validation", loc="left", weight="bold", fontsize=11
    )
    a, b = p["control"], p["candidate"]
    low, high = b["cost"] * 0.80, a["cost"] * 1.15
    ax.set(
        xlim=(low, high),
        ylim=(81, 95),
        xlabel="Normalized inference cost ($)",
        ylabel="Proofs (% of 8 attempts)",
    )
    dot(ax, a, "Control", GRAY, (5, -12), "s")
    dot(ax, b, "Submission", TEAL, (-5, 10), "D")
    cost_arrow(ax, a, b, TEAL)
    ax = axes[1]
    p = data["candidates"]["submission_three"]
    h = data["candidates"]["history_earlier"]["candidate"]
    ax.set_title(
        "Earlier triggers · training", loc="left", weight="bold", fontsize=11
    )
    ax.set(
        xlim=(0.645, 0.80),
        ylim=(39, 63),
        xlabel="Normalized inference cost ($)",
        ylabel="Proofs (% of 16 attempts)",
    )
    dot(ax, p["control"], "Control", GRAY, (7, -13), "s")
    dot(ax, p["candidate"], "Submission", TEAL, (7, 8), "D")
    dot(ax, h, "History", GOLD, (-4, 8))
    cost_arrow(ax, p["control"], p["candidate"], TEAL)
    cost_arrow(ax, p["control"], h, GOLD)
    for ax in axes:
        ax.grid(alpha=0.15)
        ax.tick_params(axis="y", length=0)
    export(fig, "candidates")


def sources_document(data: Row) -> str:
    history = data["historical"]
    pilot_table = table(
        [
            "Component",
            "Solver attempts",
            "Fresh proposals",
            "Known normalized $",
            "Unknown receipts",
        ],
        [
            [
                r["label"],
                str(r["attempts"]),
                str(r["research"]),
                ("≥" if r["unknown"] else "") + f"{r['cost']:.8f}",
                str(r["unknown"]),
            ]
            for r in history["components"]
        ],
    )
    later_table = table(
        [
            "Study",
            "Qualification / training / validation",
            "Research",
            "Known normalized $",
            "Unknown receipts",
        ],
        [
            [
                r["study"],
                " / ".join(map(str, r["phases"])),
                str(r["research"]),
                ("≥" if r["unknown"] else "") + f"{r['cost']:.8f}",
                str(r["unknown"]),
            ]
            for r in data["census"]
        ],
    )
    replay_table = table(
        ["Archived audit", "Exact", "Mismatched", "Unrun"],
        [
            [r["label"], f"{r['passed']}/{r['total']}", str(r["failed"]), "0"]
            for r in data["replays"]
        ],
    )
    legacy_table = table(
        [
            "Historical candidate",
            "Attempts",
            "Additional smoke",
            "Proofs: control → candidate",
            "Original outcome",
        ],
        [
            [
                f"Hint {r['hint']}",
                str(r["attempts"]),
                str(r["smoke_attempts"]),
                f"{r['control_solved']} → {r['candidate_solved']}",
                r["outcome"],
            ]
            for r in history["legacy"]["arms"]
        ],
    )
    return (
        """# Ladon: evidence, history and reproduction

The main PDF has four sections and three figures. Dates, archive identifiers
and operational detail remain here. This is a revision of the five-page
brief preserved under checkpoints/initial; the original dated PDF is unchanged.
No model calls, prover runs or new statistical analyses are added.

## Scope of the expanded inventory

The recovered count is **1,233 solver attempts**: 289 early automated attempts,
48 qualification/pilot attempts and 896 later comparative-study attempts.
This includes smoke tests, qualifications and consumed failures. It is an
activity count, not a count of unique problems or independent experiments.
Informal AutoResearch preceded the named loop. Its complete ledger was not
recovered, so it is described qualitatively and excluded from numeric totals.
Its automatic-completion idea is attributed to Guille's account of that work.

The 944 subscription-backed attempts have row-level exports in cells.csv.
The same CSV includes 160 separately labelled ACE baseline attempts, giving
**1,104 rows**. The 289 early automated attempts are reconstructed from
night/arm/verdict metadata, not represented as newly certified cell records.
Blank request counts in the five pilot exports mean the source did not
provide a per-cell request count; their aggregate request ledgers remain known.
No archived result is re-certified by this report.

### Early automated research

The five completed non-dry nights are 2026-09-03, 2026-09-04, 2026-09-04b,
2026-09-04c and 2026-09-04d. The ledger records nine hint outcomes: six offline
analyses and three benchmarked candidates; seven INSPECT and two DISCARD.
All five nights refer to the same completed 80-attempt baseline directory.
That baseline is counted once, then 200 candidate attempts and nine separate
smoke attempts are added. Skipped hints, repeated baseline references and
unstarted allowances add no attempts.

"""
        + legacy_table
        + """

Historical rules used different statistical grouping and jointly solved
cost subsets. The old outcomes are preserved as history and are not treated
as current evidence of statistical support. Some generated historical prose
reverses the hint 64 proof counts; the structured verdict and ledger agree
on 56 control versus 53 candidate. The report uses those structured records.
Historical Claude estimates and API bills are not pooled with normalized
login costs. The corrected shared-baseline API cost is $1.74689016.

### Earlier subscription-backed qualification and pilots

"""
        + pilot_table
        + """

These seven registrations contribute 48 consumed attempts: 43 complete,
three censored with known costs and two with unknown usage. There are six
fresh implementation requests. Reused hint 64 preparation is charged once
in the initial qualification study. The first optimization pilot retained
an implementation that later failed its intended-mechanism audit. Three
of four follow-ups passed their original gates; the fourth was subsequently
identified as a host false rejection. Original and later judgments remain
separate. None completed an optimization comparison.

Additional output-control diagnostics consumed three requests, with a
$0.04963120 known lower bound and one unresolved receipt. They are diagnostics,
not solver attempts or implementation proposals. The stopped strengthening
readiness study dispatched no model request and contributes zero attempts.

### Later comparative studies

"""
        + later_table
        + """

- Broad candidate study: research-continuation-20260929-r4 supplies the
  qualification/training records. validation-continuation-20260930 supplies
  the final 240-row validation export, replacing the partial snapshot.
  Inherited admissions count once: 4,091 + 3,501 = 7,592. Costs include four
  new diagnostic requests and exclude previously paid patch preparation.
- Focused cycles: cycles-20260930 contains 104 consumed attempts. Its unrun
  conditional validation allowance is not included.
- Scaled validation study: night-20261001 contains 300 solver attempts and
  two separate research requests. Its fresh earlier-submission finalist was
  excluded from validation by the registered time-fit rule.

The three later studies contain 896 opportunities: 879 complete, fifteen
censored and two failed. They issued thirteen implementation requests;
twelve passed their gates and one ended with unknown usage. Together with
the earlier pilots, the login records contain nineteen fresh implementation
requests. These counts exclude legacy Claude planning/evaluation sessions
and diagnostic prompts. They do not estimate a researcher success rate.
Unknown costs are never imputed. All displayed cost comparisons include
unsuccessful attempts within their stated scope.

## Audit and operational details

"""
        + replay_table
        + """

The exact-replay audit covers 629 trajectories, with 625 exact and four
retained mismatches. It does not cover every historical attempt. Replay
uses saved model responses with a fresh prover; independent proof certification
is a separate check. The mismatches concern prover failure feedback or a
resumed time boundary. They remain failed audits, not discarded records.

Scaled-study validation consumed all 240 opportunities: 229 complete, two
failed and nine censored with unresolved costs. After the retry-notification
repair, all 39 requests with 120 retry notices completed with authoritative
usage. The earlier nine unknown costs remain. This is evidence that the
repaired path ran, not a general reliability estimate.

The scaled study lasted 12.816 hours. Five stop-to-first-resumption intervals
totaled 8.598 hours, including diagnosis, verification, approval/preparation
and the canary. Other elapsed time is not a measurement of pure computation.
The qualification comparison observed 19.10 versus 43.13 attempts per active
hour with one and four workers, respectively: 2.258 times throughput. It used
six problems and two draws per profile, with different sampled trajectories.
Human supervision and server compute are outside the model cost ledgers.
The timing figure is retained only in the initial report checkpoint.

## Interpretation and automatic completion

Research directions in the later studies were supplied to the model. Code
proposals, mechanism activation, practical retention, statistical support
and default promotion are separate claims. Inactive history removal receives
no credit for a cheaper stochastic trajectory. No recent candidate is promoted.
Current analyses use 90% intervals, two-sided alpha 0.10, theorem grouping,
family sensitivity and the registered Holm correction. Historical gates
remain historical; reused validation data are development evidence.

The completion comparison uses B0 versus A0 from the independent ACE audit:
forty validationX theorems, two draws, Luna-medium and matched core tools.
Checker assistance and instructions change together. Costs are the audit's
reconstructed API fees, including cache-write accounting. All selected
successful cells belong to the saved independent kernel certificates.
The 160 attempts are separate from Ladon's activity count.
Relative coverage change is (candidate/control - 1) × 100. Spending saved is
(1 - candidate/control) × 100. Percentage-point coverage changes are named.
All prior cell values, candidate comparisons and completion uncertainty are
checked against the initial Ladon export. The ACE report's mutable latest
figure-data file is no longer a live dependency; its selected evidence was
already frozen in that export. The original source hash remains in the
checkpoint's source manifest.

## Method and subscription references

Karpathy's reference loop uses a fixed training-time budget, editable train.py,
fixed preparation/evaluation, and scalar keep/revert decisions:
https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md

Automatic-completion predecessors:
https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f
https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md

The subscription explanation describes Ladon's existing codex.py adapter,
not a new integration. The trusted controller uses the installed Codex app
server with cached ChatGPT-managed authentication. Model actions are returned
as structured data; Delphyne owns strategy/tool execution. Quota checks use
the provider's reported windows. Thresholds are study-specific. Token receipts
supply normalized research costs, not subscription invoices. Native Codex
tools are disabled. API fallback is explicit, separately qualified and was
not used by these login studies. Legacy nights used Claude subscription-backed
research sessions and API-backed proof solving; the current two-role login
adapter must not be retroactively attributed to them.

Official authentication and app-server documentation, checked October 2, 2026:
https://learn.chatgpt.com/docs/auth
https://learn.chatgpt.com/docs/app-server

## Presentation and source hashes

Caladea typography, dark-gray body text, bold conclusions, configuration
boxes and vector cost/coverage figures follow the requested ACE evidence
review. Its style.tex and layout.lua are unchanged. No testX statements,
results or protected challenge data were opened. Existing experiments,
protocols, budgets and the reference PDF are preserved.

Paths below are relative to examples/omphalos. source_manifest.json pins
inputs; checkpoint_manifest.json protects the original report and evidence.

"""
        + "\n".join(
            f"- `{name}` — `{digest}`"
            for name, digest in data["input_hashes"].items()
        )
        + "\n"
    )


def verify_checkpoints() -> None:
    pins = json.loads((DEST / "checkpoint_manifest.json").read_text())
    if not pins or any(
        sha(DEST / name) != digest for name, digest in pins.items()
    ):
        raise ValueError("A preserved report checkpoint changed")


def cell_export(rows: list[Row]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream, fieldnames=list(rows[0]), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    verify_checkpoints()
    data = collect()
    manifest = DEST / "source_manifest.json"
    if manifest.exists():
        previous = json.loads(manifest.read_text())
        if previous != data["input_hashes"]:
            raise ValueError(
                "Pinned evidence changed; review before updating the brief"
            )
    elif args.check:
        raise ValueError("Build the report before checking its output")
    refresh_tables(data, args.check)
    if args.check:
        exported = json.loads((DEST / "figure_data.json").read_text())
        expected = {k: v for k, v in data.items() if k != "cells"}
        if exported != expected:
            raise ValueError("Exported numerical evidence differs")
        if (DEST / "cells.csv").read_text() != cell_export(data["cells"]):
            raise ValueError("Cell export differs from its source attempts")
        if (DEST / "sources.md").read_text() != sources_document(data):
            raise ValueError("The source index needs refreshing")
        for name in ("style.tex", "layout.lua"):
            if sha(DEST / name) != data["input_hashes"][REFERENCE + name]:
                raise ValueError("The reference presentation changed")
        print(
            "Evidence reconciled: 1,233 recorded Ladon attempts; 160 separate completion attempts; four sections; no model/prover calls."
        )
        return
    manifest.write_text(
        json.dumps(data["input_hashes"], indent=2, sort_keys=True) + "\n"
    )
    (DEST / "sources.md").write_text(sources_document(data))
    (DEST / "cells.csv").write_text(cell_export(data.pop("cells")))
    (DEST / "figure_data.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n"
    )
    style()
    research_flow()
    completion_figure(data)
    candidate_figure(data)
    command = [
        "pandoc",
        "report.md",
        "--from=markdown-tex_math_dollars",
        "-o",
        "report.pdf",
        "--pdf-engine=xelatex",
        "--lua-filter=layout.lua",
        "--include-in-header=style.tex",
        "-V",
        "papersize:a4",
        "-V",
        "geometry:margin=0.65in",
        "-V",
        "fontsize=10pt",
        "-V",
        "mainfont:Caladea",
        "-V",
        "monofont:DejaVu Sans Mono",
        "-V",
        "colorlinks:true",
    ]
    result = subprocess.run(command, cwd=DEST, text=True, capture_output=True)
    (DEST / "build.log").write_text(result.stdout + result.stderr)
    result.check_returncode()
    shutil.copyfile(DEST / "report.pdf", DEST / "LADON-evidence-review.pdf")
    if data["input_hashes"] != {name: sha(ROOT / name) for name in SOURCES}:
        raise ValueError("An input changed during export")
    verify_checkpoints()
    print("Exported Ladon PDF, editable Markdown, three figures and evidence.")


if __name__ == "__main__":
    run()
