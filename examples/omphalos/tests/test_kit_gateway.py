"""
Offline checks of the KIT gateway branch of the model registry.

No request is sent: these tests only look at how a `kit:` name is
resolved, priced and refused.
"""

# pyright: strict

import math
from datetime import date

import delphyne as dp
import pytest

from runtime import model_registry as mr

LUNA = "kit:azure.gpt-5.6-luna"
LOCAL = "kit:kit.glm-5.3-flash"


def test_prefix_is_stripped_and_other_names_are_not_gateway_names() -> None:
    assert mr.kit_gateway_model_id(LUNA) == "azure.gpt-5.6-luna"
    assert mr.kit_gateway_model_id("gpt-5.6-luna") is None
    assert mr.kit_gateway_model_id("azure.gpt-5.6-luna") is None


def test_gateway_rate_is_kits_and_not_the_provider_rate() -> None:
    on = date(2026, 11, 20)
    kit = mr.pricing_for(LUNA, on=on)
    openai = mr.pricing_for("gpt-5.6-luna", on=on)
    assert math.isclose(kit.dollars_per_input_token, 0.22e-6)
    assert math.isclose(kit.dollars_per_cached_input_token, 0.022e-6)
    assert math.isclose(kit.dollars_per_output_token, 1.32e-6)
    assert kit.dollars_per_input_token > openai.dollars_per_input_token
    assert mr.price_tokens(LOCAL, 1000, 500, 1000, on=on) == 0.0


def test_unknown_gateway_model_and_early_date_raise() -> None:
    with pytest.raises(ValueError, match="No KIT gateway rate"):
        mr.pricing_for("kit:azure.gpt-5.6-terra")
    with pytest.raises(ValueError, match="earliest known entry"):
        mr.pricing_for(LUNA, on=date(2026, 11, 19))


def test_make_model_requires_the_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(mr.KIT_GATEWAY_KEY_VARIABLE, raising=False)
    with pytest.raises(ValueError, match=mr.KIT_GATEWAY_KEY_VARIABLE):
        mr.make_model(LUNA, api="responses")


def test_make_model_refuses_an_unregistered_gateway_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(mr.KIT_GATEWAY_KEY_VARIABLE, "offline")
    with pytest.raises(ValueError, match="No KIT gateway rate"):
        mr.make_model("kit:google.claude-opus-5.5")


@pytest.mark.parametrize("api", ["responses", "chat_completions"])
def test_make_model_targets_the_gateway(
    monkeypatch: pytest.MonkeyPatch, api: mr.ApiType
) -> None:
    monkeypatch.setenv(mr.KIT_GATEWAY_KEY_VARIABLE, "offline")
    monkeypatch.delenv("KIT_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("OMPHALOS_CAMPAIGN_LEDGER", raising=False)
    model = mr.make_model(
        LUNA, api=api, for_tool_calls=True, reasoning_effort="medium"
    )
    expected = (
        dp.OpenAIResponsesModel
        if api == "responses"
        else dp.OpenAICompatibleModel
    )
    assert isinstance(model, expected)
    assert model.base_url == mr.KIT_GATEWAY_BASE_URL
    assert model.api_key == "offline"
    assert model.options == {
        "model": "azure.gpt-5.6-luna",
        "reasoning_effort": "medium",
    }
    assert model.pricing == mr.pricing_for(LUNA)


def test_gateway_does_not_force_effort_none_for_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(mr.KIT_GATEWAY_KEY_VARIABLE, "offline")
    monkeypatch.delenv("OMPHALOS_CAMPAIGN_LEDGER", raising=False)
    model = mr.make_model(LUNA, for_tool_calls=True)
    assert isinstance(model, dp.OpenAICompatibleModel)
    assert model.options == {"model": "azure.gpt-5.6-luna"}


def test_base_url_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(mr.KIT_GATEWAY_KEY_VARIABLE, "offline")
    monkeypatch.setenv("KIT_LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.delenv("OMPHALOS_CAMPAIGN_LEDGER", raising=False)
    model = mr.make_model(LOCAL)
    assert isinstance(model, dp.OpenAICompatibleModel)
    assert model.base_url == "https://example.invalid/v1"


#####
##### Reporting cost with KIT's surcharges
#####


def _usage(
    inp: int, cached: int, out: int, written: int | None = None
) -> dict[str, object]:
    details: dict[str, int] = {"cached_tokens": cached}
    if written is not None:
        details["cache_write_tokens"] = written
    return {
        "input_tokens": inp,
        "output_tokens": out,
        "input_tokens_details": details,
    }


def test_reported_cache_writes_are_charged_a_quarter_more() -> None:
    on = date(2026, 11, 20)
    cost = mr.kit_gateway_cost(
        "azure.gpt-5.6-luna", _usage(1_000_000, 600_000, 100_000, 300_000), on
    )
    # 100k ordinary at 0.22, 600k cached at 0.022, 300k written at 0.275,
    # 100k output at 1.32, all per million.
    expected = 0.1 * 0.22 + 0.6 * 0.022 + 0.3 * 0.275 + 0.1 * 1.32
    # 1,000,000 input tokens is above the long-context size: input x2,
    # output x1.5.
    long = (0.1 * 0.22 + 0.6 * 0.022 + 0.3 * 0.275) * 2 + 0.1 * 1.32 * 1.5
    assert cost["long_context"] and cost["exact"]
    assert math.isclose(cost["price"], long)
    assert cost["price"] == cost["price_upper"]
    short = mr.kit_gateway_cost(
        "azure.gpt-5.6-luna", _usage(100_000, 60_000, 10_000, 30_000), on
    )
    assert not short["long_context"]
    assert math.isclose(short["price"], expected / 10)


def test_unreported_cache_writes_give_two_bounds() -> None:
    on = date(2026, 11, 20)
    cost = mr.kit_gateway_cost(
        "azure.gpt-5.6-luna", _usage(100_000, 60_000, 10_000), on
    )
    recorded = mr.price_tokens(
        "kit:azure.gpt-5.6-luna", 100_000, 60_000, 10_000, on=on
    )
    assert not cost["exact"] and cost["written"] is None
    # The lower bound is the price the run itself recorded.
    assert math.isclose(cost["price"], recorded)
    assert math.isclose(
        cost["price_upper"] - cost["price"], 40_000 * 0.25 * 0.22e-6
    )


def test_free_models_cost_nothing_and_are_exact() -> None:
    cost = mr.kit_gateway_cost(
        "kit.glm-5.3-flash", _usage(50_000, 0, 9_000), date(2026, 11, 20)
    )
    assert cost["price"] == cost["price_upper"] == 0.0 and cost["exact"]


def test_cost_refuses_bad_usage_and_unregistered_models() -> None:
    on = date(2026, 11, 20)
    with pytest.raises(ValueError, match="Cache categories exceed input"):
        mr.kit_gateway_cost("azure.gpt-5.6-luna", _usage(10, 8, 1, 5), on)
    with pytest.raises(ValueError, match="Missing or invalid token usage"):
        mr.kit_gateway_cost("azure.gpt-5.6-luna", {"input_tokens": 10}, on)
    with pytest.raises(ValueError, match="No KIT gateway rate"):
        mr.kit_gateway_cost("azure.gpt-9", _usage(1, 0, 1), on)


def test_every_priced_gateway_model_has_surcharges() -> None:
    assert set(mr.KIT_GATEWAY_PRICING) == set(mr.KIT_GATEWAY_SURCHARGES)
