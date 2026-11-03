"""Export the corrected gates and fixed offline runtime study, without LLMs.

Both harnesses: python -m tools.reports.ladon_continuation_review.
Only the named Ladon report and candidate artifacts are read. Failed original
gate results remain unchanged; corrected checks are a separate observation.
"""

import csv
import json
from pathlib import Path
import statistics
from typing import Any

from runtime.paths import OMPHALOS_ROOT
from ladon.v2.artifacts import file_sha, save


def build() -> Path:
    name = "research-continuation-20260928-r2"
    report = OMPHALOS_ROOT / "report/ladon_v2" / name
    campaign = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2" / name
    micro = report / "offline-evaluation/microbenchmark"
    registration = json.loads((micro / "registration.json").read_text())
    result = json.loads((micro / "result.json").read_text())
    rows = [
        json.loads(p.read_text())
        for p in sorted((micro / "measurements").glob("*.json"))
    ]
    indexed = {
        (r["case"], r["repeat"], r["temperature"], r["arm"]): r for r in rows
    }
    expected = {
        (c["id"], rep, temperature, arm)
        for c in registration["cases"]
        for rep in range(registration["repetitions"])
        for temperature in registration["temperatures"]
        for arm in ("control", "candidate")
    }
    if set(indexed) != expected or len(rows) != len(expected):
        raise ValueError("Offline runtime panel is incomplete or duplicated")
    pairs: list[dict[str, Any]] = []
    for case in registration["cases"]:
        for temperature in registration["temperatures"]:
            for rep in range(registration["repetitions"]):
                a = indexed[case["id"], rep, temperature, "control"]
                b = indexed[case["id"], rep, temperature, "candidate"]
                pairs.append(
                    {
                        "case": case["id"],
                        "theorem": case["theorem"],
                        "temperature": temperature,
                        "repeat": rep,
                        "control_seconds": a["seconds"],
                        "candidate_seconds": b["seconds"],
                        "ratio": b["seconds"] / a["seconds"],
                        "removed_tactics": len(a["commands"])
                        - len(b["commands"]),
                        "parity": a["feedback"] == b["feedback"]
                        and a["proof"] == b["proof"]
                        and all(r.get("certificate", True) for r in (a, b)),
                    }
                )
    gates: list[dict[str, Any]] = []
    for path in sorted((report / "corrected-gates").glob("*.json")):
        gate = json.loads(path.read_text())
        original = campaign / "candidates" / path.stem
        if file_sha(original / "candidate.json") != gate["candidate_sha256"]:
            raise ValueError("Candidate changed after its gate audit")
        gates.append(
            {
                "candidate": path.stem,
                "passed": gate["result"]["passed"],
                "scenarios": len(gate["result"]["scenarios"]),
                "candidate_code_changed": gate["candidate_code_changed"],
                "evidence_sha256": file_sha(path),
            }
        )
    output = report / "post-repair"
    output.mkdir(exist_ok=True)
    review = {
        "fresh_inference": 0,
        "corrected_gates": gates,
        "microbenchmark": {
            k: v for k, v in result.items() if k != "certificates"
        },
        "distinct_theorems": len({p["theorem"] for p in pairs}),
        "paired_measurements": pairs,
        "limitation": "Six proof inputs from three easy qualification theorems; five paired repeats per input/temperature. Runtime ratios do not measure solver cost or coverage. Original failed gates remain in the stopped campaign.",
    }
    save(output / "review.json", review)
    index = output / "manifest.json"
    if index.exists():
        previous = json.loads(index.read_text())
        if any(
            file_sha(output / name) != sha for name, sha in previous.items()
        ):
            raise ValueError("Existing review export changed")
        return output
    with (output / "runtime-pairs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(pairs[0]))
        writer.writeheader()
        writer.writerows(pairs)

    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    # Matplotlib's variadic plotting kwargs are incompletely typed.
    plot: Any = plt
    fig, ax = plot.subplots(figsize=(8.5, 4.2), constrained_layout=True)
    for i, temperature in enumerate(("cold", "warm")):
        values = [p["ratio"] for p in pairs if p["temperature"] == temperature]
        offsets = [(j % 6 - 2.5) * 0.04 for j in range(len(values))]
        ax.scatter([i + offset for offset in offsets], values, alpha=0.5, s=20)
        median = statistics.median(values)
        ax.plot(
            [i - 0.3, i + 0.3], [median, median], color="black", linewidth=2
        )
        ax.annotate(f"median {median:.3f}", (i + 0.32, median), fontsize=9)
    ax.axhline(1.0, color="#555555", linestyle="--", label="Equal runtime")
    ax.axhline(0.9, color="#357a38", linestyle=":", label="10% reduction")
    ax.set(
        xticks=[0, 1],
        xticklabels=["Cold Rocq", "Warm Rocq"],
        ylabel="Candidate / control prover time",
        title="Saved #64: fixed proof corpus, 30 pairs per temperature",
        xlim=(-0.5, 1.8),
    )
    ax.legend(loc="best", fontsize=9)
    for extension in ("pdf", "svg", "png"):
        fig.savefig(output / f"prover-time.{extension}", dpi=180)
    plot.close(fig)
    save(
        index,
        {
            p.name: file_sha(p)
            for p in sorted(output.iterdir())
            if p.name != "manifest.json"
        },
    )
    return output


if __name__ == "__main__":
    print(build())
