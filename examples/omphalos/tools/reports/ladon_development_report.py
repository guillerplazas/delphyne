"""Export complete and censored Ladon panels without changing frozen hosts.

Both harnesses: python -m tools.reports.ladon_development_report CAMPAIGN.
This read-only consumer keeps the full summary and every registered cell.
Missing economic measurements remain unavailable in tables and figures.
"""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from typing import Any

from runtime.paths import OMPHALOS_ROOT
from ladon.v2.artifacts import digest, file_sha, save


def arms(report: dict[str, Any]) -> list[dict[str, Any]]:
    requests: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for request in report["requests"]:
        if request["role"] == "solver":
            requests[
                request["stage"], request["request"].split(":")[0]
            ].append(request)
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for cell in report["cells"]:
        grouped[cell["stage"], cell["arm"]].append(cell)
    rows: list[dict[str, Any]] = []
    for (stage, arm), cells in grouped.items():
        calls = [
            q
            for c in cells
            for q in requests[
                stage,
                digest(
                    {
                        "problem": c["problem"],
                        "replicate": c["replicate"],
                        "arm": arm,
                        "partition": stage,
                    }
                ),
            ]
        ]
        unknown = sum(q["cost"] is None for q in calls)
        attempted = sum(c["state"] != "not_started" for c in cells)
        complete = sum(
            c["state"] in ("complete", "failed") and c["cost"] is not None
            for c in cells
        )
        lower = sum(q["cost"] or 0 for q in calls)
        rows.append(
            {
                "stage": stage,
                "arm": arm,
                "registered": len(cells),
                "attempted": attempted,
                "complete_cost_cells": complete,
                "censored_cells": sum(c["state"] == "censored" for c in cells),
                "other_unfinished_cells": sum(
                    c["state"]
                    not in ("complete", "failed", "censored", "not_started")
                    for c in cells
                ),
                "unstarted": len(cells) - attempted,
                "certified_proofs": sum(c["solved"] for c in cells),
                "cost_qualified_proofs": sum(
                    c["qualified_solve"] for c in cells
                ),
                "requests": len(calls),
                "unpriced_requests": unknown,
                "known_cost_lower_bound": lower,
                "complete_panel_cost": lower
                if complete == len(cells) and not unknown
                else None,
            }
        )
    return rows


def markdown(report: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    usage = report["new_total"]
    lines = [
        f"# Ladon development study — {report['campaign']}",
        "",
        f"Collection status: **{report['status']}**. No default promotion.",
        "",
        f"Logical-study admissions: **{usage['requests']}**, including inherited requests once. Known normalized lower bound: **${usage['recorded_cost_lower_bound']:.8f}**; unpriced requests: **{usage['unknown_cost_requests']}**. API cash charges: **$0**.",
        "",
        "Counts describe observed execution. Missing costs are not zero; an incomplete panel cannot earn an economic verdict. During execution, unpriced requests include pending calls as well as terminal unknown receipts. Use ladon_live for that distinction and current process evidence.",
        "",
    ]
    for stage in ("qualification", "train", "validation"):
        selected = [r for r in rows if r["stage"] == stage]
        if not selected:
            continue
        lines += [
            f"## {stage.capitalize()}",
            "",
            "| Arm | Attempted / registered | Complete costs | Censored | Other unfinished | Certified / cost-qualified proofs | Unpriced requests | Known cost lower bound |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in selected:
            lines.append(
                f"| {r['arm']} | {r['attempted']}/{r['registered']} | {r['complete_cost_cells']} | {r['censored_cells']} | {r['other_unfinished_cells']} | {r['certified_proofs']}/{r['cost_qualified_proofs']} | {r['unpriced_requests']} | ${r['known_cost_lower_bound']:.6f} |"
            )
        lines.append("")
    for title, outcome in (
        ("Training selection", report.get("selection")),
        ("Development evaluation", report.get("outcome")),
    ):
        comparisons: dict[str, Any] = (
            outcome.get("reports", {}) if outcome else {}
        )
        lines += [f"## {title}", ""]
        if not comparisons:
            lines += [
                "No completed comparison is available at this checkpoint.",
                "",
            ]
        for name, comparison in comparisons.items():
            if not comparison["complete"]:
                lines += [
                    f"- **{name}: inconclusive and ineligible.** Required paired measurements are incomplete; cost ratio, effect interval and primary p-value are unavailable.",
                    "",
                ]
                continue
            p = comparison.get("primary_p_holm")
            lines += [
                f"- **{name}: {comparison['practical']['decision']}.** Qualified solves: {comparison['solved_b']}/{comparison['cells']} versus {comparison['solved_a']}/{comparison['cells']}; cost ratio {comparison['cost_ratio']}; primary Holm p={format(p, '.4g') if p is not None else 'not applicable at this stage'}.",
                f"  90% theorem-clustered intervals: coverage difference {comparison['effect_ci90']}; cost ratio {comparison['cost_ratio_ci90']}.",
                "",
            ]
    lines += [
        "## Interpretation",
        "",
        *["- " + s for s in report["limitations"]],
        "",
        "The full summary, registered cells, individual requests and research opportunities are exported alongside these tables. Cost-qualified proof counts apply the original normalized stopping/scoring threshold. Training is exploratory; validationX is reused development data.",
        "",
    ]
    return "\n".join(lines)


def export(report: dict[str, Any], output: Path) -> Path:
    provenance = {
        "report_sha256": digest(report),
        "exporter_sha256": file_sha(Path(__file__)),
        "fresh_inference": 0,
    }
    folder = output / digest(provenance)[:16]
    index = folder / "manifest.json"
    if index.exists():
        prior = json.loads(index.read_text())
        if any(file_sha(folder / name) != sha for name, sha in prior.items()):
            raise ValueError("Development export changed")
        return folder
    rows = arms(report)
    save(folder / "exporter.json", provenance)
    save(folder / "summary.json", report)
    (folder / "summary.md").write_text(markdown(report, rows))
    for name, values in (
        ("arms", rows),
        ("cells", report["cells"]),
        ("requests", report["requests"]),
        ("opportunities", report["opportunities"]),
    ):
        with (folder / (name + ".csv")).open("w", newline="") as stream:
            fields = list(dict.fromkeys(k for v in values for k in v))
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(
                {
                    k: json.dumps(v, sort_keys=True)
                    if isinstance(v, (dict, list))
                    else v
                    for k, v in row.items()
                }
                for row in values
            )
    save(
        index,
        {p.name: file_sha(p) for p in sorted(folder.iterdir()) if p.is_file()},
    )
    return folder


def main() -> None:
    from runtime.development_only import install

    install()
    from ladon.v2.study_report import summarize

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
    folder = (base / args.campaign).resolve()
    if folder.parent != base.resolve():
        raise ValueError("Expected one Ladon campaign name")
    report = summarize(folder)
    destination = export(report, args.output)
    print(
        json.dumps({**report, "export_directory": str(destination)}, indent=2)
    )


if __name__ == "__main__":
    main()
