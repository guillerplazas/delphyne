"""Fixed readiness smoke test with zero model requests and no resampling.

Register 32 checks, alternating Luna/medium and Astra/high, each with a fresh
server. The shared recovery policy permits at most two attempts / 60 seconds
per check. All 32 must finish ready to pass; any terminal failure stops and
keeps the unstarted denominator. This tests operability, not a causal
reliability improvement or process reuse. Model qualification is separate.
"""

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import shutil
import time
from typing import Any

from .artifacts import file_sha, save
from .codex import AppServer, CLIENT_VERSION
from .journal import Halt
from .login_errors import READINESS_METHODS, failure_evidence
from .readiness import BACKOFF_SECONDS, POLICY, TOTAL_SECONDS, ready
from .runtime_identity import identity

CHECKS = 32
MODELS = (("gpt-5.6-luna", "medium"), ("gpt-6-astra", "high"))


class ReadOnlyServer(AppServer):
    """Prevent even accidental inference, forced refresh or login requests."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.messages = 0

    def send(self, value: dict[str, Any]) -> None:
        method = value.get("method")
        if method not in READINESS_METHODS | {"initialized"}:
            raise Halt("Readiness smoke forbids this wire operation")
        if method == "account/read" and value.get("params") != {
            "refreshToken": False
        }:
            raise Halt("Readiness smoke forbids a forced token refresh")
        self.messages += 1
        if self.messages > 16:
            raise Halt("Readiness smoke wire-message allowance exhausted")
        super().send(value)


def run(folder: Path) -> dict[str, Any]:
    if (folder / "result.json").exists():
        return json.loads((folder / "result.json").read_text())
    if (folder / "registration.json").exists():
        raise Halt("Interrupted readiness smoke cannot be resampled")
    files: dict[str, str] = {}
    for name in (
        "__init__.py",
        "readiness_smoke.py",
        "codex.py",
        "output_control.py",
        "login_errors.py",
        "readiness.py",
        "contracts.py",
        "journal.py",
        "artifacts.py",
        "process.py",
        "lifeline.py",
        "runtime_identity.py",
    ):
        source = Path(__file__).with_name(name)
        target = folder / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        files[name] = file_sha(source)
    save(
        folder / "registration.json",
        {
            "protocol": "ladon-readiness-smoke-1",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "policy": POLICY,
            "checks": CHECKS,
            "models_alternating": MODELS,
            "process_lifetime": "per_request",
            "max_attempts_per_check": 2,
            "max_seconds_per_attempt": 30,
            "max_seconds_per_check": TOTAL_SECONDS,
            "backoff_seconds": BACKOFF_SECONDS,
            "max_messages_per_process": 16,
            "client_version": CLIENT_VERSION,
            "runtime": identity(),
            "source_manifest": files,
            "inference_requests": 0,
            "forced_refresh": False,
            "pass_rule": "32/32 ready; stop at first terminal failure; no replacements",
            "statistical_reliability_claim": False,
        },
    )
    rows: list[dict[str, Any]] = []
    for index in range(CHECKS):
        model, effort = MODELS[index % len(MODELS)]
        events: list[dict[str, Any]] = []
        started = time.monotonic()
        driver: AppServer | None = None
        processes = 0
        path = folder / "events" / f"{index:02}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        row: dict[str, Any] = {
            "index": index,
            "model": model,
            "effort": effort,
        }
        with path.open("x") as stream:

            def event(value: dict[str, Any]) -> None:
                # Native notifications can contain host/account identities.
                if not value.get("method", "").startswith("ladon/"):
                    return
                events.append(value)
                stream.write(json.dumps(value, sort_keys=True) + "\n")
                stream.flush()

            def reset() -> None:
                nonlocal driver
                if driver is not None:
                    driver.__exit__(None, None, None)
                driver = None

            def check(deadline: float) -> dict[str, Any]:
                nonlocal driver, processes
                processes += 1
                driver = ReadOnlyServer(
                    seconds=max(0.001, deadline - time.monotonic()),
                    events=event,
                    tracked=True,
                ).__enter__()
                return driver.preflight(model, effort)

            try:
                row["preflight"] = ready(
                    check, reset, event, deadline=started + TOTAL_SECONDS
                )
                row["passed"] = True
            except Exception as exc:
                row.update(passed=False, error=failure_evidence(exc))
            except BaseException:
                save(
                    folder / "interrupted.json",
                    {"index": index, "inference_requests": 0},
                )
                raise
            finally:
                reset()
        failures = [
            e["params"]
            for e in events
            if e["method"] == "ladon/readiness"
            and e["params"]["outcome"] == "failed"
        ]
        row.update(
            elapsed_seconds=time.monotonic() - started,
            processes=processes,
            failures=failures,
            recovered=bool(failures) and row["passed"],
        )
        rows.append(row)
        save(folder / "checks" / f"{index:02}.json", row)
        print(
            json.dumps(
                {
                    k: row[k]
                    for k in (
                        "index",
                        "model",
                        "passed",
                        "recovered",
                        "elapsed_seconds",
                    )
                }
            ),
            flush=True,
        )
        if not row["passed"]:
            break
    times = sorted(r["elapsed_seconds"] for r in rows)
    result = {
        "protocol": "ladon-readiness-smoke-1",
        "registered": CHECKS,
        "completed": len(rows),
        "unstarted": CHECKS - len(rows),
        "passed": len(rows) == CHECKS and all(r["passed"] for r in rows),
        "first_failures": sum(bool(r["failures"]) for r in rows),
        "recovered": sum(r["recovered"] for r in rows),
        "terminal_failures": sum(not r["passed"] for r in rows),
        "elapsed_seconds": sum(times),
        "p95_seconds": times[math.ceil(0.95 * len(times)) - 1],
        "inference_requests": 0,
        "process_lifetime": "per_request",
        "statistical_reliability_claim": False,
        "checks": rows,
    }
    save(folder / "result.json", result)
    return result
