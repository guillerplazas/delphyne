"""Continue the unused research schedule without repeating failed diagnostics.

The September 28 amendment separates deliberate cancellation from ordinary
inference accounting. The old unknown receipt stays unknown. Its admission
and known preparation costs carry forward; it cannot become a zero bill or
a passed test. Every new request still needs a full receipt.
"""

import json
from typing import Any

from runtime.paths import OMPHALOS_ROOT

from .artifacts import digest, file_sha, manifest
from .journal import Halt
from .runtime_identity import identity
from .study_budget import OUTPUT_CEILINGS, StudyBudget
from .summary import accounting

PREDECESSOR = (
    OMPHALOS_ROOT / "experiments/campaigns/ladon_v2/output-control-20260928"
)
CAMPAIGN = "research-continuation-20260928"
FIXTURES = (
    "saved_context_typed",
    "escaping_typed",
    "proof_typed",
    "batch_typed",
)
AUTHORIZATION = (
    "Why doyou keep stopping? if something breaks, inspect, understand and fic. "
    "If it is too critical, then you report top me. "
    "The idea is to carry out the original plan"
)


def prior_evidence() -> dict[str, Any]:
    seal = json.loads((PREDECESSOR / "archive-manifest.json").read_text())
    if manifest(PREDECESSOR, seal["files"]) != seal["files"]:
        raise Halt("Predecessor archive changed")
    spec = json.loads((PREDECESSOR / "study.json").read_text())
    state = StudyBudget(PREDECESSOR, digest(spec)).read()
    rows = state["requests"]
    if (
        state["attempts"]
        or state["corrections"]
        or [r["id"] for r in rows]
        != ["diagnostic:0", "diagnostic:1", "diagnostic:2"]
        or any(r["role"] != "diagnostic" for r in rows)
        or any(r["cost"] is None for r in rows[:2])
        or rows[2]["cost"] is not None
    ):
        raise Halt("Continuation does not match the unused research schedule")
    registration = json.loads(
        (PREDECESSOR / "output-diagnostics/registration.json").read_text()
    )
    if registration["runtime"] != identity():
        raise Halt("Cannot reuse readiness from another client/runtime")
    readiness = json.loads(
        (PREDECESSOR / "readiness-smoke/result.json").read_text()
    )
    if not readiness["passed"] or readiness["completed"] != 32:
        raise Halt("Predecessor readiness did not pass")
    for index in (0, 1):
        result = json.loads(
            (
                PREDECESSOR
                / f"output-diagnostics/turns/{index:02}/result.json"
            ).read_text()
        )
        if not result["passed"]:
            raise Halt("Predecessor normal-role diagnostic did not pass")
    cancelled = json.loads(
        (PREDECESSOR / "output-diagnostics/turns/02/result.json").read_text()
    )
    settlement = cancelled["settlement"]["params"]
    if settlement["terminal"] != "interrupted" or settlement["authoritative"]:
        raise Halt("Unexpected predecessor cancellation evidence")
    bills = accounting(
        {
            "requests": [
                {
                    **r,
                    "receipt": json.dumps(
                        {"usage": json.loads(r["receipt"] or "null")}
                    ),
                }
                for r in rows
            ]
        }
    )
    return {
        "campaign": str(PREDECESSOR.relative_to(OMPHALOS_ROOT)),
        "archive_sha256": file_sha(PREDECESSOR / "archive-manifest.json"),
        "study_identity": digest(spec),
        "usage": bills,
        "consumed_requests": len(rows),
        "readiness": readiness,
        "cancellation": cancelled,
        "unknown_usage_policy": "Retain as unknown preparation usage; no full pipeline cost or amortization claim. Every new request requires authoritative usage.",
        "retired_diagnostics": [
            r["name"]
            for r in registration["rows"][3:]
            if r["name"] not in FIXTURES
        ],
    }


def ceilings(prior: dict[str, Any]) -> dict[str, int]:
    """Retire five unused diagnostics, retaining all research opportunities."""
    return {
        **OUTPUT_CEILINGS,
        "diagnostic_requests": len(FIXTURES),
        "all_requests": OUTPUT_CEILINGS["all_requests"]
        - prior["consumed_requests"]
        - len(prior["retired_diagnostics"]),
    }


def check_fixture(name: str, value: dict[str, Any]) -> None:
    """Require the requested action, beyond merely accepting its JSON type."""
    commands = {
        "escaping_typed": [
            'SearchPattern (prime _ /\\ _ \\/ _). (* "quoted" λ *)'
        ],
        "batch_typed": ["Check nat.", "Check plus."],
    }
    if name in commands:
        calls = value["tool_calls"]
        if (
            value["content"].strip()
            or [c["name"] for c in calls]
            != ["SearchRocq"] * len(commands[name])
            or [c["arguments"].get("command") for c in calls] != commands[name]
        ):
            raise Halt("Typed diagnostic changed the requested tool action")
    elif name == "proof_typed" and value["content"].strip() != (
        "```coq\nintros; split; assumption.\n```"
    ):
        raise Halt("Typed diagnostic changed the requested proof")
