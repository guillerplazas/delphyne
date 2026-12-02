"""Opt-in, process-safe admission and receipts for paid ACE campaigns.

The ordinary Delphyne dollar budget is a stopping rule, not a billing
ceiling. This ledger reserves a request's upper bound before dispatch.
Unknown charges retain their entire reservation; crashed workers never
silently release money. Cached requests bypass the adapter and cost zero.
Both agent harnesses use the same Python adapter and SQLite ledger.
"""

# pyright: strict

import json
import math
import os
import re
import sqlite3
import time
import uuid
from dataclasses import dataclass, field, fields, replace
from pathlib import Path
from typing import Any, Literal, cast, override

import openai
from openai import omit

from delphyne.stdlib import openai_api as oa
from delphyne import Budget
from delphyne.core.refs import ToolCall
from delphyne.stdlib.models import (
    LLM,
    LLMBusyException,
    LLMOutput,
    LLMRequest,
    LLMResponse,
    ModelPricing,
)
from runtime.admission_events import record
from runtime.proof_blocks import NO_ANSWER


class CampaignExhausted(RuntimeError):
    """No more requests can be admitted within a campaign allocation."""


class Ledger:
    def __init__(self, path: Path):
        self.path = path

    def create(self, ceiling: float, stages: dict[str, float]) -> None:
        if (
            not math.isfinite(ceiling)
            or ceiling <= 0
            or any(not math.isfinite(v) or v <= 0 for v in stages.values())
        ):
            raise ValueError("budgets must be positive")
        if sum(stages.values()) > ceiling + 1e-9:
            raise ValueError("stage allocations exceed campaign ceiling")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS settings (config TEXT)")
            db.execute(
                "CREATE TABLE IF NOT EXISTS allocation_origin (config TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS transfers (created REAL, source TEXT, target TEXT, amount REAL, reason TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS receipts ("
                "id TEXT PRIMARY KEY, stage TEXT, model TEXT, pid INTEGER, "
                "created REAL, reserved REAL, charged REAL, status TEXT, "
                "usage TEXT, cell TEXT)"
            )
            if "cell" not in {
                r[1] for r in db.execute("PRAGMA table_info(receipts)")
            }:
                db.execute("ALTER TABLE receipts ADD COLUMN cell TEXT")
            config = json.dumps([ceiling, stages], sort_keys=True)
            old = db.execute("SELECT config FROM settings").fetchone()
            origin = db.execute(
                "SELECT config FROM allocation_origin"
            ).fetchone()
            original_config = (
                origin[0]
                if origin is not None
                else old[0]
                if old is not None
                else config
            )
            if original_config != config:
                raise ValueError("ledger already has a different allocation")
            if origin is None:
                db.execute(
                    "INSERT INTO allocation_origin VALUES (?)",
                    (original_config,),
                )
            if old is None:
                db.execute("INSERT INTO settings VALUES (?)", (config,))

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=60)

    def transfer(
        self, source: str, target: str, amount: float, reason: str
    ) -> None:
        """Move unused stage capacity; total authorization never changes."""
        if (
            not math.isfinite(amount)
            or amount <= 0
            or not reason.strip()
            or source == target
        ):
            raise ValueError("invalid allocation transfer")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            ceiling, stages = json.loads(
                db.execute("SELECT config FROM settings").fetchone()[0]
            )
            if source not in stages or target not in stages:
                raise ValueError("unknown allocation")
            used = float(
                db.execute(
                    "SELECT COALESCE(SUM(COALESCE(charged,reserved)),0) FROM receipts WHERE stage=?",
                    (source,),
                ).fetchone()[0]
            )
            if stages[source] - amount < used - 1e-9:
                raise CampaignExhausted(
                    "cannot transfer committed or reserved money"
                )
            stages[source] -= amount
            stages[target] += amount
            db.execute(
                "UPDATE settings SET config=?",
                (json.dumps([ceiling, stages], sort_keys=True),),
            )
            db.execute(
                "INSERT INTO transfers VALUES (?,?,?,?,?)",
                (time.time(), source, target, amount, reason),
            )

    def reserve(
        self,
        stage: str,
        model: str,
        amount: float,
        cell: str = "",
        *,
        halt_on_billing_issue: bool = False,
        free: bool = False,
    ) -> str:
        """Admit one request and return its receipt key.

        `free` admits a reservation of zero dollars, for a model whose
        registered rates are all zero (hosted at KIT). The request still
        gets a receipt, so it counts against a daily request quota and
        its usage is kept. Without `free` a zero amount raises: it would
        mean a missing price.

        `halt_on_billing_issue` refuses every reservation once some
        receipt holds money whose charge is unknown or disputed. A
        receipt that reserved nothing holds no money, so a timeout or a
        rate-limit answer of a free model does not stop the campaign.
        """
        if not math.isfinite(amount) or amount < 0:
            raise ValueError("reservation must be positive")
        if amount == 0 and not free:
            raise ValueError("reservation must be positive")
        if amount > 0 and free:
            raise ValueError("a free request reserves nothing")
        deadline = time.monotonic() + 1800
        while True:
            with self.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                if (
                    halt_on_billing_issue
                    and db.execute(
                        "SELECT 1 FROM receipts WHERE reserved > 0 AND ("
                        "status='unknown_charge' "
                        "OR charged > reserved + 1e-9 "
                        "OR json_extract(usage, '$.exception') IS NOT NULL"
                        ") LIMIT 1"
                    ).fetchone()
                ):
                    raise CampaignExhausted(
                        "Campaign billing requires reconciliation"
                    )
                row = db.execute("SELECT config FROM settings").fetchone()
                if row is None:
                    raise ValueError("uninitialized campaign ledger")
                ceiling, stages = json.loads(row[0])
                if stage not in stages:
                    raise ValueError(f"unknown campaign stage: {stage}")
                totals = db.execute(
                    "SELECT stage, SUM(COALESCE(charged,reserved)), "
                    "SUM(CASE WHEN charged IS NULL THEN reserved ELSE 0 END) "
                    "FROM receipts GROUP BY stage"
                ).fetchall()
                used = sum(float(r[1]) for r in totals)
                pending = sum(float(r[2]) for r in totals)
                own = next((float(r[1]) for r in totals if r[0] == stage), 0)
                own_pending = next(
                    (float(r[2]) for r in totals if r[0] == stage), 0
                )
                if used + amount <= ceiling and own + amount <= stages[stage]:
                    key = uuid.uuid4().hex
                    db.execute(
                        "INSERT INTO receipts VALUES (?,?,?,?,?,?,NULL,?,NULL,?)",
                        (
                            key,
                            stage,
                            model,
                            os.getpid(),
                            time.time(),
                            amount,
                            "in_flight",
                            cell,
                        ),
                    )
                    return key
                if (
                    used - pending + amount > ceiling
                    or own - own_pending + amount > stages[stage]
                    or time.monotonic() >= deadline
                ):
                    raise CampaignExhausted(
                        f"{stage}: committed ${own - own_pending:.4f}; "
                        f"cannot reserve ${amount:.4f}"
                    )
            time.sleep(0.25)

    def settle(
        self, key: str, charge: float | None, usage: dict[str, Any]
    ) -> None:
        if charge is not None and (not math.isfinite(charge) or charge < 0):
            raise ValueError("invalid charge; reservation remains in force")
        exceeded = False
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT reserved,charged FROM receipts WHERE id=?", (key,)
            ).fetchone()
            if row is None or row[1] is not None:
                raise ValueError("missing or already settled reservation")
            # Unknown billing is a liability, never a free retry.
            actual = float(row[0]) if charge is None else charge
            status = "unknown_charge" if charge is None else "settled"
            db.execute(
                "UPDATE receipts SET charged=?,status=?,usage=? WHERE id=?",
                (actual, status, json.dumps(usage, sort_keys=True), key),
            )
            exceeded = actual > float(row[0]) + 1e-9
        if exceeded:
            # Preserve the actual charge even when the bound was violated.
            raise RuntimeError("billing exceeded the reserved upper bound")

    def summary(self) -> dict[str, Any]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT stage,status,COUNT(*),SUM(COALESCE(charged,reserved)) "
                "FROM receipts GROUP BY stage,status"
            ).fetchall()
            ceiling, allocations = json.loads(
                db.execute("SELECT config FROM settings").fetchone()[0]
            )
            transfers = db.execute("SELECT * FROM transfers").fetchall()
        return {
            "ceiling": ceiling,
            "allocations": allocations,
            "transfers": [
                dict(
                    zip(("created", "source", "target", "amount", "reason"), r)
                )
                for r in transfers
            ],
            "liability": sum(float(r[3]) for r in rows),
            "groups": [
                dict(zip(("stage", "status", "requests", "dollars"), r))
                for r in rows
            ],
        }


@dataclass(kw_only=True)
class CampaignResponsesModel(oa.OpenAIResponsesModel):
    """Responses transport with one visible, reserved HTTP attempt.

    Uses Delphyne's request translation and response parsing unchanged. SDK
    retries are disabled: every retry by the policy gets its own receipt.
    Input admission bounds UTF-8 payload bytes (at most one text token per
    byte), all prior generated tokens for opaque reasoning references, and
    32K tokens of framing allowance. Images/audio are not used by this
    campaign. Actual usage is checked against the reservation on every call.
    """

    ledger_file: str
    stage: str
    cell: str = ""
    reasoning_allowance: int = field(init=False, default=0)
    output_limit: int = 32768
    estimate_dollars: bool = False
    halt_on_billing_issue: bool = False
    request_timeout: float = 600
    response_archive: str | None = None
    require_standard_tariff: bool = False
    parallel_tool_calls: bool | None = None
    """Sent as the request's `parallel_tool_calls` when not `None`.
    `False` asks the provider for at most one tool call per reply."""
    max_tool_calls: int | None = None
    """Keep at most this many distinct tool calls of a reply (see
    `limit_tool_calls`); `None` keeps the reply as received."""
    tool_call_ids: Literal["alnum9"] | None = None
    """Form of the tool-call ids sent back in the conversation; `None`
    sends Delphyne's (`call_1`, `call_2`, ...). See `alnum9_call_ids`."""

    def _input_bound(self, req: LLMRequest) -> int:
        inp, _ = oa.translate_chat_for_responses(
            req, self.reasoning_cache, self.convert_user_feedback_to_tool
        )
        tools = [oa._make_responses_tool(t) for t in req.tools]  # pyright: ignore[reportPrivateUsage]
        fmt = oa._responses_response_format(  # pyright: ignore[reportPrivateUsage]
            req.structured_output, self.no_json_schema
        )
        return (
            len(json.dumps([inp, tools, fmt], default=str).encode())
            + self.reasoning_allowance
            + 32768
        )

    @override
    def estimate_budget(self, req: LLMRequest) -> Budget:
        estimate = super().estimate_budget(req)
        if not self.estimate_dollars:
            return estimate
        full = self.add_model_defaults(req)
        assert self.pricing is not None
        bound = (
            self._input_bound(full) * self.pricing.dollars_per_input_token
            + full.options.get("max_completion_tokens", self.output_limit)
            * self.pricing.dollars_per_output_token
        )
        return estimate + Budget({"price": bound})

    @override
    def add_model_defaults(self, req: LLMRequest) -> LLMRequest:
        req = super().add_model_defaults(req)
        return replace(
            req,
            options={
                **req.options,
                "max_completion_tokens": min(
                    req.options.get(
                        "max_completion_tokens", self.output_limit
                    ),
                    self.output_limit,
                ),
            },
        )

    @override
    def _send_final_request(self, req: LLMRequest) -> LLMResponse:
        if req.num_completions != 1:
            raise ValueError("campaign transport requires one completion")
        assert self.pricing is not None
        options = req.options
        assert "model" in options and "max_completion_tokens" in options
        inp, log = oa.translate_chat_for_responses(
            req, self.reasoning_cache, self.convert_user_feedback_to_tool
        )
        tools = [oa._make_responses_tool(t) for t in req.tools]  # pyright: ignore[reportPrivateUsage]
        fmt = oa._responses_response_format(  # pyright: ignore[reportPrivateUsage]
            req.structured_output, self.no_json_schema
        )
        if self.tool_call_ids == "alnum9":
            inp = alnum9_call_ids(inp)
        bound_input = self._input_bound(req)
        bound = (
            bound_input * self.pricing.dollars_per_input_token
            + options["max_completion_tokens"]
            * self.pricing.dollars_per_output_token
        )
        ledger = Ledger(Path(self.ledger_file))
        key = ledger.reserve(
            self.stage,
            options["model"],
            bound,
            self.cell,
            halt_on_billing_issue=self.halt_on_billing_issue,
            free=is_free(self.pricing),
        )
        record(
            "model",
            "invoked",
            receipt=key,
            cached=False,
            output_limit=options["max_completion_tokens"],
            estimate_dollars=bound,
        )
        try:
            with openai.OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                max_retries=0,
                timeout=self.request_timeout,
            ) as client:
                response = client.responses.create(
                    model=options["model"],
                    input=inp,
                    temperature=options.get("temperature", omit),
                    reasoning={"effort": options["reasoning_effort"]}
                    if "reasoning_effort" in options
                    else omit,
                    max_output_tokens=options["max_completion_tokens"],
                    top_logprobs=options.get("top_logprobs", omit),
                    tools=tools if tools else omit,
                    text=fmt,
                    tool_choice=options.get("tool_choice", omit),
                    include=["message.output_text.logprobs"]
                    if options.get("logprobs", False)
                    else [],
                    store=True,
                    service_tier="default"
                    if self.require_standard_tariff
                    else omit,
                    parallel_tool_calls=omit
                    if self.parallel_tool_calls is None
                    else self.parallel_tool_calls,
                )
        except Exception as ex:
            rejected = isinstance(ex, openai.APIStatusError) and (
                ex.status_code in {400, 401, 403, 404, 422, 429}
            )
            ledger.settle(
                key,
                0.0 if rejected else None,
                {"exception": type(ex).__name__},
            )
            record(
                "model",
                "rejected" if rejected else "unknown_charge",
                receipt=key,
            )
            if busy(ex, free=is_free(self.pricing)):
                raise LLMBusyException(ex) from ex
            raise
        usage = response.usage
        if self.response_archive is not None:
            # Optional trusted-parent evidence sink; no credentials are part
            # of a Responses object. Exclusive creation prevents overwrites.
            archive = Path(self.response_archive)
            archive.parent.mkdir(parents=True, exist_ok=True)
            with archive.open("x") as stream:
                stream.write(response.model_dump_json())
                stream.flush()
                os.fsync(stream.fileno())
        if usage is None:
            ledger.settle(key, None, {"response_id": response.id})
            raise RuntimeError("response has no billing usage")
        if self.require_standard_tariff:
            details = cast(
                dict[str, Any], usage.to_dict().get("input_tokens_details", {})
            )
            unsupported = (
                response.service_tier != "default"
                or usage.input_tokens > 128000
                or any(
                    value for name, value in details.items() if "write" in name
                )
            )
            if unsupported:
                ledger.settle(
                    key,
                    None,
                    {
                        "response_id": response.id,
                        "exception": "UnqualifiedTariff",
                        "usage": usage.to_dict(),
                    },
                )
                raise RuntimeError("Unqualified tariff; reservation retained")
        spent = oa._compute_spent_budget(  # pyright: ignore[reportPrivateUsage]
            1, self.model_class, self.pricing, usage
        )
        ledger.settle(
            key,
            spent["price"],
            {
                **usage.to_dict(),
                "response_id": response.id,
                "model": response.model,
                "input_bound": bound_input,
                "status": response.status,
                "http_timeout_seconds": self.request_timeout,
            },
        )
        self.reasoning_allowance += usage.output_tokens
        record(
            "model",
            "settled",
            receipt=key,
            dollars=spent["price"],
            output_tokens=usage.output_tokens,
            status=response.status,
            truncated=response.status == "incomplete",
        )
        output, parsed_log = self._parse_response(response, req)
        if output is None and reasoning_only_cut_off(response):
            output = LLMOutput(NO_ANSWER, finish_reason="length")
        if output is not None and self.max_tool_calls is not None:
            output = limit_tool_calls(output, self.max_tool_calls)
        return LLMResponse(
            [] if output is None else [output],
            Budget(spent),
            [*log, *parsed_log],
            response.model,
            usage.to_dict(),
        )


def reasoning_only_cut_off(response: Any) -> bool:
    """The reply reached the output limit while the model was still
    reasoning: it holds no text and no tool call.

    Delphyne returns no output for such a reply, and the search then has
    nothing to continue from: the attempt ends, unsolved, without the
    model being told. On the platform check of 2026-11-25 two of five
    GLM attempts ended this way after their first request. The request
    was answered and billed, so it is a turn like any other: the
    transport returns `NO_ANSWER` in its place, the solver's parser
    answers it with a message saying what happened
    (`runtime/proof_blocks.py`), and the attempt goes on within its
    request limit. A reply that was cut off after some text is not this
    case; the proof-block reader already handles it.
    """
    details = getattr(response, "incomplete_details", None)
    return (
        getattr(response, "status", None) == "incomplete"
        and getattr(details, "reason", None) == "max_output_tokens"
    )


def busy(ex: BaseException, *, free: bool) -> bool:
    """Whether a refused request may be sent again
    (`LLMBusyException`; the policy decides how often). A rate limit or
    a timeout: yes. A server error (HTTP 5xx): only for a model without
    a price, where a request that ran after all cannot be charged twice.
    KIT's gateway answered 500, "Server Connection Error", to 5 of 206
    cells on 25 and 26 November 2026."""
    if isinstance(ex, (openai.RateLimitError, openai.APITimeoutError)):
        return True
    return free and isinstance(ex, openai.InternalServerError)


def is_free(pricing: ModelPricing) -> bool:
    """Every registered rate of the model is zero: a request costs no
    money and reserves none (`Ledger.reserve`, `free`)."""
    return (
        pricing.dollars_per_input_token == 0
        and pricing.dollars_per_cached_input_token == 0
        and pricing.dollars_per_output_token == 0
    )


def alnum9_call_ids[T](inp: T) -> T:
    """The request's input with every tool-call id rewritten to nine
    letters and digits: `call_7` becomes `call00007`.

    Why: the Mistral model hosted at KIT refuses any other form. Its
    first request passes; the second, which sends back the first tool
    call, is answered "Tool call id was call_1 but must be a-z, A-Z,
    0-9, with a length of 9" (platform check, 2026-11-25). The rewriting
    depends on the id alone, so a call keeps its id from one request to
    the next and the conversation's prefix stays the same.
    """

    def rewritten(item: Any) -> Any:
        entry = cast(dict[str, Any], item) if isinstance(item, dict) else {}
        if "call_id" not in entry:
            return cast(Any, item)
        match = re.fullmatch(r"call_(\d{1,5})", str(entry["call_id"]))
        if match is None:
            raise ValueError(f"Unexpected tool-call id {entry['call_id']!r}")
        return {**entry, "call_id": f"call{int(match[1]):05d}"}

    return cast(T, [rewritten(item) for item in cast(list[Any], inp)])


def limit_tool_calls(output: LLMOutput, limit: int) -> LLMOutput:
    """`output` with repeated tool calls removed and at most `limit` kept,
    in the order the model made them.

    Why: a locally hosted model answered one request with 436 tool calls,
    many of them identical (KIT gateway check, 2026-11-20). Identical
    calls cannot be told apart in the conversation that follows, and
    Delphyne's Responses translation then refuses to build the next
    request. The provider already billed the reply; only what the solver
    acts on is reduced.
    """
    if limit < 1:
        raise ValueError("at least one tool call must be allowed")
    kept: list[ToolCall] = []
    for call in output.tool_calls:
        if call not in kept:
            kept.append(call)
    if len(kept) == len(output.tool_calls) <= limit:
        return output
    return replace(output, tool_calls=tuple(kept[:limit]))


def for_campaign(model: LLM) -> LLM:
    """Wrap only explicitly opted-in Responses campaigns."""
    path = os.environ.get("OMPHALOS_CAMPAIGN_LEDGER")
    if not path:
        return model
    if not isinstance(model, oa.OpenAIResponsesModel):
        raise ValueError("campaign ledger supports Responses models only")
    args: dict[str, Any] = {
        f.name: getattr(model, f.name) for f in fields(model) if f.init
    }
    return CampaignResponsesModel(
        **args,
        ledger_file=str(Path(path).resolve()),
        stage=os.environ["OMPHALOS_CAMPAIGN_STAGE"],
        cell=os.environ.get("OMPHALOS_CAMPAIGN_CELL", ""),
        estimate_dollars=os.environ.get("OMPHALOS_ESTIMATE_DOLLARS") == "1",
    )
