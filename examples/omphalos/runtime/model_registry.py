"""
Model resolution and pricing for the omphalos baselines.

Delphyne's `price` budget metric is the quantity every cost claim in
this project rests on, so it must never be an estimate. The stdlib
pricing table (`delphyne.stdlib.standard_models.PRICING`) resolves an
unknown model name through a *longest-prefix* fallback: any
`gpt-5.4-*` or `gpt-5.6-*` name matches the `gpt-5` entry and is
silently billed at 1.25 / 0.125 / 10.00 per M tokens. That is how the
archived gpt-5.4 sweeps under `obsolete/experiments/previous/` came to be
under-billed by ~1.75x (see `tools/analysis/reprice.py`, which corrects them
offline, and the 2026-08-10 entry in `PROGRESS.md`).

This module is therefore the single source of truth for the pricing of
every model omphalos has ever run, and it *refuses* to guess: a name in
a guarded family (`_GUARDED_FAMILIES`) that has no exact entry raises
instead of falling through to the prefix match. Everything outside
those families keeps stdlib behavior unchanged.

**Rates are dated, because prices change under you.** On 2026-07-30
OpenAI cut gpt-5.6-luna by 80% and gpt-5.6-terra by 20% (sol unmoved),
which lands squarely in the middle of this project's run history: the
2026-07-21/22 sweeps were billed at the old rates and the 2026-08-12
Responses arms at the new ones. A single rate per model cannot describe
both, and using one silently overstated every August figure by 20%.

That is the same failure as the gpt-5.4 mispricing seen from the other
side. The exact-match guard catches an *unknown model name*; it cannot
catch a *stale rate for a name it knows*. Dating the entries is what
closes that gap, and it is why `pricing_for` takes an `on` date: a cost
is only meaningful relative to when it was incurred.

Published API rates (dollars per million input / cached-input / output
tokens), newest first per model:

- gpt-6-astra:  10.00 / 1.00 / 50.00   verified 2026-09-19
- gpt-5.6-sol:   4.00 / 0.40 / 20.00   verified 2026-09-19
                 5.00 / 0.50 / 30.00   previous registry assumption
- gpt-5.6-terra: 2.00 / 0.20 / 12.00   from 2026-07-30
                 2.50 / 0.25 / 15.00   before that
- gpt-5.6-luna:  0.20 / 0.02 /  1.20   from 2026-07-30
                 1.00 / 0.10 /  6.00   before that
- gpt-5.4:       2.50 / 0.25 / 15.00

The September 19 boundary records verification, not an inferred provider
price-change date. Earlier entries are preserved for archival reproducibility.
The independent campaign additionally accounts for cache writes, service
tiers, regional processing and long-context premiums in its local adapter.

The upstream fix (adding these entries to the stdlib table and dropping
the prefix inference) lives on the `fix/openai-pricing` branch. Even
once it lands, this module stays useful: it is what makes a *missing*
rate an error rather than a plausible-looking number, and the stdlib
table is undated.

**The KIT gateway (since 2026-11-20).** A name of the form
`kit:<gateway-model-id>` (`kit:azure.gpt-5.6-luna`) is served by KIT's
KI-Toolbox instead of the provider's own endpoint. It is a different
billing party with its own published rates, so such names resolve only
through `KIT_GATEWAY_PRICING`, by exact match, and never through the
tables above. See `KIT_GATEWAY_BASE_URL` for the endpoint and what was
measured about it.
"""

# pyright: strict

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal, cast

import delphyne as dp
from delphyne.stdlib.models import (
    PER_MILLION,
    LLM,
    ModelPricing,
    ReasoningEffort,
    RequestOptions,
)
from delphyne.stdlib.standard_models import PRICING as STDLIB_PRICING

type OmphalosReasoningEffort = Literal[
    "none", "low", "medium", "high", "xhigh", "max"
]
"""
The reasoning-effort ladder gpt-5.6 actually accepts, measured rather
than assumed (`tools/maintenance/probe_responses_api.py`; the provider names all six
in its own rejection message).

It differs from the stdlib `ReasoningEffort` at both ends: the stdlib
offers `"minimal"`, which every gpt-5.6 variant *rejects*, and stops at
`"high"`, leaving `"xhigh"` and `"max"` unreachable. Values are `cast`
to the stdlib type where they enter `RequestOptions` — the same pattern
this project used for `"none"` before the stdlib literal was widened.
Widening it again upstream is HINTS #3; nothing here is blocked on that.
"""

type ApiType = Literal["chat_completions", "responses"]
"""
Which OpenAI API a model is reached through.

`"chat_completions"` is what every archived omphalos run used and stays
the default, so those runs keep replaying byte-identically.
`"responses"` unlocks the Responses API, and with it the only way to
give a gpt-5.6 model tools *and* reasoning at the same time.
"""

# fmt: off


_LAUNCH = date(2000, 1, 1)
"""
Stand-in "since forever" date for a rate with no known predecessor. Any
real run postdates it, so it is the terminal entry of every history and
guarantees `pricing_for` always resolves.
"""


def _per_million(inp: float, cached_inp: float, out: float) -> ModelPricing:
    return ModelPricing(
        dollars_per_input_token=inp * PER_MILLION,
        dollars_per_cached_input_token=cached_inp * PER_MILLION,
        dollars_per_output_token=out * PER_MILLION,
    )


PRICE_CUT_2026_07_30 = date(2026, 7, 30)
"""
The day OpenAI cut gpt-5.6 prices (luna -80%, terra -20%, sol unmoved).
Named because several entries below and one guard in `tools/analysis/reprice.py`
refer to the same boundary.
"""

OMPHALOS_PRICING: Mapping[str, Sequence[tuple[date, ModelPricing]]] = {
    # gpt-5.6 family — canonical since the 2026-07-21 migration.
    # Each list is ordered newest-first; `pricing_for` picks the first
    # entry whose date is not in the future relative to the query.
    "gpt-5.6-sol": [
        (date(2026, 9, 19), _per_million(4.00, 0.40, 20.00)),
        (_LAUNCH, _per_million(5.00, 0.50, 30.00)),
    ],
    # Verified against official model pages on 2026-09-19. Older
    # measurements retain their dated rates; no inferred launch date.
    "gpt-6-astra": [
        (date(2026, 9, 19), _per_million(10.00, 1.00, 50.00)),
    ],
    "gpt-5.6-terra": [
        (PRICE_CUT_2026_07_30, _per_million(2.00, 0.20, 12.00)),
        (_LAUNCH, _per_million(2.50, 0.25, 15.00)),
    ],
    "gpt-5.6-luna": [
        (PRICE_CUT_2026_07_30, _per_million(0.20, 0.02, 1.20)),
        (_LAUNCH, _per_million(1.00, 0.10, 6.00)),
    ],
    # gpt-5.4 family — the archived sweeps under `obsolete/experiments/previous/`
    # all ran on the dated snapshot; the bare name is listed so the
    # family rate is documented in one place.
    "gpt-5.4": [(_LAUNCH, _per_million(2.50, 0.25, 15.00))],
    "gpt-5.4-2026-03-05": [(_LAUNCH, _per_million(2.50, 0.25, 15.00))],
}
"""
Exact per-model rate *histories* for every model omphalos has run.

Adding a model to a benchmark sweep means adding its published rate
here first; changing a price means *prepending* a dated entry rather
than editing the old one, so archived runs keep reproducing at the rate
they were actually billed at.
"""

KIT_GATEWAY_PRICING: Mapping[str, Sequence[tuple[date, ModelPricing]]] = {
    # Rates from KIT's own model table
    # (https://www.scc.kit.edu/en/services/ki-toolbox.php), read on
    # 2026-11-20: dollars per million input / output tokens, a cache
    # hit billed at 10% of input. KIT states the figures follow the
    # official Azure (EU) prices, which is why luna is 10% above the
    # OpenAI rate.
    "azure.gpt-5.6-luna": [
        (date(2026, 11, 20), _per_million(0.22, 0.022, 1.32)),
    ],
    # Hosted at KIT: "no charge", outside the monthly budget.
    "kit.glm-5.3-flash": [
        (date(2026, 11, 20), _per_million(0.0, 0.0, 0.0)),
    ],
    "kit.deepseek-v4-flash": [
        (date(2026, 11, 20), _per_million(0.0, 0.0, 0.0)),
    ],
    # Hosted at KIT like the two above. KIT's page lists it among the
    # locally hosted models, without a per-token cost (read 2026-11-25
    # through an automated reader; to be confirmed by hand).
    "kit.mistral-small-4-119b-a8b": [
        (date(2026, 11, 25), _per_million(0.0, 0.0, 0.0)),
    ],
}
"""
Rate histories for models reached through the KIT gateway, keyed by the
gateway's own model ID (what `GET /models` lists) and maintained exactly
like `OMPHALOS_PRICING`: by hand, from the operator's page, newest
first, never edited in place.

Two limits of these figures:

- KIT adds a 25% surcharge on *cache writes* for gpt-5.6 and later.
  `ModelPricing` has no cache-write rate, so the recorded `price`
  under-counts by 25% of the input rate on every token written to the
  cache. The amount KIT actually charged is shown per user at
  https://my.litellm.scc.kit.edu.
- A zero rate makes a dollar budget inert. Runs on a local model are
  bounded by `num_requests` alone.
"""

# fmt: on


@dataclass(frozen=True)
class KitSurcharges:
    """What KIT charges on top of the three rates of `ModelPricing`."""

    cache_write: float = 1.0
    """Factor on the input rate for input tokens written to the cache."""
    long_context_tokens: int | None = None
    """Input size of one request above which the long-context factors
    apply; `None` when the model has no such rule."""
    long_input: float = 1.0
    long_output: float = 1.0


KIT_GATEWAY_SURCHARGES: Mapping[str, KitSurcharges] = {
    # Cache writes: KIT's page, read 2026-11-20 ("25% surcharge on cache
    # writes for GPT 5.6 and later"). Long context: the page's footnote
    # as an automated summary gave it on 2026-11-23 (above 272,000 input
    # tokens, input x2 and output x1.5); to be confirmed by hand. No
    # recorded baseline request comes near that size.
    "azure.gpt-5.6-luna": KitSurcharges(
        cache_write=1.25,
        long_context_tokens=272_000,
        long_input=2.0,
        long_output=1.5,
    ),
    "kit.glm-5.3-flash": KitSurcharges(),
    "kit.deepseek-v4-flash": KitSurcharges(),
    "kit.mistral-small-4-119b-a8b": KitSurcharges(),
}
"""
Surcharges per gateway model, maintained by hand next to
`KIT_GATEWAY_PRICING`: a model priced there must have an entry here, so
that a report never silently uses the three-rate price for a model that
is charged more (`kit_gateway_cost` raises otherwise).
"""

KIT_GATEWAY_TOOL_CALL_IDS: Mapping[str, Literal["alnum9"]] = {
    # Platform check of 2026-11-25: this model answers 400 to a request
    # that sends back a tool call under Delphyne's id (`call_1`): "must
    # be a-z, A-Z, 0-9, with a length of 9".
    "kit.mistral-small-4-119b-a8b": "alnum9",
}
"""
Gateway models that accept tool-call ids in one form only
(`runtime/campaign_budget.py`, `alnum9_call_ids`). A model that is not
listed gets Delphyne's ids, as every recorded run did.
"""


def kit_gateway_tool_call_ids(model_name: str) -> Literal["alnum9"] | None:
    """The form of tool-call ids a `kit:` model needs, or `None`."""
    gateway_id = kit_gateway_model_id(model_name)
    return KIT_GATEWAY_TOOL_CALL_IDS.get(gateway_id or "")


KIT_GATEWAY_PREFIX = "kit:"
"""Model-name prefix that selects the KIT gateway in `make_model`."""

KIT_GATEWAY_BASE_URL = "https://ki-toolbox.scc.kit.edu/openai"
"""
Default endpoint of the KIT gateway; `KIT_LLM_BASE_URL` overrides it.

Measured on 2026-11-20 with a personal KI-Toolbox key. KIT documents
`/api/v1`, which serves Chat Completions only (`/api/v1/responses`
answers 405). This path serves both APIs. Through it
`azure.gpt-5.6-luna` accepted strict function tools together with
reasoning on either API, returned `cached_tokens`, and completed a
two-turn Responses exchange with `store=True`.
"""

KIT_GATEWAY_KEY_VARIABLE = "KIT_LLM_API_KEY"
"""Environment variable holding the personal KI-Toolbox API key."""


def kit_gateway_model_id(model_name: str) -> str | None:
    """
    The gateway's model ID for a `kit:` name, or `None` for any other.
    """
    if not model_name.startswith(KIT_GATEWAY_PREFIX):
        return None
    return model_name.removeprefix(KIT_GATEWAY_PREFIX)


def kit_gateway_cost(
    gateway_id: str, usage: Mapping[str, Any], on: date
) -> dict[str, Any]:
    """
    What KIT charges for one request, from the usage block the gateway
    returned, with the surcharges the in-run price leaves out.

    Why two prices exist: the solver's stopping rule uses the three-rate
    `ModelPricing` (Delphyne has no rate for cache writes), so the price a
    run records is low by the cache-write surcharge. A report states what
    the run cost, which is this figure.

    Cache writes are charged only if the gateway reports them
    (`input_tokens_details.cache_write_tokens`). When it does not, the
    exact charge is unknown and two bounds are returned: `price`, as if
    nothing was written, and `price_upper`, as if every input token that
    was not a cache hit was written. `exact` says which case applies.
    """
    rates = _kit_gateway_pricing(gateway_id, on)
    surcharges = KIT_GATEWAY_SURCHARGES.get(gateway_id)
    if surcharges is None:
        raise ValueError(
            f"No KIT surcharges registered for {gateway_id!r}. Add an entry "
            "to KIT_GATEWAY_SURCHARGES (an empty one if KIT charges none)."
        )
    details = cast(Mapping[str, Any], usage.get("input_tokens_details") or {})
    inp, out = usage.get("input_tokens"), usage.get("output_tokens")
    cached = details.get("cached_tokens", 0)
    written = details.get("cache_write_tokens")
    counts = [inp, out, cached] + ([] if written is None else [written])
    if any(type(v) is not int or v < 0 for v in counts):
        raise ValueError("Missing or invalid token usage")
    inp, out, cached = cast(int, inp), cast(int, out), cast(int, cached)
    if cached + (written or 0) > inp:
        raise ValueError("Cache categories exceed input")
    long = (
        surcharges.long_context_tokens is not None
        and inp > surcharges.long_context_tokens
    )
    input_factor = surcharges.long_input if long else 1.0
    output_factor = surcharges.long_output if long else 1.0

    def price(writes: int) -> float:
        ordinary = inp - cached - writes
        return (
            ordinary * rates.dollars_per_input_token
            + cached * rates.dollars_per_cached_input_token
            + writes * surcharges.cache_write * rates.dollars_per_input_token
        ) * input_factor + out * rates.dollars_per_output_token * output_factor

    exact = written is not None or surcharges.cache_write == 1.0
    return dict(
        input=inp,
        cached=cached,
        written=written,
        output=out,
        price=price(written or 0),
        price_upper=price(written if written is not None else inp - cached),
        exact=exact,
        long_context=long,
    )


def _kit_gateway_pricing(gateway_id: str, on: date) -> ModelPricing:
    history = KIT_GATEWAY_PRICING.get(gateway_id)
    if history is None:
        known = ", ".join(sorted(KIT_GATEWAY_PRICING))
        raise ValueError(
            f"No KIT gateway rate registered for {gateway_id!r}. Known "
            f"gateway models: {known}. Add the rate KIT publishes to "
            "KIT_GATEWAY_PRICING before running it."
        )
    for effective_from, pricing in history:
        if effective_from <= on:
            return pricing
    earliest = min(d for d, _ in history)
    raise ValueError(
        f"No KIT gateway rate registered for {gateway_id!r} on "
        f"{on.isoformat()}: the earliest known entry starts "
        f"{earliest.isoformat()}."
    )


_GUARDED_FAMILIES = ("gpt-5.4", "gpt-5.5", "gpt-5.6", "gpt-6")
"""
Name prefixes for which the stdlib's prefix fallback is *wrong* (they
all resolve to `gpt-5`, which is 2x cheaper). A name starting with one
of these must have an exact `OMPHALOS_PRICING` entry or we refuse to
price it at all.
"""


def _require_exact_pricing(model_name: str, on: date) -> ModelPricing:
    history = OMPHALOS_PRICING.get(model_name)
    if history is None:
        known = ", ".join(sorted(OMPHALOS_PRICING))
        raise ValueError(
            f"No pricing registered for {model_name!r}. Known models: "
            f"{known}. Add the published rate to OMPHALOS_PRICING rather "
            "than letting the stdlib prefix fallback bill it at gpt-5 "
            "rates."
        )
    for effective_from, pricing in history:
        if effective_from <= on:
            return pricing
    earliest = min(d for d, _ in history)
    raise ValueError(
        f"No rate registered for {model_name!r} on {on.isoformat()}: the "
        f"earliest known entry starts {earliest.isoformat()}. A run "
        "cannot predate every rate we know about — check the date, or "
        "add the older published rate."
    )


def current_pricing_date() -> date:
    """
    Today, as the default "as of" for pricing questions.

    Isolated in one function so that "what would this cost now" has a
    single definition, and so tests can point at it.
    """
    return date.today()


def pricing_for(model_name: str, on: date | None = None) -> ModelPricing:
    """
    Resolve a model name to the rate in force on a given date, or raise.

    Used by offline analysis (`tools/analysis/reprice.py`) to recompute the cost
    of an archived run from its recorded token counts. Unlike the
    stdlib resolver this never infers a rate from a name prefix: a
    guarded-family name must be in `OMPHALOS_PRICING`, any other name
    must be an *exact* key of the stdlib table, and anything else is an
    error.

    `on` defaults to today, which answers "what would this cost now".
    Pass a run's start date to answer "what did this actually cost" —
    the two diverge across the 2026-07-30 price cut, and conflating them
    is how the August figures came to be overstated by 20%.

    Note that the stdlib table is undated, so non-guarded models resolve
    to a single rate regardless of `on`. That is a known limitation
    rather than an assertion those prices never moved; guarded families
    are the ones this project makes cost claims about.

    A `kit:` name resolves through `KIT_GATEWAY_PRICING` only: the
    gateway is billed by KIT at KIT's rates, not the provider's.
    """
    gateway_id = kit_gateway_model_id(model_name)
    if gateway_id is not None:
        return _kit_gateway_pricing(
            gateway_id, on if on is not None else current_pricing_date()
        )
    if model_name in OMPHALOS_PRICING or model_name.startswith(
        _GUARDED_FAMILIES
    ):
        return _require_exact_pricing(
            model_name, on if on is not None else current_pricing_date()
        )
    entry = STDLIB_PRICING.get(model_name)
    if entry is None:
        raise ValueError(
            f"No exact pricing entry for {model_name!r} in either "
            "OMPHALOS_PRICING or the stdlib table. Refusing to infer a "
            "rate from a name prefix: add the published rate to "
            "OMPHALOS_PRICING."
        )
    inp, cached_inp, out = entry
    return _per_million(inp, cached_inp, out)


def stdlib_fallback_pricing(model_name: str) -> ModelPricing | None:
    """
    The rate the *stdlib* would infer for this name, or `None`.

    Delphyne resolves an unknown model by longest matching prefix, so
    `gpt-5.4-2026-03-05` silently becomes `gpt-5`. This module exists to
    stop that happening, but the archived gpt-5.4 sweeps were billed
    that way, and reproducing it is what lets `tools/analysis/reprice.py` call
    those prices *explained* rather than mysterious.
    """
    candidates = [k for k in STDLIB_PRICING if model_name.startswith(k)]
    if not candidates:
        return None
    inp, cached_inp, out = STDLIB_PRICING[max(candidates, key=len)]
    return _per_million(inp, cached_inp, out)


def price_tokens(
    model_name: str,
    input_tokens: int,
    cached_input_tokens: int,
    output_tokens: int,
    on: date | None = None,
) -> float:
    """
    Cost of a token count at the rate in force on `on` (default today).

    The one place this arithmetic lives. Every analysis tool needs it —
    `reprice`, `budget_ablation`, `decision_audit`, `report_chart_data`
    — and each recomputing it invites exactly the drift this module
    exists to prevent. Mirrors `delphyne.stdlib.openai_api`'s own
    formula, which is what makes a recomputed price comparable with a
    recorded one.
    """
    non_cached = input_tokens - cached_input_tokens
    assert non_cached >= 0, (
        f"{model_name}: cached ({cached_input_tokens}) exceeds input "
        f"({input_tokens})"
    )
    rates = pricing_for(model_name, on=on)
    return (
        non_cached * rates.dollars_per_input_token
        + cached_input_tokens * rates.dollars_per_cached_input_token
        + output_tokens * rates.dollars_per_output_token
    )


def make_model(
    model_name: str,
    *,
    for_tool_calls: bool = False,
    api: ApiType = "chat_completions",
    reasoning_effort: OmphalosReasoningEffort | None = None,
    use_reasoning_cache: bool = True,
    convert_user_feedback_to_tool: bool = True,
) -> LLM:
    """
    Resolve a model name to an LLM with *correct* pricing.

    Guarded-family names (see `_GUARDED_FAMILIES`) must match
    `OMPHALOS_PRICING` exactly: an unknown variant raises instead of
    inheriting gpt-5 rates through the stdlib's prefix fallback. Every
    other name keeps the stdlib behavior, including non-OpenAI
    providers.

    `for_tool_calls` must be set when the model will receive function
    tools (the agentic baseline). It only does anything on Chat
    Completions, where the gpt-5.6 family rejects function tools unless
    `reasoning_effort` is explicitly `"none"`, so tool-bearing gpt-5.6
    requests run *without reasoning* while plain requests keep the
    server default. Every archived agentic number was measured under
    that constraint (`reasoning_tokens: 0` in each cached response), so
    the agentic baseline has never been evaluated with reasoning on.
    The workaround is deliberately not applied to gpt-5.4, which accepts
    tools with reasoning: applying it there would change what a replay
    of an archived run does.

    `api="responses"` is what lifts the constraint. On the Responses API
    tools and reasoning coexist, so `for_tool_calls` stops forcing
    `"none"` and `reasoning_effort` is whatever the caller asks for. Two
    Responses-only features come along with it, both on by default
    because both are needed for the omphalos interact loop to benefit:

    - `use_reasoning_cache` resends the reasoning items the model
      produced on earlier turns instead of making it re-derive them,
      which saves output tokens and keeps the prompt prefix stable.
    - `convert_user_feedback_to_tool` presents verifier feedback as a
      tool result rather than a user message. OpenAI only persists the
      KV cache across tool calls following an assistant message, not
      across ordinary user turns -- and omphalos feedback arrives as a
      user message on every verification round, so without this the
      reasoning cache would be invalidated at each cycle. It requires
      `tag_user_feedback_messages=True` on the prompting policy, which
      is why the policies gate that flag on the API.

    Note that Chat Completions is *not* obviously the worse deal here.
    With reasoning off the prefix never changes, so the archived agentic
    runs already sit at an 85-91% prompt-cache hit rate; the Responses
    API is worth its complexity only if reasoning buys enough
    convergence to pay for the extra output tokens. That is an
    experiment, not an assumption -- see `experiments/responses_*`.

    A `kit:<gateway-model-id>` name is served by the KIT gateway
    (`_make_kit_gateway_model`) with the same arguments.
    """
    gateway_id = kit_gateway_model_id(model_name)
    if gateway_id is not None:
        return _make_kit_gateway_model(
            gateway_id,
            api=api,
            reasoning_effort=reasoning_effort,
            use_reasoning_cache=use_reasoning_cache,
            convert_user_feedback_to_tool=convert_user_feedback_to_tool,
        )
    guarded = model_name in OMPHALOS_PRICING or model_name.startswith(
        _GUARDED_FAMILIES
    )
    options: RequestOptions | None = None
    effort = reasoning_effort
    if (
        effort is None
        and api == "chat_completions"
        and for_tool_calls
        and model_name.startswith("gpt-5.6")
    ):
        effort = "none"
    if effort is not None:
        # `OmphalosReasoningEffort` is wider than the stdlib literal at
        # both ends (see its docstring); the value is validated against
        # the provider, not the type.
        options = {"reasoning_effort": cast(ReasoningEffort, effort)}
    if not guarded:
        return dp.standard_model(
            model_name,
            options,
            api_type=api,
            use_reasoning_cache=(
                use_reasoning_cache if api == "responses" else None
            ),
            convert_user_feedback_to_tool=(
                convert_user_feedback_to_tool if api == "responses" else None
            ),
        )
    # A model built here is about to issue requests, so it is billed at
    # today's rate. Historical rates are for `pricing_for(..., on=...)`
    # and offline analysis of runs that already happened.
    pricing = _require_exact_pricing(model_name, current_pricing_date())
    from runtime.campaign_budget import for_campaign

    return for_campaign(
        dp.openai_model(
            model_name,
            options,
            pricing=pricing,
            api_type=api,
            use_reasoning_cache=(
                use_reasoning_cache if api == "responses" else None
            ),
            convert_user_feedback_to_tool=(
                convert_user_feedback_to_tool if api == "responses" else None
            ),
        )
    )


def _make_kit_gateway_model(
    gateway_id: str,
    *,
    api: ApiType,
    reasoning_effort: OmphalosReasoningEffort | None,
    use_reasoning_cache: bool,
    convert_user_feedback_to_tool: bool,
) -> LLM:
    """
    Build a model served by the KIT gateway, billed at KIT's rate.

    The gateway ID must have an exact `KIT_GATEWAY_PRICING` entry and
    the key must be in `KIT_LLM_API_KEY`; either one missing raises
    before any request is sent.

    Unlike the direct OpenAI path, no reasoning effort is forced for
    tool-bearing Chat Completions requests: the gateway accepts gpt-5.6
    function tools together with reasoning on that API (measured, see
    `KIT_GATEWAY_BASE_URL`), so the caller's effort is sent as given
    and an omitted one stays omitted.
    """
    pricing = _kit_gateway_pricing(gateway_id, current_pricing_date())
    api_key = os.environ.get(KIT_GATEWAY_KEY_VARIABLE)
    if not api_key:
        raise ValueError(
            f"{KIT_GATEWAY_KEY_VARIABLE} is not set. Create a key in the "
            "KI-Toolbox (Einstellungen > Konto > API-Schlüssel) and export "
            "it in the shell that launches the run; see docs/usage.md."
        )
    base_url = os.environ.get("KIT_LLM_BASE_URL") or KIT_GATEWAY_BASE_URL
    options: RequestOptions = {"model": gateway_id}
    if reasoning_effort is not None:
        options["reasoning_effort"] = cast(ReasoningEffort, reasoning_effort)
    from runtime.campaign_budget import for_campaign

    if api == "responses":
        return for_campaign(
            dp.OpenAIResponsesModel(
                options=options,
                api_key=api_key,
                base_url=base_url,
                pricing=pricing,
                use_reasoning_cache=use_reasoning_cache,
                convert_user_feedback_to_tool=convert_user_feedback_to_tool,
            )
        )
    return for_campaign(
        dp.OpenAICompatibleModel(
            options=options,
            api_key=api_key,
            base_url=base_url,
            pricing=pricing,
        )
    )
