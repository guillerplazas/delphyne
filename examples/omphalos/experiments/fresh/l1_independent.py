"""
The independent tests of the ideas that left Ladon: I1, I2 and I3
(`ladon/v3/README.md`; plan, section 6, *L1*).

**Not authorized, never run.** Guille authorizes each launch. I1 and the
replications of I2 run on models hosted at KIT, which are free. The
transfer to the paid reference model in I2 costs money and needs its own
authorization and ceiling.

**Why this script is separate from the search.** In September and
October the ideas Ladon produced were never tested one by one outside
its loop, and the bundle that was reported mixed them with automatic
completion and a book. Here each idea is first tested alone, by a script
the search does not run, on problems the search never read. ACE's books
are tested the same way in their own line. The two lines meet only in
the plan's merge, X1.

**Order, and what each step asks.**

- **I1**: one idea alone against the baseline, on the workhorse model.
  Every idea that left Ladon gets its I1, whether it left as supported
  or as promising.
- **I2**: the same comparison on another model. On another free model
  (DeepSeek, since GLM became the workhorse on 2026-11-30) it is a
  replication, reported per model and never pooled into one test with
  I1. On the reference model it is the transfer: does a
  saving found on a free model hold where tokens are billed?
- **I3**: a merge of ideas (itself a program variant), against the
  baseline and against each of its parts, so that a gain is never
  credited to one of several changes.

**Program.** Control: the baseline cell of the model, from its one
source (`experiments/fresh/models.py`); in I3 also the cell of one part.
Treatment: the same cell with `program` set. Nothing else differs.

**Panel.** check: validationX and ladonX, 80 problems. The planner reads
totals and the verdict, never an attempt. Failures here are not mined.

**What is registered, and where.** As in the search: each comparison is
a file written before its launch (`python -m ladon.v3 register I1
<model> <candidate>`), and each registered look is a batch of this
script.

**Decision rule** (`ladon/v3/verdict.py`): the search's, with one
addition. The I1 comparisons of a model form a declared family: the word
`supported` needs the Holm-adjusted test (`verdict --family`). A
candidate that loses the word is promising and still moves on. Raw and
adjusted figures are both reported.

**What an outcome here is.** Development evidence. The check panel has
been used for selection before, so nothing on it is a thesis result; the
confirmation panel (T1) is, and Guille opens it.

**Before the first batch.** `python -m ladon.v3 freeze l1_independent`.
**After each batch.** `python -m experiments.fresh.recheck
l1_independent <batch>`, then `python -m ladon.v3 verdict l1_independent
<comparison> --look <n>`, then `python -m ladon.v3 kept --write`.

Usage (`campaign.USAGE`):
    python -m experiments.fresh.l1_independent cells
    python -m experiments.fresh.l1_independent open <ceiling>
    python -m experiments.fresh.l1_independent <comparison>-look1 run --wait
"""

# pyright: strict

from experiments.fresh import campaign as fc
from ladon.v3 import registry

CAMPAIGN = registry.INDEPENDENT

if __name__ == "__main__":
    fc.run_cli(CAMPAIGN, registry.batches(CAMPAIGN))
