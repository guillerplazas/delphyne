"""Read-only reporting for a fixed, explicitly authorized Ladon cohort.

Both harnesses: python -m tools.reports.ladon_cohort followup-20260928
Add --output report/ladon_v2/followup-20260928 to save a hashed export.
This command cannot launch or resume inference.
"""
# ruff: noqa: E402 -- guard closed datasets before experiment imports

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from runtime.development_only import install

install()

from runtime.paths import OMPHALOS_ROOT
from ladon.v2.artifacts import digest, file_sha, save
from ladon.v2.summary import combine, summarize

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"


def report(folder: Path) -> dict[str, Any]:
    authorization = json.loads((folder / "authorization.json").read_text())
    names = authorization["runs"]
    if len(names) != authorization["run_ceiling"] or len(set(names)) != len(
        names
    ):
        raise ValueError("Cohort must list every distinct authorized run")
    runs: list[dict[str, Any]] = []
    histories: dict[str, dict[str, Any]] = {}
    for name in names:
        path = (BASE / name).resolve()
        if not path.is_relative_to(BASE) or path == BASE:
            raise ValueError("Run must be inside the Ladon v2 archive")
        if not (path / "study.json").exists():
            runs.append(
                {"campaign": name, "status": "not_started", "terminal": False}
            )
            continue
        value = summarize(path)
        exit_file = path / "run-exit.json"
        value["terminal"] = exit_file.exists()
        value["run_exit"] = (
            json.loads(exit_file.read_text()) if exit_file.exists() else None
        )
        for candidate in value["candidates"]:
            if candidate["source"] == "reused":
                key = digest(candidate["origin"])
                bill = candidate["historical_accounting"]
                if key in histories and histories[key] != bill:
                    raise ValueError(
                        "Conflicting historical receipt accounting"
                    )
                histories[key] = bill
        runs.append(value)
    measured = [run for run in runs if "new_consumption" in run]
    totals = combine([run["new_consumption"] for run in measured])
    return {
        "schema_version": 2,
        "cohort": folder.name,
        "authorization_sha256": file_sha(folder / "authorization.json"),
        "operational_amendments": {
            path.name: file_sha(path)
            for path in sorted(folder.glob("operational-amendment-*.json"))
        },
        "run_ceiling": authorization["run_ceiling"],
        "benchmark_attempt_ceiling": authorization[
            "benchmark_attempt_ceiling"
        ],
        "fresh_research_request_ceiling": authorization[
            "fresh_research_request_ceiling"
        ],
        "terminal_runs": sum(run["terminal"] for run in runs),
        "finished_runs": sum(run.get("finished", False) for run in runs),
        "registered_cells": sum(run["registered_cells"] for run in measured),
        "attempted_cells": sum(run["attempted_cells"] for run in measured),
        "new_consumption": totals,
        "new_research": combine([run["new_research"] for run in measured]),
        "new_solver": combine([run["new_solver"] for run in measured]),
        "historical_research_unique": combine(list(histories.values())),
        "historical_origins": len(histories),
        "api_charge": sum(run["api_charge"] for run in measured)
        if all(run["api_charge"] is not None for run in measured)
        else None,
        "proposal_yield": {
            (
                "fresh_registered_mechanism_gate_rejections"
                if key == "fresh_mechanism_failures"
                else key
            ): sum(run["proposal_yield"][key] for run in measured)
            for key in (
                "fresh_requests",
                "fresh_retained",
                "fresh_gates_passed",
                "fresh_mechanism_failures",
                "fresh_validated",
                "fresh_validation_practical_successes",
            )
        },
        "runs": runs,
        "limitations": [
            "Four fixed opportunities; failures and censored attempts remain in the record.",
            "Repeated hints and theorem panels do not sample independent research tasks.",
            "Each complete solver panel has its own matched comparison; no pooled p-value.",
            "Historical research cost is counted once per unique origin, separately from new usage.",
            "Subscription normalization is not a cash charge or attributable quota percentage.",
            "An unresolved receipt keeps total cost unknown; recorded cost is only a lower bound.",
            "Registered gate rejections are preserved decisions; adjudicated host false positives must not be labeled proposal defects.",
            "ValidationX is exposed development data; testX and protected challenge remain closed.",
        ],
    }


def rows(value: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "campaign": run["campaign"],
            "status": run["status"],
            "terminal": run["terminal"],
            "attempted_cells": run.get("attempted_cells", 0),
            "registered_cells": run.get("registered_cells", 0),
            "research_requests": run.get("new_research", {}).get(
                "requests", 0
            ),
            "research_cost": run.get("new_research", {}).get("cost"),
            "solver_cost": run.get("new_solver", {}).get("cost"),
            "new_cost": run.get("new_consumption", {}).get("cost"),
            "recorded_cost_lower_bound": run.get("new_consumption", {}).get(
                "recorded_cost_lower_bound"
            ),
            "unknown_cost_requests": run.get("new_consumption", {}).get(
                "unknown_cost_requests", 0
            ),
        }
        for run in value["runs"]
    ]


def export(value: dict[str, Any], destination: Path) -> Path:
    root = destination.resolve() / digest(value)[:16]
    if not root.is_relative_to(OMPHALOS_ROOT):
        raise ValueError("Exports must stay inside Omphalos")
    if (root / "manifest.json").exists():
        frozen = json.loads((root / "manifest.json").read_text())
        if frozen["report_digest"] != digest(value) or any(
            file_sha(root / name) != sha
            for name, sha in frozen["files"].items()
        ):
            raise ValueError("Cohort export changed after sealing")
        return root
    save(root / "cohort.json", value)
    table = rows(value)
    with (root / "runs.csv").open("w", newline="") as stream:
        writer: csv.DictWriter[str] = csv.DictWriter(
            stream, fieldnames=list(table[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(table)
    lines = [
        "# Ladon four-run follow-up",
        "",
        f"Terminal runs: {value['terminal_runs']}/{value['run_ceiling']}; complete studies: {value['finished_runs']}.",
        f"New API-equivalent cost: {_cost(value['new_consumption'])}; API charges: {value['api_charge']}.",
        f"Historical preparation, unique origins only: {value['historical_research_unique']['cost']}.",
        "",
        "| Run | Status | Attempts / registered | Fresh research requests | Recorded normalized cost | Unknown receipts |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in table:
        recorded = row["recorded_cost_lower_bound"]
        cost_label = "not started" if recorded is None else f"${recorded:.8f}"
        lines.append(
            f"| {row['campaign']} | {row['status']} | {row['attempted_cells']} / {row['registered_cells']} | {row['research_requests']} | {cost_label} | {row['unknown_cost_requests']} |"
        )
    lines += [
        "",
        "## Interpretation",
        "",
        *[f"- {item}" for item in value["limitations"]],
        "",
    ]
    (root / "cohort.md").write_text("\n".join(lines))
    _figure(value, root)
    save(
        root / "manifest.json",
        {
            "report_digest": digest(value),
            "files": {
                path.name: file_sha(path)
                for path in sorted(root.iterdir())
                if path.is_file()
            },
        },
    )
    return root


def _cost(bill: dict[str, Any]) -> str:
    if bill["cost"] is None:
        return (
            f"unknown (recorded lower bound "
            f"${bill['recorded_cost_lower_bound']:.8f}; "
            f"{bill['unknown_cost_requests']} unresolved receipt(s))"
        )
    return f"${bill['cost']:.8f}"


def _figure(value: dict[str, Any], root: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plotting: Any = plt
    fig, ax = plotting.subplots(figsize=(7, 4), layout="constrained")
    labels = [f"Run {index + 1}" for index in range(len(value["runs"]))]
    research = [
        run.get("new_research", {}).get("recorded_cost_lower_bound", 0)
        for run in value["runs"]
    ]
    solver = [
        run.get("new_solver", {}).get("recorded_cost_lower_bound", 0)
        for run in value["runs"]
    ]
    ax.bar(labels, research, label="Research", color="#32658d")
    ax.bar(labels, solver, bottom=research, label="Solver", color="#d99142")
    ax.set(
        ylabel="Recorded API-equivalent dollars",
        title="Four-run follow-up: new resource use",
    )
    ax.legend()
    totals = [r + s for r, s in zip(research, solver)]
    ax.set_ylim(0, max(max(totals, default=0) * 1.3, 0.1))
    for index, (run, total) in enumerate(zip(value["runs"], totals)):
        unknown = run.get("new_consumption", {}).get(
            "unknown_cost_requests", 0
        )
        label = f"${total:.4f}"
        if unknown:
            label += f"\n+ {unknown} unknown receipt(s)"
        if "new_consumption" not in run:
            label = "Not started"
        ax.annotate(
            label,
            (index, total),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )
    historical = value["historical_research_unique"][
        "recorded_cost_lower_bound"
    ]
    fig.supxlabel(
        f"Historical preparation: ${historical:.5f}, shared once and excluded from these bars"
    )
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(root / f"consumption.{suffix}", dpi=160)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    folder = (BASE / args.cohort).resolve()
    if not folder.is_relative_to(BASE) or folder == BASE:
        raise ValueError("Cohort must be inside the Ladon v2 archive")
    value = report(folder)
    if args.output:
        print(export(value, args.output))
    print(
        json.dumps(
            {key: item for key, item in value.items() if key != "runs"},
            indent=2,
        )
    )
    print(json.dumps(rows(value), indent=2))


if __name__ == "__main__":
    main()
