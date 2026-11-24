"""Export V2 from the independent audit and reproduced development studies.

Both harnesses: python -m obsolete.experiments.ace_independent_audit.writing_brief_v2
Use --check for read-only evidence validation. No solver, API or historical
driver is launched. The narrative is edited separately
in obsolete/report/ace_independent_audit/writing_brief_v2/report.md.
"""

import argparse
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, cast

from . import writing_brief_v2_evidence as supplement

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as _pyplot
import matplotlib.patches as _patches
import numpy as np

plt: Any = _pyplot
patches: Any = _patches
ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "obsolete/report/ace_independent_audit"
DEST = REPORT / "writing_brief_v2"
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
PREPARATION_PROTOCOLS = (
    "author_selection.json",
    "full_learning_protocol.json",
    "adaptive_frozen_protocol.json",
)
SELECTED = {
    "train": ("B0", "A0", "A1", "A2", "S1", "R1", "O1"),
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
TEST_COMPOSITION_SHA256 = (
    "c1c90d036e1a7edbfcd000b6c772ee17d8fdccde8ab249bd61d58d9405b87139"
)
UPSTREAM_COMMIT = "82709de050e1db6e6ef2f07bcb0393560b94992a"
IMPLEMENTATION_FILES = (
    "prove_ace.py",
    "prove_agentic.py",
    "ace/ace_playbook.py",
    "obsolete/experiments/ace_independent_audit/solver.py",
    "obsolete/experiments/ace_independent_audit/learning.py",
    "obsolete/experiments/ace_independent_audit/learning_v3.py",
    "obsolete/experiments/ace_independent_audit/workflow.py",
    "obsolete/experiments/ace_independent_audit/core.py",
    "obsolete/experiments/ace_independent_audit/final_learning.py",
    "obsolete/experiments/ace_independent_audit/pilot_book_followup.py",
    "obsolete/experiments/ace_independent_audit/adaptive_frozen.py",
    "obsolete/experiments/ace_independent_audit/campaign.py",
    "obsolete/experiments/ace_independent_audit/analysis.py",
    "obsolete/experiments/ace_independent_audit/rule_repairs.py",
    "obsolete/experiments/ace_independent_audit/teacher.py",
    "runtime/skills.py",
    "runtime/pytanque_utils.py",
    "obsolete/experiments/ace_independent_audit/learning_cache.py",
    "demos/agentic.demo.yaml",
    "tools/data/make_partitions.py",
)
INK = "#3F3F3F"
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


def test_partition_composition() -> dict[str, Any]:
    """Load the pinned, separately authorized composition-only record.

    The experiment package retains its closed-data guard. The standalone
    evidence command reads the authorized list and exports only counts.
    """
    path = DEST / "test_partition_composition.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != TEST_COMPOSITION_SHA256:
        raise ValueError("Test composition record changed")
    result: dict[str, Any] = json.loads(raw)
    if set(result["categories"]) != set(CATEGORY_GROUPS):
        raise ValueError("Test composition categories differ")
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
    partitions["test"] = test_partition_composition()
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
        test_partition_scope="Composition checked from the list under explicit user authorization; testX statements and results remain excluded.",
    )


def solver_records(
    rows: list[dict[str, Any]], certificate: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Check raw saved attempts before exporting their observations."""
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
    return records, raw_hashes


def fixed_book_diagnosis(
    rows: list[dict[str, Any]], mechanisms: dict[str, Any]
) -> dict[str, Any]:
    """Reconcile the A0/A2 cost diagnosis with the complete saved panel."""
    selected = {
        arm: [
            r for r in rows if r["stage"] == "validation" and r["arm"] == arm
        ]
        for arm in ("A0", "A2")
    }
    if identities(selected["A0"]) != identities(selected["A2"]):
        raise ValueError("Unmatched fixed-book diagnosis")
    groups: dict[str, Any] = {}
    for arm, cells in selected.items():
        summary = panel(cells, False)
        costs = {
            key: math.fsum(r["costs"][key] for r in cells)
            for key in ("input", "cached", "input_cost", "output_cost")
        }
        metrics = dict(
            cost=summary["cost"],
            initial_input_mean=math.fsum(
                r["trace_summary"]["initial_input_tokens"] for r in cells
            )
            / len(cells),
            cache_fraction=costs["cached"] / costs["input"],
            failure_cost_fraction=summary["failure_cost"] / summary["cost"],
            peak_input_tokens=max(
                r["trace_summary"]["peak_input_tokens"] for r in cells
            ),
        )
        reference = mechanisms["groups"][f"validation/{arm}"]
        for key, value in metrics.items():
            equal(value, reference[key], f"{arm} diagnosis {key}")
        for key, value in costs.items():
            equal(value, reference["costs"][key], f"{arm} diagnosis {key}")
        equal(
            costs["input_cost"] + costs["output_cost"],
            summary["cost"],
            f"{arm} token fees",
        )
        groups[arm] = dict(**metrics, costs=costs)
    by_theorem: list[dict[str, Any]] = []
    for theorem in sorted({r["theorem"] for r in selected["A0"]}):
        item: dict[str, Any] = dict(theorem=theorem)
        for arm, cells in selected.items():
            matched = [r for r in cells if r["theorem"] == theorem]
            item[arm] = dict(
                cost=math.fsum(r["costs"]["price"] for r in matched),
                solves=sum(r["solved"] for r in matched),
                requests=sum(r["counts"]["requests"] for r in matched),
                peak_feedback_characters=max(
                    r["trace_summary"][
                        "largest_serialized_feedback_characters"
                    ]
                    for r in matched
                ),
            )
        item["extra_cost"] = item["A2"]["cost"] - item["A0"]["cost"]
        by_theorem.append(item)
    largest = max(by_theorem, key=lambda item: item["extra_cost"])
    reference = next(
        r
        for r in mechanisms["comparisons"]["validation/A2"]["per_theorem"]
        if r["theorem"] == largest["theorem"]
    )
    equal(largest["extra_cost"], -reference["dollars_saved"], "largest excess")
    return dict(
        groups=groups,
        largest_regression=largest,
        paired_problems=40,
        attempts_per_arm=80,
        interpretation="Complete-panel cost decomposition and local rule probes do not identify the cause of each lost proof. The largest regression remains in every reported total.",
    )


def verify_pipeline_evidence(
    rows: list[dict[str, Any]],
    replays: list[dict[str, Any]],
    certificate: dict[str, Any],
    hashes: dict[str, str],
) -> dict[str, Any]:
    """Require original proof certificates and exact lower-budget records."""
    originals = {r["cell"]: r for r in rows if r["arm"] in ("B0", "O1")}
    selected = [r for r in replays if r["arm"] == "O1" and r["cap"] == 0.05]
    if len(originals) != 320 or len(selected) != 160:
        raise ValueError("Incomplete whole-pipeline comparison")
    proved = {
        cell
        for proof in certificate["independent_kernel_checks"]
        if proof["passed"] and proof["returncode"] == 0
        for cell in proof["cells"]
    }
    for row in originals.values():
        if row["solved"] and row["cell"] not in proved:
            raise ValueError("Whole-pipeline proof lacks a kernel certificate")
    for row in selected:
        original = originals[row["cell"]]
        path = (
            ROOT
            / "obsolete/experiments/campaigns/ace_independent_audit/budget_replay"
            / f"{row['cell']}.json"
        )
        saved = read(path)
        if saved["hashes"] != {
            "cache.yaml": original["cache_sha"],
            "result.yaml": original["result_sha"],
        }:
            raise ValueError("Whole-pipeline replay sources changed")
        matching = [r for r in saved["rows"] if r["cap"] == 0.05]
        expected = {k: v for k, v in row.items() if k != "attempted_requests"}
        if matching != [expected]:
            raise ValueError("Whole-pipeline replay differs from its record")
        if row["paid_calls"] or (row["solved"] and not original["solved"]):
            raise ValueError("Replay introduced a new response or proof")
        hashes[str(path.relative_to(ROOT))] = sha(path)
    return dict(
        original_attempts=len(originals),
        certified_original_successes=sum(
            r["solved"] for r in originals.values()
        ),
        replay_certificates=len(selected),
        retained_proofs=sum(r["solved"] for r in selected),
        paid_calls=0,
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
    protocol_hashes: dict[str, str] = {}
    for name in PREPARATION_PROTOCOLS:
        path = ROOT / "obsolete/experiments/campaigns/ace_independent_audit" / name
        relative = str(path.relative_to(ROOT))
        digest = sha(path)
        if digest != sealed[relative]:
            raise ValueError(f"Sealed preparation protocol changed: {name}")
        protocol_hashes[relative] = digest
    certificate = data["study_certification.json"]
    if not certificate["passed"] or certificate["solver_cells"] != 2044:
        raise ValueError("Complete independent-study certification required")
    rows: list[dict[str, Any]] = []
    for name in SOURCES[:3]:
        rows.extend(data[name])
    rows = [r for r in rows if r["arm"] in SELECTED.get(r["stage"], ())]
    if len(rows) != 1280 or len({r["cell"] for r in rows}) != 1280:
        raise ValueError("Selected fresh-cell denominator changed")
    records, raw_hashes = solver_records(rows, certificate)
    pipeline = verify_pipeline_evidence(
        rows, data["budget_replay_cells.json"], certificate, raw_hashes
    )
    online_rows = [
        r
        for r in data["fresh_cells.json"]
        if r["stage"] == "train"
        and r["arm"] in ("online_A2", "online_B1", "online_B2")
    ]
    if len(online_rows) != 240:
        raise ValueError("Online curriculum denominator changed")
    online_records, online_hashes = solver_records(online_rows, certificate)
    online = data["final_economics.json"]["online"]
    for arm, economy in online.items():
        group = [r for r in online_rows if r["arm"] == "online_" + arm]
        observed = panel(group, False)
        for metric in ("n", "solves", "cost"):
            equal(observed[metric], economy["inference"][metric], arm)
        equal(
            economy["operational_cost"],
            observed["cost"] + economy["learning"]["cost"],
            "online total",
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
        replay_specs = [
            (arm, cap) for arm in ("A0", "O1") for cap in ALLOWANCES[:-1]
        ]
        if stage == "train":
            replay_specs.append(("R1", 0.09))
        for arm, cap in replay_specs:
            group = [
                r
                for r in data["budget_replay_cells.json"]
                if r["stage"] == stage and r["arm"] == arm and r["cap"] == cap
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
        pipeline_certification=pipeline,
        preparation_protocol_hashes=protocol_hashes,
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
        online=dict(
            recipes=online,
            records=online_records,
            raw_file_hashes=online_hashes,
            attempts=len(online_records),
        ),
        comparisons=comparisons,
        joint=joint,
        fixed_book_outcomes=transitions,
        fixed_book_diagnosis=fixed_book_diagnosis(
            rows, data["fresh_mechanisms.json"]
        ),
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
        (
            "repairs_budget",
            "train/A0/0.09",
            "train/R1/0.09",
            "budget/train/R1/0.09",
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
    for arm in ("A1", "S1"):
        specs.append(
            (
                "train/" + arm,
                "train/A0/0.10",
                f"train/{arm}/0.10",
                f"serving/train/{arm}",
            )
        )
    for stage in SELECTED:
        specs.append(
            (
                f"{stage}/pipeline/0.05",
                f"{stage}/B0/0.10",
                f"{stage}/O1/0.05",
                None,
            )
        )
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
    settings = [(arm, 0.1) for arm in ("B0", "A0", "A2", "O1")]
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


def workflow_box(
    ax: Any,
    x: float,
    y: float,
    width: float,
    height: float,
    title: str,
    body: str = "",
    *,
    role: bool = False,
    accent: bool = False,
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
            zorder=3,
        )
    )
    ax.text(
        x + width / 2,
        y + height * (0.69 if body else 0.5),
        title,
        ha="center",
        va="center",
        fontsize=9 if role else 10,
        fontfamily="DejaVu Sans Mono" if role else "Caladea",
        weight="normal" if role else "bold",
        color="#000000",
        zorder=4,
    )
    if body:
        ax.text(
            x + width / 2,
            y + height * 0.29,
            body,
            ha="center",
            va="center",
            fontsize=9,
            color=INK,
            linespacing=1.1,
            zorder=4,
        )


def workflow_arrow(
    ax: Any,
    points: list[tuple[float, float]],
    *,
    color: str = GRAY,
) -> None:
    if len(points) > 2:
        ax.plot(
            [p[0] for p in points[:-1]],
            [p[1] for p in points[:-1]],
            color=color,
            linewidth=1.2,
            zorder=2,
        )
    ax.annotate(
        "",
        xy=points[-1],
        xytext=points[-2],
        arrowprops=dict(
            arrowstyle="->",
            color=color,
            linewidth=1.2,
            shrinkA=0,
            shrinkB=1.5,
        ),
        zorder=2,
    )


def implementation_flow() -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.05))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    workflow_box(
        ax,
        0.01,
        0.62,
        0.23,
        0.30,
        "1  Proposed rule",
        "Structured addition",
        accent=True,
    )
    workflow_box(
        ax, 0.01, 0.12, 0.23, 0.28, "Current book", "Existing rule text"
    )
    workflow_box(
        ax,
        0.33,
        0.37,
        0.28,
        0.30,
        "2  Code checks",
        "Similar wording?\nEnough space?",
    )
    workflow_arrow(
        ax, [(0.25, 0.76), (0.28, 0.76), (0.28, 0.57), (0.325, 0.57)]
    )
    workflow_arrow(
        ax, [(0.25, 0.26), (0.28, 0.26), (0.28, 0.47), (0.325, 0.47)]
    )
    ax.text(
        0.83,
        0.99,
        "3  Update outcome",
        ha="center",
        va="top",
        weight="bold",
        color="#000000",
        fontsize=10,
    )
    for y, title, body, accent in (
        (0.67, "Repeated advice", "Keep existing entry", False),
        (0.37, "Too large", "Skip this addition", False),
        (0.07, "New advice that fits", "Append the new entry", True),
    ):
        workflow_box(ax, 0.71, y, 0.28, 0.24, title, body, accent=accent)
        workflow_arrow(
            ax,
            [(0.62, 0.52), (0.66, 0.52), (0.66, y + 0.12), (0.705, y + 0.12)],
            color=TEAL if accent else GRAY,
        )
    ax.text(
        0.44,
        0.12,
        "Other rule text stays in place",
        ha="center",
        fontsize=9,
        color=INK,
    )
    export(fig, "implementation_flow")


def fixed_training_flow() -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.8))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    workflow_box(
        ax,
        0.02,
        0.71,
        0.20,
        0.22,
        "Generator",
        "Luna · no playbook",
        role=True,
    )
    workflow_box(
        ax,
        0.30,
        0.71,
        0.24,
        0.22,
        "Saved attempts",
        "40 fixed proof histories",
    )
    workflow_arrow(ax, [(0.23, 0.82), (0.293, 0.82)])
    ax.text(
        0.78,
        0.82,
        "Learning cannot change\nthese recorded attempts",
        ha="center",
        va="center",
        fontsize=10,
        color=INK,
    )
    nodes = (
        (0.02, "Reflector", "Sol · explain\nthe result", True, False),
        (0.22, "Curator", "Sol · propose\nnew advice", True, False),
        (0.42, "Code updates", "The current\nplaybook", False, True),
        (0.62, "Auditor", "Sol · review\nthe finished book", True, False),
        (0.82, "Frozen book", "No further\nlearning", False, True),
    )
    for x, title, body, role, accent in nodes:
        workflow_box(
            ax, x, 0.29, 0.16, 0.25, title, body, role=role, accent=accent
        )
    workflow_arrow(
        ax, [(0.42, 0.70), (0.42, 0.62), (0.10, 0.62), (0.10, 0.55)]
    )
    ax.text(0.26, 0.645, "Read one saved attempt", ha="center", fontsize=9)
    for x in (0.18, 0.38, 0.58, 0.78):
        workflow_arrow(ax, [(x + 0.007, 0.415), (x + 0.033, 0.415)])
    workflow_arrow(
        ax,
        [(0.50, 0.28), (0.50, 0.13), (0.10, 0.13), (0.10, 0.28)],
        color=TEAL,
    )
    ax.text(0.30, 0.03, "Repeat for all 40 histories", ha="center", fontsize=9)
    ax.text(0.60, 0.59, "After learning", ha="center", fontsize=9)
    workflow_arrow(ax, [(0.90, 0.28), (0.90, 0.15)])
    ax.text(
        0.90,
        0.05,
        "Evaluate with Luna",
        ha="center",
        fontsize=10,
        weight="bold",
        color="#000000",
    )
    export(fig, "fixed_training_flow")


def adaptive_training_flow() -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.8))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    ax.text(
        0.12,
        0.97,
        "Start with an empty book",
        ha="center",
        va="top",
        fontsize=9,
    )
    workflow_arrow(ax, [(0.10, 0.88), (0.10, 0.80)])
    for x, title, body, role, accent in (
        (0.02, "Generator", "Luna · uses\ncurrent advice", True, False),
        (
            0.22,
            "Checked result",
            "Of the next\ntraining problem",
            False,
            False,
        ),
        (0.42, "Reflector", "Sol · explain\nthe result", True, False),
        (0.62, "Curator", "Sol · propose\nnew advice", True, False),
        (0.82, "Code updates", "The current\nplaybook", False, True),
    ):
        workflow_box(
            ax, x, 0.54, 0.16, 0.25, title, body, role=role, accent=accent
        )
    for x in (0.18, 0.38, 0.58, 0.78):
        workflow_arrow(ax, [(x + 0.007, 0.665), (x + 0.033, 0.665)])
    workflow_arrow(
        ax,
        [(0.90, 0.53), (0.90, 0.39), (0.10, 0.39), (0.10, 0.53)],
        color=TEAL,
    )
    ax.text(
        0.42,
        0.32,
        "Next problem uses the updated playbook",
        ha="center",
        fontsize=10,
        weight="bold",
        color="#000000",
    )
    workflow_box(
        ax,
        0.53,
        0.01,
        0.19,
        0.21,
        "Frozen book",
        "No final review",
        accent=True,
    )
    workflow_box(
        ax, 0.81, 0.01, 0.18, 0.21, "Evaluation", "Luna only\nFixed book"
    )
    workflow_arrow(
        ax,
        [
            (0.90, 0.39),
            (0.985, 0.39),
            (0.985, 0.27),
            (0.625, 0.27),
            (0.625, 0.23),
        ],
    )
    ax.text(0.82, 0.31, "After 40 updates", ha="center", fontsize=9)
    workflow_arrow(ax, [(0.73, 0.115), (0.803, 0.115)])
    export(fig, "adaptive_training_flow")


def baseline_figure(data: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.05))
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.23, top=0.82)
    ps = data["panels"]
    b, a = ps["validation/B0/0.10"], ps["validation/A0/0.10"]
    scatter_axes(
        ax,
        "Validation · both agents are non-ACE",
        (1.64, 2.03),
        (57, 75),
    )
    point(ax, b, "B0  Plain checking", GRAY, (9, 7), "s")
    point(ax, a, "A0  Automatic completion", GRAY, (9, 7))
    arrow(ax, b, a, GRAY)
    ax.text(1.68, 59, "More success, lower cost", color=TEAL, fontsize=9)
    export(fig, "baselines")


def adaptive_figure(data: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.65))
    fig.subplots_adjust(
        left=0.09, right=0.98, bottom=0.25, top=0.80, wspace=0.36
    )
    for ax, stage, title, xlim, ylim in (
        (axes[0], "train", "Training reuse", (1.42, 1.82), (73, 83)),
        (axes[1], "validation", "Validation", (1.58, 2.03), (62, 74)),
    ):
        scatter_axes(ax, title, xlim, ylim)
        ps = {
            a: data["panels"][f"{stage}/{a}/0.10"] for a in ("A0", "A2", "O1")
        }
        for arm, label, color, offset, marker in (
            ("A0", "A0 · assisted", GRAY, (-8, 8), "o"),
            ("A2", "A2 · fixed", RUST, (-6, -20), "s"),
            ("O1", "O1 · adaptive", TEAL, (7, 9), "D"),
        ):
            if stage == "validation":
                offset = (
                    (6, 10)
                    if arm == "A0"
                    else (0, -24)
                    if arm == "O1"
                    else (-6, -20)
                )
            point(ax, ps[arm], label, color, offset, marker)
        arrow(ax, ps["A0"], ps["A2"], RUST, 0.15)
        arrow(ax, ps["A0"], ps["O1"], TEAL, -0.12)
    export(fig, "learned_advice")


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
            ("A0", "A0  Assisted agent", GRAY, "o", "-", 7),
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
            if stage == "train":
                saving = data["joint"]["train"]["combined"]["saving"]
                ax.text(
                    0.04,
                    0.10,
                    f"{100 * saving:.2f}% less cost\n"
                    f"Same {data['panels']['train/O1/0.05']['solves']}/80 proofs",
                    transform=ax.transAxes,
                    fontsize=8.5,
                    color=INK,
                    bbox=dict(facecolor="white", edgecolor="none", alpha=0.9),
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


def configuration_map(data: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 3.25))
    fig.subplots_adjust(left=0.10, right=0.98, bottom=0.21, top=0.84)
    scatter_axes(
        ax,
        "Validation · contribution of completion, advice and limits",
        (1.39, 2.02),
        (58, 76),
    )
    ps = data["panels"]
    labels = (
        ("B0", "0.10", "Plain agent B0 · $0.10", GRAY, (-5, -19), "s"),
        ("A0", "0.10", "Assisted A0 · $0.10", GRAY, (4, 28), "o"),
        ("A2", "0.10", "Fixed A2 · $0.10", RUST, (8, 10), "s"),
        ("O1", "0.10", "Adaptive O1 · $0.10", TEAL, (0, -28), "D"),
        ("A0", "0.075", "A0 · $0.075", GRAY, (0, 9), "o"),
        ("O1", "0.075", "O1 · $0.075", TEAL, (-4, 27), "D"),
        ("A0", "0.05", "A0 · $0.05", GRAY, (5, -22), "o"),
        ("O1", "0.05", "O1 · $0.05", TEAL, (-4, -22), "D"),
    )
    for arm, cap, label, color, offset, marker in labels:
        point(ax, ps[f"validation/{arm}/{cap}"], label, color, offset, marker)
    for start, end, color, bend in (
        ("B0/0.10", "A0/0.10", GRAY, -0.15),
        ("A0/0.10", "O1/0.10", TEAL, 0),
        ("A0/0.10", "A0/0.075", GRAY, -0.45),
        ("A0/0.075", "A0/0.05", GRAY, 0.12),
        ("O1/0.10", "O1/0.075", TEAL, 0.35),
        ("O1/0.075", "O1/0.05", TEAL, 0.12),
    ):
        arrow(
            ax, ps[f"validation/{start}"], ps[f"validation/{end}"], color, bend
        )
    ax.text(
        1.40,
        59,
        "Filled: original runs   Open: saved responses, lower allowance",
        fontsize=8,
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


def result_table(
    panels: dict[str, Any],
    comparisons: list[tuple[str, str, str]],
) -> str:
    rows: list[list[str]] = []
    for label, key, baseline in comparisons:
        p, b = panels[key], panels[baseline]
        coverage = p["solves"] / p["n"]
        base_coverage = b["solves"] / b["n"]
        change = (
            100 * (coverage / base_coverage - 1) if base_coverage else None
        )
        saving = 100 * (1 - p["cost"] / b["cost"]) if b["cost"] else None
        rows.append(
            [
                label,
                f"{p['solves']}/{p['n']} ({100 * p['solves'] / p['n']:.1f}%)",
                f"{p['cost']:.3f}",
                f"{p['cost_per_solve']:.4f}"
                if p["cost_per_solve"] is not None
                else "—",
                f"{change:+.1f}" if change is not None else "—",
                f"{saving:+.1f}" if saving is not None else "—",
            ]
        )
    return table(
        [
            "Setting",
            "Proofs (%)",
            "Cost ($)",
            "$ / proof",
            "Coverage Δ (%)",
            "Saved (%)",
        ],
        rows,
    )


def report_tables(data: dict[str, Any]) -> dict[str, str]:
    ps = data["panels"]
    result: dict[str, str] = {}
    result["book_recipes"] = table(
        ["Book", "Preparation recipe", "Author", "Prep ($)"],
        [["A1", "Previously selected book.", "—", "Unknown"]]
        + [
            [
                arm,
                recipe,
                "Luna" if arm == "S1" else "Sol",
                f"{data['preparation'][arm]['preparation_cost']:.2f}",
            ]
            for arm, recipe in (
                ("A2", "Forty fixed sources; terminal review."),
                ("P1", "Eight sources; no terminal review."),
                ("S1", "A2 sources and procedure."),
                ("B1", "Forty plain sources; terminal review."),
                ("B2", "B1 sources plus checked completions."),
            )
        ],
    )
    result["baseline"] = result_table(
        ps,
        [
            (a, f"validation/{a}/0.10", "validation/B0/0.10")
            for a in ("B0", "A0")
        ],
    )
    for stage in ("train", "validation"):
        result[f"learning_{stage}"] = result_table(
            ps,
            [
                (a, f"{stage}/{a}/0.10", f"{stage}/A0/0.10")
                for a in ("A0", "A2", "O1")
            ],
        )
    result["budgets"] = result_table(
        ps,
        [
            (f"{a} / ${cap}", f"validation/{a}/{cap}", f"validation/A0/{cap}")
            for cap in ("0.10", "0.075", "0.05")
            for a in ("A0", "O1")
        ],
    )
    result["joint"] = result_table(
        ps,
        [
            (f"{a} / ${cap}", f"validation/{a}/{cap}", "validation/A0/0.10")
            for a, cap in (("A0", "0.10"), ("O1", "0.075"), ("O1", "0.05"))
        ],
    )
    result["whole_pipeline"] = result_table(
        ps,
        [
            (
                f"{label} {arm}/${cap}",
                f"{stage}/{arm}/{cap}",
                f"{stage}/B0/0.10",
            )
            for stage, label in (
                ("train", "Training"),
                ("validation", "Validation"),
            )
            for arm, cap in (("B0", "0.10"), ("O1", "0.05"))
        ],
    )
    result["repairs"] = result_table(
        ps, [(a, f"train/{a}/0.10", "train/A2/0.10") for a in ("A2", "R1")]
    )
    result["books_assisted"] = result_table(
        ps,
        [
            (a, f"validation/{a}/0.10", "validation/A0/0.10")
            for a in ("A0", "A1", "A2", "P1", "S1")
        ],
    )
    result["books_plain"] = result_table(
        ps,
        [
            (a, f"validation/{a}/0.10", "validation/B0/0.10")
            for a in ("B0", "B1", "B2")
        ],
    )
    result["joint_uncertainty"] = table(
        ["O1 vs A0/$0.10", "Saving, 90% interval", "Two-sided p"],
        [
            [
                f"{label} / ${cap}",
                f"{100 * v['saving_ci90'][0]:.1f}% to {100 * v['saving_ci90'][1]:.1f}%",
                f"{v['two_sided_sign_flip_p']:.3f}",
            ]
            for stage, label, cap in (
                ("train", "Training", "0.05"),
                ("validation", "Validation", "0.075"),
                ("validation", "Validation", "0.05"),
            )
            for v in [
                data["uncertainty"][f"{stage}/combined/{cap}"]["theorem"]
            ]
        ],
    )
    result["pipeline_uncertainty"] = table(
        ["O1/$0.05 vs B0/$0.10", "Saving, 90% interval", "Two-sided p"],
        [
            [
                label,
                f"{100 * v['saving_ci90'][0]:.1f}% to {100 * v['saving_ci90'][1]:.1f}%",
                f"{v['two_sided_sign_flip_p']:.3f}",
            ]
            for stage, label in (
                ("train", "Training"),
                ("validation", "Validation"),
            )
            for v in [data["uncertainty"][f"{stage}/pipeline/0.05"]["theorem"]]
        ],
    )
    result["decomposition"] = table(
        [
            "Validation allowance",
            "Budget alone",
            "ACE at same allowance",
            "Combined vs A0/$0.10",
        ],
        [
            [
                f"${cap}",
                *[
                    f"{100 * data['uncertainty'][f'validation/{kind}/{cap}']['theorem']['saving']:.2f}%"
                    for kind in ("budget", "matched", "combined")
                ],
            ]
            for cap in ("0.075", "0.05")
        ],
    )
    cats = data["category_analysis"]["partitions"]
    result["partitions"] = table(
        ["Category", "TrainX", "ValidationX", "TestX"],
        [
            [
                name,
                str(cats["train"]["categories"][key]),
                str(cats["validation"]["categories"][key]),
                str(cats["test"]["categories"][key]),
            ]
            for key, name in (
                ("imo", "IMO"),
                ("aime", "AIME"),
                ("amc", "AMC"),
                ("mathd/algebra", "Mathd algebra"),
                ("mathd/numbertheory", "Mathd number theory"),
                ("induction", "Induction"),
                ("algebra", "Other algebra"),
            )
        ]
        + [["Total", "40", "40", "40"]],
    )
    result["outcomes"] = table(
        ["Fixed A2 vs assisted A0", "Attempts", "A0 cost ($)", "A2 cost ($)"],
        [
            [
                label,
                str(v["cells"]),
                f"{v['baseline_cost']:.3f}",
                f"{v['arm_cost']:.3f}",
            ]
            for kind, label in (
                ("both_solve", "Both solve"),
                ("lost", "Only A0 solves"),
                ("gained", "Only A2 solves"),
                ("both_fail", "Both fail"),
            )
            for v in [
                data["fixed_book_outcomes"].get(
                    kind, dict(cells=0, baseline_cost=0.0, arm_cost=0.0)
                )
            ]
        ],
    )
    result["fixed_diagnosis"] = table(
        ["Validation outcome", "Attempts", "A0 ($)", "A2 ($)", "Extra ($)"],
        [
            [
                label,
                str(v["cells"]),
                f"{v['baseline_cost']:.3f}",
                f"{v['arm_cost']:.3f}",
                f"{v['arm_cost'] - v['baseline_cost']:+.3f}",
            ]
            for kind, label in (
                ("both_solve", "Both solve"),
                ("lost", "Only A0 solves"),
                ("gained", "Only A2 solves"),
                ("both_fail", "Both fail"),
            )
            for v in [
                data["fixed_book_outcomes"].get(
                    kind, dict(cells=0, baseline_cost=0.0, arm_cost=0.0)
                )
            ]
        ]
        + [
            [
                "All attempts",
                str(ps["validation/A0/0.10"]["n"]),
                f"{ps['validation/A0/0.10']['cost']:.3f}",
                f"{ps['validation/A2/0.10']['cost']:.3f}",
                f"{ps['validation/A2/0.10']['cost'] - ps['validation/A0/0.10']['cost']:+.3f}",
            ]
        ],
    )
    diagnosis = data["fixed_book_diagnosis"]
    result["fixed_input_costs"] = table(
        ["Measured quantity", "A0", "A2"],
        [
            [
                label,
                *[
                    format(
                        diagnosis["groups"][arm][key]
                        if key in diagnosis["groups"][arm]
                        else diagnosis["groups"][arm]["costs"][key],
                        spec,
                    )
                    for arm in ("A0", "A2")
                ],
            ]
            for label, key, spec in (
                (
                    "Mean first-request input (tokens)",
                    "initial_input_mean",
                    ",.0f",
                ),
                (
                    "Cached share of all input",
                    "cache_fraction",
                    ".1%",
                ),
                ("Input fees ($)", "input_cost", ".3f"),
                ("Output fees ($)", "output_cost", ".3f"),
            )
        ]
        + [
            [
                "Largest cost regression: one problem, two attempts ($)",
                *[
                    f"{diagnosis['largest_regression'][arm]['cost']:.3f}"
                    for arm in ("A0", "A2")
                ],
            ]
        ],
    )
    result["categories"] = table(
        ["Validation group", "Attempts", "Proofs A0 → O1", "Cost A0 → O1 ($)"],
        [
            [
                group,
                str(b["attempts"]),
                f"{b['solves']} → {a['solves']}",
                f"{b['cost']:.3f} → {a['cost']:.3f}",
            ]
            for group in ("Competition", "Mathd", "Induction / algebra")
            for b, a in [
                [
                    data["category_analysis"]["panels"][
                        f"validation/{arm}/0.10"
                    ]["category_group"][group]
                    for arm in ("A0", "O1")
                ]
            ]
        ],
    )
    other = data["supplement"]["panels"]
    result["demonstrations"] = result_table(
        other,
        [
            (label, f"demos/{stage}/{arm}", f"demos/{stage}/control")
            for stage, title in (
                ("train", "Train"),
                ("validation", "Validation"),
            )
            for arm, label in (
                ("control", f"{title} control"),
                ("package", f"{title} package"),
            )
        ],
    )
    result["larger_budgets"] = result_table(
        other,
        [
            (f"{name} / ${cap}", f"budget/{arm}/{cap}", f"budget/{arm}/0.10")
            for arm, name in (("nonace", "Non-ACE"), ("ace", "ACE"))
            for cap in ("0.10", "0.20")
        ],
    )
    for model in ("luna", "terra"):
        result[f"continuation_{model}"] = result_table(
            other,
            [
                (
                    f"{profile} / L{level}",
                    f"continuation/{model}/{profile}/{level}",
                    f"continuation/{model}/{profile}/0",
                )
                for profile in ("C", "E")
                for level in (0, 1, 2)
            ],
        )
    result.update(review_tables(data))
    return result


def review_tables(data: dict[str, Any]) -> dict[str, str]:
    """Additional comparisons from the completed evidence review."""
    ps = data["panels"]
    prep = data["preparation"]
    cache = data["diagnostics"]["cache"]
    other = data["supplement"]["panels"]
    result = {
        "teacher_validation": result_table(
            ps,
            [
                (a, f"validation/{a}/0.10", "validation/B1/0.10")
                for a in ("B1", "B2")
            ],
        ),
        "training_joint": result_table(
            ps,
            [
                (f"{a} / ${cap}", f"train/{a}/{cap}", "train/A0/0.10")
                for a, cap in (("A0", "0.10"), ("O1", "0.05"))
            ],
        ),
        "training_books": result_table(
            ps,
            [
                (a, f"train/{a}/0.10", "train/A0/0.10")
                for a in ("A0", "A1", "A2", "S1")
            ],
        ),
        "repair_budget": result_table(
            ps,
            [
                (a + " / $0.09", f"train/{a}/0.09", "train/A0/0.09")
                for a in ("A0", "R1")
            ],
        ),
        "output_limits": result_table(
            other,
            [
                (
                    f"{label} / {cap:,}",
                    f"output/{arm}/{cap}",
                    "output/nonace/32768",
                )
                for cap in (32768, 8192)
                for arm, label in (("nonace", "Non-ACE"), ("ace", "ACE"))
            ],
        ),
        "session_reset": result_table(
            other,
            [
                (label, key, "budget/nonace/0.10")
                for label, key in (
                    ("Ordinary non-ACE", "budget/nonace/0.10"),
                    ("Reset non-ACE", "reset/control"),
                    ("Reset ACE", "reset/ace"),
                )
            ],
        ),
    }
    for key, costs in (
        (
            "author_preparation",
            (
                (
                    "Sol → Luna: full preparation",
                    prep["A2"]["preparation_cost"],
                    prep["S1"]["preparation_cost"],
                ),
            ),
        ),
        (
            "learning_cache_costs",
            (
                (
                    "Cache policy: six-call input fees",
                    cache["original_input"],
                    cache["actual_input"],
                ),
                (
                    "Cache policy: six-call total fees",
                    cache["original_total"],
                    cache["actual_total"],
                ),
            ),
        ),
    ):
        result[key] = table(
            [
                "Change and cost measured",
                "Before ($)",
                "After ($)",
                "Saved (%)",
            ],
            [
                [
                    name,
                    f"{before:.3f}",
                    f"{after:.3f}",
                    f"{100 * (1 - after / before):.1f}",
                ]
                for name, before, after in costs
            ],
        )
    result["online_costs"] = table(
        ["Recipe", "Proofs", "Solver ($)", "Learning ($)", "Total ($)"],
        [
            [
                "A0 without learning",
                "63/80",
                f"{ps['train/A0/0.10']['cost']:.3f}",
                "0.000",
                f"{ps['train/A0/0.10']['cost']:.3f}",
            ]
        ]
        + [
            [
                label,
                f"{v['inference']['solves']}/80",
                f"{v['inference']['cost']:.3f}",
                f"{v['learning']['cost']:.3f}",
                f"{v['operational_cost']:.3f}",
            ]
            for arm, label in (
                ("A2", "Online assisted"),
                ("B1", "Online plain"),
                ("B2", "Online checked evidence"),
            )
            for v in [data["online"]["recipes"][arm]]
        ],
    )
    diagnostics = data["diagnostics"]
    role = diagnostics["role_parser"]
    whole = diagnostics["monolithic_parser"]
    proof = diagnostics["proof_parser"]
    result["parser_checks"] = table(
        ["Diagnostic", "Before", "After", "Meaning"],
        [
            [
                "Structured role replies",
                f"{role['old_valid']}/{role['responses']} parse",
                f"{role['v3_valid']}/{role['responses']} parse",
                "Valid existing values preserved.",
            ],
            [
                "Whole-book serialization",
                f"{whole['originally_valid']}/{whole['replies']} parse",
                f"{whole['repaired_valid']}/{whole['replies']} parse",
                "Saved replies repaired; future learning untested.",
            ],
            [
                "Proof extraction, one A0 attempt",
                f"{proof['observed_requests']} calls; ${proof['observed_cost']:.5f}",
                f"{proof['conditional_requests']} calls; ${proof['conditional_cost']:.5f}",
                "Controller replay accepts an existing checked proof earlier.",
            ],
        ],
    )
    return result


def refresh_tables(data: dict[str, Any]) -> None:
    """Replace labelled numeric tables; preserve all authored narrative."""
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


def open_question_inventory() -> dict[str, Any]:
    """Keep the question roadmap traceable to exact report statements."""
    path = DEST / "open_questions.json"
    inventory = read(path)
    text = (DEST / "report.md").read_text()
    narrative, roadmap = text.split("# Appendix I ", 1)

    def normalize(value: str) -> str:
        return " ".join(re.sub(r"[*`]", "", value).split())

    normalized = normalize(narrative)
    ids = {q["id"] for q in inventory["questions"]}
    if len(inventory["questions"]) != 15 or ids != {
        f"Q{i}" for i in range(1, 16)
    }:
        raise ValueError("Open-question roadmap is incomplete")
    referenced: set[str] = set()
    for item in inventory["claims"]:
        if normalize(item["quote"]) not in normalized:
            raise ValueError(
                "Open-question source text changed: " + item["quote"]
            )
        if not set(item["questions"]) <= ids:
            raise ValueError("Unknown open-question reference")
        referenced.update(item["questions"])
    for item in inventory["boundaries"]:
        if normalize(item["quote"]) not in normalized:
            raise ValueError(
                "Evidence-boundary source text changed: " + item["quote"]
            )
    if referenced != ids or any(
        roadmap.count("{#" + q.lower() + "}") != 1 for q in ids
    ):
        raise ValueError("Unlinked or repeated open-question entry")
    return dict(inventory, sha256=sha(path))


def sources_document(data: dict[str, Any]) -> str:
    pipeline_summary = "; ".join(
        f"{stage} {baseline['solves']}→{arm['solves']}/80, "
        f"${baseline['cost']:.8f}→${arm['cost']:.8f} "
        f"({100 * (1 - arm['cost'] / baseline['cost']):.6f}% saved)"
        for stage in ("train", "validation")
        for baseline, arm in [
            (
                data["panels"][f"{stage}/B0/0.10"],
                data["panels"][f"{stage}/O1/0.05"],
            )
        ]
    )
    pipeline_proofs = data["pipeline_certification"]
    lines = [
        "# ACE V2 evidence index",
        "",
        "Main figures use the independent audit's completed fresh panels and certified controller replays. Appendices identify earlier implementations explicitly. Their archived behavior was replayed, and successful proofs were independently compiled by the audit; these are not fresh replications of model sampling.",
        "",
        "## Costs and baselines",
        "",
        "Every result includes failed attempts. Preparation is separate. Coverage Δ is relative: 100 × (treatment coverage / baseline coverage − 1); Saved is 100 × (1 − treatment cost / baseline cost). A zero denominator yields no percentage. Percentage-point changes are separately labeled. Each report table states its own baseline.",
        "",
        data["supplement"]["pricing"],
        "",
        f"The whole-pipeline comparison uses B0 at $0.10 versus O1 at $0.05 on each partition: {pipeline_summary}. It combines automatic completion, the adaptive book and a lower allowance. The matched A0 comparisons remain separate. All {pipeline_proofs['original_attempts']} original B0/O1 attempts have checked raw hashes; {pipeline_proofs['certified_original_successes']} original successes have kernel certificates. The {pipeline_proofs['replay_certificates']} O1/$0.05 certificates retain {pipeline_proofs['retained_proofs']} of those proofs and exactly match the sealed replay rows. The extra training B0 panel is newly displayed, not newly run. These aggregate gains exclude O1's preparation cost; the primary validation cost test is inconclusive. Both cluster analyses appear below.",
        "",
        "## Exact panel totals",
        "",
        table(
            ["Panel", "Evidence", "Attempts", "Proofs", "Inference cost ($)"],
            [
                [
                    key,
                    p["evidence"],
                    str(p["n"]),
                    str(p["solves"]),
                    f"{p['cost']:.8f}",
                ]
                for key, p in {
                    **data["panels"],
                    **data["supplement"]["panels"],
                }.items()
            ],
        ),
        "",
        "## Paired uncertainty",
        "",
        "Primary comparisons cluster both replicates by theorem. The alternative analysis uses broader proof-method families. The 90% intervals use a paired cluster bootstrap; two-sided p-values use sign flips of paired cost differences, with inclusive floating-point ties from statistical_review.json. These are different procedures rather than inversion of the same test, so a positive interval can coexist with p >= 0.10. Intervals alone do not override an inconclusive primary test. Neither procedure is the probability that a hypothesis is true. Lower-allowance replays add no independent samples; development selection and train reuse limit generalization.",
        "",
    ]
    rows: list[list[str]] = []
    for name, comp in {
        **data["uncertainty"],
        **data["supplement"]["uncertainty"],
    }.items():
        for level in ("theorem", "family"):
            v = comp[level]
            rows.append(
                [
                    name,
                    level,
                    comp["baseline"],
                    comp["treatment"],
                    f"{100 * v['saving']:.4f}",
                    f"{100 * v['saving_ci90'][0]:.4f} to {100 * v['saving_ci90'][1]:.4f}",
                    f"{v['two_sided_sign_flip_p']:.6f}",
                ]
            )
    lines += [
        table(
            [
                "Comparison",
                "Grouping",
                "Control",
                "Treatment",
                "Saving (%)",
                "90% interval",
                "p",
            ],
            rows,
        ),
        "",
        "## Implementation and demonstrations",
        "",
        "The Generator, Reflector, Curator and optional local Auditor are Delphyne programs with typed queries. The audit loads only demos/agentic.demo.yaml. Its learning queries have no matching demonstrations. Earlier prove_ace_learning.py uses learning_examples() and the ace_roles, ace_role_revision and ace_learning demonstration files; source-family exclusion and role matching control selection. Reflection/curation entered the September 14 package; the changed review treatment did not pass its pilot gate. No demonstration-only effect or demonstration benefit for the audit Auditor is identified. Source hashes are pinned in supplement_manifest.json.",
        "",
        "prove_agentic.py defines core = ReadSkill + SearchRocq; rich = ReadSkill + InspectAt + TryAutomation; probing additionally exposes TryTactics. Checker completion is a separate code path. The main audit uses core tools, regardless of plain/assisted checking. B0 and A0 are both non-ACE and agentic. No matched reproduced non-agentic main panel is available.",
        "",
        "Automation attribution: Guille clarified on 2 October 2026 that the idea emerged from informal AutoResearch work before it was called Ladon. This is the author's account of development history. Repository commit 6fc2ceb69529f6dbdcf03fc1717ae4655df2abcb (11 June 2026) contains check_assisted; the named Ladon loop appears in 064e71b00 (3 September). The paragraph credits integration of automation into Omphalos verification. The [Rocq-MCP automation commit](https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f) and [compiler-guided repair workflow](https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md) establish related upstream mechanisms. runtime/pytanque_utils.py retains a valid prefix when available, probes remaining goals, replays assembled closers and checks Qed before accepting; transport failures need not leave a usable state.",
        "",
        "The optional local Auditor was added after inspection found unsupported and contradictory accumulated advice. The full fixed-source A2/B1/B2/S1 recipes enable it; short-book P1 and adaptive O1 omit it. R1 inherits A2's reviewed book, then applies the joint manual edits without a new Auditor run. It reviews source-linked rules, but no isolated Auditor-benefit experiment exists. Structured incremental merging is inherited from ACE; local changes include typed entries, lexical duplicate matching and explicit storage/size checks. Reflector-inferred use preserves the baseline Generator interface and demonstrations. Attribution tags remain model judgments.",
        "",
        "Role policies: solver.py uses depth-first search, one model response per decision, baseline demonstrations and the shared 32-request/$0.10 stopping limits. learning.py and workflow.py use depth-first search and up to two requests per structured learning task, stopping at the first parsed answer. campaign.py loads no matching learning-role demonstrations. The main learning author is Sol-medium; S1 substitutes Luna-medium. final_learning.py reviews the fixed-source book in five batches of eight source attempts. core.py and adaptive_frozen.py define the adaptive curriculum and freeze after forty updates without terminal review. These files are hashed in implementation_sources; no search-algorithm ablation is claimed.",
        "",
        "## Model assignments and author selection",
        "",
        "The evolving-book loop follows [ACE §3](https://arxiv.org/html/2510.04618v3#S3). [ACE §4.2](https://arxiv.org/html/2510.04618v3#S4.SS2) explicitly assigns the same non-thinking DeepSeek-V3.1 to Generator, Reflector and Curator in its main experiments to avoid knowledge transfer from a stronger learning model. Appendix A.1 switches all three roles together; Appendix A.4 separately declares an experiment varying the Reflector while retaining DeepSeek-V3.1 for Generator and Curator. The paper therefore documents these model choices. Our O1 instead uses a Luna Generator and Sol Reflector/Curator during preparation, followed by Luna-only frozen evaluation. Its measured effect combines the complete preparation recipe with any knowledge contributed by Sol; it does not isolate ACE from the learning-model choice.",
        "",
        "author_selection.json records an exploratory full-conversation author pilot and selects Sol-medium by solver cost within its coverage tolerance. full_learning_protocol.json and final_learning.py retain that choice for the main fixed-source recipes, while registering S1 as a Luna-medium follow-up with identical A2 source attempts, order and learning/review procedure. adaptive_frozen_protocol.json records O1's Luna/Sol roles and selects the first curriculum order before completion. The larger fixed-source S1/A2 comparison supports a much cheaper preparation option with competitive observed coverage; it is not a matched adaptive comparison. No Luna-authored O1 measurement establishes whether Sol is necessary. The brief uses this pilot only to explain selection history and promotes none of its performance numbers. All three protocol hashes are checked against artifact_manifest.json and exported under preparation_protocol_hashes.",
        "",
        "## Fixed-source diagnosis",
        "",
        "Appendix G concerns the A2 fixed-source recipe, not every book frozen for serving. Both A2 and O1 freeze their books before evaluation. The exporter reconstructs all A0/A2 validation token fees, initial-input means, cache shares and paired theorem costs from fresh_cells.json, then reconciles them with [fresh_mechanisms.json](../fresh_mechanisms.json). Every original attempt remains in the comparison. These cost decompositions locate the recorded regression; they do not establish why the model took every action or which rule caused a lost proof.",
        "",
        table(
            ["Quantity", "A0", "A2"],
            [
                [
                    label,
                    *[
                        f"{data['fixed_book_diagnosis']['groups'][arm]['costs'][key]:.8f}"
                        for arm in ("A0", "A2")
                    ],
                ]
                for label, key in (
                    ("Input fees ($)", "input_cost"),
                    ("Output fees ($)", "output_cost"),
                )
            ],
        ),
        "",
        f"The largest positive paired cost difference is {data['fixed_book_diagnosis']['largest_regression']['theorem']}: A0 ${data['fixed_book_diagnosis']['largest_regression']['A0']['cost']:.8f}, A2 ${data['fixed_book_diagnosis']['largest_regression']['A2']['cost']:.8f}, extra ${data['fixed_book_diagnosis']['largest_regression']['extra_cost']:.8f}. Both attempts fail in both arms. The A2 pair uses {data['fixed_book_diagnosis']['largest_regression']['A2']['requests']} requests versus A0's {data['fixed_book_diagnosis']['largest_regression']['A0']['requests']}; its largest serialized feedback has {data['fixed_book_diagnosis']['largest_regression']['A2']['peak_feedback_characters']:,} characters. This concentration remains in the reported panel and motivates caution about repeatability; no favorable exclusion replaces the result.",
        "",
        "The [full report's rule diagnosis](../long_report.md#stronger-authors-help-with-some-errors-but-still-need-verification) traces A2 rocq-00058 to source step 39, mathd_algebra_224, and terminal audit 4. The Reflector suggests an unverified repair, the Curator describes it as established by verifier evidence, and the Auditor retains it. [rule_repair_certification.json](../rule_repair_certification.json) pins the source chain and compiler/source hashes: same_set_learned_imports fails; same_set_repaired_imports compiles. The Rabs_right and positive-multiplication probes establish separate incorrect/overbroad instructions. Missing-import drafts are explicitly excluded. This is local executable evidence, not causal attribution for all validation losses. Appendix C retains the exact joint manual intervention and its training-only outcome.",
        "",
        "Fixed-source helpful/harmful tags describe retrospective compatibility with book-free trajectories; they are not observations of the Generator following the evolving advice. The absence of that training feedback is a hypothesis about underperformance, not an isolated treatment effect. O1 changes trajectories, order and terminal review as well as adaptation. All main preparations already use the repaired role parser; the historical serialization defect in Appendix F is not assigned as the cause of A2's current regression.",
        "",
        "## Preparation and manual corrections",
        "",
        table(
            ["Book", "Learning model", "Preparation ($)"],
            [
                [
                    a,
                    "Luna-medium" if a == "S1" else "Sol-medium",
                    f"{data['preparation'][a]['preparation_cost']:.8f}",
                ]
                for a in ("A2", "P1", "S1", "B1", "B2", "O1")
            ],
        ),
        "",
        "R1 reuses A2 preparation and unpriced joint work by Guille and the audit coding assistant, as confirmed by the user. rule_repairs.py and rule_repair_certification.json identify rocq-00009, rocq-00024 and rocq-00058. Import-aware corrected probes are authoritative; initial drafts missing imports are excluded. The performance comparison bundles all three edits on familiar training problems. O1 instead freezes the first preselected online_A2 curriculum after 40 updates; its book never imports R1. adaptive_frozen_protocol.json and the final curriculum event record the dependency chain.",
        "",
        table(
            ["Rule", "Exact corrected instruction"],
            [
                [key, text.strip()]
                for key, text in data["repair_texts"].items()
            ],
        ),
        "",
        "## Supplemental evidence",
        "",
        f"Supplemental tables reconstruct {data['supplement']['earlier_panel_attempts']} full-panel attempts plus 96 cumulative continuation observations from 61 execution directories. Exact result/cache hashes are checked against the independent development census. All displayed successes must appear in historical_proof_certification.json. The earlier campaign replay records cover every displayed directory, including the exact rejected-dispatch prefix of one capacity failure. That failure remains in the denominator at levels 1 and 2. Cumulative levels are never summed as independent spending.",
        "",
        "Budget appendix: ace_economy_20260916 and ace_economy_budget_20260916, validation only; 64 requests and 300 verifier seconds. The book/control and allowance comparisons use matched configurations, with controls separated in time. The earlier policy reserves a possible next response before admission; the main audit stops after a crossing request. The nominal dollar limits therefore have different operational meanings.",
        "",
        "Continuation appendix: ace_capacity_20260912, eight selected trainX problems. C has no book; E uses one source-corrected Terra-authored book. Both use version-2 goal visibility. L0: 64 requests/300 verifier seconds, $0.10 Luna or $1 Terra. L1 doubles money; L2 retains L1 money and raises requests/verifier time to 128/600. The prompt preserves its original advertised turn allowance to replay the prefix. No paid prefix is counted twice within a cumulative result. This joint extension is not a request-only ablation.",
        "",
        "Output/session appendix: ace_x3_reproduction_20260918 supplies all 320 factorial attempts, with output-token limits 32768/8192 crossed with the same old book/empty context. Separate replay certificates cover every cell. ace_economy_session_20260916 supplies the 80 matched non-ACE reset controls; ace_economy_20260916 supplies ACE reset and ordinary controls. The original admission controller and independent cache-write-aware cost reconstruction are different ledgers. The output-cap diagnosis is a saved-admission sensitivity analysis, not a fresh counterfactual run. Corresponding source data are in reproduction_output_cap_diagnosis.json.",
        "",
        "## Learning economics and reliability",
        "",
        "B1 already supplies original proposals and Rocq feedback from forty saved Luna attempts with plain checking. B2 uses these identical sources and appends successful automatically found completions in training_only_completion. teacher.py invokes bounded tactic probes without a model, rechecks successful scripts with plain Rocq checking and independently compiles them. Original source scores are unchanged. Both books use Sol learning/review and Luna evaluation with plain checking. The intervention is extra evidence during preparation; manual R1 edits are unrelated. Longer learning inputs increase preparation cost. The validation cost saving has p < 0.10 under both theorem/family analyses, while the coverage interval touches zero. fresh_mechanisms.json records fewer capped responses; this is an observed mechanism, not identification of a causal individual rule. A0 remains the stronger observed overall pipeline.",
        "",
        "S1 versus A2 preserves fixed source attempts and authoring procedure, substituting Luna for Sol. Preparation totals include source generation. It does not test a Luna-authored O1. Online recipes use two orders of forty trainX problems and pay all forty updates per order, including the final one. Their 240 solver caches/results are independently hashed and reconciled to final_economics.json; learning receipts are covered by receipt_certification.json. All three tables retain the full operational learning bill. O1 preparation is one preselected online curriculum, frozen before evaluation.",
        "",
        table(
            [
                "Cache diagnostic cost",
                "Original ($)",
                "Repeated ($)",
                "Saving (%)",
            ],
            [
                [
                    label,
                    f"{c[before]:.8f}",
                    f"{c[after]:.8f}",
                    f"{100 * c[saving]:.6f}",
                ]
                for label, before, after, saving in (
                    (
                        "Six input fees",
                        "original_input",
                        "actual_input",
                        "input_saving",
                    ),
                    (
                        "Six total fees",
                        "original_total",
                        "actual_total",
                        "total_saving",
                    ),
                )
                for c in [data["diagnostics"]["cache"]]
            ],
        ),
        "",
        "The six cache-policy calls were already completed during the independent study. learning_cache_protocol.json preselects full_A2 reflection/curation at steps10/30 and reviews0/4. The exporter checks all twelve raw response hashes and requires exact payload equality except prompt_cache_options. Same input tokens and no reads/writes isolate the input tariff; output lengths/content vary. Six parseable outputs do not establish semantic equivalence or downstream proof performance. No full preparation bill is retrospectively reduced. Solver history can benefit from caching; this policy concerns one-shot learning requests.",
        "",
        "Parser diagnostics are sealed in parser_diagnostic.json, monolithic_parser_certification.json and parser_replay_certification.json. Previously valid role values are preserved. The monolithic repair tests saved serialization only, not future adaptive prompts. The proof-extraction replay changes zero benchmark records and retains the entire capped-response charge. context_repair_certification.json separately checks a structural proof repair; it does not repair the original failed trajectory or isolate knowledge loss.",
        "",
        "## Review coverage and disposition",
        "",
        "The final pass reviewed the long/short independent reports, diagnosis, all 26 matched historical contrasts, all 17 original historical contrasts, budget frontiers, fresh frozen/online recipes, preparation diagnostics and certificates. The table below accounts for all 43 historical comparisons; the sealed original files contain the full panel definitions. Numerical entries are descriptive inventory, not additional promoted performance claims. Reviewed p-values used in the report come from statistical_review.json or the identical paired implementation, never superseded narrative estimates.",
        "",
        table(
            ["Evidence family", "Location", "Decision"],
            [
                [
                    "Automation; fixed/adaptive books",
                    "Figures 1–2",
                    "Matched fresh core panels retained.",
                ],
                [
                    "B2 versus B1; S1 versus A2; six cache calls",
                    "Main learning page",
                    "Promoted with preparation costs and diagnostic scope.",
                ],
                [
                    "O1 and A0 allowance replay",
                    "Figures 3–4",
                    "Training and validation clearly separated.",
                ],
                [
                    "Other frozen books and online bills",
                    "Appendix B",
                    "Serving and ongoing learning accounted separately.",
                ],
                [
                    "Manual R1 edits and $0.09 replay",
                    "Appendix C",
                    "Training diagnostic with human input.",
                ],
                [
                    "Larger money/request limits; output/reset",
                    "Appendix D",
                    "Reproduced earlier controllers kept separate.",
                ],
                [
                    "Parsing and oversized feedback",
                    "Appendix F",
                    "Saved-output/compiled-proof diagnostics; no score replacement.",
                ],
                [
                    "A2 cost regression and retained false advice",
                    "Appendix G",
                    "Matched cost decomposition and checked local defects; no individual-rule coverage attribution.",
                ],
                [
                    "Paired cost uncertainty and transfer limits",
                    "Appendix H",
                    "Primary theorem analysis retained alongside family sensitivity, for both assisted and plain baselines.",
                ],
                [
                    "Short-book pilot headline",
                    "Appendix B",
                    "Full repeat did not sustain the pilot advantage.",
                ],
                [
                    "Older 55.5% bounded headline",
                    "Excluded",
                    "Its matching development baseline is absent from this independent census; no independently reconciled paired claim.",
                ],
                [
                    "Training B1 exact cost",
                    "Excluded",
                    "Unresolved invoice interval; never rendered as an exact bill.",
                ],
                [
                    "New Luna adaptive authorship; demo-only benefit",
                    "Appendix I, Q3/Q5",
                    "No matched result available.",
                ],
            ],
        ),
        "",
        table(
            [
                "Historical contrast",
                "Proofs control → arm",
                "Saved (%)",
                "Disposition",
                "Reason",
            ],
            [
                [
                    v["comparison"],
                    f"{v['baseline_solves']}/{v['n']} → {v['arm_solves']}/{v['n']}"
                    if v["complete"]
                    else "Incomplete",
                    f"{100 * v['saving']:.2f}"
                    if v["saving"] is not None
                    else "—",
                    v["location"],
                    v["reason"],
                ]
                for v in data["diagnostics"]["review_disposition"]
            ],
        ),
        "",
        "## Paper mechanisms and figure definitions",
        "",
        "[ACE §2.2–3](https://arxiv.org/html/2510.04618v3#S2.SS2) and the [pinned repository](https://github.com/ace-agent/ace/tree/"
        + UPSTREAM_COMMIT
        + ") define the reference mechanisms. A2 growth added 59 rules without duplicate merges or size rejections; later review could edit selected entries. The audit has no matched whole-memory rewriting treatment or length-only treatment. context_repair_certification.json concerns oversized verifier feedback on the original P1 failure, not context collapse through rewriting. A separately compiled repair never replaces that failed benchmark outcome.",
        "",
        "Figure 3 shows all sixteen recorded A0/O1 settings at $0.05, $0.075, $0.09 and $0.10 across training/validation. Lines connect measured settings without extrapolation. Figure 4 shows eight configurations previously introduced in the main story. Filled markers are original samples; open markers are controller replays. The successful-cost staircase and duplicate nominal-allowance figure remain in V1; they are not figures in V2.",
        "",
        "Three workflow diagrams explain rule additions, fixed-source learning and adaptive learning. The first concerns growth updates, not later Auditor edits. Fixed-source learning reads forty attempts recorded without a book; adaptive learning lets each updated book guide the next source attempt. Both freeze the book for evaluation. The diagrams introduce no new measurements.",
        "",
        "## Integrity and reproduction",
        "",
        "Run python -m obsolete.experiments.ace_independent_audit.writing_brief_v2 --check from examples/omphalos. It validates source seals, the three author/preparation protocols, raw hashes, complete panels, paired identities, the A0/A2 diagnosis, whole-pipeline proof/replay certificates, supplemental replay/proof coverage, six cache-diagnostic payload pairs, the exact open-question quotations, the 37-file V1 checkpoint and all five earlier dated V2 PDF checkpoints. Rebuild without --check; no API or prover launch occurs. Both Codex and Claude Code use the same commands.",
        "",
        "The user explicitly authorized reading benchmarks/testX.txt for category counts. The standalone writing_brief_v2_evidence.py --test-composition check command verifies only this list; the exporter reads its pinned aggregate record and retains the experiment package's closed-data guard. No listed statements, test results, protected challenge data, mixed seals or eager benchmark loaders are accessed. No test theorem identities are exported or joined to results. All experimental evidence remains scoped to trainX/validationX. The list hash and counts are in test_partition_composition.json and category_analysis.partitions.test; detailed source hashes and coordinates are in figure_data.json. checkpoint.json preserves the original exporter and report hashes.",
        "",
    ]
    inventory = data["open_questions"]
    lines.extend(
        [
            "## Unresolved claim inventory",
            "",
            "Appendix I groups repeated limitations into fifteen proposed studies. This inventory retains the exact report wording, with Markdown emphasis removed. These are proposed comparisons, not completed results. Each quote is checked against report.md on every build. Scope definitions and missing historical records are listed separately below.",
            "",
            table(
                ["Section", "Exact statement", "Proposed study"],
                [
                    [
                        item["section"],
                        "“" + item["quote"] + "”",
                        ", ".join(
                            f"[{q}](report.md#{q.lower()})"
                            for q in item["questions"]
                        ),
                    ]
                    for item in inventory["claims"]
                ],
            ),
            "",
            "### Evidence boundaries and archival gaps",
            "",
            table(
                ["Section", "Exact statement", "Treatment"],
                [
                    [
                        item["section"],
                        "“" + item["quote"] + "”",
                        item["treatment"],
                    ]
                    for item in inventory["boundaries"]
                ],
            ),
            "",
        ]
    )
    return "\n".join(lines)


def verify_checkpoint() -> None:
    for relative, expected in read(DEST / "checkpoint.json")["files"].items():
        if sha(ROOT / relative) != expected:
            raise ValueError(f"V1 checkpoint changed: {relative}")
    for relative, expected in read(DEST / "v2_checkpoints.json")[
        "files"
    ].items():
        if sha(ROOT / relative) != expected:
            raise ValueError(f"V2 checkpoint changed: {relative}")


def supplemental_comparisons(data: dict[str, Any]) -> dict[str, Any]:
    families = read(
        ROOT / "obsolete/experiments/campaigns/ace_independent_audit/families.json"
    )["mapping"]
    specs = (
        [
            (
                "supplement/money/" + arm,
                f"budget/{arm}/0.10",
                f"budget/{arm}/0.20",
            )
            for arm in ("nonace", "ace")
        ]
        + [
            (
                "supplement/book/" + cap,
                f"budget/nonace/{cap}",
                f"budget/ace/{cap}",
            )
            for cap in ("0.10", "0.20")
        ]
        + [
            (
                "supplement/demos/" + stage,
                f"demos/{stage}/control",
                f"demos/{stage}/package",
            )
            for stage in ("train", "validation")
        ]
        + [
            (
                "supplement/output/" + str(cap),
                f"output/nonace/{cap}",
                f"output/ace/{cap}",
            )
            for cap in (32768, 8192)
        ]
        + [
            (
                "supplement/output/joint",
                "output/nonace/8192",
                "output/ace/32768",
            ),
            ("supplement/reset/matched", "reset/control", "reset/ace"),
            ("supplement/reset/ordinary", "budget/nonace/0.10", "reset/ace"),
        ]
    )
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in data["supplement"]["records"]:
        groups.setdefault(row["panel"], []).append(row)
    return {
        name: dict(
            baseline=base,
            treatment=arm,
            theorem=clustered_comparison(groups[base], groups[arm], {}),
            family=clustered_comparison(groups[base], groups[arm], families),
        )
        for name, base, arm in specs
    }


def larger_budget_figure(data: dict[str, Any]) -> None:
    fig, ax = plt.subplots(figsize=(7.4, 2.35))
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.25, top=0.80)
    scatter_axes(
        ax,
        "Earlier implementation · 64 requests · validation",
        (1.30, 4.18),
        (53, 70),
    )
    for method, label, color, marker in (
        ("nonace", "Non-ACE", GRAY, "o"),
        ("ace", "ACE", TEAL, "D"),
    ):
        points = [
            data["supplement"]["panels"][f"budget/{method}/{cap}"]
            for cap in ("0.10", "0.20")
        ]
        ax.plot(
            [p["cost"] for p in points],
            [100 * p["solves"] / p["n"] for p in points],
            color=color,
            linewidth=1.2,
            linestyle="--" if method == "ace" else "-",
        )
        for p, cap in zip(points, ("0.10", "0.20"), strict=True):
            offset = (7, 10) if method == "nonace" else (-7, -18)
            point(ax, p, f"{label} · ${cap}", color, offset, marker)
    ax.set_xlabel("Total inference cost at common prices ($)")
    export(fig, "larger_budgets")


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate evidence without writing files",
    )
    args = parser.parse_args()
    data = inputs()
    data["supplement"] = supplement.load()
    data["diagnostics"] = supplement.diagnostics()
    data["open_questions"] = open_question_inventory()
    data["supplement"]["uncertainty"] = supplemental_comparisons(data)
    repairs = ast.parse(
        (
            ROOT / "obsolete/experiments/ace_independent_audit/rule_repairs.py"
        ).read_text()
    )
    data["repair_texts"] = next(
        ast.literal_eval(node.value)
        for node in repairs.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "REPAIRS" for t in node.targets
        )
    )
    data["scope"] = (
        "Main independent-audit panels plus reproduced development supplements. Only testX partition-list counts are included under explicit user authorization; no testX statements or results are accessed."
    )
    verify_checkpoint()
    if args.check:
        print(
            f"Evidence verified: {data['selected_paid_cells']} paid cells, "
            f"{data['selected_replay_scenarios']} budget replays; "
            f"{data['supplement']['observations']} supplemental observations; "
            f"{data['online']['attempts']} online attempts; six learning cache pairs; "
            "checkpoint unchanged; no writes or paid calls."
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
    with (DEST / "supplement_cells.csv").open("w", newline="") as stream:
        records = data["supplement"]["records"]
        fields = list(dict.fromkeys(k for r in records for k in r))
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    (DEST / "sources.md").write_text(sources_document(data))
    refresh_tables(data)
    style()
    implementation_flow()
    fixed_training_flow()
    adaptive_training_flow()
    baseline_figure(data)
    adaptive_figure(data)
    success_curves(data, actual_cost=True)
    configuration_map(data)
    larger_budget_figure(data)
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
            "mainfont:Caladea",
            "-V",
            "monofont:DejaVu Sans Mono",
            "-V",
            "colorlinks:true",
        ],
        cwd=DEST,
        check=True,
    )
    shutil.copyfile(
        DEST / "report.pdf", DEST / "ACE-V2-open-questions-2026-10-02.pdf"
    )
    print(
        "V2 exported: four main experiment figures, three workflow diagrams and one appendix figure."
    )


if __name__ == "__main__":
    run()
