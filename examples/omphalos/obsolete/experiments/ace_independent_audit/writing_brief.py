"""Export the writing brief from completed independent-audit cells.

Both harnesses: python -m obsolete.experiments.ace_independent_audit.writing_brief
Use --check for read-only evidence validation. No solver, API, historical
archive, or partition loader is imported. The narrative is edited separately
in obsolete/report/ace_independent_audit/writing_brief/report.md.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
from typing import Any, cast

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as _pyplot
import numpy as np

plt: Any = _pyplot
ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "obsolete/report/ace_independent_audit"
DEST = REPORT / "writing_brief"
RUNS = ROOT / "obsolete/experiments/campaigns/ace_independent_audit/runs"
SOURCES = (
    "fresh_cells.json",
    "adaptive_frozen_cells.json",
    "rule_repair_cells.json",
    "budget_replay_cells.json",
    "budget_frontier.json",
    "statistical_review.json",
    "final_diagnosis_reviewed.json",
    "fresh_mechanisms.json",
    "final_economics.json",
    "study_certification.json",
    "rule_repair_certification.json",
    "context_repair_certification.json",
    "book_signal.json",
)
SELECTED = {
    "train": ("A0", "A2", "R1", "O1"),
    "validation": ("B0", "A0", "A1", "A2", "P1", "S1", "B1", "B2", "O1"),
}
ALLOWANCES = (0.05, 0.075, 0.09, 0.10)
CATEGORY_GROUPS = {
    "imo": "Competition",
    "aime": "Competition",
    "amc": "Competition",
    "mathd/algebra": "Mathd",
    "mathd/numbertheory": "Mathd",
    "induction": "Induction / algebra",
    "algebra": "Induction / algebra",
}
UPSTREAM_COMMIT = "82709de050e1db6e6ef2f07bcb0393560b94992a"
IMPLEMENTATION_FILES = (
    "prove_ace.py",
    "prove_agentic.py",
    "ace/ace_playbook.py",
    "obsolete/experiments/ace_independent_audit/solver.py",
    "obsolete/experiments/ace_independent_audit/learning.py",
    "obsolete/experiments/ace_independent_audit/learning_v3.py",
    "obsolete/experiments/ace_independent_audit/final_learning.py",
    "obsolete/experiments/ace_independent_audit/pilot_book_followup.py",
    "obsolete/experiments/ace_independent_audit/adaptive_frozen.py",
    "obsolete/experiments/ace_independent_audit/campaign.py",
    "obsolete/experiments/ace_independent_audit/analysis.py",
    "obsolete/experiments/ace_independent_audit/rule_repairs.py",
    "obsolete/experiments/ace_independent_audit/teacher.py",
    "runtime/skills.py",
    "demos/agentic.demo.yaml",
    "tools/data/make_partitions.py",
)
INK = "#243447"
GRAY = "#7A8795"
TEAL = "#137D82"
GOLD = "#BB792D"
RUST = "#B65543"
ARM_NAMES = {
    "B0": "Plain agent",
    "A0": "Assisted agent",
    "A1": "Earlier book",
    "A2": "Full Sol book",
    "P1": "Short Sol book",
    "S1": "Full Luna book",
    "B1": "Plain-source book",
    "B2": "Verified training completions",
    "R1": "Joint rule corrections",
    "O1": "Adaptive book",
}


def read(path: Path) -> Any:
    return json.loads(path.read_text())


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def equal(actual: float, expected: float, label: str) -> None:
    if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10):
        raise ValueError(f"Evidence does not reconcile: {label}")


def allowance_label(allowance: float) -> str:
    """Keep the tested $0.075 setting exact, with two decimals otherwise."""
    return f"{allowance:.3f}".removesuffix("0")


def identities(rows: list[dict[str, Any]]) -> set[tuple[str, int]]:
    keys = {(str(r["theorem"]), int(r["seed"])) for r in rows}
    theorems = {t for t, _ in keys}
    expected = {(t, seed) for t in theorems for seed in (0, 1)}
    if len(rows) != 80 or len(theorems) != 40 or keys != expected:
        raise ValueError("A panel must contain forty problems, twice each")
    return keys


def panel(rows: list[dict[str, Any]], replay: bool) -> dict[str, Any]:
    identities(rows)
    costs = [
        float(r["spent_budget"]["price"] if replay else r["costs"]["price"])
        for r in rows
    ]
    solves = sum(bool(r["solved"]) for r in rows)
    total = math.fsum(costs)
    return dict(
        n=len(rows),
        solves=solves,
        cost=total,
        cost_per_solve=total / solves,
        failure_cost=math.fsum(
            cost for cost, row in zip(costs, rows) if not row["solved"]
        ),
        evidence="controller replay" if replay else "paid model runs",
        cells=[r["cell"] for r in rows],
        replicates=[
            dict(
                seed=seed,
                solves=sum(
                    bool(r["solved"]) for r in rows if r["seed"] == seed
                ),
                cost=math.fsum(
                    cost
                    for cost, row in zip(costs, rows)
                    if row["seed"] == seed
                ),
            )
            for seed in (0, 1)
        ],
    )


def comparison(
    baseline: dict[str, Any],
    treatment: dict[str, Any],
    reviewed: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result = dict(
        saving=1 - treatment["cost"] / baseline["cost"],
        baseline_cost=baseline["cost"],
        arm_cost=treatment["cost"],
        baseline_solves=baseline["solves"],
        arm_solves=treatment["solves"],
    )
    if reviewed is not None:
        if not reviewed["complete"] or reviewed["n"] != 80:
            raise ValueError("Reviewed comparison is incomplete")
        for key, value in result.items():
            equal(value, reviewed[key], key)
        result.update(
            saving_ci90=reviewed["saving_ci90"],
            two_sided_sign_flip_p=reviewed["two_sided_sign_flip_p"],
        )
    return result


def category_data(
    records: list[dict[str, Any]], panels: dict[str, Any]
) -> dict[str, Any]:
    """Join only permitted partition lists; never load benchmark statements."""
    partitions: dict[str, Any] = {}
    maps: dict[str, dict[str, str]] = {}
    for stage, filename in (
        ("train", "trainX.txt"),
        ("validation", "validationX.txt"),
    ):
        path = ROOT / "benchmarks" / filename
        mapping: dict[str, str] = {}
        for line in path.read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            statement = Path(line.strip())
            if (
                statement.parts[0] != "miniF2F"
                or statement.parts[1] not in ("valid", "test")
                or statement.suffix != ".v"
            ):
                raise ValueError("Unexpected development partition entry")
            category = "/".join(statement.parts[2:-1])
            if category not in CATEGORY_GROUPS or statement.stem in mapping:
                raise ValueError("Unknown category or duplicate problem")
            mapping[statement.stem] = category
        if len(mapping) != 40:
            raise ValueError("Development partition must contain 40 problems")
        maps[stage] = mapping
        partitions[stage] = dict(
            path=str(path.relative_to(ROOT)),
            sha256=sha(path),
            problems=len(mapping),
            categories={
                name: list(mapping.values()).count(name)
                for name in CATEGORY_GROUPS
            },
            theorem_categories=mapping,
        )
    if set(maps["train"]) & set(maps["validation"]):
        raise ValueError("Training and validation overlap")
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in records:
        category = maps[row["stage"]][row["theorem"]]
        row.update(category=category, category_group=CATEGORY_GROUPS[category])
        key = (
            f"{row['stage']}/{row['arm']}/{allowance_label(row['allowance'])}"
        )
        groups.setdefault(key, []).append(row)
    if groups.keys() != panels.keys():
        raise ValueError("Category analysis is missing an expected panel")
    summaries: dict[str, Any] = {}
    for key, rows in groups.items():
        stage = key.split("/")[0]
        identities([dict(r, seed=r["replicate"]) for r in rows])
        if {r["theorem"] for r in rows} != set(maps[stage]):
            raise ValueError("Audit panel differs from development partition")
        summaries[key] = {}
        for field in ("category", "category_group"):
            summaries[key][field] = {}
            for name in sorted({r[field] for r in rows}):
                subset = [r for r in rows if r[field] == name]
                summaries[key][field][name] = dict(
                    problems=len({r["theorem"] for r in subset}),
                    attempts=len(subset),
                    solves=sum(r["solved"] for r in subset),
                    cost=math.fsum(r["cost"] for r in subset),
                    cells=[r["cell"] for r in subset],
                )
            for metric, original in (
                ("attempts", "n"),
                ("solves", "solves"),
                ("cost", "cost"),
            ):
                equal(
                    math.fsum(
                        s[metric] for s in summaries[key][field].values()
                    ),
                    panels[key][original],
                    f"{key} {field} {metric}",
                )
    return dict(
        partitions=partitions,
        panels=summaries,
        interpretation="Descriptive groups by benchmark origin/topic, not difficulty strata or independent hypothesis tests.",
        closed_partition="Not read or verified. The generator source documents intended balance within one problem per category.",
    )


def inputs() -> dict[str, Any]:
    manifest = read(REPORT / "artifact_manifest.json")
    sealed = {r["path"]: r["sha256"] for r in manifest["review_files"]}
    hashes: dict[str, str] = {}
    data: dict[str, Any] = {}
    for name in SOURCES:
        path = REPORT / name
        hashes[name] = sha(path)
        if hashes[name] != sealed[str(path.relative_to(ROOT))]:
            raise ValueError(f"Sealed input changed: {name}")
        data[name] = read(path)
    certificate = data["study_certification.json"]
    if not certificate["passed"] or certificate["solver_cells"] != 2044:
        raise ValueError("Complete independent-study certification required")
    rows: list[dict[str, Any]] = []
    for name in SOURCES[:3]:
        rows.extend(data[name])
    rows = [r for r in rows if r["arm"] in SELECTED.get(r["stage"], ())]
    if len(rows) != 1040 or len({r["cell"] for r in rows}) != 1040:
        raise ValueError("Selected fresh-cell denominator changed")
    records: list[dict[str, Any]] = []
    raw_hashes: dict[str, str] = {}
    for row in rows:
        folder = (ROOT / row["path"]).resolve()
        if not folder.is_relative_to(RUNS) or not row["exact_cost"]:
            raise ValueError("Only exactly billed independent runs qualify")
        for name, key in (
            ("cache.yaml", "cache_sha"),
            ("result.yaml", "result_sha"),
            ("exception.txt", "exception_sha"),
        ):
            if key not in row:
                continue
            path = folder / name
            expected = row[key]
            if expected is None:
                if (
                    path.exists()
                    or row["cell"] not in certificate["terminal_failure_cells"]
                    or row["solved"]
                ):
                    raise ValueError("Uncertified missing terminal result")
                continue
            actual = sha(path)
            if actual != expected:
                raise ValueError(f"Recorded experiment changed: {path}")
            raw_hashes[str(path.relative_to(ROOT))] = actual
        records.append(
            dict(
                stage=row["stage"],
                arm=row["arm"],
                allowance=0.1,
                theorem=row["theorem"],
                replicate=row["seed"],
                solved=row["solved"],
                cost=row["costs"]["price"],
                evidence="paid model run",
                cell=row["cell"],
                raw_directory=row["path"],
            )
        )
    panels: dict[str, Any] = {}
    for stage, arms in SELECTED.items():
        reference = identities(
            [r for r in rows if r["stage"] == stage and r["arm"] == "A0"]
        )
        for arm in arms:
            group = [
                r for r in rows if r["stage"] == stage and r["arm"] == arm
            ]
            if identities(group) != reference:
                raise ValueError("Treatment and control problems differ")
            panels[f"{stage}/{arm}/0.10"] = panel(group, False)
        for arm in ("A0", "O1"):
            for cap in ALLOWANCES[:-1]:
                group = [
                    r
                    for r in data["budget_replay_cells.json"]
                    if r["stage"] == stage
                    and r["arm"] == arm
                    and r["cap"] == cap
                ]
                if identities(group) != reference or any(
                    r["paid_calls"] for r in group
                ):
                    raise ValueError("Budget replays changed scope")
                panels[f"{stage}/{arm}/{allowance_label(cap)}"] = panel(
                    group, True
                )
                original = {r["cell"]: r for r in rows}
                for row in group:
                    records.append(
                        dict(
                            stage=stage,
                            arm=arm,
                            allowance=cap,
                            theorem=row["theorem"],
                            replicate=row["seed"],
                            solved=row["solved"],
                            cost=row["spent_budget"]["price"],
                            evidence="controller replay",
                            cell=row["cell"],
                            raw_directory=original[row["cell"]]["path"],
                        )
                    )
    checked_frontier: set[str] = set()
    for row in data["budget_frontier.json"]["rows"]:
        cap = allowance_label(row["stopping_allowance"])
        key = f"{row['stage']}/{row['arm']}/{cap}"
        if key in panels:
            if key in checked_frontier:
                raise ValueError("Duplicate budget frontier point")
            checked_frontier.add(key)
            p = panels[key]
            if not row["invoice_exact"] or row["n"] != p["n"]:
                raise ValueError("Budget table is incomplete or inexact")
            equal(p["cost"], row["all_attempt_cost"], key)
            equal(p["solves"], row["solves"], key)
    if checked_frontier != set(panels):
        raise ValueError("Budget frontier is missing a selected panel")
    curves: dict[str, Any] = {}
    for stage in SELECTED:
        curves[stage] = {}
        for arm in ("A0", "O1"):
            points: list[dict[str, Any]] = []
            for cap in ALLOWANCES:
                key = f"{stage}/{arm}/{allowance_label(cap)}"
                p = panels[key]
                points.append(
                    dict(
                        allowance=cap,
                        cost=p["cost"],
                        solves=p["solves"],
                        attempts=p["n"],
                        success_percent=100 * p["solves"] / p["n"],
                        evidence=p["evidence"],
                        panel=key,
                    )
                )
            curves[stage][arm] = points
    stats = data["statistical_review.json"]["comparisons"]
    comparisons: dict[str, Any] = {}
    for stage, arm, baseline, name in (
        ("validation", "A0", "B0", "checker_assistance"),
        ("validation", "A2", "A0", "fixed_book"),
        ("validation", "P1", "A0", "short_book"),
        ("train", "R1", "A2", "manual_repair"),
        ("train", "O1", "A0", "adaptive_train"),
        ("validation", "O1", "A0", "adaptive_validation"),
    ):
        suffix = "_vs_A2" if baseline == "A2" else ""
        comparisons[name] = comparison(
            panels[f"{stage}/{baseline}/0.10"],
            panels[f"{stage}/{arm}/0.10"],
            stats.get(f"serving/{stage}/{arm}{suffix}/theorem"),
        )
    joint: dict[str, Any] = {}
    for stage in SELECTED:
        full = panels[f"{stage}/A0/0.10"]
        lower = panels[f"{stage}/A0/0.05"]
        ace = panels[f"{stage}/O1/0.05"]
        reviewed = data["final_diagnosis_reviewed.json"][
            "joint_budget_comparisons"
        ][stage]["comparisons"]
        joint[stage] = dict(
            budget=comparison(
                full,
                lower,
                reviewed["budget_only_A0_005_vs_A0_010"]["theorem"],
            ),
            matched=comparison(
                lower, ace, reviewed["matched_O1_005_vs_A0_005"]["theorem"]
            ),
            combined=comparison(
                full, ace, reviewed["joint_O1_005_vs_A0_010"]["theorem"]
            ),
            ace_share_of_original=(lower["cost"] - ace["cost"]) / full["cost"],
        )
        equal(
            joint[stage]["budget"]["saving"]
            + joint[stage]["ace_share_of_original"],
            joint[stage]["combined"]["saving"],
            "budget decomposition",
        )
    matched = {
        arm: {
            (r["theorem"], r["seed"]): r
            for r in rows
            if r["stage"] == "validation" and r["arm"] == arm
        }
        for arm in ("A0", "A2")
    }
    transitions: dict[str, Any] = {}
    for key, base in matched["A0"].items():
        treatment = matched["A2"][key]
        kind = (
            ("both_solve" if base["solved"] else "gained")
            if treatment["solved"]
            else ("lost" if base["solved"] else "both_fail")
        )
        group = transitions.setdefault(
            kind, dict(cells=0, baseline_cost=0.0, arm_cost=0.0)
        )
        group["cells"] += 1
        group["baseline_cost"] += base["costs"]["price"]
        group["arm_cost"] += treatment["costs"]["price"]
    reference = data["fresh_mechanisms.json"]["comparisons"]["validation/A2"][
        "outcome_transitions"
    ]
    for name, group in transitions.items():
        for key, value in group.items():
            equal(value, reference[name][key], f"A2 {name} {key}")
    o1 = panels["validation/O1/0.10"]
    failure_share = o1["failure_cost"] / o1["cost"]
    equal(
        failure_share,
        data["fresh_mechanisms.json"]["groups"]["validation/O1"][
            "failure_cost_fraction"
        ],
        "O1 failure spending",
    )
    categories = category_data(records, panels)
    family_path = (
        ROOT / "obsolete/experiments/campaigns/ace_independent_audit/families.json"
    )
    if sha(family_path) != sealed[str(family_path.relative_to(ROOT))]:
        raise ValueError("Sealed family mapping changed")
    hashes["families.json"] = sha(family_path)
    uncertainty = reviewed_comparisons(
        records, read(family_path)["mapping"], stats
    )
    return dict(
        input_hashes=hashes,
        source_manifest_sha256=sha(REPORT / "artifact_manifest.json"),
        raw_file_hashes=raw_hashes,
        selected_paid_cells=len(rows),
        selected_replay_scenarios=len(records) - len(rows),
        panels=panels,
        budget_curves=curves,
        category_analysis=categories,
        implementation_sources={
            name: sha(ROOT / name) for name in IMPLEMENTATION_FILES
        },
        upstream_reference=dict(
            commit=UPSTREAM_COMMIT,
            url=f"https://github.com/ace-agent/ace/tree/{UPSTREAM_COMMIT}",
            paper="https://arxiv.org/html/2510.04618v3",
        ),
        book_growth={
            arm: data["book_signal.json"]["recipes"][arm]["growth_operations"]
            for arm in ("A2", "P1")
        },
        visuals=visual_data(records, panels),
        uncertainty=uncertainty,
        preparation=data["final_economics.json"]["recipes"],
        comparisons=comparisons,
        joint=joint,
        fixed_book_outcomes=transitions,
        o1_failure_share=failure_share,
        o1_preparation=data["final_economics.json"]["recipes"]["O1"][
            "preparation_cost"
        ],
        records=records,
        paid_calls=0,
        scope="Selected complete fresh independent-audit panels and their certified controller replays; no historical comparisons or pilot results.",
    )


def clustered_comparison(
    baseline: list[dict[str, Any]],
    treatment: list[dict[str, Any]],
    families: dict[str, str],
) -> dict[str, Any]:
    """The sealed audit's paired bootstrap/sign-flip method, without loaders.

    Same RNG, sample counts, order and inclusive floating-point tie rule as
    analysis.paired. Existing comparisons below independently check parity.
    """
    indexed = {(r["theorem"], r["replicate"]): r for r in treatment}
    groups: dict[str, list[float]] = {}
    if set(indexed) != {(r["theorem"], r["replicate"]) for r in baseline}:
        raise ValueError("Unmatched uncertainty cells")
    for row in baseline:
        partner = indexed[row["theorem"], row["replicate"]]
        theorem = str(row["theorem"])
        key = families.get(theorem, theorem)
        group = groups.setdefault(key, [0.0] * 5)
        for i, value in enumerate(
            (row["cost"], partner["cost"], row["solved"], partner["solved"], 1)
        ):
            group[i] += value
    matrix = np.array(list(groups.values()))
    rng = np.random.default_rng(20260919)
    samples = matrix[
        rng.integers(0, len(matrix), size=(10000, len(matrix)))
    ].sum(axis=1)
    savings = 1 - samples[:, 1] / samples[:, 0]
    totals = matrix.sum(axis=0)
    differences = matrix[:, 1] - matrix[:, 0]
    signs = rng.choice([-1.0, 1.0], size=(50000, len(matrix)))
    permuted = np.abs(signs @ differences)
    observed = abs(totals[1] - totals[0])
    extreme = (permuted >= observed) | np.isclose(
        permuted, observed, rtol=1e-12, atol=1e-12
    )
    return dict(
        n=int(totals[4]),
        clusters=len(matrix),
        baseline_cost=float(totals[0]),
        arm_cost=float(totals[1]),
        baseline_solves=int(totals[2]),
        arm_solves=int(totals[3]),
        saving=float(1 - totals[1] / totals[0]),
        saving_ci90=[
            float(cast(Any, np.quantile(savings, q))) for q in (0.05, 0.95)
        ],
        two_sided_sign_flip_p=(1 + int(np.sum(extreme))) / 50001,
    )


def reviewed_comparisons(
    records: list[dict[str, Any]],
    families: dict[str, str],
    reviewed: dict[str, Any],
) -> dict[str, Any]:
    """Reuse reviewed inference; compute only new directions/budget contrasts."""
    specs: list[tuple[str, str, str, str | None]] = [
        ("checker", "validation/B0/0.10", "validation/A0/0.10", None),
        (
            "repairs",
            "train/A2/0.10",
            "train/R1/0.10",
            "serving/train/R1_vs_A2",
        ),
        (
            "teacher",
            "validation/B1/0.10",
            "validation/B2/0.10",
            "serving/validation/B2_vs_B1",
        ),
        (
            "author",
            "validation/A2/0.10",
            "validation/S1/0.10",
            "serving/validation/S1_vs_A2",
        ),
    ]
    for arm in ("A1", "A2", "P1", "S1", "B1", "B2"):
        base = "B0" if arm in ("B1", "B2") else "A0"
        specs.append(
            (
                "validation/" + arm,
                f"validation/{base}/0.10",
                f"validation/{arm}/0.10",
                f"serving/validation/{arm}",
            )
        )
    for stage in SELECTED:
        for cap in (0.1, 0.075, 0.05):
            label = allowance_label(cap)
            specs.append(
                (
                    f"{stage}/matched/{label}",
                    f"{stage}/A0/{label}",
                    f"{stage}/O1/{label}",
                    f"serving/{stage}/O1"
                    if cap == 0.1
                    else f"budget/{stage}/O1/{cap}",
                )
            )
            if cap < 0.1:
                for name, arm in (("budget", "A0"), ("combined", "O1")):
                    old = None
                    if cap == 0.05:
                        detail = (
                            "budget_only_A0_005_vs_A0_010"
                            if arm == "A0"
                            else "joint_O1_005_vs_A0_010"
                        )
                        old = f"joint/{stage}/{detail}"
                    specs.append(
                        (
                            f"{stage}/{name}/{label}",
                            f"{stage}/A0/0.10",
                            f"{stage}/{arm}/{label}",
                            old,
                        )
                    )
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in records:
        key = (
            f"{row['stage']}/{row['arm']}/{allowance_label(row['allowance'])}"
        )
        groups.setdefault(key, []).append(row)
    results: dict[str, Any] = {}
    for name, base, arm, old in specs:
        item: dict[str, Any] = dict(baseline=base, treatment=arm)
        for level, mapping in (("theorem", {}), ("family", families)):
            if old is not None:
                value = reviewed[f"{old}/{level}"]
                equal(
                    value["baseline_cost"],
                    math.fsum(r["cost"] for r in groups[base]),
                    base,
                )
                equal(
                    value["arm_cost"],
                    math.fsum(r["cost"] for r in groups[arm]),
                    arm,
                )
                if not value["complete"] or value["n"] != 80:
                    raise ValueError("Incomplete reviewed comparison")
                # Check the local method against both levels of one sealed pair.
                if name == "teacher":
                    calculated = clustered_comparison(
                        groups[base], groups[arm], mapping
                    )
                    for metric in ("saving", "two_sided_sign_flip_p"):
                        equal(
                            calculated[metric],
                            value[metric],
                            "statistical method parity",
                        )
                    for actual, expected in zip(
                        calculated["saving_ci90"],
                        value["saving_ci90"],
                        strict=True,
                    ):
                        equal(actual, expected, "bootstrap parity")
            else:
                value = clustered_comparison(
                    groups[base], groups[arm], mapping
                )
            item[level] = value
        results[name] = item
    return results


def visual_data(
    records: list[dict[str, Any]], panels: dict[str, Any]
) -> dict[str, Any]:
    """All curves use complete panels; a staircase step is a successful attempt."""
    stairs: dict[str, Any] = {}
    milestones: dict[str, Any] = {}
    for stage in SELECTED:
        for arm in ("A0", "O1"):
            key = f"{stage}/{arm}/0.10"
            p = panels[key]
            successes = sorted(
                (
                    r
                    for r in records
                    if r["stage"] == stage
                    and r["arm"] == arm
                    and r["allowance"] == 0.1
                    and r["solved"]
                ),
                key=lambda r: (r["cost"], r["cell"]),
            )
            stairs[f"{stage}/{arm}"] = dict(
                panel=key,
                attempts=p["n"],
                solves=p["solves"],
                total_cost=p["cost"],
                failure_cost=p["failure_cost"],
                points=[
                    dict(
                        cell=r["cell"],
                        theorem=r["theorem"],
                        replicate=r["replicate"],
                        cost=r["cost"],
                        cumulative_solves=i,
                        success_percent=100 * i / p["n"],
                    )
                    for i, r in enumerate(successes, 1)
                ],
            )
        base, ace = (stairs[f"{stage}/{arm}"] for arm in ("A0", "O1"))
        shared = min(base["solves"], ace["solves"])
        milestones[stage] = dict(
            solves=shared,
            attempts=80,
            success_percent=100 * shared / 80,
            baseline_bill=base["points"][shared - 1]["cost"],
            ace_bill=ace["points"][shared - 1]["cost"],
            selection="Highest observed coverage both reach; complete curves retained.",
        )
    settings = [(arm, 0.1) for arm in SELECTED["validation"]]
    settings += [(arm, cap) for arm in ("A0", "O1") for cap in (0.075, 0.05)]
    configurations: list[dict[str, Any]] = []
    for arm, cap in settings:
        key = f"validation/{arm}/{allowance_label(cap)}"
        p = panels[key]
        configurations.append(
            dict(
                panel=key,
                arm=arm,
                allowance=cap,
                cost=p["cost"],
                solves=p["solves"],
                attempts=p["n"],
                success_percent=100 * p["solves"] / p["n"],
                evidence=p["evidence"],
            )
        )
    return dict(
        cost_to_proof=stairs,
        common_coverage=milestones,
        configuration_map=configurations,
    )


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": GRAY,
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
        fig.savefig(
            path,
            dpi=220,
            facecolor="white",
            bbox_inches="tight",
        )
        if extension == "svg":
            path.write_text(
                "\n".join(
                    line.rstrip() for line in path.read_text().splitlines()
                )
                + "\n"
            )
    plt.close(fig)


def point(
    ax: Any,
    p: dict[str, Any],
    label: str,
    color: str,
    offset: tuple[float, float] = (6, 8),
    marker: str = "o",
) -> None:
    x, y = p["cost"], 100 * p["solves"] / p.get("n", p.get("attempts", 80))
    replay = p["evidence"] == "controller replay"
    ax.plot(
        x,
        y,
        marker=marker,
        linestyle="none",
        markersize=7,
        color=color,
        markerfacecolor="white" if replay else color,
        markeredgewidth=1.4,
        zorder=4,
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
        arrowprops=dict(arrowstyle="-", color=color, linewidth=0.5)
        if abs(offset[1]) >= 20
        else None,
    )


def arrow(
    ax: Any,
    start: dict[str, Any],
    end: dict[str, Any],
    color: str,
    bend: float = 0,
) -> None:
    ax.annotate(
        "",
        xy=(end["cost"], 100 * end["solves"] / 80),
        xytext=(start["cost"], 100 * start["solves"] / 80),
        arrowprops=dict(
            arrowstyle="->",
            color=color,
            linewidth=1.3,
            shrinkA=7,
            shrinkB=7,
            connectionstyle=f"arc3,rad={bend}",
        ),
    )


def scatter_axes(
    ax: Any,
    title: str,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    ylabel: bool = True,
) -> None:
    ax.set(xlim=xlim, ylim=ylim, xlabel="Total inference cost ($)")
    if ylabel:
        ax.set_ylabel("Success (% of 80 attempts)")
    ax.set_title(title, loc="left", fontsize=11, weight="bold", pad=12)
    ax.grid(alpha=0.15)
    ax.tick_params(axis="y", length=0)


def implementation_flow() -> None:
    fig, ax = plt.subplots(figsize=(7.4, 1.45))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    for x, label, color in (
        (0.13, "Curator proposes\na small rule", TEAL),
        (0.49, "Code checks repeats\nand available space", INK),
        (0.86, "Accepted rule joins\nthe existing book", TEAL),
    ):
        ax.text(
            x,
            0.72,
            label,
            ha="center",
            va="center",
            fontsize=10,
            bbox=dict(
                boxstyle="round,pad=0.55", fc="#F1F6F6", ec=color, lw=0.7
            ),
        )
    for a, b in ((0.265, 0.34), (0.655, 0.715)):
        ax.annotate(
            "",
            xy=(b, 0.72),
            xytext=(a, 0.72),
            arrowprops=dict(arrowstyle="->", color=GRAY),
        )
    ax.text(
        0.49,
        0.28,
        "Repeated rule → keep existing entry   •   No space → skip addition",
        ha="center",
        fontsize=8,
        color=GRAY,
    )
    ax.text(
        0.49,
        0.02,
        "Optional Auditor: review selected rules against their source attempts",
        ha="center",
        fontsize=9,
        color=TEAL,
    )
    export(fig, "implementation_flow")


def baseline_figure(data: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.05))
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.23, top=0.82)
    ps = data["panels"]
    b, a = ps["validation/B0/0.10"], ps["validation/A0/0.10"]
    scatter_axes(
        ax,
        "Validation · same agent, different checker assistance",
        (1.64, 2.03),
        (57, 75),
    )
    point(ax, b, "B0  Plain checking", GRAY, (9, 7), "s")
    point(ax, a, "A0  Automatic completion", GRAY, (9, 7))
    arrow(ax, b, a, GRAY)
    ax.text(1.68, 59, "More success, lower cost ↖", color=TEAL, fontsize=9)
    export(fig, "baselines")


def fixed_books_figure(data: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0), sharey=True)
    fig.subplots_adjust(
        left=0.10, right=0.97, bottom=0.22, top=0.83, wspace=0.25
    )
    ps = data["panels"]
    for ax, title, arms, control, limits in (
        (
            axes[0],
            "Assisted checking · control A0",
            ("A0", "A1", "A2", "P1", "S1"),
            "A0",
            (1.6, 2.17),
        ),
        (
            axes[1],
            "Plain checking · control B0",
            ("B0", "B1", "B2"),
            "B0",
            (1.65, 2.57),
        ),
    ):
        scatter_axes(ax, title, limits, (57, 76), ax is axes[0])
        for arm in arms:
            p = ps[f"validation/{arm}/0.10"]
            color = GRAY if arm == control else GOLD
            point(ax, p, arm, color, (7, 6), "o" if arm == control else "D")
        ref = ps[f"validation/{control}/0.10"]
        ax.axhline(100 * ref["solves"] / 80, color=GRAY, linestyle=":", lw=0.8)
        ax.axvline(ref["cost"], color=GRAY, linestyle=":", lw=0.8)
    arrow(axes[1], ps["validation/B1/0.10"], ps["validation/B2/0.10"], TEAL)
    export(fig, "fixed_books")


def repairs_figure(data: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.1))
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.24, top=0.81)
    ps = data["panels"]
    scatter_axes(
        ax,
        "Training reuse · A2 book with three corrected rules",
        (1.50, 1.83),
        (72, 88),
    )
    for arm, color, offset in (
        ("A0", GRAY, (8, 7)),
        ("A2", GOLD, (8, -8)),
        ("R1", TEAL, (8, 7)),
    ):
        point(
            ax,
            ps[f"train/{arm}/0.10"],
            arm + "  " + ARM_NAMES[arm],
            color,
            offset,
        )
    arrow(ax, ps["train/A2/0.10"], ps["train/R1/0.10"], TEAL)
    export(fig, "rule_repairs")


def adaptive_figure(data: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.4), sharey=True)
    fig.subplots_adjust(
        left=0.10, right=0.97, bottom=0.23, top=0.8, wspace=0.25
    )
    for ax, stage, title in zip(
        axes, ("train", "validation"), ("Training reuse", "Validation")
    ):
        scatter_axes(ax, title, (1.4, 1.9), (65, 85), ax is axes[0])
        a, o = (data["panels"][f"{stage}/{arm}/0.10"] for arm in ("A0", "O1"))
        point(ax, a, "A0", GRAY, (5, -10))
        point(ax, o, "O1", TEAL, (-8, 8), "D")
        arrow(ax, a, o, TEAL)
    export(fig, "adaptive_frozen")


def success_curves(data: dict[str, Any], *, actual_cost: bool) -> None:
    """Plot only certified settings; preserve coincident points without jitter."""
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.55), sharey=True)
    fig.subplots_adjust(
        left=0.10, right=0.97, bottom=0.24, top=0.75, wspace=0.25
    )
    for index, (ax, stage, title) in enumerate(
        zip(axes, ("train", "validation"), ("Training reuse", "Validation"))
    ):
        for arm, label, color, marker, line, size in (
            ("A0", "A0  Ordinary agent", GRAY, "o", "-", 7),
            ("O1", "O1  Adaptive ACE", TEAL, "D", "--", 4.5),
        ):
            points = data["budget_curves"][stage][arm]
            xs = [p["cost"] if actual_cost else p["allowance"] for p in points]
            ys = [p["success_percent"] for p in points]
            ax.plot(
                xs,
                ys,
                color=color,
                linestyle=line,
                linewidth=2,
                marker=marker,
                markersize=size,
                markerfacecolor="white",
                markeredgewidth=1.5,
                label=label,
            )
            # The original $0.10 run is solid; the lower settings are replays.
            ax.plot(
                xs[-1],
                ys[-1],
                linestyle="none",
                marker=marker,
                markersize=size,
                color=color,
                markerfacecolor=color,
            )
            if actual_cost:
                for i in (0, len(points) - 1):
                    if i and xs[i] == xs[i - 1] and ys[i] == ys[i - 1]:
                        note = "$0.09 / $0.10"
                    else:
                        note = "$" + allowance_label(points[i]["allowance"])
                    ax.annotate(
                        note,
                        (xs[i], ys[i]),
                        xytext=(0, 10 if arm == "O1" else -19),
                        textcoords="offset points",
                        fontsize=8,
                        ha="right" if i else "left",
                        color=color,
                    )
                if stage == "validation" and arm == "O1":
                    ax.annotate(
                        "$0.075",
                        (xs[1], ys[1]),
                        xytext=(-5, 24),
                        textcoords="offset points",
                        fontsize=8,
                        ha="right",
                        color=color,
                        arrowprops=dict(
                            arrowstyle="-", color=color, linewidth=0.5
                        ),
                    )
        ax.set_title(title, loc="left", fontsize=11, weight="bold", pad=10)
        ax.set(ylim=(65, 82.5), yticks=(65, 70, 75, 80))
        ax.grid(alpha=0.15)
        ax.tick_params(axis="y", length=0, labelleft=True)
        if index == 0:
            ax.set_ylabel("Success (% of 80 attempts)")
        if actual_cost:
            ax.set(
                xlim=(1.28, 1.80),
                xticks=(1.3, 1.5, 1.7),
                xlabel="Total inference cost ($)",
            )
        else:
            ax.set(
                xlim=(0.047, 0.103),
                xticks=ALLOWANCES,
                xticklabels=[allowance_label(c) for c in ALLOWANCES],
                xlabel="Stopping allowance per attempt ($)",
            )
            if stage == "validation":
                ax.text(
                    0.5,
                    0.82,
                    "Both curves overlap",
                    transform=ax.transAxes,
                    ha="center",
                    fontsize=9,
                    color=GRAY,
                )
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=2,
        frameon=False,
        fontsize=10,
        bbox_to_anchor=(0.55, 1.03),
    )
    export(fig, "success_by_cost" if actual_cost else "success_by_allowance")


def proof_cost_staircase(data: dict[str, Any]) -> None:
    """Recorded successful bills, with all attempts in the denominator."""
    curves = data["visuals"]["cost_to_proof"]
    maximum = max(p["cost"] for c in curves.values() for p in c["points"])
    xmax = math.ceil(maximum / 0.02) * 0.02
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
    fig.subplots_adjust(
        left=0.09, right=0.98, top=0.83, bottom=0.23, wspace=0.22
    )
    for index, (ax, stage, title) in enumerate(
        zip(axes, ("train", "validation"), ("Training reuse", "Validation"))
    ):
        for arm, label, color, line in (
            ("A0", "A0 Ordinary", GRAY, "-"),
            ("O1", "O1 Adaptive ACE", TEAL, "--"),
        ):
            curve = curves[f"{stage}/{arm}"]
            points = curve["points"]
            xs = [p["cost"] for p in points]
            ys = [p["success_percent"] for p in points]
            ax.step(
                [0.0, *xs, xmax],
                [0.0, *ys, ys[-1]],
                where="post",
                color=color,
                linestyle=line,
                linewidth=1.6,
                label=label,
            )
            ax.plot(
                xs,
                ys,
                linestyle="none",
                marker=".",
                markersize=2.5,
                color=color,
            )
        ax.set(
            xlim=(0, xmax * 1.01),
            ylim=(0, 100),
            xticks=[xmax * i / 3 for i in range(4)],
            yticks=(0, 25, 50, 75, 100),
            xlabel="Final bill per successful attempt ($)",
        )
        ax.xaxis.label.set_size(9)
        if index == 0:
            ax.set_ylabel(
                "Successes with bill ≤ x (% of all 80 attempts)", fontsize=9
            )
        ax.set_title(title, loc="left", fontsize=11, weight="bold", pad=10)
        ax.grid(alpha=0.15)
        ax.tick_params(axis="y", length=0)
        milestone = data["visuals"]["common_coverage"][stage]
        y = milestone["success_percent"]
        for key, color in (("baseline_bill", GRAY), ("ace_bill", TEAL)):
            ax.vlines(
                milestone[key], 0, y, color=color, linestyle=":", linewidth=1
            )
            ax.plot(milestone[key], y, "o", color=color, markersize=5)
        ax.annotate(
            "",
            xy=(milestone["ace_bill"], y),
            xytext=(milestone["baseline_bill"], y),
            arrowprops=dict(
                arrowstyle="<->", color=INK, linewidth=1, shrinkA=4, shrinkB=4
            ),
        )
        ax.text(
            0.98,
            0.97,
            f"Common coverage: {milestone['solves']}/80",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=8.5,
        )
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=2,
        frameon=False,
        fontsize=10,
        bbox_to_anchor=(0.55, 1.04),
    )
    export(fig, "cost_to_proof")


def configuration_map(data: dict[str, Any]) -> None:
    """All introduced validation recipes; emphasize the cost/coverage choices."""
    fig, ax = plt.subplots(figsize=(7.4, 4.3))
    fig.subplots_adjust(left=0.10, right=0.98, top=0.87, bottom=0.18)
    points = {
        (p["arm"], p["allowance"]): p
        for p in data["visuals"]["configuration_map"]
    }
    scatter_axes(
        ax,
        "Validation · configurations introduced in Figures 1–6",
        (1.39, 2.52),
        (57, 77),
    )
    offsets = {
        ("B0", 0.1): (8, -8),
        ("A0", 0.1): (8, 5),
        ("A1", 0.1): (6, 9),
        ("A2", 0.1): (6, -9),
        ("P1", 0.1): (-5, -9),
        ("S1", 0.1): (8, -8),
        ("B1", 0.1): (8, 5),
        ("B2", 0.1): (-6, 8),
        ("O1", 0.1): (-3, 8),
        ("A0", 0.075): (8, -21),
        ("A0", 0.05): (8, -15),
        ("O1", 0.075): (-6, 27),
        ("O1", 0.05): (-4, -21),
    }
    for key, p in points.items():
        arm, cap = key
        color = TEAL if arm == "O1" else GRAY if arm in ("B0", "A0") else GOLD
        label = (
            f"{arm}  ${allowance_label(cap)}" if arm in ("A0", "O1") else arm
        )
        point(ax, p, label, color, offsets[key], "D" if arm == "O1" else "o")
    for start, end, color, bend in (
        (("B0", 0.1), ("A0", 0.1), GRAY, 0),
        (("A0", 0.1), ("A0", 0.05), GRAY, 0.22),
        (("A0", 0.1), ("O1", 0.1), TEAL, 0),
        (("A0", 0.075), ("O1", 0.075), TEAL, 0),
        (("A0", 0.05), ("O1", 0.05), TEAL, 0),
    ):
        arrow(ax, points[start], points[end], color, bend)
    ax.text(
        0.02,
        0.98,
        "More success and lower cost ↖",
        transform=ax.transAxes,
        color=TEAL,
        fontsize=9,
        va="top",
    )
    fig.text(
        0.10,
        0.025,
        "Filled: original $0.10 runs    Open: controller replay    Other labelled books: $0.10",
        fontsize=8.5,
        color=GRAY,
    )
    export(fig, "contribution_map")


def table(headers: list[str], rows: list[list[str]]) -> str:
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *("| " + " | ".join(row) + " |" for row in rows),
        ]
    )


def result_table(data: dict[str, Any], keys: list[str]) -> str:
    mixed = len({key.split("/")[0] for key in keys}) > 1
    rows: list[list[str]] = []
    for key in keys:
        stage, arm, cap = key.split("/")
        p = data["panels"][key]
        prefix = (
            ("Train " if stage == "train" else "Validation ") if mixed else ""
        )
        rows.append(
            [
                f"{prefix}{arm} / ${cap}",
                f"{p['solves']}/{p['n']} ({100 * p['solves'] / p['n']:.1f}%)",
                f"{p['cost']:.3f}",
                f"{p['cost_per_solve']:.4f}",
            ]
        )
    return table(["Setting", "Proofs (%)", "Cost ($)", "$ / proof"], rows)


def report_tables(data: dict[str, Any]) -> dict[str, str]:
    ps = data["panels"]
    result = {
        "baseline": result_table(
            data, [f"validation/{a}/0.10" for a in ("B0", "A0")]
        ),
        "books": result_table(
            data,
            [
                f"validation/{a}/0.10"
                for a in ("A0", "A1", "A2", "P1", "S1", "B0", "B1", "B2")
            ],
        ),
        "repairs": result_table(
            data, [f"train/{a}/0.10" for a in ("A0", "A2", "R1")]
        ),
        "adaptive": result_table(
            data, [f"{s}/{a}/0.10" for s in SELECTED for a in ("A0", "O1")]
        ),
        "budgets": result_table(
            data,
            [
                f"validation/{a}/{cap}"
                for cap in ("0.10", "0.075", "0.05")
                for a in ("A0", "O1")
            ],
        ),
    }
    cats = data["category_analysis"]["partitions"]
    result["partitions"] = table(
        ["Category", "TrainX", "ValidationX"],
        [
            [
                name,
                str(cats["train"]["categories"][key]),
                str(cats["validation"]["categories"][key]),
            ]
            for key, name in (
                ("imo", "IMO"),
                ("aime", "AIME"),
                ("amc", "AMC"),
                ("mathd/algebra", "Mathd algebra"),
                ("mathd/numbertheory", "Mathd number theory"),
                ("induction", "Induction"),
                ("algebra", "Stand-alone algebra"),
            )
        ]
        + [["**Total problems**", "**40**", "**40**"]],
    )
    result["preparation"] = table(
        ["Book", "Learning model", "Preparation ($)"],
        [
            [
                arm + " · " + ARM_NAMES[arm],
                "Luna-medium" if arm == "S1" else "Sol-medium",
                f"{data['preparation'][arm]['preparation_cost']:.2f}",
            ]
            for arm in ("A2", "P1", "S1", "B1", "B2", "O1")
        ],
    )
    contrasts: list[list[str]] = []
    for label, key in (
        ("Checker B0 → A0", "checker"),
        ("Verified evidence B1 → B2", "teacher"),
        ("R1 vs A2 · training", "repairs"),
        ("O1 vs A0 · training", "train/matched/0.10"),
        ("O1 vs A0 · validation", "validation/matched/0.10"),
    ):
        v = data["uncertainty"][key]["theorem"]
        low, high = v["saving_ci90"]
        contrasts.append(
            [
                label,
                f"{100 * v['saving']:.1f}%",
                f"{100 * low:.1f}% to {100 * high:.1f}%",
            ]
        )
    result["effects"] = table(
        ["Comparison at $0.10", "Cost saving", "90% interval"], contrasts
    )
    rows: list[list[str]] = []
    for cap in ("0.075", "0.05"):
        for kind, label in (
            ("budget", "Budget alone"),
            ("matched", "ACE at same allowance"),
            ("combined", "Combined vs A0/$0.10"),
        ):
            v = data["uncertainty"][f"validation/{kind}/{cap}"]["theorem"]
            low, high = v["saving_ci90"]
            rows.append(
                [
                    f"${cap} · {label}",
                    f"{v['baseline_solves']} → {v['arm_solves']}",
                    f"{100 * v['saving']:.1f}%",
                    f"{100 * low:.1f}% to {100 * high:.1f}%",
                ]
            )
    result["budget_effects"] = table(
        ["Validation comparison", "Proofs / 80", "Saving", "90% interval"],
        rows,
    )
    result["stairs"] = table(
        [
            "Panel",
            "Common successes",
            "A0 bill threshold ($)",
            "O1 bill threshold ($)",
        ],
        [
            [
                "Training" if s == "train" else "Validation",
                f"{v['solves']}/80",
                f"{v['baseline_bill']:.3f}",
                f"{v['ace_bill']:.3f}",
            ]
            for s, v in data["visuals"]["common_coverage"].items()
        ],
    )
    result["failure_spend"] = table(
        ["Panel", "Method", "Total cost ($)", "Failed-attempt cost ($)"],
        [
            [
                "Training" if s == "train" else "Validation",
                a,
                f"{ps[f'{s}/{a}/0.10']['cost']:.3f}",
                f"{ps[f'{s}/{a}/0.10']['failure_cost']:.3f}",
            ]
            for s in SELECTED
            for a in ("A0", "O1")
        ],
    )
    outcome_rows: list[list[str]] = []
    for key, label in (
        ("both_solve", "Both solve"),
        ("lost", "A0 alone solves"),
        ("gained", "A2 alone solves"),
        ("both_fail", "Both fail"),
    ):
        v = data["fixed_book_outcomes"].get(
            key, dict(cells=0, baseline_cost=0.0, arm_cost=0.0)
        )
        outcome_rows.append(
            [
                label,
                str(v["cells"]),
                f"{v['baseline_cost']:.3f}",
                f"{v['arm_cost']:.3f}",
            ]
        )
    result["outcomes"] = table(
        ["A0 vs A2 · validation", "Attempts", "A0 cost ($)", "A2 cost ($)"],
        outcome_rows,
    )
    category_rows: list[list[str]] = []
    for s in SELECTED:
        for group in ("Competition", "Mathd", "Induction / algebra"):
            vs = [
                data["category_analysis"]["panels"][f"{s}/{a}/0.10"][
                    "category_group"
                ][group]
                for a in ("A0", "O1")
            ]
            b, a = vs
            category_rows.append(
                [
                    "Train" if s == "train" else "Validation",
                    group,
                    str(b["attempts"]),
                    f"{b['solves']} → {a['solves']}",
                    f"{b['cost']:.3f} → {a['cost']:.3f}",
                ]
            )
    result["categories"] = table(
        ["Panel", "Group", "Attempts", "Proofs A0 → O1", "Cost A0 → O1 ($)"],
        category_rows,
    )
    arms = list(SELECTED["validation"])

    def rank(arm: str, metric: str, descending: bool = False) -> int:
        val = ps[f"validation/{arm}/0.10"][metric]
        return 1 + sum(
            (
                ps[f"validation/{other}/0.10"][metric] > val
                if descending
                else ps[f"validation/{other}/0.10"][metric] < val
            )
            for other in arms
        )

    result["rankings"] = table(
        ["ID and reminder", "$0.10 proofs / 80", "Success rank", "Cost rank"],
        [
            [
                a + " · " + ARM_NAMES[a],
                str(ps[f"validation/{a}/0.10"]["solves"]),
                str(rank(a, "solves", True)),
                str(rank(a, "cost")),
            ]
            for a in sorted(
                arms, key=lambda a: ps[f"validation/{a}/0.10"]["cost"]
            )
        ],
    )
    return result


def refresh_tables(data: dict[str, Any]) -> None:
    """Replace labelled numeric tables; preserve all authored narrative."""
    import re

    path = DEST / "report.md"
    content = path.read_text()
    tables = report_tables(data)
    seen: set[str] = set()

    def replace(match: Any) -> str:
        name = match.group(1)
        if name not in tables or name in seen:
            raise ValueError("Unknown or repeated report table: " + name)
        seen.add(name)
        return f"<!-- report-table: {name} -->\n\n{tables[name]}\n\n<!-- /report-table -->"

    content = re.sub(
        r"<!-- report-table: ([a-z_]+) -->.*?<!-- /report-table -->",
        replace,
        content,
        flags=re.S,
    )
    if seen != tables.keys():
        raise ValueError("Missing report table: " + str(tables.keys() - seen))
    path.write_text(content)


def sources_document(data: dict[str, Any]) -> str:
    lines = [
        "# Evidence index for the ACE writing brief",
        "",
        "The [brief](report.md) uses certified independent-audit model attempts and labelled controller replays. A1 is a fresh evaluation of a previously developed book; no historical performance totals are imported. Full precision is retained below and in figure_data.json.",
        "",
        "## E1 Experiment totals",
        "",
        "All panels contain forty problems and both repetitions. Failed attempts remain in coverage denominators and cost totals. Preparation is excluded from inference cost.",
        "",
        "| Panel | Evidence | Proofs / 80 | Cost ($) | Cost / proof ($) |",
        "|---|---|---:|---:|---:|",
    ]
    for key, p in data["panels"].items():
        lines.append(
            f"| {key} | {p['evidence']} | {p['solves']} | {p['cost']:.8f} | {p['cost_per_solve']:.8f} |"
        )
    lines += [
        "",
        "## E2 Comparisons and uncertainty",
        "",
        "The main report uses theorem-clustered 90% intervals. The table also retains the more conservative grouping by proof-method family; these families are broader than literal duplicates. Repetitions are never treated as independent problems. Statistical support requires two-sided p < 0.10; intervals alone are not a verdict. New checker-direction and $0.075 joint comparisons use the same paired bootstrap and inclusive sign-flip procedure as analysis.paired (10,000 bootstrap samples, 50,000 flips, seed 20260919). Both cluster levels reproduce the sealed B2-vs-B1 statistics exactly.",
        "",
        "| Comparison | Clusters | Control → treatment | Saving (%) | 90% interval (%) | Two-sided p |",
        "|---|---|---|---:|---|---:|",
    ]
    for name, item in data["uncertainty"].items():
        for level in ("theorem", "family"):
            v = item[level]
            lo, hi = v["saving_ci90"]
            lines.append(
                f"| {name} | {level} | {item['baseline']} → {item['treatment']} | {100 * v['saving']:.6f} | {100 * lo:.6f} to {100 * hi:.6f} | {v['two_sided_sign_flip_p']:.6f} |"
            )
    lines += [
        "",
        "Budget settings were selected after examining the registered grid. Comparisons at different allowances combine policy and context changes. Matching allowances isolates the serving-time playbook change. They reuse recorded responses and cache charges, not fresh model draws. Controls reused by later R1/P1/O1/S1 blocks leave timing and caching as limitations. Validation was repeatedly used for development.",
        "",
        "## E3 Preparation and arm selection",
        "",
        report_tables(data)["preparation"],
        "",
        "Source Generator calls use Luna-medium. Sol-medium supplies the selected learning roles for A2/B1/B2/P1/O1; S1 repeats A2 preparation with Luna-medium. R1 shares A2 paid preparation, plus joint edits by Guille and the coding assistant (confirmed by Guille on 1 October 2026). Human review and local Rocq work have no assigned dollar tariff. A1 preparation cost was not reconstructed; it is not zero. A0/B0 have no learned-book preparation.",
        "",
        "| Included arm | Question answered |",
        "|---|---|",
        "| B0 / A0 | Plain versus assisted checker, with identical agentic tools. |",
        "| A1 | Fresh re-evaluation of the earlier selected book; reused validation, no held-out claim. |",
        "| A2 / P1 | Full versus early short preparation recipes; source count, order and terminal review all differ. |",
        "| S1 / A2 | Same sources and preparation procedure, changing Luna/Sol learning models. |",
        "| B1 / B2 | Same plain source attempts; B2 learning additionally receives independently verified automatic completions. |",
        "| R1 / A2 | Three explicit rule corrections on familiar training problems. |",
        "| O1 / A0 | Adaptive training followed by frozen serving. |",
        "",
        "The full arm census is fresh_cells.json plus the R1/O1 supplements. Online A2/B1/B2 are pre-update training scores, not frozen deployment results; they supply preparation evidence rather than another headline. Small author pilots selected learning recipes and do not supply headline results. Source attempts supply learning rather than independent validation. Training B1 contains an unknown timeout charge and is excluded from exact-cost figures. Other training panels add no distinct transfer comparison. Historical alternate solver contracts are outside the matched fresh audit. No matched non-agentic solver panel exists here.",
        "",
        "## E4 Implementation and historical reasons",
        "",
        "Upstream reference: [ACE paper](https://arxiv.org/html/2510.04618v3) and [pinned official repository](https://github.com/ace-agent/ace/tree/"
        + UPSTREAM_COMMIT
        + "). The paper defines Generator, Reflector and Curator; deterministic incremental merging is inherited. The extra local Auditor is distinct from the reference repository batch reducer.",
        "",
        "| Claim | Local evidence |",
        "|---|---|",
        "| Role programs and demonstrations | prove_ace.py, learning.py and learning_v3.py define typed strategies/queries. campaign.context loads only demos/agentic.demo.yaml; _ace_examples redirects Generator examples. Other ACE role demo files target different queries and are not loaded by this audit. |",
        "| Auditor motivation | AuditPlaybook docstring dates the addition to 2 September: earlier books contained unassessed and contradictory advice, without whole-book review. The brief quotes no unreproduced historical performance counts. final_learning.py supplies five batches of source-linked review. |",
        "| Structured merging | ace/ace_playbook.py normalizes sections, matches lexical similarity at 0.90 within a section, allocates stable IDs, and skips additions beyond a character-estimated token allowance. Duplicate matches preserve the existing rule rather than synthesizing a rewrite. These choices differ from formatted text parsing and embedding comparison. |",
        "| Reflector attribution | prove_ace.py preserves the existing proof/tool output contract and identical Generator examples. The Reflector infers rule use; no causal attribution or performance ablation establishes its superiority. |",
        "| Request and dollar allowances | solver.py fixes 32 requests and $0.10. prove_agentic.py explains the shared request pool. minif2f_x.py documents the train-calibrated allowance for harder X problems and retaining a loose cap for later replay. That module is read as source only, never imported. |",
        "| Plain / assisted checking | solver.py and prove_agentic.check_proof_assisted. Assisted checking tries closing tactics and returns a complete script only after goals close; every reported success is independently compiled in study_certification.json. Both variants expose only ReadSkill and SearchRocq. |",
        "| P1 versus A2 | pilot_book_followup.py and full_learning_protocol.json. P1 retains the early eight-source selected recipe; A2 uses forty sources and terminal review. |",
        "| R1 authorship | User confirmation in this conversation: both Guille and the coding assistant. rule_repairs.py and rule_repair_certification.json establish the three edits and compiled probes. They are external to the learned Auditor. |",
        "| O1 preparation | adaptive_frozen_protocol.json freezes the first predefined forty-problem curriculum after scoring and learning each step. No terminal Auditor; training reuse remains familiar. |",
        "",
        "Every local path above is relative to examples/omphalos unless it names an audit artifact. Code hashes are in figure_data.json:implementation_sources. Sealed full_learning_protocol.json and author_selection.json establish role models; upstream source URLs and citations are retained in upstream_reference.",
        "",
        "## E5 Paper mechanisms and diagnostic evidence",
        "",
        "[ACE §2.2–3](https://arxiv.org/html/2510.04618v3#S2.SS2) defines context collapse through repeated rewriting and brevity bias toward generic short advice. The audit has no isolated rewriting or length treatment. Longer and shorter book recipes also change training evidence/order/review.",
        "",
        f"A2 growth operations: {data['book_growth']['A2']}. These totals describe growth; later Auditor decisions can edit or delete individual rules. No observed deduplication benefit follows from zero duplicate proposals.",
        "",
        "context_repair_certification.json preserves validation__P1__amc12a_2008_p4__seed1 and a separately compiled arithmetic repair; the original benchmark failure remains a failure. This concerns context overflow from verifier output, not loss through rewriting. rule_repair_certification.json preserves the Same_set wrong-order failure and corrected success, targeted Rabs repair, and successful nra counterexample. book_signal.json links retained advice to source checks and terminal decisions. The compound R1 experiment cannot identify individual rule effects.",
        "",
        "## E6 Curve definitions and category data",
        "",
        "Figures 5 and 6 contain all sixteen original/replayed A0/O1 points at $0.05, $0.075, $0.09 and $0.10 across training/validation. Lines join observed settings; no intermediate measurement or smooth response model is inferred. The successful-bill staircase contains one step per successful attempt and divides by all eighty attempts; it does not include failed bills in its x coordinate or simulate a new stopping policy. Costs of failures are printed alongside. The final map uses thirteen validation configurations already introduced; arrows identify comparisons, not chronological stages or causal decompositions of whole recipes.",
        "",
        report_tables(data)["stairs"],
        "",
        report_tables(data)["failure_spend"],
        "",
        "Only benchmarks/trainX.txt and benchmarks/validationX.txt are read for category labels. No theorem statements or eager partition loader are needed. The partition generator is cited as source for intended balance, without inspecting testX. Unused testX refers to this audit, not the whole project history.",
        "",
        report_tables(data)["partitions"],
        "",
        report_tables(data)["categories"],
        "",
        "## Source integrity",
        "",
        f"{data['selected_paid_cells']} original attempts and {data['selected_replay_scenarios']} replay scenarios reconcile to their full panels and raw hashes. Certified terminal failures stay in the denominators. Lower allowances add no independent attempts. Study seals remain unchanged and rebuilding makes no model calls.",
        "",
        "The 80-problem family mapping is sealed by artifact_manifest.json. Raw hashes, exact coordinates, categories, table values and both uncertainty analyses are exported with the report. Earlier audit reports remain untouched.",
        "",
    ]
    return "\n".join(lines)


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate evidence without writing files",
    )
    args = parser.parse_args()
    data = inputs()
    if args.check:
        print(
            f"Evidence verified: {data['selected_paid_cells']} paid cells, "
            f"{data['selected_replay_scenarios']} budget replays; no writes or paid calls."
        )
        return
    (DEST / "figures").mkdir(parents=True, exist_ok=True)
    with (DEST / "cells.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(data["records"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(data.pop("records"))
    (DEST / "figure_data.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n"
    )
    (DEST / "sources.md").write_text(sources_document(data))
    refresh_tables(data)
    style()
    implementation_flow()
    baseline_figure(data)
    fixed_books_figure(data)
    repairs_figure(data)
    adaptive_figure(data)
    success_curves(data, actual_cost=False)
    success_curves(data, actual_cost=True)
    proof_cost_staircase(data)
    configuration_map(data)
    subprocess.run(
        [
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
            "mainfont:DejaVu Sans",
            "-V",
            "monofont:DejaVu Sans Mono",
            "-V",
            "colorlinks:true",
        ],
        cwd=DEST,
        check=True,
    )
    print(
        "Writing brief exported with nine figures and verified source records."
    )


if __name__ == "__main__":
    run()
