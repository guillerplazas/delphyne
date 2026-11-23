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
