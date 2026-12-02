"""
The reference tariff: what an attempt would cost on the baseline's model.

Why it exists. The models hosted at KIT are free, so the billed cost of
every attempt on them is zero and cannot rank two programs. Ladon prices
the tokens an attempt used at one fixed tariff, the one KIT charges for
the baseline's model (`azure.gpt-5.6-luna`). The figure is a model of a
bill, not a bill: whether a saving measured this way holds on the paid
model is checked by a run on that model (the transfer step).

The cache is simulated. A provider bills input tokens it has already
seen at a tenth of the rate, so a program that resends a long, unchanged
history pays little for it, and a program that rewrites the history pays
the full rate again. The old history-drop result turned on this: fewer
tokens, more dollars. What a hosting machine at KIT happens to keep in
its cache says nothing about that, so the cached share of each request
is computed from the conversation itself:

- a request's input is its tool definitions followed by its messages;
- the cached part is the longest common prefix with an earlier request
  of the same attempt, and for the first request the tool definitions
  and the leading system messages, which every attempt of a
  configuration shares;
- the share of characters in that prefix, applied to the request's
  reported input tokens, gives the cached tokens; below
  `min_cache_tokens` nothing is cached;
- every input token that is not cached is written to the cache and pays
  the cache-write surcharge.

`check_against_bill` in the tests compares this with what KIT recorded
for the baseline's model on 2026-11-20.

Three prices are computed from the same tokens (`Cache`):

- `simulated`: the above; the primary figure;
- `reported`: the cached tokens the provider reported;
- `none`: no cache and no surcharge; an upper view of what input costs.

The rates are written by hand, like every price table of omphalos
(`runtime/model_registry.py`), and dated. A new tariff is a new entry; an
entry is never edited, because reports name the tariff they used.
"""

# pyright: strict

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

Cache = Literal["simulated", "reported", "none"]

PER_MILLION = 1e-6


@dataclass(frozen=True)
class Tariff:
    name: str
    input: float
    """Dollars per input token."""
    cached_input: float
    output: float
    cache_write: float
    """Factor on the input rate for input tokens that were not cached."""
    min_cache_tokens: int
    """A shorter prefix is not cached."""


REFERENCE = Tariff(
    # KIT's rates for azure.gpt-5.6-luna, read on 2026-11-20
    # (`KIT_GATEWAY_PRICING`, `KIT_GATEWAY_SURCHARGES`): $0.22 input,
    # $0.022 cache hit, $1.32 output per million tokens, cache writes
    # +25%. The 1,024-token minimum is the provider's published rule for
    # prompt caching.
    name="luna-kit-2026-11-20",
    input=0.22 * PER_MILLION,
    cached_input=0.022 * PER_MILLION,
    output=1.32 * PER_MILLION,
    cache_write=1.25,
    min_cache_tokens=1024,
)
"""The tariff of Ladon's primary figure."""


@dataclass(frozen=True)
class Request:
    """One billed request, as the tariff needs it."""

    input_tokens: int
    output_tokens: int
    """Reasoning tokens included, as providers bill them."""
    reported_cached: int
    """Cached input tokens the provider reported."""
    shared: float
    """Share of the input's characters in the longest prefix it has in
    common with an earlier request of the attempt (0 to 1)."""

    def cached(self, tariff: Tariff, cache: Cache) -> int:
        if cache == "none":
            return 0
        tokens = (
            min(self.reported_cached, self.input_tokens)
            if cache == "reported"
            else int(self.input_tokens * self.shared)
        )
        return tokens if tokens >= tariff.min_cache_tokens else 0

    def price(
        self, tariff: Tariff = REFERENCE, cache: Cache = "simulated"
    ) -> float:
        cached = self.cached(tariff, cache)
        write = 1.0 if cache == "none" else tariff.cache_write
        return (
            cached * tariff.cached_input
            + (self.input_tokens - cached) * tariff.input * write
            + self.output_tokens * tariff.output
        )


def price(
    requests: Sequence[Request],
    tariff: Tariff = REFERENCE,
    cache: Cache = "simulated",
) -> float:
    """What the requests of one attempt cost under `tariff`."""
    return sum(r.price(tariff, cache) for r in requests)


#####
##### Reading a recorded attempt
#####


def _parts(request: Mapping[str, Any]) -> list[str]:
    """The input of a request as the provider receives it: the tool
    definitions, then one part per message."""
    tools = json.dumps(request.get("tools") or [], sort_keys=True)
    chat = cast(Sequence[Any], request.get("chat") or ())
    return [tools, *(json.dumps(m, sort_keys=True) for m in chat)]


def _static_head(request: Mapping[str, Any]) -> int:
    """Parts every attempt of a configuration starts with: the tool
    definitions and the leading system messages."""
    chat = cast(Sequence[Mapping[str, Any]], request.get("chat") or ())
    head = 1
    for message in chat:
        if message.get("role") != "system":
            break
        head += 1
    return head


def _common(a: Sequence[str], b: Sequence[str]) -> int:
    """Characters of the longest common prefix of two inputs."""
    shared = 0
    for x, y in zip(a, b):
        if x == y:
            shared += len(x)
            continue
        for i, (c, d) in enumerate(zip(x, y)):
            if c != d:
                return shared + i
        return shared + min(len(x), len(y))
    return shared


def requests_of_entries(
    raw: Sequence[Mapping[str, Any]],
) -> tuple[Request, ...]:
    """The billed requests of a request cache, in issue order
    (`tools/analysis/stop_rule_replay.py`, `entries_of_cache`). An entry
    without token counts raises: a cost with a request missing is not a
    cost."""
    requests: list[Request] = []
    earlier: list[list[str]] = []
    for entry in raw:
        output = cast(Mapping[str, Any] | None, entry.get("output"))
        budget = cast(Mapping[str, Any] | None, (output or {}).get("budget"))
        values = cast(Mapping[str, Any], (budget or {}).get("values") or {})
        if "price" not in values:
            continue
        if "input_tokens" not in values or "output_tokens" not in values:
            raise ValueError("A billed request has no token counts")
        request = cast(
            Mapping[str, Any],
            cast(Mapping[str, Any], entry.get("input") or {}).get("request")
            or {},
        )
        parts = _parts(request)
        total = sum(len(p) for p in parts)
        shared = max(
            (_common(parts, old) for old in earlier),
            default=sum(len(p) for p in parts[: _static_head(request)]),
        )
        requests.append(
            Request(
                input_tokens=int(values["input_tokens"]),
                output_tokens=int(values["output_tokens"]),
                reported_cached=int(values.get("cached_input_tokens", 0)),
                shared=shared / total if total else 0.0,
            )
        )
        earlier.append(parts)
    return tuple(requests)
