"""Read reproduced development evidence for the V2 appendices.

Both harnesses use writing_brief_v2. This module never imports historical
drivers, dispatches a request, or opens a mixed campaign seal. Costs come
from the sealed independent census, including its cache-write accounting.
"""

import argparse
from copy import deepcopy
import gzip
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "obsolete/report/ace_independent_audit"
DEST = REPORT / "writing_brief_v2"
CAMPAIGNS = ROOT / "obsolete/experiments/campaigns"

SPECS = {
    "budget/nonace/0.10": (
        "ace_economy_20260916",
        "validation",
        "agentic",
        80,
    ),
    "budget/ace/0.10": ("ace_economy_20260916", "validation", "ace", 80),
    "budget/nonace/0.20": (
        "ace_economy_budget_20260916",
        "validation",
        "agentic",
        80,
    ),
    "budget/ace/0.20": ("ace_economy_20260916", "validation", "budget", 80),
    "demos/train/control": (
        "ace_revision_20260913",
        "train",
        "candidate__proof",
        40,
    ),
    "demos/train/package": ("ace_learning_20260914", "train", "B__proof", 40),
    "demos/validation/control": (
        "ace_revision_20260913",
        "validation",
        "candidate__proof",
        80,
    ),
    "demos/validation/package": (
        "ace_learning_20260914",
        "validation",
        "B__proof",
        80,
    ),
    "reset/control": (
        "ace_economy_session_20260916",
        "validation",
        "agentic_session",
        80,
    ),
    "reset/ace": ("ace_economy_20260916", "validation", "session", 80),
    **{
        f"output/{method}/{cap}": (
            "ace_x3_reproduction_20260918",
            "validation",
            f"{arm}_{cap}",
            80,
        )
        for method, arm in (("nonace", "none"), ("ace", "x3"))
        for cap in (32768, 8192)
    },
}


def read(path: Path) -> Any:
    return json.loads(path.read_text())


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def equal(a: float, b: float, label: str) -> None:
    if not math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-10):
        raise ValueError(f"Evidence mismatch: {label}: {a} != {b}")


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ids = {(r["theorem"], r["replicate"]) for r in rows}
    if len(ids) != len(rows) or not rows:
        raise ValueError("Missing or duplicated supplemental observations")
    solves = sum(r["solved"] for r in rows)
    cost = math.fsum(r["cost"] for r in rows)
    return dict(
        n=len(rows),
        solves=solves,
        cost=cost,
        cost_per_solve=cost / solves if solves else None,
        failure_cost=math.fsum(r["cost"] for r in rows if not r["solved"]),
        evidence="reproduced earlier development run",
    )


def load() -> dict[str, Any]:
    pinned = read(DEST / "supplement_manifest.json")["files"]
    for relative, expected in pinned.items():
        if sha(ROOT / relative) != expected:
            raise ValueError(f"Supplement source changed: {relative}")
    audit = read(REPORT / "artifact_manifest.json")
    review = {r["path"]: r["sha256"] for r in audit["review_files"]}
    raw_index = audit["local_raw_evidence"]["index"]
    if sha(ROOT / raw_index["path"]) != raw_index["sha256"]:
        raise ValueError("Independent raw inventory changed")
    census_hashes: dict[str, str] = {}
    with (ROOT / raw_index["path"]).open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["category"] == "scoped_historical_census":
                census_hashes[row["path"]] = row["sha256"]
    for relative, expected in census_hashes.items():
        if sha(ROOT / relative) != expected:
            raise ValueError("Sealed development census changed")
    for name in (
        "historical_catalog.json",
        "historical_proof_certification.json",
    ):
        path = REPORT / name
        if sha(path) != review[str(path.relative_to(ROOT))]:
            raise ValueError("Independent historical certificate changed")
    catalog = read(REPORT / "historical_catalog.json")
    proof_certificate = read(REPORT / "historical_proof_certification.json")
    if proof_certificate["failed_cells"]:
        raise ValueError("Historical proof certification is incomplete")
    compiled = {
        path
        for c in proof_certificate["certificates"]
        if c["passed"]
        for path in c["cells"]
    }
    allowed: dict[str, set[str]] = {}
    for stage in ("train", "validation"):
        allowed[stage] = {
            Path(line).stem
            for line in (ROOT / "benchmarks" / f"{stage}X.txt")
            .read_text()
            .splitlines()
            if line.strip() and not line.startswith("#")
        }
        if len(allowed[stage]) != 40:
            raise ValueError("Development partition changed")
    selected: dict[str, dict[str, Any]] = {}
    wanted: set[str] = set()
    for key, (campaign, stage, arm, n) in SPECS.items():
        prefix = "training" if stage == "train" else stage
        label = (
            arm + "__{theorem}__seed*"
            if key.startswith("output/")
            else prefix + "__" + arm + "__{theorem}__seed*"
        )
        candidates = [
            p
            for p in catalog["solver_panels"]
            if p["campaign"] == campaign
            and p["stage"] == stage
            and p["label"] == label
        ]
        if len(candidates) != 1:
            raise ValueError(f"Ambiguous supplemental panel: {key}")
        p = candidates[0]
        if not p["full_partition"] or p["n"] != n or p["missing_usage"]:
            raise ValueError("Incomplete or inexact supplemental panel")
        selected[key] = p
        wanted.update(p["cells"])
    capacity = read(
        CAMPAIGNS / "ace_capacity_20260912/mechanism_report_v2.json"
    )
    continuation_rows = [
        row
        for level in ("0", "1", "2")
        for row in capacity[level]["rows"]
        if row["profile"] in ("C", "E")
    ]
    if len(continuation_rows) != 96:
        raise ValueError("Continuation denominator changed")
    wanted.update(r["source"] for r in continuation_rows)
    raw: dict[str, dict[str, Any]] = {}
    for filename in ("raw_cells.jsonl", "exception_cells.jsonl"):
        with (REPORT / filename).open() as stream:
            for line in stream:
                row = json.loads(line)
                if row["path"] in wanted:
                    if row["path"] in raw:
                        raise ValueError("Ambiguous raw supplemental cell")
                    raw[row["path"]] = row
    if set(raw) != wanted:
        raise ValueError("Missing supplemental raw evidence")
    raw_hashes: dict[str, str] = {}
    for path, row in raw.items():
        stage = row["stage"]
        if stage not in allowed or row["theorem"] not in allowed[stage]:
            raise ValueError("Supplement escaped development scope")
        if not row["exact_cost"] or (row["solved"] and path not in compiled):
            raise ValueError("Uncertified supplemental cost or proof")
        for filename, field in (
            ("cache.yaml", "cache_sha"),
            ("result.yaml", "result_sha"),
        ):
            if row[field] is None:
                if (
                    filename != "result.yaml"
                    or row.get("status") != "platform_error"
                ):
                    raise ValueError("Uncertified missing result")
                exception = ROOT / path / "exception.txt"
                if exception.read_text() != row["exception"]:
                    raise ValueError("Retained failure diagnostic changed")
                raw_hashes[str(exception.relative_to(ROOT))] = sha(exception)
                continue
            relative = path + "/" + filename
            actual = sha(ROOT / relative)
            if actual != row[field]:
                raise ValueError(f"Supplement raw file changed: {relative}")
            raw_hashes[relative] = actual
    replayed: dict[str, set[str]] = {}
    for campaign, filename in (
        ("ace_economy_20260916", "replay.json"),
        ("ace_economy_budget_20260916", "replay.json"),
        ("ace_learning_20260914", "replays/254.json"),
        ("ace_revision_20260913", "replays/319.json"),
        ("ace_economy_session_20260916", "replay.json"),
        ("ace_x3_reproduction_20260918", "verification/replay.json"),
    ):
        result = read(CAMPAIGNS / campaign / filename)
        if not result["passed"] or result["paid_calls"] != 0:
            raise ValueError("Supplement replay not certified")
        replayed[campaign] = {
            r["cell"] for r in result["cells"] if r["passed"]
        }
    records: list[dict[str, Any]] = []
    panels: dict[str, Any] = {}
    for key, p in selected.items():
        group: list[dict[str, Any]] = []
        for path in p["cells"]:
            row = raw[path]
            if Path(path).name not in replayed[p["campaign"]]:
                raise ValueError("A displayed attempt lacks exact replay")
            cfg = row["config"]
            expected_cap = (
                float(key.rsplit("/", 1)[1])
                if key.startswith("budget/")
                else 0.10
            )
            if (
                cfg["budget"]["num_requests"] != 64
                or cfg["budget"]["price"] != expected_cap
            ):
                raise ValueError("Supplement budget contract changed")
            group.append(
                dict(
                    panel=key,
                    stage=row["stage"],
                    theorem=row["theorem"],
                    replicate=row["seed"],
                    solved=row["solved"],
                    cost=row["costs"]["price"],
                    raw_directory=path,
                    campaign=row["campaign"],
                    allowance=expected_cap,
                    requests=64,
                )
            )
        expected = {
            (t, seed)
            for t in allowed[p["stage"]]
            for seed in ((0,) if p["stage"] == "train" else (0, 1))
        }
        if {(r["theorem"], r["replicate"]) for r in group} != expected:
            raise ValueError(
                "Supplement cell identities differ from full panel"
            )
        panel = summary(group)
        equal(panel["cost"], p["cost"], key)
        equal(panel["solves"], p["solves"], key)
        panels[key] = panel
        records.extend(group)
    verified_paths: set[str] = set()
    for suffix in ("mechanisms", "headroom1", "headroom2"):
        replay = read(
            CAMPAIGNS / "ace_capacity_20260912" / f"replay_{suffix}.json"
        )
        if not replay["all_passed"]:
            raise ValueError("Continuation replay failed")
        for row in replay["results"]:
            if not row["passed"] or row["http_calls"]:
                raise ValueError("Continuation replay made a new request")
            verified_paths.add(row["source"])
    protocol = read(CAMPAIGNS / "ace_capacity_20260912/protocol.json")
    conservation = read(
        CAMPAIGNS / "ace_capacity_20260912/prefix_cost_conservation.json"
    )
    for row in conservation:
        equal(row["difference"], 0, "continuation prefix cost conservation")
    expected_cases = set(protocol["diagnostic_panel"])
    continuation_groups: dict[str, list[dict[str, Any]]] = {}
    for observed in continuation_rows:
        path = observed["source"]
        row = raw[path]
        if path not in verified_paths or row["solved"] != observed["solved"]:
            raise ValueError("Continuation evidence disagrees")
        model = observed["model"].removeprefix("gpt-5.6-")
        level = observed["level"]
        key = f"continuation/{model}/{observed['profile']}/{level}"
        record = dict(
            panel=key,
            stage="train",
            theorem=row["theorem"],
            replicate=0,
            solved=row["solved"],
            cost=row["costs"]["price"],
            raw_directory=path,
            campaign=row["campaign"],
            allowance=(0.10 if model == "luna" else 1.0) * (2 if level else 1),
            requests=128 if level == 2 else 64,
            carried=observed["carried"],
            failed=observed["failed"],
        )
        continuation_groups.setdefault(key, []).append(record)
        records.append(record)
    for key, group in continuation_groups.items():
        if len(group) != 8 or {r["theorem"] for r in group} != expected_cases:
            raise ValueError("Incomplete continuation panel")
        panels[key] = summary(group)
    return dict(
        panels=panels,
        records=records,
        raw_file_hashes=raw_hashes,
        source_hashes=pinned,
        census_hashes=census_hashes,
        unique_execution_directories=len(wanted),
        observations=len(records),
        earlier_panel_attempts=sum(p["n"] for p in selected.values()),
        continuation_observations=96,
        continuation_unique_attempts=len(
            {r["source"] for r in continuation_rows}
        ),
        pricing="Independent census: standard US tariff dated 2026-09-19, including recorded cache reads and writes. Reconstructed costs are distinct from the older controller's allowance accounting.",
        evidence="Exact recorded replays plus independently compiled successful proofs; no new model sampling. Continuations count the entire saved prefix once in each cumulative level.",
        paid_calls=0,
    )


def verify_cache_pair(
    original: dict[str, Any], diagnostic: dict[str, Any]
) -> None:
    """Require identical model-visible inputs for the cache diagnostic."""
    expected = deepcopy(original["payload"])
    expected.setdefault("extra_body", {})["prompt_cache_options"] = {
        "mode": "explicit"
    }
    if diagnostic["payload"] != expected:
        raise ValueError("Learning cache diagnostic changed model input")


def diagnostics() -> dict[str, Any]:
    """Read sealed diagnostics without importing their experiment drivers."""
    manifest = read(REPORT / "artifact_manifest.json")
    sealed = {r["path"]: r["sha256"] for r in manifest["review_files"]}
    names = (
        "learning_cache_diagnostic.json",
        "learning_scope_certification.json",
        "receipt_certification.json",
        "monolithic_parser_certification.json",
        "parser_replay_certification.json",
        "reproduction_output_cap_diagnosis.json",
        "historical_matched_comparisons.json",
        "historical_original_comparisons.json",
    )
    paths = {name: REPORT / name for name in names}
    paths["role_parser"] = (
        CAMPAIGNS / "ace_independent_audit/parser_diagnostic.json"
    )
    hashes: dict[str, str] = {}
    data: dict[str, Any] = {}
    for name, path in paths.items():
        relative = str(path.relative_to(ROOT))
        digest = sha(path)
        if sealed.get(relative) != digest:
            raise ValueError("Diagnostic source changed: " + relative)
        hashes[relative] = digest
        data[name] = read(path)
    if not data["receipt_certification.json"]["passed"]:
        raise ValueError("Learning receipts are not certified")
    scope = data["learning_scope_certification.json"]
    if not scope["passed"] or scope["author_diagnostic_sources"] != 6:
        raise ValueError("Learning diagnostic scope is not certified")
    cache = data["learning_cache_diagnostic.json"]
    if len(cache["results"]) != 6 or cache["benchmark_cells"] != 0:
        raise ValueError("Unexpected learning cache diagnostic")
    raw_hashes: dict[str, str] = {}
    for row in cache["results"]:
        source = row["source"]
        original_path = (
            CAMPAIGNS / "ace_independent_audit" / source["response_file"]
        )
        actual_path = (
            CAMPAIGNS
            / "ace_independent_audit/responses"
            / row["cell"]
            / (row["receipt"] + ".json.gz")
        )
        for path, expected in (
            (original_path, source["response_sha"]),
            (actual_path, row["raw_sha"]),
        ):
            digest = sha(path)
            if digest != expected:
                raise ValueError("Learning diagnostic response changed")
            raw_hashes[str(path.relative_to(ROOT))] = digest
        with gzip.open(original_path, "rt") as stream:
            original = json.load(stream)
        with gzip.open(actual_path, "rt") as stream:
            actual = json.load(stream)
        verify_cache_pair(original, actual)
        if not (
            row["parsing"]["valid"]
            and row["identical_input_tokens"]
            and row["no_cache_reads_or_writes"]
        ):
            raise ValueError("Learning diagnostic outcome changed")
    for field, key in (
        ("original", "original_total"),
        ("actual", "actual_total"),
    ):
        equal(
            math.fsum(r[field]["price"] for r in cache["results"]),
            cache[key],
            "six-call total",
        )
        equal(
            math.fsum(r[field]["input_cost"] for r in cache["results"]),
            cache["input_cost"][field],
            "six-call input cost",
        )
    monolithic = data["monolithic_parser_certification.json"]
    parser = data["role_parser"]
    proof = data["parser_replay_certification.json"]
    if (
        not monolithic["common_valid_values_unchanged"]
        or not parser["valid_output_semantics_preserved"]
        or proof["benchmark_outcomes_changed"]
        or any(x["paid_calls"] for x in (monolithic, parser, proof))
        or any(r["paid_calls"] for r in proof["replays"])
    ):
        raise ValueError("Parser diagnostic scope changed")
    return dict(
        source_hashes=hashes,
        raw_file_hashes=raw_hashes,
        cache=dict(
            calls=cache["calls"],
            valid_outputs=cache["valid_outputs"],
            original_input=cache["input_cost"]["original"],
            actual_input=cache["input_cost"]["actual"],
            input_saving=cache["input_cost"]["saving"],
            original_total=cache["original_total"],
            actual_total=cache["actual_total"],
            total_saving=1 - cache["actual_total"] / cache["original_total"],
            benchmark_cells=0,
        ),
        role_parser=parser["stats"],
        monolithic_parser={
            k: v
            for k, v in monolithic.items()
            if not isinstance(v, (dict, list))
        },
        proof_parser=proof,
        output_limits={
            k: v
            for k, v in data["reproduction_output_cap_diagnosis.json"].items()
            if k not in ("cells", "first_shadow_denials")
        },
        review_disposition=historical_disposition(data),
        paid_calls=0,
    )


def historical_disposition(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Account for every contrast in the audit's two historical inventories."""
    rows: list[dict[str, Any]] = []
    for record in data["historical_matched_comparisons.json"]:
        name = record["comparison"]
        base, arm = record["baseline"], record["arm"]
        location = "Evidence index"
        reason = "Earlier recipe; fresh matched panels lead the main report."
        if name in ("economy/ace_vs_ordinary", "economy/budget_matched"):
            location, reason = (
                "Appendix D.1",
                "Matched book and money controls retained.",
            )
        elif name in (
            "economy/session_vs_ordinary",
            "economy/session_matched",
        ):
            location, reason = (
                "Appendix D.4",
                "Both ordinary and reset controls retained.",
            )
        elif name.startswith("reproduction/"):
            location, reason = (
                "Appendix D.3",
                "Complete output-limit factorial retained.",
            )
        elif name.startswith("attribution_terra/"):
            reason = "Different solver cost class; the separate capacity diagnostic appears in D.2."
        elif name.startswith("refinement/"):
            reason = "Control-dependent trade-offs; reset control lesson retained in D.4."
        elif name.startswith(("sanitized/", "thesis/")):
            reason = "No cost advantage over the ordinary reference; matched-control gains remain in this index."
        elif name.startswith("historical_online/"):
            reason = "The independent study's complete online recipes and learning bills are in B."
        rows.append(
            dict(
                comparison=name,
                complete=True,
                n=base["n"],
                baseline_solves=base["solves"],
                arm_solves=arm["solves"],
                saving=1 - arm["cost"] / base["cost"],
                location=location,
                reason=reason,
            )
        )
    for record in data["historical_original_comparisons.json"]:
        name = record["campaign"] + "/" + record["identity"][:10]
        location = "Evidence index"
        reason = "Earlier overlapping recipe; no fresh main-study ablation of this change."
        if not record["complete"]:
            reason = "Incomplete paired panel; excluded from outcome claims."
        elif "mono" in record["campaign"]:
            location, reason = (
                "Appendix F",
                "Serialization diagnosis retained; original score cannot isolate context collapse.",
            )
        rows.append(
            dict(
                comparison=name,
                complete=record["complete"],
                n=record.get("n"),
                baseline_solves=record.get("baseline_solves"),
                arm_solves=record.get("arm_solves"),
                saving=record.get("saving"),
                location=location,
                reason=reason,
            )
        )
    if len(rows) != 43:
        raise ValueError("Historical comparison inventory changed")
    return rows


def partition_composition(raw: bytes) -> dict[str, Any]:
    """Summarize a partition list without opening its referenced files."""
    counts = dict.fromkeys(
        (
            "imo",
            "aime",
            "amc",
            "mathd/algebra",
            "mathd/numbertheory",
            "induction",
            "algebra",
        ),
        0,
    )
    names: set[str] = set()
    for line in raw.decode().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        statement = Path(line)
        parts = statement.parts
        if (
            len(parts) < 4
            or parts[0] != "miniF2F"
            or parts[1] not in ("valid", "test")
            or statement.suffix != ".v"
        ):
            raise ValueError("Unexpected testX partition entry")
        category = "/".join(parts[2:-1])
        if category not in counts or statement.stem in names:
            raise ValueError("Unknown category or duplicate testX entry")
        names.add(statement.stem)
        counts[category] += 1
    if len(names) != 40:
        raise ValueError("testX composition requires forty unique entries")
    return dict(
        path="benchmarks/testX.txt",
        sha256=hashlib.sha256(raw).hexdigest(),
        problems=len(names),
        categories=counts,
        scope="User-authorized partition-list composition only; no statements or results read, and no theorem identities exported.",
    )


def composition_command() -> None:
    """Use by file path: this explicitly authorized read is not a campaign.

    Guille authorized the testX list for report composition on 1 October.
    Keep the existing experiment-package guard unchanged. This standalone
    command imports no experiment drivers and reads no listed statements.
    Both harnesses use the same command documented in the report README.
    """
    parser = argparse.ArgumentParser(description=composition_command.__doc__)
    parser.add_argument(
        "--test-composition", choices=("write", "check"), required=True
    )
    args = parser.parse_args()
    record = partition_composition(
        (ROOT / "benchmarks/testX.txt").read_bytes()
    )
    path = DEST / "test_partition_composition.json"
    if args.test_composition == "write":
        path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    elif json.loads(path.read_text()) != record:
        raise ValueError("Recorded test composition no longer matches list")
    print(
        "Verified test composition: 40 entries; no statements or results read."
    )


if __name__ == "__main__":
    composition_command()
