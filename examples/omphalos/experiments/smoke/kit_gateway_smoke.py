"""
Platform check of the KIT gateway: can omphalos run through it at all?

The OpenAI account behind the archived runs ran out of funds on
2026-11-20. KIT's KI-Toolbox serves `azure.gpt-5.6-luna` and locally
hosted models through an OpenAI-compatible endpoint
(`runtime.model_registry.KIT_GATEWAY_BASE_URL`). This script runs the
agentic solver at B0's limits on five trainX problems through that
endpoint, on three models:

- `kit:azure.gpt-5.6-luna`: the baseline's own model, billed by KIT
  against a personal monthly budget.
- `kit:kit.glm-5.3-flash`: hosted at KIT at no charge, so its dollar
  allowance is inert and the 32-request budget alone bounds a cell.
- `kit:kit.deepseek-v4-flash`: also hosted at KIT at no charge. Added
  on 2026-11-20 after the run of the first two arms: four of the five
  GLM cells failed on request timeouts, and in single requests GLM
  timed out twice in three while DeepSeek answered all three. The GLM
  cells stay in the record as failed and are not retried.

Limits are B0's: core toolset, medium reasoning, Responses API, 32
requests, a $0.10 stopping allowance, definitions shown, one seed.

**The program is not B0's** (found 2026-11-23, after the run). The
config runs `prove_theorem_agentic`, whose checker completes a proof
automatically and whose prompt says so: that is A0's program. B0 checks
proofs exactly as written (`audit_robust_solver(assisted=False)`). The
32,768 output-token cap of the audit runs is not set here either,
because `for_campaign` only adds it under a campaign ledger. Neither
difference affects the pass rule below, which is about the platform.

**This is a platform check, not a measurement.** Registered before
running: an arm passes if all five of its cells finish without a
platform error and each records its token usage. Five problems and one
seed support no claim about solve rates or costs, and none is drawn; the gateway arm
is not compared with the archived B0 runs.

The problems are the first five lines of `benchmarks/trainX.txt`, taken
in file order so that nothing about them is selected. The config class
is local because `experiments.common.minif2f_x`, which owns
`XAgenticConfig`, loads testX at import time.

Needs `KIT_LLM_API_KEY` in the launching shell (`docs/usage.md`).
Spending bound: five luna cells at a $0.10 allowance each.

Usage:
    python -m experiments.smoke.kit_gateway_smoke run --max_workers=5
    python -m experiments.smoke.kit_gateway_smoke status
"""

# pyright: strict

from dataclasses import dataclass

import experiments.common.miniF2F_bench as mf
import experiments.common.omphalos_launch as ol

import delphyne as dp

TRAINX = mf.LazyPartition("benchmarks/trainX.txt")
NUM_PROBLEMS = 5
MODELS = (
    "kit:azure.gpt-5.6-luna",
    "kit:kit.glm-5.3-flash",
    "kit:kit.deepseek-v4-flash",
)

TOOLSET = "core"
EFFORT = "medium"
NUM_REQUESTS = 32
DOLLAR_ALLOWANCE = 0.10


@dataclass
class TrainXGatewayConfig(mf.ResponsesAgenticConfig):
    """B0's limits on a trainX problem, resolved without testX."""

    show_definitions: bool = True

    def _problem(self) -> tuple[str, str]:
        return TRAINX[self.bench_name]

    def instantiate(self, context: object) -> dp.RunStrategyArgs:
        args = super().instantiate(context)
        args.args["show_definitions"] = self.show_definitions
        return args


def config_name(cfg: TrainXGatewayConfig, _uid: object) -> str:
    """`{bench}__{toolset}-{effort}__{model}__seed{n}`, colon-free."""
    model = cfg.model_name.replace(":", "-")
    return (
        f"{cfg.bench_name}__{cfg.toolset}-{cfg.reasoning_effort}"
        f"__{model}__seed{cfg.seed}"
    )


def make_configs() -> list[TrainXGatewayConfig]:
    return [
        TrainXGatewayConfig(
            bench_name=name,
            model_name=model,
            temperature=None,
            toolset=TOOLSET,
            num_requests=NUM_REQUESTS,
            seed=0,
            loop=False,
            max_dollar_budget=DOLLAR_ALLOWANCE,
            reasoning_effort=EFFORT,
        )
        for model in MODELS
        for name in list(TRAINX)[:NUM_PROBLEMS]
    ]


if __name__ == "__main__":
    ol.OmphalosExperiment(
        config_class=TrainXGatewayConfig,
        context=dp.workspace_execution_context(__file__),
        configs=make_configs(),
        output_dir="experiments/output/kit_gateway_smoke",
        config_naming=config_name,
    ).run_cli()
