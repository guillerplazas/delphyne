"""
The candidate models of the experiment plan, as data.

One row per model of `docs/experiment_plan.md`, section 3. The
qualification step (`q0_qualification.py`) and the matrix
(`e1_matrix.py`) both read this table, so a model is added, dropped or
given another reasoning effort in one place. Such a change is an
amendment to a registered experiment: record it in `PROGRESS.md` before
the next launch.

What is and is not known on 2026-11-24:

- Only `azure.gpt-5.6-luna`, `kit.glm-5.3-flash` and
  `kit.deepseek-v4-flash` have a price checked by hand
  (`runtime/model_registry.py`, `KIT_GATEWAY_PRICING`). The other names
  below came through an automated summary of KIT's page. A campaign
  script refuses to launch a batch until every model in it is registered
  (`campaign.require_prices`), so a wrong name or price cannot reach a
  run.
- Which models accept a reasoning effort through the gateway is known
  for the Azure models only. For the others `effort` is `None`: the
  request carries no setting. The qualification step finds out.
- The limits of the two rate-limited models (`LOCAL_DAILY_REQUESTS`,
  `LOCAL_TOOL_CALLS`) are untried on the gateway.
"""

# pyright: strict

from dataclasses import dataclass

from experiments.fresh.campaign import Job

LOCAL_DAILY_REQUESTS = 1000
"""Daily request quota given to each rate-limited model. KIT allows 2,000
requests a day per account; two such models share it."""

LOCAL_TOOL_CALLS = 4
"""Tool calls acted on per reply for the rate-limited models. One of them
returned hundreds of parallel calls on 2026-11-20; the request also asks
for no parallel calls."""


@dataclass(frozen=True)
class Candidate:
    configuration: str
    """Row name in the matrix."""
    model_name: str
    effort: str | None = None
    """Reasoning effort of the model's baseline row; `None` sends none."""
    efforts: tuple[str, ...] = ()
    """Efforts the qualification step compares; empty for no comparison."""
    draws: int = 4
    """Draws of the matrix."""
    rate_limited: bool = False

    def job(
        self,
        campaign: str,
        panel: str,
        *,
        configuration: str | None = None,
        effort: str | None = None,
    ) -> Job:
        """A template cell of this model on `panel`: the baseline program
        at 32 requests, with no dollar allowance. `effort` and
        `configuration` override the row's own for the effort comparison.
        """
        return Job(
            campaign=campaign,
            panel=panel,
            configuration=configuration or self.configuration,
            problem="",
            draw=0,
            model_name=self.model_name,
            reasoning_effort=effort or self.effort,
            parallel_tool_calls=False if self.rate_limited else None,
            max_tool_calls=LOCAL_TOOL_CALLS if self.rate_limited else None,
            daily_requests=LOCAL_DAILY_REQUESTS if self.rate_limited else None,
        )


REFERENCE = "luna"
"""The baseline's model. Its effort, medium, is part of the baseline's
definition and is not compared again."""

CANDIDATES: tuple[Candidate, ...] = (
    Candidate("mistral-small", "kit:kit.mistral-small-4-119b-a8b"),
    Candidate(
        "deepseek-flash", "kit:kit.deepseek-v4-flash", rate_limited=True
    ),
    Candidate("glm-flash", "kit:kit.glm-5.3-flash", rate_limited=True),
    Candidate(
        "gpt-5-nano",
        "kit:azure.gpt-5-nano",
        effort="medium",
        efforts=("low", "medium"),
    ),
    Candidate("claude-haiku", "kit:google.claude-haiku-5.5"),
    Candidate(
        "gpt-6-luna",
        "kit:azure.gpt-6-luna",
        effort="medium",
        efforts=("low", "medium"),
    ),
    Candidate(REFERENCE, "kit:azure.gpt-5.6-luna", effort="medium"),
    Candidate(
        "terra",
        "kit:azure.gpt-6.1-terra",
        effort="medium",
        efforts=("low", "medium"),
        draws=2,
    ),
)
"""In order of price. `terra` is the one stronger model: two draws."""


def candidate(configuration: str) -> Candidate:
    for row in CANDIDATES:
        if row.configuration == configuration:
            return row
    raise ValueError(f"Unknown candidate {configuration!r}")
