"""Illustrate the first two #109 trajectories, including non-activation.

Both harnesses: python -m tools.reports.ladon_history_exposure
Read-only source audit, no model calls. These two cells illustrate a
mechanism; they do not estimate candidate benefit or independent variance.
"""
# ruff: noqa: E402 -- close protected data before framework imports

import csv
import json
from typing import Any, cast

from runtime.development_only import install

install()

import delphyne as dp
from delphyne.utils.typing import pydantic_dump, pydantic_load
from runtime.paths import OMPHALOS_ROOT
from ladon.v2.artifacts import file_sha, manifest, save

NAME = "research-continuation-20260928-r3"
REPORT = OMPHALOS_ROOT / "report/ladon_v2" / NAME
TRAIN = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2" / NAME / "train"


def audit(name: str) -> dict[str, Any]:
    source = REPORT / name
    value = json.loads(source.read_text())
    evidence = TRAIN / "attempts" / value["attempt"]
    result = json.loads((evidence / "result.json").read_text())
    if result["solved"] != ("first" in name) or (
        "second" in name and result.get("termination") != "time_budget"
    ):
        raise ValueError(
            "Illustrated outcomes differ from the completed cells"
        )
    events = [
        json.loads(line)
        for line in (evidence / "worker-events.jsonl").read_text().splitlines()
    ]
    raw = [e["prefix"] for e in events if e.get("event") == "raw_prefix"]
    count = len(value["rows"])
    excluded = value.get("unadmitted_prepared_queries_excluded", 0)
    if len(raw) != 3 * (count + excluded) or any(
        raw[i] != [] or raw[i + 1] != [] for i in range(0, len(raw), 3)
    ):
        raise ValueError("Unexpected live/fixed-example prefix ordering")
    if excluded:
        stop = json.loads((evidence / "time-budget.json").read_text())
        if excluded != 1 or stop["admitted"] or stop["request_index"] != count:
            raise ValueError("Excluded prefix is not the unadmitted stop")
    prefixes = raw[2::3]
    if not all(b[: len(a)] == a for a, b in zip(prefixes, prefixes[1:])):
        raise ValueError("Raw history changed between requests")
    for i, row in enumerate(value["rows"]):
        path = evidence / f"call-{i:04}.json"
        call = json.loads(path.read_text())
        prefix = cast(
            dp.AnswerPrefix, pydantic_load(dp.AnswerPrefix, prefixes[i])
        )
        size = len(
            json.dumps(
                pydantic_dump(dp.AnswerPrefix, prefix),
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )
        )
        if (
            file_sha(path) != row["call_sha256"]
            or row["decision"] != i + 1
            or len(prefixes[i]) != row["raw_messages"]
            or size != row["canonical_prefix_characters"]
            or len(call["request"]["chat"]) != row["rendered_messages"]
        ):
            raise ValueError("Exposure audit differs from recorded evidence")
    return value


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output = REPORT / "history-exposure"
    if (output / "manifest.json").exists():
        seal = json.loads((output / "manifest.json").read_text())
        if manifest(output, seal["files"]) != seal["files"]:
            raise ValueError("Export changed after sealing")
        for name, sha in seal["source_audits"].items():
            if file_sha(REPORT / name) != sha:
                raise ValueError("Source audit changed after sealing")
            audit(name)
        print(output)
        return
    records = [
        audit(f"h109-{order}-live-mechanism.json")
        for order in ("first", "second")
    ]
    output.mkdir(parents=True, exist_ok=True)
    rows = [
        dict(candidate=f"h109_p{i + 1}", **row)
        for i, record in enumerate(records)
        for row in record["rows"]
    ]
    with (output / "trajectories.csv").open("w", newline="") as stream:
        writer: csv.DictWriter[str] = csv.DictWriter(
            stream, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)
    plotting: Any = plt
    fig, axes = plotting.subplots(2, 2, figsize=(10, 6), layout="constrained")
    for i, record in enumerate(records):
        data = record["rows"]
        x = [r["decision"] for r in data]
        axes[i, 0].plot(
            x,
            [r["canonical_prefix_characters"] for r in data],
            color="#22658b",
            marker=".",
        )
        axes[i, 0].axhline(
            24000, color="#a33a35", linestyle="--", label="Trigger: 24,000"
        )
        axes[i, 0].set(
            ylabel="Raw prefix characters",
            title=f"#109 proposal {i + 1}: preserved history",
        )
        axes[i, 0].legend(loc="upper left", fontsize=8)
        axes[i, 1].plot(
            x,
            [r["raw_messages"] + 6 for r in data],
            linestyle="--",
            color="#777777",
            label="Full history + fixed context",
        )
        axes[i, 1].plot(
            x,
            [r["rendered_messages"] for r in data],
            color="#bd752b",
            marker=".",
            label="Rendered request",
        )
        axes[i, 1].set(
            ylabel="Chat messages", title="History supplied to the model"
        )
        axes[i, 1].legend(loc="upper left", fontsize=8)
        for ax in axes[i]:
            ax.set(xlabel="Admitted decision", ylim=(0, None))
            ax.grid(alpha=0.2)
    fig.suptitle(
        "First #109 training cells: mechanism exposure\nProposal 1 solved; proposal 2 reached the time-admission boundary",
        fontsize=12,
    )
    for extension in ("pdf", "svg", "png"):
        fig.savefig(output / f"history.{extension}", dpi=180)
    plotting.close(fig)
    save(
        output / "manifest.json",
        {
            "files": {
                p.name: file_sha(p)
                for p in sorted(output.iterdir())
                if p.is_file()
            },
            "source_audits": {
                f"h109-{order}-live-mechanism.json": file_sha(
                    REPORT / f"h109-{order}-live-mechanism.json"
                )
                for order in ("first", "second")
            },
            "scope": "Two illustrative first cells on one theorem; no benefit estimate or independent-observation claim",
            "fresh_inference": 0,
        },
    )
    print(output)


if __name__ == "__main__":
    main()
