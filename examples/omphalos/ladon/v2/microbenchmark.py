"""Fixed #64 corpus, five AB/BA pairs, cold and warm Rocq; no inference."""

from dataclasses import asdict
import json
from pathlib import Path
import statistics
import sys
import tempfile
from typing import Any

import delphyne as dp
from runtime.paths import OMPHALOS_ROOT
from runtime.pytanque_utils import DEFAULT_EXTRA_IMPORTS

from .artifacts import digest, file_sha, save
from .journal import Halt
from .process import run
from .sandbox import command
from .verifier import verify


def corpus() -> list[dict[str, Any]]:
    base = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
    cases: dict[str, dict[str, Any]] = {}
    for n in range(1, 5):
        root = base / f"pilot-login-20260928-followup-{n}/qualification"
        for path in sorted((root / "attempts").glob("*/job.json")):
            job = json.loads(path.read_text())
            source = root / "snapshots/control" / job["problem_file"]
            for call in sorted(path.parent.glob("call-*.json")):
                data = json.loads(call.read_text())
                for output in data["response"]["outputs"]:
                    content = output.get("content")
                    if output.get("tool_calls") or not isinstance(
                        content, str
                    ):
                        continue
                    try:
                        script = dp.last_code_block.parse(
                            dp.Answer(None, content)
                        )
                    except dp.ParseError:
                        continue
                    case = {
                        "theorem": job["theorem"],
                        "problem_file": job["problem_file"],
                        "source": source.read_text(),
                        "source_sha256": file_sha(source),
                        "script": script,
                    }
                    cases.setdefault(
                        digest([case["source_sha256"], script]), case
                    )
    return [{"id": key, **value} for key, value in sorted(cases.items())]


SCRIPT = r"""
import json
import os
import time
from dataclasses import asdict
from pytanque import Pytanque
from runtime import pytanque_utils as pt
from runtime.rocq_server import MANAGER
os.environ["OMPHALOS_CHECK_MEMO"] = "0"
original = Pytanque.run
commands = []
def observed(self, state, cmd, *args, **kwargs):
    commands.append(cmd)
    return original(self, state, cmd, *args, **kwargs)
Pytanque.run = observed
rows = []
for temperature in ("cold", "warm"):
    if temperature == "cold":
        MANAGER.recycle("registered cold timing")
    commands.clear()
    start = time.monotonic()
    feedback = pt.check_assisted(case["problem_file"], case["theorem"], pt.split_into_tactics(case["script"]))
    elapsed = time.monotonic() - start
    proof = "\n".join(feedback.proof_so_far) if feedback.auto_finished else case["script"]
    rows.append({"temperature": temperature, "seconds": elapsed, "feedback": asdict(feedback), "proof": proof if feedback.success else None, "commands": list(commands)})
print("ladon-micro: " + json.dumps(rows))
"""


def benchmark(folder: Path, candidate: Path | None) -> dict[str, Any]:
    path = folder / "microbenchmark/result.json"
    if path.exists():
        return json.loads(path.read_text())
    if candidate is None:
        return {"parity": False, "reason": "no_candidate"}
    root = folder / "microbenchmark"
    registration = root / "registration.json"
    if registration.exists():
        raise Halt("Interrupted microbenchmark is incomplete; no resampling")
    cases = corpus()
    sources = {
        "control": folder / "qualification/snapshots/control",
        "candidate": candidate / "repo",
    }
    save(
        registration,
        {
            "cases": cases,
            "repetitions": 5,
            "temperatures": ["cold", "warm"],
            "arm_order": "AB/BA alternating by repetition",
            "fresh_inference": 0,
            "purpose": "mechanism and correctness; qualification corpus is not a representative performance panel",
        },
    )
    rows: list[dict[str, Any]] = []
    certificates: dict[str, Any] = {}
    for case in cases:
        for repeat in range(5):
            order = (
                ("control", "candidate")
                if repeat % 2 == 0
                else ("candidate", "control")
            )
            for arm in order:
                if (
                    file_sha(sources[arm] / case["problem_file"])
                    != case["source_sha256"]
                ):
                    raise Halt("Microbenchmark statement changed")
                script = "case = " + repr(case) + "\n" + SCRIPT
                with tempfile.TemporaryDirectory(prefix="ladon-micro-") as tmp:
                    result = run(
                        command(
                            sources[arm],
                            Path(tmp) / "scratch",
                            [sys.executable, "-c", script],
                        ),
                        cwd=sources[arm],
                        seconds=120,
                    )
                save(
                    root / "processes" / f"{case['id']}-{repeat}-{arm}.json",
                    asdict(result),
                )
                if (
                    result.returncode
                    or result.timed_out
                    or result.output_limited
                ):
                    raise Halt("Microbenchmark process failed")
                values = next(
                    (
                        json.loads(line.removeprefix("ladon-micro: "))
                        for line in result.stdout.splitlines()
                        if line.startswith("ladon-micro: ")
                    ),
                    None,
                )
                if values is None:
                    raise Halt("Microbenchmark did not produce measurements")
                for value in values:
                    row = {
                        "case": case["id"],
                        "repeat": repeat,
                        "arm": arm,
                        **value,
                    }
                    if value["proof"] is not None:
                        key = digest([case["source_sha256"], value["proof"]])
                        if key not in certificates:
                            certificates[key] = verify(
                                case["source"],
                                case["theorem"],
                                value["proof"],
                                imports=DEFAULT_EXTRA_IMPORTS,
                            )
                        row["certificate"] = certificates[key]["passed"]
                    rows.append(row)
                    save(
                        root
                        / "measurements"
                        / f"{case['id']}-{repeat}-{arm}-{value['temperature']}.json",
                        row,
                    )
    pairs = {
        (r["case"], r["repeat"], r["temperature"], r["arm"]): r for r in rows
    }
    parity = bool(rows)
    removed = 0
    timings: dict[str, list[float]] = {"cold": [], "warm": []}
    for row in rows:
        if row["arm"] != "control":
            continue
        other = pairs[
            row["case"], row["repeat"], row["temperature"], "candidate"
        ]
        parity = (
            parity
            and row["feedback"] == other["feedback"]
            and row["proof"] == other["proof"]
            and all(r.get("certificate", True) for r in (row, other))
        )
        removed += max(0, len(row["commands"]) - len(other["commands"]))
        if row["seconds"] > 0:
            timings[row["temperature"]].append(
                other["seconds"] / row["seconds"]
            )
    result = {
        "parity": parity,
        "unique_cases": len(cases),
        "measurements": len(rows),
        "removed_tactic_executions": removed,
        "mechanism_exercised": removed > 0,
        "median_paired_time_ratios": {
            k: statistics.median(v) if v else None for k, v in timings.items()
        },
        "fresh_inference": 0,
        "certificates": certificates,
    }
    save(path, result)
    return result
