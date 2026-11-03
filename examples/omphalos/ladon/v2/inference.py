"""Trusted inference broker. Candidate outputs never determine usage."""

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import time
from typing import Any, Protocol, cast

import delphyne as dp
from delphyne.core.refs import ToolCall
from delphyne.stdlib.models import (
    LLMOutput,
    LLMRequest,
    LLMResponse,
    ModelPricing,
)
from delphyne.utils.typing import pydantic_dump, pydantic_load
from jsonschema.exceptions import ValidationError

from .artifacts import canonical, digest, save
from .codex import AppServer, Completion, ControlledCompletion
from . import actions
from .output_control import Limits
from .contracts import (
    TIME_ADMISSION_RESERVE_SECONDS,
    TimeBudgetExhausted,
    ControlledStop,
    OutputTrialSpec,
    StudyTrialSpec,
    TrialSpec,
    Usage,
)
from .journal import Halt, Journal
from .readiness import ready


def shared_api_ledger() -> Path:
    from runtime.paths import OMPHALOS_ROOT

    # One authorized fallback ceiling across every role and pilot stage.
    return (
        OMPHALOS_ROOT
        / "experiments/campaigns/ladon_v2/_budgets/pilot-20260921.sqlite3"
    )


class ResearchDriver(Protocol):
    def complete(
        self, prompt: str, schema: dict[str, Any], *, model: str, effort: str
    ) -> Completion: ...


class SolverBackend(Protocol):
    def request(self, payload: dict[str, Any]) -> dict[str, Any]: ...


def action_schema(req: LLMRequest) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["content", "tool_calls"],
        "properties": {
            "content": {"type": "string"},
            "tool_calls": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["name", "arguments"],
                    "properties": {
                        "name": {
                            "type": "string",
                            "enum": [t.name for t in req.tools]
                            or ["unavailable"],
                        },
                        "arguments": {
                            "type": "string",
                            "description": "JSON object containing the tool arguments",
                        },
                    },
                },
            },
        },
    }


def action_output(value: dict[str, Any], req: LLMRequest) -> LLMOutput:
    if (
        set(value) != {"content", "tool_calls"}
        or not isinstance(value["content"], str)
        or not isinstance(value["tool_calls"], list)
    ):
        raise ValueError("Malformed decision envelope")
    raw_calls = cast(list[Any], value["tool_calls"])
    if len(raw_calls) > 8:
        raise ValueError("Too many tool calls in one decision")
    allowed = {tool.name for tool in req.tools}
    calls: list[ToolCall] = []
    for raw_call in raw_calls:
        if not isinstance(raw_call, dict):
            raise ValueError("Invalid tool call")
        call = cast(dict[str, Any], raw_call)
        if set(call) != {"name", "arguments"} or call["name"] not in allowed:
            raise ValueError("Unregistered tool")
        args = json.loads(call["arguments"])
        if not isinstance(args, dict):
            raise ValueError("Tool arguments must be an object")
        calls.append(ToolCall(call["name"], cast(dict[str, Any], args)))
    if calls and value["content"].strip():
        raise ValueError("Return a proposal or tool calls, not both")
    if not calls and not value["content"].strip():
        raise ValueError("Empty model decision")
    return LLMOutput(
        content=value["content"],
        tool_calls=calls,
        finish_reason="tool_calls" if calls else "stop",
    )


class Broker:
    def __init__(
        self,
        journal: Journal,
        spec: TrialSpec,
        attempt: str,
        evidence: Path,
        deadline: float,
        *,
        replay: list[dict[str, Any]] | None = None,
        replay_stop: dict[str, Any] | None = None,
        resume_request: dict[str, Any] | None = None,
    ) -> None:
        self.journal, self.spec, self.attempt = journal, spec, attempt
        self.evidence, self.deadline = evidence, deadline
        self.replay = replay
        self.index = 0
        self.api_model: Any = None
        self.replay_stop = replay_stop
        self.resume_request = resume_request
        self.progress_count = 0
        self.login: AppServer | None = None
        self.operation_starts: dict[int, float] = {}
        self.prover_seconds = 0.0
        self.prover_calls = 0
        self.replay_diagnostics: Path | None = None
        progress_path = evidence / "worker-events.jsonl"
        self.replay_progress: list[dict[str, Any]] | None = (
            [
                json.loads(line)
                for line in progress_path.read_text().splitlines()
            ]
            if replay is not None
            and isinstance(spec, StudyTrialSpec)
            and progress_path.exists()
            else None
        )

    def close(self) -> None:
        if self.login is not None:
            self.login.__exit__(None, None, None)
            self.login = None

    def progress(self, value: dict[str, Any]) -> None:
        if self.replay_progress is not None:

            def stable(event: dict[str, Any]) -> dict[str, Any]:
                return {
                    k: v
                    for k, v in event.items()
                    if k not in ("elapsed_seconds", "host_monotonic_seconds")
                }

            if self.progress_count >= len(self.replay_progress) or stable(
                value
            ) != stable(self.replay_progress[self.progress_count]):
                if self.replay_diagnostics is not None:
                    save(
                        self.replay_diagnostics / "divergence.json",
                        {
                            "progress_index": self.progress_count,
                            "inference_index": self.index,
                            "expected": self.replay_progress[
                                self.progress_count
                            ]
                            if self.progress_count < len(self.replay_progress)
                            else None,
                            "observed": value,
                            "fresh_inference": 0,
                        },
                    )
                raise Halt("Exact replay worker event diverged")
        self.progress_count += 1
        now = time.monotonic()
        if value.get("operation") == "check_assisted":
            ident = int(value["id"])
            if value.get("event") == "operation_started":
                if ident in self.operation_starts:
                    raise Halt("Duplicate worker operation start")
                self.operation_starts[ident] = now
                self.prover_calls += 1
            elif value.get("event") in (
                "operation_completed",
                "operation_failed",
            ):
                started = self.operation_starts.pop(ident, None)
                if started is None:
                    raise Halt("Worker operation ended without a start")
                self.prover_seconds += now - started
        if self.replay is None:
            path = self.evidence / "worker-events.jsonl"
            with path.open("a") as stream:
                stream.write(
                    canonical({**value, "host_monotonic_seconds": now}) + "\n"
                )
                stream.flush()
                os.fsync(stream.fileno())
        if (
            self.replay_stop
            and self.replay_stop.get("boundary") == "worker_wait"
            and self.progress_count == self.replay_stop["progress_count"]
        ):
            raise TimeBudgetExhausted("Replay of recorded worker stop")

    def request(self, payload: dict[str, Any]) -> dict[str, Any]:
        request_bytes = len(canonical(payload).encode())
        if request_bytes > 512 * 1024:
            if self.resume_request is None:
                if self.replay is not None:
                    raise Halt(
                        "Replay unexpectedly reached an oversized request"
                    )
                self._input_limit(payload, request_bytes)
            elif (
                self.replay is None
                or self.index != len(self.replay)
                or payload != self.resume_request
            ):
                raise Halt("Oversized continuation request diverged")
            # An explicitly recorded rejected request may reach the exact
            # continuation checks below, but can never reach admission.
        req = pydantic_load(LLMRequest, payload)
        if req.num_completions != 1 or (
            req.structured_output is not None
            and self.spec.role != "researcher"
        ):
            raise Halt("Unsupported decision contract")
        if any(
            t.name
            not in {
                "ReadSkill",
                "SearchRocq",
                "InspectAt",
                "TryAutomation",
                "TryTactics",
            }
            for t in req.tools
        ):
            raise Halt("Unregistered solver tool capability")
        if (
            self.resume_request is not None
            and self.replay is not None
            and self.index == len(self.replay)
        ):
            if (
                payload != self.resume_request
                or self.replay_progress is None
                or self.progress_count != len(self.replay_progress)
                or self.operation_starts
            ):
                raise Halt("Continuation prefix or pending request diverged")
            # The replay reconstructed the same worker state. Retain original
            # prover timings; replay overhead consumes the remaining cell
            # clock but must not replace the original measured operations.
            starts: dict[int, float] = {}
            seconds = 0.0
            count = 0
            for progress_event in self.replay_progress:
                if progress_event.get("operation") != "check_assisted":
                    continue
                ident = int(progress_event["id"])
                if progress_event["event"] == "operation_started":
                    starts[ident] = float(
                        progress_event["host_monotonic_seconds"]
                    )
                    count += 1
                elif progress_event["event"] in (
                    "operation_completed",
                    "operation_failed",
                ):
                    seconds += float(
                        progress_event["host_monotonic_seconds"]
                    ) - starts.pop(ident)
            if starts:
                raise Halt("Continuation has unfinished prover operations")
            self.prover_seconds, self.prover_calls = seconds, count
            save(
                self.evidence / "resume-boundary.json",
                {
                    "calls": self.index,
                    "progress_count": self.progress_count,
                    "request": payload,
                    "fresh_inference_before_boundary": 0,
                },
            )
            self.resume_request = None
            self.replay = None
            self.replay_progress = None
        if request_bytes > 512 * 1024:
            self._input_limit(payload, request_bytes)
        if self.replay is not None:
            if (
                self.replay_stop
                and self.index == self.replay_stop.get("request_index")
                and self.replay_stop.get("boundary") == "request"
            ):
                if payload != self.replay_stop["request"]:
                    raise Halt("Replay stop request diverged")
                # A late completion is accounting evidence, never an answer
                # delivered to the strategy after its work deadline.
                if self.index < len(self.replay):
                    if self.replay[self.index].get("delivered", True):
                        raise Halt("Replay stop would drop a delivered answer")
                    self.index += 1
                error = (
                    ControlledStop
                    if self.replay_stop.get("kind") == "controlled_stop"
                    else TimeBudgetExhausted
                )
                raise error("Replay of recorded admission stop")
            if (
                self.index >= len(self.replay)
                or self.replay[self.index]["request"] != payload
            ):
                raise Halt("Exact replay diverged")
            response = self.replay[self.index]["response"]
            self.index += 1
            return response
        if isinstance(self.spec, StudyTrialSpec):
            save(
                self.evidence / f"intent-{self.index:04}.json",
                {
                    "request": payload,
                    "request_index": self.index,
                    "remaining_seconds": self.deadline - time.monotonic(),
                    "admitted": False,
                },
            )
        left = self.deadline - time.monotonic()
        if left < TIME_ADMISSION_RESERVE_SECONDS:
            self._time_stop(payload, "Insufficient time for another decision")
        if self.spec.backend == "responses_api":
            return self._api(req, payload, left)
        # Auth/quota checks precede admission: no inference was dispatched if
        # preflight fails. Once admitted, missing usage always remains unknown.
        native = self.evidence / f"events-{self.index}.jsonl"
        native.parent.mkdir(parents=True, exist_ok=True)
        with native.open("x") as stream:

            def event(value: dict[str, Any]) -> None:
                stream.write(canonical(value) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                from .contracts import ConcurrentTrialSpec

                if (
                    isinstance(self.spec, ConcurrentTrialSpec)
                    and value.get("method") == "ladon/quota"
                ):
                    from .concurrent import coordinator

                    active = coordinator(self.spec)
                    if active.quota:
                        active.quota.observe(
                            value["params"],
                            self.spec.identity + ":" + self.attempt,
                        )

            with self._ready_login(payload, event) as driver:
                # Startup and quota/model discovery consume the same cell
                # clock. Never admit against the pre-startup time estimate.
                if (
                    self.deadline - time.monotonic()
                    < TIME_ADMISSION_RESERVE_SECONDS
                ):
                    self._time_stop(
                        payload, "Startup consumed the decision time reserve"
                    )
                started = time.time()
                monotonic_start = time.monotonic()
                key = self.journal.admit(self.attempt, payload, self.spec)
                settled = False
                try:
                    researcher = self.spec.role == "researcher"
                    typed = isinstance(self.spec, OutputTrialSpec)
                    prompt = (
                        (
                            "Produce the registered research proposal in the supplied schema.\n"
                            if researcher
                            else "Choose the next action for this Delphyne transcript. content is a proof proposal (retain the requested code fence), or return tool_calls with typed object arguments.\n"
                            if typed
                            else "Choose the next action for this Delphyne transcript. content is a proof proposal (retain the requested code fence), or return tool_calls with JSON-encoded arguments.\n"
                        )
                        + (
                            "Tools are unavailable on this decision. Submit a nonempty proof proposal in content, retaining the requested code fence; tool_calls must be empty.\n"
                            if isinstance(self.spec, OutputTrialSpec)
                            and not researcher
                            and not req.tools
                            and self.spec.action_contract
                            in ("typed-actions-2", "typed-actions-3")
                            else ""
                        )
                        + canonical(
                            actions.provider_payload(
                                payload,
                                contract=self.spec.action_contract
                                if isinstance(self.spec, OutputTrialSpec)
                                else None,
                            )
                        )
                    )
                    if researcher and req.structured_output:
                        schema = (
                            actions.bounded(
                                req.structured_output.schema, researcher=True
                            )
                            if typed
                            else req.structured_output.schema
                        )
                    else:
                        schema = (
                            actions.schema(
                                req,
                                require_submission=isinstance(
                                    self.spec, OutputTrialSpec
                                )
                                and self.spec.action_contract
                                in ("typed-actions-2", "typed-actions-3"),
                            )
                            if typed
                            else action_schema(req)
                        )
                    if isinstance(self.spec, OutputTrialSpec):
                        driver.control = Limits(
                            self.spec.role,
                            self.deadline,
                            key,
                            version=self.spec.output_control,
                        )
                    result = driver.complete(
                        prompt,
                        schema,
                        model=self.spec.model,
                        effort=self.spec.effort,
                    )
                    if isinstance(self.spec, StudyTrialSpec):
                        save(
                            self.evidence / f"completion-{self.index:04}.json",
                            asdict(result),
                        )
                    self.journal.settle(
                        key,
                        result.usage,
                        self.spec,
                        {
                            "model": result.model,
                            "thread": result.thread,
                            "turn": result.turn,
                            "started_at": started,
                            "elapsed_seconds": time.monotonic()
                            - monotonic_start,
                        },
                    )
                    settled = True
                    if (
                        isinstance(result, ControlledCompletion)
                        and result.stop is not None
                    ):
                        save(
                            self.evidence / "control-stop.json",
                            {
                                "kind": "controlled_stop",
                                "boundary": "request",
                                "request": payload,
                                "request_index": self.index,
                                "progress_count": self.progress_count,
                                "admitted": True,
                                "receipt_id": key,
                                "stop": result.stop,
                            },
                        )
                        raise ControlledStop(result.stop["reason"])
                    try:
                        output = (
                            LLMOutput(content=canonical(result.value))
                            if researcher
                            else actions.output(result.value, req)
                            if typed
                            else action_output(result.value, req)
                        )
                    except (ValueError, TypeError, KeyError, ValidationError):
                        # Preserve the paid malformed answer as parser feedback.
                        output = LLMOutput(content=canonical(result.value))
                    cost = self.spec.tariff.price(result.usage)
                    response = LLMResponse(
                        [output],
                        dp.Budget(
                            {
                                "num_requests": 1,
                                "num_completions": 1,
                                "input_tokens": result.usage.input_tokens,
                                "cached_input_tokens": result.usage.cached_input_tokens,
                                "output_tokens": result.usage.output_tokens,
                                "price": cost,
                            }
                        ),
                        model_name=result.model,
                        usage_info={
                            **asdict(result.usage),
                            "cost_basis": "normalized_api_tariff",
                            "receipt_id": key,
                        },
                    )
                    late = (
                        isinstance(self.spec, StudyTrialSpec)
                        and time.monotonic() >= self.deadline
                    )
                    encoded = self._record(
                        payload, response, delivered=not late
                    )
                    if late:
                        self._time_stop(
                            payload,
                            "Receipt settled after work deadline",
                            admitted=True,
                        )
                    return encoded
                except BaseException as exc:
                    if not settled:
                        self.journal.settle(
                            key,
                            None,
                            self.spec,
                            {
                                "error_type": type(exc).__name__,
                                "started_at": started,
                                "elapsed_seconds": time.monotonic()
                                - monotonic_start,
                            },
                        )
                    raise

    @contextmanager
    def _ready_login(
        self,
        payload: dict[str, Any],
        event: Callable[[dict[str, Any]], None],
    ) -> Generator[AppServer]:
        study = isinstance(self.spec, StudyTrialSpec)

        def check(deadline: float) -> AppServer:
            if self.login is None:
                from .codex import CONCURRENT_CLIENT_VERSIONS
                from .contracts import ConcurrentTrialSpec

                options: dict[str, Any] = {}
                if isinstance(self.spec, ConcurrentTrialSpec):
                    options["client_versions"] = CONCURRENT_CLIENT_VERSIONS
                if isinstance(self.spec, OutputTrialSpec):
                    options["control"] = Limits(
                        self.spec.role,
                        self.deadline,
                        "pending",
                        version=self.spec.output_control,
                    )
                driver = AppServer(
                    seconds=max(0.001, deadline - time.monotonic()),
                    events=event,
                    tracked=study,
                    **options,
                )
                # __enter__ cleans up its process if initialization fails.
                self.login = driver.__enter__()
            self.login.events = event
            self.login.deadline = deadline
            self.login.preflight(self.spec.model, self.spec.effort)
            return self.login

        try:
            try:
                driver = ready(
                    check,
                    self.close,
                    event,
                    deadline=self.deadline - TIME_ADMISSION_RESERVE_SECONDS,
                )
            except TimeoutError:
                if (
                    self.deadline - time.monotonic()
                    <= TIME_ADMISSION_RESERVE_SECONDS
                ):
                    self._time_stop(payload, "Readiness used the time reserve")
                raise
            driver.deadline = self.deadline + (
                self.spec.settlement_grace_seconds
                if isinstance(self.spec, StudyTrialSpec)
                else 0
            )
            # Admission and inference occur in the caller, outside the
            # recovery handler. An admitted response can never be retried.
            yield driver
        except BaseException:
            self.close()
            raise
        finally:
            if (
                not isinstance(self.spec, StudyTrialSpec)
                or self.spec.process_lifetime == "per_request"
            ):
                self.close()

    def _input_limit(
        self, payload: dict[str, Any], request_bytes: int
    ) -> None:
        from .runner import CandidateFailure

        save(
            self.evidence / "input-limit.json",
            {
                "kind": "input_byte_limit",
                "request_bytes": request_bytes,
                "limit_bytes": 512 * 1024,
                "request_sha256": digest(payload),
                "request_index": self.index,
                "progress_count": self.progress_count,
                "admitted": False,
            },
        )
        # The hard input limit rejects this candidate request. Existing
        # CandidateFailure handling ends only this accounted opportunity.
        # journal.finish still rejects any unresolved prior model usage.
        raise CandidateFailure("Oversized inference request")

    def _time_stop(
        self, payload: dict[str, Any], reason: str, *, admitted: bool = False
    ) -> None:
        save(
            self.evidence / "time-budget.json",
            {
                "reason": reason,
                "remaining_seconds": self.deadline - time.monotonic(),
                "reserve_seconds": TIME_ADMISSION_RESERVE_SECONDS,
                "request_index": self.index - int(admitted),
                "request": payload,
                "admitted": admitted,
                "boundary": "request",
                "progress_count": self.progress_count,
            },
        )
        raise TimeBudgetExhausted(reason)

    def _record(
        self,
        payload: dict[str, Any],
        response: LLMResponse,
        *,
        delivered: bool = True,
    ) -> dict[str, Any]:
        encoded: Any = pydantic_dump(LLMResponse, response)
        record = {"request": payload, "response": encoded}
        if isinstance(self.spec, StudyTrialSpec):
            record["delivered"] = delivered
        save(
            self.evidence / f"call-{self.index:04}.json",
            record,
        )
        self.index += 1
        return encoded

    def _api(
        self, req: LLMRequest, payload: dict[str, Any], seconds: float
    ) -> dict[str, Any]:
        from runtime.campaign_budget import CampaignResponsesModel, Ledger

        ledger = Ledger(shared_api_ledger())
        ledger.create(
            self.spec.api_ceiling, {"inference": self.spec.api_ceiling}
        )
        with ledger.connect() as db:
            if db.execute(
                "SELECT 1 FROM receipts WHERE status IN ('in_flight','unknown_charge') OR charged > reserved + 1e-9 OR json_extract(usage, '$.exception') IS NOT NULL LIMIT 1"
            ).fetchone():
                raise Halt(
                    "Shared API billing requires reconciliation before admission"
                )
        if self.api_model is None:
            ledger_path = shared_api_ledger()
            rates = self.spec.tariff
            self.api_model = CampaignResponsesModel(
                options={"model": self.spec.model},
                pricing=ModelPricing(
                    rates.input_per_million / 1e6,
                    rates.cached_per_million / 1e6,
                    rates.output_per_million / 1e6,
                ),
                ledger_file=str(ledger_path),
                stage="inference",
                cell=self.spec.campaign + ":" + self.attempt,
                use_reasoning_cache=True,
                convert_user_feedback_to_tool=True,
                halt_on_billing_issue=True,
                require_standard_tariff=True,
            )
        model = self.api_model
        model.request_timeout = seconds
        model.response_archive = str(
            self.evidence / f"provider-{self.index:04}.json"
        )
        full = model.add_model_defaults(
            replace(
                req,
                options={
                    **req.options,
                    "model": self.spec.model,
                    "reasoning_effort": self.spec.effort,
                },
            )
        )
        bound = (
            model._input_bound(full) * model.pricing.dollars_per_input_token
            + full.options["max_completion_tokens"]
            * model.pricing.dollars_per_output_token
        )
        if model._input_bound(full) > 128000:
            raise Halt(
                "API fallback context exceeds its qualified tariff envelope"
            )
        key = self.journal.admit(
            self.attempt, payload, self.spec, reservation=bound
        )
        settled = False
        try:
            response = model.send_request(full, None)
            raw = response.usage_info
            if not isinstance(raw, dict):
                raise Halt("API response lacks usage")
            raw = cast(dict[str, Any], raw)
            usage = Usage(
                raw["input_tokens"],
                raw.get("input_tokens_details", {}).get("cached_tokens", 0),
                raw["output_tokens"],
                raw.get("output_tokens_details", {}).get(
                    "reasoning_tokens", 0
                ),
            )
            settled = True  # settle persists overruns before raising
            self.journal.settle(
                key, usage, self.spec, {"model": response.model_name}
            )
            return self._record(payload, response)
        except BaseException as exc:
            if not settled:
                self.journal.settle(
                    key, None, self.spec, {"error_type": type(exc).__name__}
                )
            raise
