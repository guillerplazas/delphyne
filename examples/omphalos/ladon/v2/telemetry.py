"""Stage timing and sanitized subscription observations, without inference."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
import time
from typing import Any

from .artifacts import save
from .codex import AppServer
from .contracts import Backend


def observe_quota(backend: Backend) -> dict[str, Any]:
    if backend != "codex_chatgpt":
        return {"applicable": False}
    try:
        with AppServer(seconds=30) as driver:
            return {"available": True, **driver.read_quota()}
    except Exception as exc:
        # Telemetry cannot replace the broker's mandatory admission check.
        return {"available": False, "error_type": type(exc).__name__}


@contextmanager
def stage_observation(
    folder: Path, stage: str, backend: Backend
) -> Generator[None]:
    stamp = time.time_ns()
    path = folder / "telemetry" / f"{stamp}-{stage}"
    before = observe_quota(backend)
    started = time.time()
    monotonic_start = time.monotonic()
    save(
        path.with_suffix(".start.json"),
        {"stage": stage, "started_at": started, "quota": before},
    )
    error = None
    try:
        yield
    except BaseException as exc:
        error = type(exc).__name__
        raise
    finally:
        elapsed = time.monotonic() - monotonic_start
        ended = time.time()
        save(
            path.with_suffix(".end.json"),
            {
                "stage": stage,
                "started_at": started,
                "ended_at": ended,
                "elapsed_seconds": elapsed,
                "error_type": error,
                "quota": observe_quota(backend),
            },
        )
