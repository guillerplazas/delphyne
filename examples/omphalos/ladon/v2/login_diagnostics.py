"""Registered ABBAABBA readiness comparison; never dispatches inference."""

from contextlib import ExitStack
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import shutil
import time
from typing import Any, Literal

from .artifacts import file_sha, save
from .codex import AppServer
from .journal import Halt
from .login_errors import failure_evidence
from .readiness import BACKOFF_SECONDS, POLICY, TOTAL_SECONDS, ready
from .runtime_identity import identity

Lifetime = Literal["per_request", "per_attempt"]


@dataclass(frozen=True)
class ReadinessResult:
    variant: Lifetime
    block: int
    cycle: int
    elapsed_seconds: float
    first_timeout: bool
    exhausted: bool
    error: str | None
    first_error: str | None = None


def choose(rows: list[dict[str, Any]]) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    for variant in ("per_request", "per_attempt"):
        selected = [r for r in rows if r["variant"] == variant]
        times = sorted(r["elapsed_seconds"] for r in selected)
        metrics[variant] = {
            "checks": len(selected),
            "first_timeouts": sum(r["first_timeout"] for r in selected),
            "first_failures": sum(
                bool(r["first_timeout"] or r.get("first_error"))
                for r in selected
            ),
            "exhausted": sum(r["exhausted"] for r in selected),
            "other_errors": sum(bool(r["error"]) for r in selected),
            "p95_seconds": times[math.ceil(0.95 * len(times)) - 1]
            if times
            else None,
        }
    a, b = metrics["per_request"], metrics["per_attempt"]
    full = len(rows) == 256 and all(
        m["checks"] == 128 for m in metrics.values()
    )
    safe_a = full and not a["exhausted"] and not a["other_errors"]
    safe_b = full and not b["exhausted"] and not b["other_errors"]
    benefit = full and (
        b["exhausted"] < a["exhausted"]
        or (
            a["first_failures"] > 0
            and b["first_failures"] <= a["first_failures"] / 2
        )
        or (
            b["first_failures"] <= a["first_failures"]
            and b["p95_seconds"] <= 0.8 * a["p95_seconds"]
        )
    )
    selected = (
        "per_attempt"
        if safe_b and benefit
        else "per_request"
        if safe_a
        else None
    )
    return {
        "complete": full,
        "metrics": metrics,
        "selected": selected,
        "reuse_practical_benefit": bool(benefit),
        "live_qualification_required": True,
        "inference_requests": 0,
        "statistical_reliability_claim": False,
    }


def diagnose(folder: Path) -> dict[str, Any]:
    result_path = folder / "result.json"
    if result_path.exists():
        return json.loads(result_path.read_text())
    if (folder / "registration.json").exists():
        raise Halt("Interrupted diagnostics cannot be resampled")
    sources = {}
    for name in (
        "login_diagnostics.py",
        "codex.py",
        "process.py",
        "contracts.py",
        "login_errors.py",
        "readiness.py",
        "runtime_identity.py",
        "lifeline.py",
    ):
        source = Path(__file__).with_name(name)
        target = folder / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        sources[name] = file_sha(source)
    save(
        folder / "registration.json",
        {
            "protocol": POLICY,
            "order": "ABBAABBA",
            "cycles_per_block": 32,
            "seconds_per_attempt": 30,
            "max_attempts": 2,
            "total_seconds_per_check": TOTAL_SECONDS,
            "backoff_seconds": BACKOFF_SECONDS,
            "model": "gpt-5.6-luna",
            "effort": "medium",
            "runtime": identity(),
            "implementation_sha256": file_sha(Path(__file__)),
            "sources": sources,
            "inference_requests": 0,
            "selection": "zero exhausted checks; reuse must reduce exhaustion, halve first failures, or reduce p95 by 20% without more failures; otherwise use qualified per-request",
        },
    )
    rows: list[dict[str, Any]] = []
    fatal = False
    for block, label in enumerate("ABBAABBA"):
        variant: Lifetime = "per_request" if label == "A" else "per_attempt"
        with ExitStack() as stack:
            driver: AppServer | None = None
            for cycle in range(32):
                started = time.monotonic()
                first_timeout = exhausted = False
                error = None
                first_error = None
                path = folder / "events" / f"{block:02}-{cycle:02}.jsonl"
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x") as stream:

                    def event(value: dict[str, Any]) -> None:
                        nonlocal first_timeout, first_error, exhausted
                        if value.get("method") == "ladon/readiness":
                            params = value["params"]
                            if params.get("category") == "timeout":
                                first_timeout = True
                                exhausted = not params["retry"]
                            elif params.get("outcome") == "failed":
                                first_error = params["category"]
                        stream.write(json.dumps(value, sort_keys=True) + "\n")
                        stream.flush()

                    def reset() -> None:
                        nonlocal driver
                        if driver is not None:
                            driver.__exit__(None, None, None)
                        driver = None

                    def check(deadline: float) -> None:
                        nonlocal driver
                        if driver is None:
                            driver = stack.enter_context(
                                AppServer(
                                    seconds=max(
                                        0.001, deadline - time.monotonic()
                                    ),
                                    events=event,
                                    tracked=True,
                                )
                            )
                        driver.events = event
                        driver.deadline = deadline
                        driver.preflight("gpt-5.6-luna", "medium")

                    try:
                        ready(
                            check,
                            reset,
                            event,
                            deadline=started + TOTAL_SECONDS,
                        )
                    except TimeoutError:
                        exhausted = True
                    except Exception as exc:
                        error = json.dumps(
                            failure_evidence(exc), sort_keys=True
                        )
                        fatal = True
                    if variant == "per_request" and driver is not None:
                        driver.__exit__(None, None, None)
                        driver = None
                row = asdict(
                    ReadinessResult(
                        variant,
                        block,
                        cycle,
                        time.monotonic() - started,
                        first_timeout,
                        exhausted,
                        error,
                        first_error,
                    )
                )
                rows.append(row)
                save(folder / "checks" / f"{block:02}-{cycle:02}.json", row)
                if fatal:
                    break
        if fatal:
            break
    result = {**choose(rows), "checks": rows}
    save(result_path, result)
    return result
