"""
E1, the matrix of models by problems of `docs/experiment_plan.md`
(section 6): the advisor's proposal, and the noise run of every model.

**Not authorized, never run.** Guille authorizes the launch and its
ceiling; this docstring is the registration. It runs after Q0
(`q0_qualification.py`), with the models and efforts Q0 left in
`experiments/fresh/models.py`.

**Questions.** What does each model solve, and at what cost? How much do
two identical runs of one model differ?

**Program.** The baseline: `fresh_solver`, proofs checked as written, 32
requests, no dollar allowance, no playbook. Only the model changes
between rows.

**Problems.** The matrix panel: trainX, validationX and ladonX, 120
problems.

**Draws, fixed here.** Four per model, two for the stronger model
(`models.Candidate.draws`). None is added after a result is seen.

**Batches.**

- `main`: every model and draw, except the reference model's last two
  draws. Cells are ordered by draw, then problem, then model, so the
  models alternate and none runs in a block of its own.
- `late`: the reference model's draws 2 and 3, launched when `main` has
  finished. They show whether the provider drifted during the campaign.

With the eight models of 2026-11-24: 3,360 and 240 cells.

**Primary number.** Per model, the cost of the panel, with its proofs
beside it. An attempt counts as a proof only if the re-check passes. A
cell that ends on a platform error stays in the panel as unsolved.

**Readings.**

1. Per model: cost, proofs, share of cost spent on failed attempts,
   platform failures.
2. Noise: each model's band from its own draws (two against two) and the
   standard deviation of cost and proofs. Drift: the reference model's
   `late` draws against its `main` draws.
3. Each model against the reference: paired test on cost and on proofs,
   clustered by problem (`tools/analysis/paired_evaluation.py`), Holm
   over the models, two-sided alpha 0.10.
4. Problems only some models solve; problems none solves.

**Then.**

- More than 10% platform failures: the model is reported as not usable
  at these limits and left out of the sequences (E2).
- Cheaper than the reference and not below it in proofs outside the
  band: proposed to Guille as reference model for W2.
- The reference's `late` draws outside the band of its `main` draws:
  nothing from different weeks is pooled.
- Solved by no model: listed for a check of the statement.

**After each batch.** `python -m experiments.fresh.recheck e1_matrix
<batch>`, then `python -m experiments.fresh.records e1_matrix <batch>
--csv <file>`. The sequences are scored on the two files together
(`tools/analysis/cascade.py`).

Usage (`campaign.USAGE`):
    python -m experiments.fresh.e1_matrix cells
    python -m experiments.fresh.e1_matrix open <ceiling>
    python -m experiments.fresh.e1_matrix main run --wait
"""

# pyright: strict

from dataclasses import replace

from experiments.fresh import campaign as fc, models, panels

CAMPAIGN = "e1_matrix"
PANEL = "matrix"
EARLY_DRAWS = 2
"""Draws of the reference model that run in `main`."""


def _cells() -> list[fc.Job]:
    """Every cell of the matrix: by draw, then problem, then model."""
    problems = list(panels.panel(PANEL))
    templates = [row.job(CAMPAIGN, PANEL) for row in models.CANDIDATES]
    draws = max(row.draws for row in models.CANDIDATES)
    return [
        replace(template, problem=problem, draw=draw)
        for draw in range(draws)
        for problem in problems
        for row, template in zip(models.CANDIDATES, templates)
        if draw < row.draws
    ]


def _late(cell: fc.Job) -> bool:
    return cell.configuration == models.REFERENCE and cell.draw >= EARLY_DRAWS


def main() -> list[fc.Job]:
    return [c for c in _cells() if not _late(c)]


def late() -> list[fc.Job]:
    return [c for c in _cells() if _late(c)]


BATCHES = {"main": main, "late": late}

if __name__ == "__main__":
    fc.run_cli(CAMPAIGN, BATCHES)
