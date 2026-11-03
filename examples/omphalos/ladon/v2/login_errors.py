"""Sanitized RPC evidence and conservative readiness error classification.

Only explicit overload and identified HTTP 502/503/504 qualify for recovery.
A numeric JSON-RPC internal-error code alone never authorizes a retry.
"""

import re
from typing import Any, Literal, cast

from .journal import Halt

READINESS_METHODS = frozenset(
    {"initialize", "account/read", "account/rateLimits/read", "model/list"}
)
Category = Literal[
    "timeout",
    "overloaded",
    "upstream_unavailable",
    "authentication_required",
    "authentication_mode",
    "access_denied",
    "quota_rejected",
    "quota_unknown",
    "model_unavailable",
    "invalid_request",
    "unknown",
]


def sanitize_message(value: object) -> str:
    """Bounded diagnostic text, without identity, paths or credential values.

    Arbitrary error.data and request parameters are never persisted. Quoted
    values are suppressed too: an unknown server format must not echo them.
    """
    if not isinstance(value, str):
        return "No textual server error"
    text = value[:16384]
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text)
    text = re.sub(
        r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+", "Bearer [REDACTED]", text
    )
    text = re.sub(
        r"(?i)\b(access[_-]?token|refresh[_-]?token|id[_-]?token|"
        r"authorization|bearer|password|secret|api[_-]?key|"
        r"account[_-]?id|installation[_-]?id|user[_-]?id|"
        r"username|email|login[_-]?id)\b[\s:=]+"
        r"(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)",
        r"\1=[REDACTED]",
        text,
    )
    for pattern in (
        r"https?://[^\s<>]+",
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        r"\b(?:sk-|eyJ)[A-Za-z0-9._-]+",
        r"\b[A-Za-z0-9_-]{32,}(?:\.[A-Za-z0-9_-]+)*\b",
        r"\b[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\b",
        r"(?<!\w)(?:/[\w.~@%+-]+)+",
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        r'"[^"\n]*"',
        r"'[^'\n]*'",
    ):
        text = re.sub(pattern, "[REDACTED]", text)
    return " ".join(text.split())[:1024]


class ReadinessError(Halt):
    def __init__(self, category: Category, message: str) -> None:
        self.category = category
        super().__init__(message)


class RPCError(ReadinessError):
    def __init__(
        self,
        method: str,
        error: object,
        *,
        rpc_id: int,
        elapsed_seconds: float,
        inference_admitted: bool,
    ) -> None:
        raw = cast(dict[str, Any], error) if isinstance(error, dict) else {}
        code = raw.get("code")
        self.code = code if type(code) is int else None
        message = sanitize_message(raw.get("message"))
        # Prefer structured status. The pinned quota RPC also has a specific
        # transport-error envelope in its message; arbitrary mentions of a
        # status code in prose/body are never enough to retry.
        data = raw.get("data")
        info = (
            cast(dict[str, Any], data).get("codexErrorInfo")
            if isinstance(data, dict)
            else None
        )
        status: int | None = None
        category: Category = "unknown"
        if info == "unauthorized":
            category = "authentication_required"
        elif isinstance(info, str) and info in (
            "usageLimitExceeded",
            "rateLimitExceeded",
            "sessionBudgetExceeded",
        ):
            category = "quota_rejected"
        elif info == "serverOverloaded":
            category = "overloaded"
        elif isinstance(info, dict) and set(cast(dict[str, Any], info)) == {
            "httpConnectionFailed"
        }:
            details = cast(dict[str, Any], info).get("httpConnectionFailed")
            if isinstance(details, dict):
                candidate = cast(dict[str, Any], details).get("httpStatusCode")
                if type(candidate) is int and 100 <= candidate <= 599:
                    status = candidate
        if (
            status is None
            and category == "unknown"
            and self.code == -32603
            and method == "account/rateLimits/read"
            and isinstance(raw.get("message"), str)
        ):
            match = re.match(
                r"^failed to fetch codex rate limits: GET https://[^\s]+ "
                r"failed: (401 Unauthorized|403 Forbidden|429 Too Many Requests|"
                r"502 Bad Gateway|503 Service Unavailable|504 Gateway Timeout)"
                r"(?:;|$)",
                raw["message"],
            )
            if match:
                status = int(match[1][:3])
        if status == 401:
            category = "authentication_required"
        elif status == 403:
            category = "access_denied"
        elif status == 429:
            category = "quota_rejected"
        elif status in (502, 503, 504):
            category = "upstream_unavailable"
        elif (
            category == "unknown"
            and self.code == -32001
            and raw.get("message") == ("Server overloaded; retry later.")
        ):
            category = "overloaded"
        if self.code in (-32700, -32600, -32601, -32602):
            category = "invalid_request"
        elif self.code is None:
            category = "unknown"
        self.method = method
        self.inference_admitted = inference_admitted
        self.evidence = {
            "operation": method,
            "rpc_id": rpc_id,
            "code": self.code,
            "message": message,
            "category": category,
            "http_status": status,
            "elapsed_seconds": elapsed_seconds,
            "inference_admitted": inference_admitted,
        }
        super().__init__(
            category,
            f"App-server rejected {method}: {self.code} ({category}): {message}",
        )


def retryable(error: Exception) -> bool:
    if isinstance(error, TimeoutError):
        return True
    return (
        isinstance(error, RPCError)
        and error.method in READINESS_METHODS
        and not error.inference_admitted
        and error.category in ("overloaded", "upstream_unavailable")
    )


def failure_evidence(error: Exception) -> dict[str, Any]:
    if isinstance(error, RPCError):
        return dict(error.evidence)
    return {
        "category": "timeout"
        if isinstance(error, TimeoutError)
        else error.category
        if isinstance(error, ReadinessError)
        else "unknown",
        "message": sanitize_message(str(error)),
        "error_type": type(error).__name__,
    }
