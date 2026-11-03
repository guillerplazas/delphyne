"""One bounded readiness policy, shared by brokers and diagnostics.

The callback only initializes and reads account/quota/model state. It must
not admit or dispatch inference. Caller code resumes outside this handler.
"""

from collections.abc import Callable
import time
from typing import Any

from .contracts import (
    LOGIN_READINESS_ATTEMPTS,
    LOGIN_READINESS_SECONDS,
)
from .login_errors import failure_evidence, retryable

POLICY = "ladon-readiness-2"
TOTAL_SECONDS = 60.0
BACKOFF_SECONDS = 1.0


def ready[T](
    check: Callable[[float], T],
    reset: Callable[[], None],
    event: Callable[[dict[str, Any]], None],
    *,
    deadline: float,
) -> T:
    """Return a ready resource, or raise the last classified failure.

    Startup, checks, reset and backoff all use one absolute deadline. Cleanup
    can extend wall time, but never creates another request allowance.
    """
    end = min(deadline, time.monotonic() + TOTAL_SECONDS)
    last: Exception | None = None
    for index in range(LOGIN_READINESS_ATTEMPTS):
        now = time.monotonic()
        if now >= end:
            if last is not None:
                raise last
            raise TimeoutError("Readiness total deadline exhausted")
        started = now
        attempt_deadline = min(end, now + LOGIN_READINESS_SECONDS)
        try:
            result = check(attempt_deadline)
            if time.monotonic() >= attempt_deadline:
                raise TimeoutError("Readiness deadline exhausted")
        except Exception as exc:
            last = exc
            reset()
            remaining = end - time.monotonic()
            again = (
                retryable(exc)
                and index + 1 < LOGIN_READINESS_ATTEMPTS
                and remaining > BACKOFF_SECONDS
            )
            event(
                {
                    "method": "ladon/readiness",
                    "params": {
                        **failure_evidence(exc),
                        "attempt": index + 1,
                        "outcome": "failed",
                        "elapsed_seconds": time.monotonic() - started,
                        "inference_admitted": False,
                        "retry": again,
                        "backoff_seconds": BACKOFF_SECONDS if again else 0,
                    },
                }
            )
            if not again:
                raise
            time.sleep(BACKOFF_SECONDS)
        else:
            event(
                {
                    "method": "ladon/readiness",
                    "params": {
                        "attempt": index + 1,
                        "outcome": "ready",
                        "elapsed_seconds": time.monotonic() - started,
                        "inference_admitted": False,
                    },
                }
            )
            return result
    raise AssertionError("Readiness loop ended without an outcome")
