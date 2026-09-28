"""Untrusted strategy process. Inference crosses a bounded JSON pipe."""

from dataclasses import replace
import json
from pathlib import Path
import sys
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
    main()
