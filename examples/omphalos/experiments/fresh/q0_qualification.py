"""
Q0, the qualification step of `docs/experiment_plan.md` (section 6).

**Not authorized, never run.** Guille authorizes the launch and its
ceiling; this docstring is the registration.

**Questions.** Does each candidate model run the baseline program
through the KIT gateway? Which reasoning effort does each model get in
the matrix? Does the recorded cost match what KIT bills?

**Program.** The baseline: `fresh_solver`, proofs checked as written, 32
requests, no dollar allowance, no playbook.

**Batches.**

- `platform`: every model of `experiments/fresh/models.py` on the first
  five trainX problems in list order, one draw. 8 models, 40 cells.
- `effort`: every model with efforts to compare, on the first 20 trainX
  problems, one draw at each effort. 3 models, 120 cells. The reference
  model is left out: its effort, medium, defines the baseline.

**Order.** `platform` first. A model that fails it is removed from
`models.CANDIDATES`, or fixed and retried once, before `effort` is
launched. The change is recorded in `PROGRESS.md`.

**Readings and what follows.**

- *Platform.* A model passes if its five cells end without a platform
  error and each records its token use. A model that fails gets one
  retry after a fix of its limits, then is dropped from the matrix.
- *Effort.* Per model, cost per proof at each effort. Keep the cheaper
  one unless it loses more than 2 proofs of 20; write it into
  `models.CANDIDATES`. This is a choice, not a result: 20 problems and
  one draw support no claim, and none is reported.
- *Billing.* After the batches Guille reads the spend in MyLiteLLM. The
  tariff cost of `experiments/fresh/records.py` must agree within 5%. If
  it does not, the tariff is corrected before the matrix.
- *Then.* The measured cost per attempt of each model re-prices the
  plan. If the total passes the approved budget, a paid row is cut
  before the matrix is launched, not after.

**After each batch.** `python -m experiments.fresh.recheck
q0_qualification <batch>`, then `python -m experiments.fresh.records
q0_qualification <batch> --csv <file>`.

Usage (`campaign.USAGE`):
    python -m experiments.fresh.q0_qualification cells
    python -m experiments.fresh.q0_qualification open <ceiling>
    python -m experiments.fresh.q0_qualification platform run --wait
"""

# pyright: strict

from dataclasses import replace

from experiments.fresh import campaign as fc, models, panels

CAMPAIGN = "q0_qualification"
PANEL = "trainX"
PLATFORM_PROBLEMS = 5
EFFORT_PROBLEMS = 20


def _first(count: int) -> list[str]:
    return list(panels.panel(PANEL))[:count]


def platform() -> list[fc.Job]:
    """Every candidate on the first problems, once."""
    return [
        replace(row.job(CAMPAIGN, PANEL), problem=problem)
        for problem in _first(PLATFORM_PROBLEMS)
        for row in models.CANDIDATES
    ]


def effort() -> list[fc.Job]:
    """Every candidate with efforts to compare, at each of them. The
    configurations of one model alternate problem by problem."""
    return [
        replace(
            row.job(
                CAMPAIGN,
                PANEL,
                configuration=f"{row.configuration}-{level}",
                effort=level,
            ),
            problem=problem,
        )
        for problem in _first(EFFORT_PROBLEMS)
        for row in models.CANDIDATES
        for level in row.efforts
    ]


BATCHES = {"platform": platform, "effort": effort}

if __name__ == "__main__":
    fc.run_cli(CAMPAIGN, BATCHES)
