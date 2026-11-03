"""One registered output-control campaign, usable from either harness.

The original protocol registers 32 readiness checks and twelve diagnostics.
The continuation reuses passing evidence and runs four unstarted typed
fixtures; the deliberate cancellation stays unknown historical preparation.
Neither path replaces admitted requests. New ordinary turns need receipts.
"""

from dataclasses import asdict
import json
import os
from pathlib import Path
import time
from typing import Any, cast

from delphyne.stdlib.models import LLMRequest, Schema, UserMessage
from delphyne.utils.typing import pydantic_dump, pydantic_load
from runtime.paths import OMPHALOS_ROOT

from . import actions
from .artifacts import canonical, digest, file_sha, save
from .candidates import PROPOSAL_SCHEMA
from .codex import AppServer, ControlledCompletion
from .contracts import Tariff
from .inference import action_output, action_schema
from .journal import Halt
from .output_control import Limits, SETTLEMENT_SECONDS, SLASH_LIMIT, VERSION
from .readiness import ready
from .readiness_smoke import run as smoke
from .registration import tariff
from .runtime_identity import identity
from .sandbox import snapshot
from .study_budget import StudyBudget
from .study_runner import (
    code_identity,
    prepare,
    read,
    run as run_study,
    worker_manifest,
)

FAILED_CONTEXT = (
    "experiments/campaigns/ladon_v2/readiness-repair-20260928/qualification/attempts/"
    "9ecd4e6d595cd0cebb5781726df1d97a576a8d0337839e53de65454b9ea90574:0/intent-0012.json"
)


def fixtures() -> list[dict[str, Any]]:
    source = json.loads((OMPHALOS_ROOT / FAILED_CONTEXT).read_text())[
        "request"
    ]
    tools = pydantic_load(LLMRequest, source).tools

    def request(
        text: str, *, research: bool = False, tools_enabled: bool = False
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            pydantic_dump(
                LLMRequest,
                LLMRequest(
                    chat=(UserMessage(text),),
                    options={},
                    tools=tools if tools_enabled else (),
                    structured_output=Schema(
                        "research_proposal", None, PROPOSAL_SCHEMA
                    )
                    if research
                    else None,
                ),
            ),
        )

    rows: list[dict[str, Any]] = [
        {
            "name": "normal_solver",
            "role": "solver",
            "format": "typed",
            "request": request(
                "Return the proof proposal ```coq\nexact I.\n``` and no tool calls."
            ),
        },
        {
            "name": "normal_researcher",
            "role": "researcher",
            "format": "typed",
            "request": request(
                "Return a diagnostic proposal titled 'format check', hypothesis 'schema only', risk 'none', and an empty edits array.",
                research=True,
            ),
        },
        {
            "name": "interrupt_before_solver",
            "role": "solver",
            "format": "typed",
            "interrupt": "before_output",
            "request": request(
                "Compute 987654321 * 123456789 by hand and give a detailed derivation as content, with no tool calls."
            ),
        },
        {
            "name": "interrupt_during_researcher",
            "role": "researcher",
            "format": "typed",
            "interrupt": "during_output",
            "request": request(
                "Return a diagnostic proposal with title 'interrupt test', risk 'none', empty edits, and a hypothesis listing the first 5000 positive integers in order. This is an output transport fixture.",
                research=True,
            ),
        },
    ]
    command = 'SearchPattern (prime _ /\\ _ \\/ _). (* "quoted" λ *)'
    cases = [
        ("saved_context", source),
        (
            "escaping",
            request(
                "Return exactly one SearchRocq tool call with command equal to this JSON string: "
                + canonical(command),
                tools_enabled=True,
            ),
        ),
        (
            "proof",
            request(
                "Return exactly this content and no calls: ```coq\nintros; split; assumption.\n```"
            ),
        ),
        (
            "batch",
            request(
                'Return two SearchRocq calls, in order, with commands "Check nat." and "Check plus.". Return empty content.',
                tools_enabled=True,
            ),
        ),
    ]
    for name, payload in cases:
        for form in ("old", "typed"):
            rows.append(
                {
                    "name": name + "_" + form,
                    "role": "solver",
                    "format": form,
                    "request": payload,
                }
            )
    return rows


def register(folder: Path, *, continuation: bool = False) -> dict[str, Any]:
    path = folder / "output-diagnostics/registration.json"
    if path.exists():
        return read(folder)
    prior: dict[str, Any] | None = None
    if continuation:
        from .continuation import CAMPAIGN, prior_evidence

        if folder.name != CAMPAIGN:
            raise Halt("Continuation is restricted to its registered campaign")
        prior = prior_evidence()
    frozen = code_identity()
    worker = snapshot(folder / "source")
    if worker != worker_manifest(frozen) or frozen != code_identity():
        raise Halt("Controller changed while freezing diagnostic source")
    authorization: dict[str, Any] = {
        "date": "2026-09-28",
        "user_approval": "sounds good lets go",
        "approved_plan": "report/ladon_v2/output-control-assessment-20260928/README.md",
        "approved_plan_sha256": file_sha(
            OMPHALOS_ROOT
            / "report/ladon_v2/output-control-assessment-20260928/README.md"
        ),
        "login_only": True,
        "api_fallback": False,
        "no_replacements": True,
        "sequence": [
            "offline",
            "32 read-only checks",
            "12 diagnostic turns",
            "12 qualification cells",
            "8 proposals",
            "264 train attempts",
            "240 validation attempts",
        ],
        "diagnostic_normalized_stop": 2.0,
        "all_request_ceiling": 16532,
        "unknown_usage_stops_study": True,
        "default_promoted": False,
    }
    if prior is not None:
        from .continuation import AUTHORIZATION

        authorization.update(
            user_approval=AUTHORIZATION,
            amendment="docs/ladon_research_continuation.md",
            amendment_sha256=file_sha(
                OMPHALOS_ROOT / "docs/ladon_research_continuation.md"
            ),
            sequence=[
                "reuse 32 read-only checks and two normal role checks",
                "four previously unstarted typed diagnostics",
                "12 qualification cells",
                "8 proposals",
                "264 train attempts",
                "240 validation attempts",
            ],
            unknown_usage_stops_study="Every new request; prior deliberate cancellation remains unknown preparation usage",
            prior=prior,
        )
        save(
            folder / "readiness-smoke/result.json",
            {**prior["readiness"], "reused_from": prior["campaign"]},
        )
    save(folder / "authorization.json", authorization)
    rows = fixtures()
    if prior is not None:
        from .continuation import FIXTURES

        rows = [r for r in rows if r["name"] in FIXTURES]
    for row in rows:
        req = pydantic_load(LLMRequest, row["request"])
        researcher = row["role"] == "researcher"
        row["model"] = "gpt-6-astra" if researcher else "gpt-5.6-luna"
        row["effort"] = "high" if researcher else "medium"
        row["tariff"] = asdict(tariff(row["model"]))
        row["schema"] = (
            actions.bounded(PROPOSAL_SCHEMA, researcher=True)
            if researcher
            else actions.schema(req)
            if row["format"] == "typed"
            else action_schema(req)
        )
        prefix = (
            "Produce the registered research proposal in the supplied schema.\n"
            if researcher
            else "Choose the next action for this Delphyne transcript. content is a proof proposal (retain the requested code fence), or return tool_calls with "
            + ("typed object" if row["format"] == "typed" else "JSON-encoded")
            + " arguments.\n"
        )
        row["prompt"] = prefix + canonical(row["request"])
    save(
        path,
        {
            "protocol": VERSION,
            "rows": rows,
            "runtime": identity(),
            "code_manifest": frozen,
            "registered_turns": len(rows),
            "readiness_checks": 0 if prior else 32,
            "process_lifetime": "per_request",
            "diagnostic_normalized_stop": 2.0,
            "last_call_overshoot_retained": True,
            "slash_limit": SLASH_LIMIT,
            "solver_visible_bytes": 65536,
            "researcher_visible_bytes": 262144,
            "solver_active_seconds": 120,
            "researcher_active_seconds": 180,
            "cell_seconds": 600,
            "settlement_seconds": SETTLEMENT_SECONDS,
            "source_fixture": FAILED_CONTEXT,
            "source_fixture_sha256": file_sha(OMPHALOS_ROOT / FAILED_CONTEXT),
            "pass_rule": "Four authoritative matched receipts and valid requested typed actions; reuse prior normal-role/readiness checks. Cancellation accounting remains unsupported."
            if prior
            else "12 authoritative matched receipts, two exercised interruptions, all normal and typed fixtures valid; no replacement after any fault",
            "cancelled_usage_policy": "v0.158.0 provides no authoritative finality marker for interrupted/failed turns; retain unknown even with intermediate counters",
            **({"continuation": prior} if prior else {}),
        },
    )
    return prepare(folder, output_control=True, prior_diagnostics=prior)


def require_pass(folder: Path, record: dict[str, Any]) -> None:
    path = folder / "output-diagnostics/registration.json"
    if file_sha(path) != record["output_control_registration_sha256"]:
        raise Halt("Diagnostic registration changed")
    registration = json.loads(path.read_text())
    diagnostic_source = record.get(
        "diagnostic_source_manifest",
        record.get("operational_parent", {}).get(
            "source_manifest", record["code_manifest"]
        ),
    )
    if (
        registration["runtime"] != identity()
        or registration["code_manifest"] != diagnostic_source
        or record["code_manifest"] != code_identity()
    ):
        raise Halt("Diagnostic runtime/source changed")
    for path in (
        folder / "readiness-smoke/result.json",
        folder / "output-diagnostics/result.json",
    ):
        if not path.exists() or not json.loads(path.read_text())["passed"]:
            raise Halt("Output diagnostics did not qualify")


def run(folder: Path, *, continuation: bool = False) -> dict[str, Any]:
    for name in ("stopped.json", "finished.json"):
        if (folder / name).exists():
            return {
                "closed": json.loads((folder / name).read_text()),
                "fresh_inference": 0,
            }
    if (folder / "output-diagnostics/started.json").exists():
        raise Halt(
            "Diagnostic opportunities already started; never redispatch"
        )
    record = register(folder, continuation=continuation)
    registration = json.loads(
        (folder / "output-diagnostics/registration.json").read_text()
    )
    if (
        registration["code_manifest"] != code_identity()
        or registration["runtime"] != identity()
    ):
        raise Halt("Frozen source/runtime changed")
    budget = StudyBudget(folder, digest(record))
    phase = "readiness"
    rows: list[dict[str, Any]] = []
    try:
        readiness = (
            json.loads((folder / "readiness-smoke/result.json").read_text())
            if "prior_diagnostics" in record
            else smoke(folder / "readiness-smoke")
        )
        if not readiness["passed"]:
            raise Halt("Read-only readiness smoke failed")
        phase = "output_diagnostics"
        expected = len(registration["rows"])
        save(
            folder / "output-diagnostics/started.json",
            {"registered": expected},
        )
        for index, row in enumerate(registration["rows"]):
            rates = pydantic_load(Tariff, row["tariff"])
            path = folder / "output-diagnostics/turns" / f"{index:02}"
            path.mkdir(parents=True)
            driver: AppServer | None = None
            key = "diagnostic:" + str(index)
            settled = admitted = False
            events: list[dict[str, Any]] = []
            result: dict[str, Any] = {
                "index": index,
                "name": row["name"],
                "role": row["role"],
                "passed": False,
            }
            with (path / "events.jsonl").open("x") as stream:

                def event(value: dict[str, Any]) -> None:
                    stream.write(canonical(value) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                    if value.get("method") in (
                        "ladon/settlement",
                        "ladon/interrupt_sent",
                    ):
                        events.append(value)

                def close() -> None:
                    nonlocal driver
                    if driver is not None:
                        driver.__exit__(None, None, None)
                        driver = None

                def check(deadline: float) -> AppServer:
                    nonlocal driver
                    driver = AppServer(
                        seconds=max(0.001, deadline - time.monotonic()),
                        events=event,
                        tracked=True,
                        control=Limits(
                            row["role"],
                            time.monotonic() + 600,
                            key,
                            row.get("interrupt"),
                        ),
                    ).__enter__()
                    driver.preflight(row["model"], row["effort"])
                    return driver

                try:
                    live = ready(
                        check, close, event, deadline=time.monotonic() + 60
                    )
                    budget.admit_diagnostic(key)
                    admitted = True
                    value = live.complete(
                        row["prompt"],
                        row["schema"],
                        model=row["model"],
                        effort=row["effort"],
                    )
                    save(path / "completion.json", asdict(value))
                    budget.settle_diagnostic(key, value.usage, rates)
                    settled = True
                    req = pydantic_load(LLMRequest, row["request"])
                    if row.get("interrupt"):
                        result["exercised"] = (
                            isinstance(value, ControlledCompletion)
                            and value.stop is not None
                            and any(
                                e["method"] == "ladon/interrupt_sent"
                                for e in events
                            )
                            and any(
                                e["method"] == "ladon/settlement"
                                and e["params"]["terminal"] == "interrupted"
                                for e in events
                            )
                        )
                        if not result["exercised"]:
                            raise Halt(
                                "Completion won the cancellation race; opportunity unexercised"
                            )
                    elif (
                        isinstance(value, ControlledCompletion) and value.stop
                    ):
                        raise Halt("Normal diagnostic hit output guard")
                    elif row["role"] == "solver":
                        if row["format"] == "typed":
                            actions.output(value.value, req)
                            if "prior_diagnostics" in record:
                                from .continuation import check_fixture

                                check_fixture(row["name"], value.value)
                        else:
                            # Old parser failures are A/B observations. A full
                            # receipt is still required; typed failures stop.
                            try:
                                action_output(value.value, req)
                                result["valid_action"] = True
                            except (ValueError, TypeError, KeyError):
                                result["valid_action"] = False
                    else:
                        actions.validate(row["schema"], value.value)
                    result.update(
                        passed=True,
                        usage=asdict(value.usage),
                        normalized_cost=rates.price(value.usage),
                    )
                except BaseException as exc:
                    if admitted and not settled:
                        budget.settle_diagnostic(key, None, rates)
                    result.update(
                        error_type=type(exc).__name__,
                        message=str(exc),
                        admitted=admitted,
                        usage_known=settled,
                    )
                    raise
                finally:
                    close()
                    result["settlement"] = (
                        events[-1]
                        if events
                        and events[-1]["method"] == "ladon/settlement"
                        else None
                    )
                    save(path / "result.json", result)
                    rows.append(result)
                    print(canonical(result), flush=True)
        value = {
            "registered": expected,
            "completed": len(rows),
            "unstarted": expected - len(rows),
            "passed": len(rows) == expected and all(r["passed"] for r in rows),
            "rows": rows,
        }
        save(folder / "output-diagnostics/result.json", value)
        require_pass(folder, record)
    except BaseException as exc:
        save(
            folder / "output-diagnostics/result.json",
            {
                "registered": len(registration["rows"]),
                "completed": len(rows),
                "unstarted": len(registration["rows"]) - len(rows),
                "passed": False,
                "rows": rows,
            },
        )
        value = {
            "phase": phase,
            "error_type": type(exc).__name__,
            "reason": str(exc),
            "permanently_closed": True,
        }
        save(folder / "stopped.json", value)
        return value
    return run_study(folder, through="validation")
