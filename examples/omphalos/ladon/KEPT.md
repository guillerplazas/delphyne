# Ideas that left Ladon

*Which program changes did Ladon produce, where are they, what did each
show?* GENERATED from `ladon/v3/log.tsv` by `python -m ladon.v3 kept
--write`; do not edit. How to read a card:

- **Switch**: the value of `Job.program` that turns the change on
  (`experiments/fresh/campaign.py`). Each change is one module and runs
  alone or inside a merge.
- **Steps**: G1 is the screen inside the search; I1 the idea alone
  against the baseline, outside the search; I2 the same on another
  model; I3 a merge. Cost is the treatment's over the baseline's at the
  reference tariff, minus one: negative saves.
- **Outcome words**: supported, promising, unclear, no effect shown,
  harmful (`ladon/v3/verdict.py`). None of them is a thesis result;
  that needs the confirmation panel (T1).
- Making a change the default needs Guille.

No idea has left Ladon yet.

## Ideas without a candidate yet

From `ladon/v3/ideas.tsv`, which holds the old record of each.

- L01: A sliding window that trims the history at every step
- L02: History trimming above a size, as Ladon v2 wrote it
- L03: Earlier or forced submission of a proof
- L04: Take the last complete proof block of a reply
- L05: Reuse the prover's state after a failed goal query
- L06: A hint on error and repair rules for syntax errors
- L07: Checked-change control
- L08: Notes carried across a history drop
- L09: A one-line answer to a proof that was already sent
- L10: A warning on large natural-number literals
- L11: No charge against the request limit for a prover crash
- L12: The nearest existing names after a failed lookup
