"""Untrusted strategy process. Inference crosses a bounded JSON pipe."""

from dataclasses import asdict, replace
from functools import wraps
import json
from pathlib import Path
import sys
import time
from typing import Any

from pydantic import TypeAdapter

import delphyne as dp
from delphyne.stdlib.commands.run_strategy import (
    run_strategy,
    RunStrategyResponse,
)
from delphyne.stdlib.models import LLM, LLMRequest, LLMResponse
from delphyne.stdlib.tasks import run_command
from delphyne.utils.typing import pydantic_dump, pydantic_load

from prove_agentic import _matching_toolset_examples  # pyright: ignore[reportPrivateUsage]

from .artifacts import canonical

_WIRE = sys.stdout
_identity = ""


def emit(value: Any) -> None:
    _WIRE.write(canonical(value) + "\n")
    _WIRE.flush()


def observe_execution() -> None:
    """Diagnostic events; the host still owns bills and proof certificates."""
    import prove_agentic as agentic
    from runtime import pytanque_utils as pt

    counter = 0

    def measured(function: Any, operation: str) -> Any:
        @wraps(function)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            nonlocal counter
            counter += 1
            ident, started = counter, time.monotonic()
            emit(
                {
                    "kind": "progress",
                    "event": "operation_started",
                    "operation": operation,
                    "id": ident,
                }
            )
            try:
                result = function(*args, **kwargs)
            except BaseException as exc:
                emit(
                    {
                        "kind": "progress",
                        "event": "operation_failed",
                        "operation": operation,
                        "id": ident,
                        "error_type": type(exc).__name__,
                        "elapsed_seconds": time.monotonic() - started,
                    }
                )
                raise
            emit(
                {
                    "kind": "progress",
                    "event": "operation_completed",
                    "operation": operation,
                    "id": ident,
                    "elapsed_seconds": time.monotonic() - started,
                }
            )
            return result

        return wrapped

    for name in (
        "check_assisted",
        "query",
        "inspect_at",
        "try_automation",
        "try_tactics",
    ):
        function = getattr(pt, name)
        setattr(pt, name, measured(function, name))
    original = agentic.ProposeProofScriptAgentic.query_prefix

    def prefix(
        self: agentic.ProposeProofScriptAgentic,
    ) -> dp.AnswerPrefix | None:
        emit(
            {
                "kind": "progress",
                "event": "raw_prefix",
                "prefix": [asdict(m) for m in self.prefix],
            }
        )
        return original(self)

    agentic.ProposeProofScriptAgentic.query_prefix = prefix


class ProxyModel(LLM):
    def add_model_defaults(self, req: LLMRequest) -> LLMRequest:
        return replace(req, options={**req.options, "model": _identity})

    def _send_final_request(self, req: LLMRequest) -> LLMResponse:
        emit({"kind": "inference", "request": pydantic_dump(LLMRequest, req)})
        reply = json.loads(sys.stdin.readline())
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return pydantic_load(LLMResponse, reply["response"])


def solver_policy(
    api: bool = False,
) -> dp.Policy[dp.Branch, dp.PromptingPolicy]:
    return dp.dfs() & dp.few_shot(
        ProxyModel(),
        max_requests=1,
        select_examples=_matching_toolset_examples(),
        tag_user_feedback_messages=api,
    )


def main() -> None:
    global _identity
    job: dict[str, Any] = json.loads(sys.stdin.readline())
    _identity = job["identity"]
    # All framework and Rocq diagnostics go to the separately drained pipe.
    sys.stdout = sys.stderr
    if job.get("stream_progress"):
        observe_execution()
    context = dp.ExecutionContext(
        strategy_dirs=[Path("/workspace")],
        modules=["prove_standard", "prove_agentic", "ladon.v2.worker"],
        prompt_dirs=[
            Path("/workspace") / p
            for p in (
                "prompts",
                "prompts/baselines/agentic",
                "prompts/baselines/standard",
            )
        ],
        demo_files=[
            Path("/workspace/demos") / p
            for p in ("agentic.demo.yaml", "standard.demo.yaml")
        ],
        workspace_root=Path("/workspace"),
        cache_root=Path("/scratch"),
    )
    args = dp.RunStrategyArgs(
        strategy="prove_theorem_agentic",
        args={
            "problem_file": job["problem_file"],
            "theorem_name": job["theorem"],
            "toolset": "core",
            "turn_budget": job["max_decisions"],
            "show_definitions": True,
        },
        policy="solver_policy",
        policy_args={"api": job["backend"] == "responses_api"},
        budget={
            "num_requests": job["max_decisions"],
            "price": job["normalized_stop"],
        },
        cache_file="cache.yaml",
        export_raw_trace=True,
        export_browsable_trace=False,
        export_log=True,
    )
    result = run_command(run_strategy, args, ctx=context, add_header=False)
    emit(
        {
            "kind": "result",
            "response": {
                "success": result.result.success if result.result else False,
                "values": list(result.result.values) if result.result else [],
                "spent_budget": dict(result.result.spent_budget)
                if result.result
                else {},
                "trace": TypeAdapter(RunStrategyResponse).dump_python(
                    result.result, mode="json"
                )
                if result.result
                else None,
                "diagnostics": [str(d) for d in result.diagnostics],
            },
        }
    )


if __name__ == "__main__":
    sys.modules["ladon.v2.worker"] = sys.modules[__name__]
    try:
        main()
    except (
        ValueError,
        TypeError,
        NameError,
        AttributeError,
        AssertionError,
    ) as exc:
        # Deterministic candidate exceptions consume the cell. Transport,
        # process and Rocq availability failures still stop the campaign.
        emit({"kind": "candidate_error", "error_type": type(exc).__name__})
        raise
