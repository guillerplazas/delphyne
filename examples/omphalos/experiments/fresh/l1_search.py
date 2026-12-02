"""
L1, the search of Ladon v3: the live screens (G1) of its candidates
(`ladon/v3/README.md`; plan, section 6, *L1*).

**Not authorized, never run.** Guille authorizes each launch; in the
first campaign, each batch. The models are hosted at KIT and free: a
screen spends request quota and days.

**Question.** Does one change to the baseline program, alone, make the
panel cheaper without losing proofs?

**Program.** Control: the baseline cell of the model, from its one
source (`experiments/fresh/models.py`). Treatment: the same cell with
`program` set to the candidate (`experiments/fresh/programs.py`).
Nothing else differs.

**Panel.** fit_screen, 100 problems. The planner reads totals only.

**What is registered, and where.** This script has no cells of its own.
Each candidate's screen is registered as a file before its launch
(`python -m ladon.v3 register G1 <model> <candidate>`;
`ladon/v3/registry.py`): the looks, the smallest saving of interest and
the proof band of each look, taken from the calibration. A registration
is written once and never edited. One batch per registered look appears
here under the name `<comparison>-look<n>`; it holds the look's new
draws of both arms, alternating problem by problem.

**Decision rule**, the same for every candidate (`ladon/v3/verdict.py`):

- primary number: cost of the panel at the reference tariff, treatment
  over control, with its interval; proofs beside it as a guard;
- looks at 2, 4 and 8 draws per arm unless the registration says
  otherwise, the level 0.10 divided among them;
- outcomes: supported, promising, unclear, no effect shown, harmful. A
  promising or unclear candidate gets its next registered look. A
  supported candidate leaves Ladon; so does one still promising at its
  last look. Only a harmful one is closed.

A screen is not a result. What leaves here is tested alone, outside the
search, by `experiments/fresh/l1_independent.py`.

**Size of the search**, fixed here: at most 12 candidates through gate
G0 and at most 6 live screens. The search ends there, whatever it found;
"no candidate left" is a result and is reported with the step curve
(`python -m ladon.v3 curve`).

**Before the first batch.** `python -m ladon.v3 freeze l1_search`.
**After each batch.** `python -m experiments.fresh.recheck l1_search
<batch>`, then `python -m ladon.v3 verdict l1_search <comparison>
--look <n>`.

Usage (`campaign.USAGE`):
    python -m experiments.fresh.l1_search cells
    python -m experiments.fresh.l1_search open 1
    python -m experiments.fresh.l1_search <comparison>-look1 run --wait
"""

# pyright: strict

from collections.abc import Callable

from experiments.fresh import campaign as fc
from ladon.v3 import registry

CAMPAIGN = registry.SEARCH
MAX_CANDIDATES = 12
MAX_SCREENS = 6


def batches() -> dict[str, Callable[[], list[fc.Job]]]:
    """One batch per registered look. Raises when more screens are
    registered than the search allows."""
    screens = registry.entries(CAMPAIGN)
    if len(screens) > MAX_SCREENS:
        raise ValueError(
            f"{len(screens)} screens are registered; the search allows "
            f"{MAX_SCREENS}"
        )
    return registry.batches(CAMPAIGN)


if __name__ == "__main__":
    fc.run_cli(CAMPAIGN, batches())
