"""Typed login actions and versioned provider request envelopes.

Optional arguments are represented by object variants, so omission retains
the tool's own default. Null is never invented as a default sentinel.
"""

from copy import deepcopy
from itertools import combinations
from typing import Any, cast

from delphyne.core.refs import ToolCall
from delphyne.stdlib.models import LLMOutput, LLMRequest
from jsonschema import Draft202012Validator

VERSION = "typed-actions-1"
MAX_CALLS = 8
SOLVER_STRING = 16384
RESEARCH_STRING = 65536
MAX_ARRAY = 64


def provider_payload(
    payload: dict[str, Any], *, contract: str | None
) -> dict[str, Any]:
    """Preserve legacy input; v3 keeps cache namespaces in host evidence.

    The provider model is supplied separately by the trusted registration.
    Raw requests still identify the worker cache and exact replay. The new
    copy changes only the model-facing envelope, never the stored request.
    """
    if contract not in (
        None,
        "typed-actions-1",
        "typed-actions-2",
        "typed-actions-3",
    ):
        raise ValueError("Unknown provider request contract")
    if contract != "typed-actions-3":
        return payload
    result = deepcopy(payload)
    result["options"].pop("model", None)
    return result


def bounded(
    schema: dict[str, Any], *, researcher: bool = False
) -> dict[str, Any]:
    """Bound known tool schemas; reject recursive or foreign references."""
    source = deepcopy(schema)
    definitions = source.pop("$defs", {})

    def visit(raw: dict[str, Any], depth: int = 0) -> dict[str, Any]:
        if depth > 12:
            raise ValueError("Recursive or excessively nested action schema")
        value = dict(raw)
        if "$ref" in value:
            ref = value.pop("$ref")
            prefix = "#/$defs/"
            if (
                not ref.startswith(prefix)
                or ref[len(prefix) :] not in definitions
            ):
                raise ValueError("Unregistered schema reference")
            return visit(
                {**definitions[ref[len(prefix) :]], **value}, depth + 1
            )
        for key in ("title", "default"):
            value.pop(key, None)
        if "anyOf" in value:
            value["anyOf"] = [visit(v, depth + 1) for v in value["anyOf"]]
        kind = value.get("type")
        if kind == "object":
            properties = value.get("properties", {})
            required = value.get("required", [])
            optional = sorted(set(properties) - set(required))
            if len(optional) > 4:
                raise ValueError("Too many optional action arguments")
            variants: list[dict[str, Any]] = []
            for count in range(len(optional) + 1):
                for chosen in combinations(optional, count):
                    keys = [k for k in properties if k in (*required, *chosen)]
                    variants.append(
                        {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                k: visit(properties[k], depth + 1)
                                for k in keys
                            },
                            "required": keys,
                        }
                    )
            return variants[0] if len(variants) == 1 else {"anyOf": variants}
        if kind == "array":
            value["items"] = visit(value["items"], depth + 1)
            value["maxItems"] = min(
                value.get("maxItems", MAX_ARRAY), MAX_ARRAY
            )
        if kind == "string":
            limit = RESEARCH_STRING if researcher else SOLVER_STRING
            value["maxLength"] = min(value.get("maxLength", limit), limit)
        return value

    return visit(source)


def schema(
    req: LLMRequest, *, require_submission: bool = False
) -> dict[str, Any]:
    branches = [
        {
            "type": "object",
            "additionalProperties": False,
            "required": ["name", "arguments"],
            "properties": {
                "name": {"type": "string", "enum": [tool.name]},
                "arguments": bounded(tool.schema),
            },
        }
        for tool in req.tools
    ]
    # Root-level anyOf is unsupported. Mutual exclusion is also checked on
    # the host; the envelope keeps the historical content/tool_calls shape.
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["content", "tool_calls"],
        "properties": {
            "content": {
                "type": "string",
                "maxLength": SOLVER_STRING,
                **(
                    {"minLength": 1}
                    if require_submission and not req.tools
                    else {}
                ),
            },
            "tool_calls": {
                "type": "array",
                "maxItems": MAX_CALLS if branches else 0,
                "items": {"anyOf": branches}
                if branches
                else {"type": "string"},
            },
        },
    }


def output(value: dict[str, Any], req: LLMRequest) -> LLMOutput:
    validate(schema(req), value)
    content = cast(str, value["content"])
    calls = [ToolCall(c["name"], c["arguments"]) for c in value["tool_calls"]]
    if bool(calls) == bool(content.strip()):
        raise ValueError("Return a proof or tool calls exclusively")
    return LLMOutput(
        content=content,
        tool_calls=calls,
        finish_reason="tool_calls" if calls else "stop",
    )


def validate(schema: dict[str, Any], value: Any) -> None:
    validator: Any = Draft202012Validator(schema)
    validator.validate(value)
