"""Trusted inference broker. Candidate outputs never determine usage."""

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

from .artifacts import canonical, save
from .codex import AppServer, Completion
from .contracts import TrialSpec, Usage
from .journal import Halt, Journal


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
    ) -> None:
        self.journal, self.spec, self.attempt = journal, spec, attempt
        self.evidence, self.deadline = evidence, deadline
        self.replay = replay
        self.index = 0
        self.api_model: Any = None

    def request(self, payload: dict[str, Any]) -> dict[str, Any]:
        if len(canonical(payload).encode()) > 512 * 1024:
            raise Halt("Oversized inference request")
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
        if self.replay is not None:
            if (
                self.index >= len(self.replay)
                or self.replay[self.index]["request"] != payload
            ):
                raise Halt("Exact replay diverged")
            response = self.replay[self.index]["response"]
            self.index += 1
            return response
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise Halt("Cell deadline")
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

            with AppServer(seconds=left, events=event) as driver:
                driver.preflight(self.spec.model, self.spec.effort)
                key = self.journal.admit(self.attempt, payload, self.spec)
                settled = False
                try:
                    researcher = self.spec.role == "researcher"
                    prompt = (
                        "Produce the registered research proposal in the supplied schema.\n"
                        if researcher
                        else "Choose the next action for this Delphyne transcript. content is a proof proposal (retain the requested code fence), or return tool_calls with JSON-encoded arguments.\n"
                    ) + canonical(payload)
                    schema = (
                        req.structured_output.schema
                        if researcher and req.structured_output
                        else action_schema(req)
                    )
                    result = driver.complete(
                        prompt,
                        schema,
                        model=self.spec.model,
                        effort=self.spec.effort,
                    )
                    self.journal.settle(
                        key,
                        result.usage,
                        self.spec,
                        {
                            "model": result.model,
                            "thread": result.thread,
                            "turn": result.turn,
                        },
                    )
                    settled = True
                    try:
                        output = (
                            LLMOutput(content=canonical(result.value))
                            if researcher
                            else action_output(result.value, req)
                        )
                    except (ValueError, TypeError, KeyError):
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
                    return self._record(payload, response)
                except BaseException as exc:
                    if not settled:
                        self.journal.settle(
                            key,
                            None,
                            self.spec,
                            {"error_type": type(exc).__name__},
                        )
                    raise

    def _record(
        self, payload: dict[str, Any], response: LLMResponse
    ) -> dict[str, Any]:
        encoded: Any = pydantic_dump(LLMResponse, response)
        save(
            self.evidence / f"call-{self.index:04}.json",
            {"request": payload, "response": encoded},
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
