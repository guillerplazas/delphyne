"""Shared, fail-closed admission guard for the October 1 night study.

Notifications never cancel an admitted turn. Admission and observation use
the same accounting lock; settled usage still reaches both journals.
"""

from datetime import datetime
import math
from pathlib import Path
import time
from typing import Any
import json

from .artifacts import save
from .journal import ACCOUNTING_LOCK, Halt

CEILINGS = {
    "qualification": 12,
    "train": 48,
    "validation": 320,
    "solver_attempts": 380,
    "research_requests": 2,
    "all_requests": 12162,
}

POLICY: dict[str, Any] = {
    "baseline_used_percent": 39,
    "baseline_observed_at": "2026-10-01T09:28:56.118349+00:00",
    "ceiling_used_percent": 79,
    "stop_admission_used_percent": 77,
    "maximum_age_seconds": 30,
    "bucket": "codex",
    "window_minutes": 10080,
    "resets_at": 1791191895,
}

# Both asynchronous notifications and full RPC reads have exhibited a
# two-second timestamp offset within the same weekly bucket. Compare with
# the original anchor, never the previous reading: tolerance cannot drift.
RESET_JITTER_SECONDS = 5
NOTIFICATION_RESET_JITTER_SECONDS = RESET_JITTER_SECONDS


class QuotaStop(Halt):
    """No new request may be issued; existing responses must settle."""


class QuotaGuard:
    def __init__(self, root: Path, policy: dict[str, Any]) -> None:
        if policy != POLICY:
            raise Halt("Night quota policy differs from the authorization")
        self.path = root / "quota-state.json"
        self.policy = policy
        prior: dict[str, Any] = (
            json.loads(self.path.read_text()) if self.path.exists() else {}
        )
        self.high_water = max(39.0, prior.get("high_water_used_percent", 39))
        self.reason: str | None = prior.get("stop_reason")
        self.latest: dict[str, Any] | None = prior.get("latest")
        # A persisted observation never grants admission after restart.
        self.fresh: dict[str, float] = {}

    def status(self) -> dict[str, Any]:
        return {
            "high_water_used_percent": self.high_water,
            "stop_reason": self.reason,
            "latest": self.latest,
            "ceiling_used_percent": self.policy["ceiling_used_percent"],
            "stop_admission_used_percent": self.policy[
                "stop_admission_used_percent"
            ],
        }

    def observe(self, snapshot: dict[str, Any], owner: str) -> None:
        with ACCOUNTING_LOCK:
            try:
                at = datetime.fromisoformat(snapshot["observed_at"])
                age = time.time() - at.timestamp()
                if at.tzinfo is None or not -2 <= age <= 30:
                    raise ValueError("Stale or invalid quota timestamp")
                notification = snapshot.get("source") == "notification"
                permission = snapshot.get("ordinary_usage_allowed")
                if (
                    (
                        permission is not True
                        and not (notification and permission is None)
                    )
                    or snapshot.get("quota_ok") is not True
                    or snapshot.get("quota_rejected") is not False
                ):
                    raise ValueError("Account usage unavailable or rejected")
                bucket = snapshot["buckets"][self.policy["bucket"]]
                windows = [
                    w
                    for w in bucket.values()
                    if w.get("windowDurationMins") == 10080
                ]
                if len(windows) != 1:
                    raise ValueError("Weekly quota window is ambiguous")
                window = windows[0]
                reset = window.get("resetsAt")
                if (
                    type(reset) is not int
                    or abs(reset - self.policy["resets_at"])
                    > RESET_JITTER_SECONDS
                ):
                    raise ValueError("Weekly quota reset identity changed")
                used = window.get("usedPercent")
                if (
                    type(used) not in (int, float)
                    or not math.isfinite(used)
                    or not 0 <= used <= 100
                ):
                    raise ValueError("Invalid weekly quota percentage")
                self.high_water = max(self.high_water, used)
                self.latest = snapshot
                if not notification:
                    self.fresh[owner] = time.monotonic()
                if self.high_water >= 77:
                    self.reason = self.reason or "Weekly campaign reserve"
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                self.reason = self.reason or f"Unknown quota: {exc}"
            save(self.path, self.status(), immutable=False)

    def require(self, owner: str) -> None:
        with ACCOUNTING_LOCK:
            if self.reason:
                raise QuotaStop(self.reason)
            at = self.fresh.get(owner)
            if at is None or time.monotonic() - at > 30:
                raise QuotaStop("Admission lacks fresh owner quota telemetry")
