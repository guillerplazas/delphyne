# Ladon login pilot — September 28, 2026

**Stopped after finding an invalid #79 proposal and a missing mechanism
check. No solver improvement verdict is available.**

The pending implementation was committed as Guille in `8349f949`.
This single pilot used ChatGPT login for both model roles: Astra/high for
research and Luna/medium for solving. It reused the recorded #64 proposal
and made exactly one fresh research request for #79. Follow-up code and
evidence are staged for review; the default strategy is unchanged.

## Measured results and consumption

| Component | Benchmark attempts | Model requests | API-equivalent cost |
|---|---:|---:|---:|
| Qualification | 6 complete | 8 | $0.01149428 |
| Fresh #79 research | — | 1 | $0.40016000 |
| Training | 1 censored | 26 | $0.05443900 |
| **New total** | **7** | **35** | **$0.46609328** |
| Historical #64 research, reused | — | 1 historical | $0.40988000 |

Actual API charges: **$0**. All 35 new requests have known usage and durable
receipts. Native totals are 323,480 input tokens (26,624 cached) and 11,982
output tokens (9,775 reasoning); the parenthesized counters are subsets.
Recorded stage wall time is 822.36 seconds, including setup within those
stages. This is not a prediction of the time or cost of a completed pilot.
The subscription's reported weekly bucket stayed at 1% used, with the same
reset timestamp. Rounded account-wide quota does not measure this pilot's
marginal consumption.

- Qualification: **6/6 independent named-theorem kernel checks** and **6/6
  exact unpaid decision replays** passed.
- Training: 72 cells registered; **1 censored and 71 not started**. The one
  attempt was a control on `amc12b_2002_p11`. Neither candidate was benchmarked.
- Validation: not registered or run. Its 160 conditional cells were a ceiling.
- Total: 7 attempts out of 78 registered cells, under the 238-attempt ceiling.
  The censored control is preserved and cannot be replaced.
- Fresh proposal: 1/1 retained and passed the original generic checks;
  **0/1 passed the subsequently audited intended mechanism**. There is no
  completed selection or practical-usefulness estimate.

## Why the run stopped

The proposal says to omit the unchanged pitfalls section until failed or
incomplete proof verification, then restore it for subsequent turns.
Its implementation searches the answer prefix for `dp.Error`. Delphyne's
interactive search converts that error into `FeedbackMessage` before adding
it to the prefix. The condition therefore never becomes true: this candidate
permanently removes the advice.

The original gates tested syntax, proof soundness and automation edge cases.
They did not test this guidance transition. An unpaid mechanism audit during
the first training control caught the defect. The pilot received SIGTERM
while all admitted requests were accounted for, before the next admission.
It exited with code 130 and sealed the interrupted cell as censored.
There are no unresolved bills, replacement cells or subsequent live runs.

The saved candidate, original gate results, snapshots and registrations remain
unchanged. The later audit is explicitly marked post-registration. A terminal
stop record prevents resuming this pilot through the pilot command.

## Offline fixes and verification

- Give future research requests the frozen chat-history types and conversion
  implementation as read-only context, alongside the editable sources.
- Before registering a #79 benchmark, render the candidate on eight real
  feedback histories. Require the unchanged block after failed/incomplete
  proofs, persistence after later tool turns, and the expected prompt elsewhere.
- Regression: the preserved candidate fails; a corrected temporary fixture
  passes all eight scenarios. Unrelated prompt changes are rejected too. The
  fixture is an unpaid test, not another research proposal or promoted arm.
- Summaries preserve the original gate and later failed audit separately,
  include every registered cell, and separate new from historical consumption.
- **68 scoped Ladon tests pass**, plus the earlier 12 Rocq transport tests
  and 13/13 sampled bridge-parity checks. Ruff, the harness-invariant check
  and pinned Pyright 1.1.406 on the changed Ladon surface pass. All four
  campaign source snapshots match their frozen manifests.
- Full root Pyright is blocked by existing missing `why3py.simple` outside
  Omphalos. Full Omphalos with the pinned version also exposes existing ACE
  diagnostics outside this change; the installed 1.1.409 check passed before
  the final mechanism fix. Aggregate data tests were excluded because they
  access closed partitions.
- Whitespace checks pass on source and handwritten documentation. Archived
  snapshots and generated CSV/SVG files retain their original bytes and hashes.

No default was promoted. testX and protected challenge data stayed closed.
Changed sources require a new registration. **Guille decides whether and
how many further live pilots to run after this consumption report.**

## Thesis use and reproducible evidence

Use this as an engineering case study of a research pipeline detecting an
invalid intervention, with the initially missing check disclosed. It does
not estimate solver savings, unseen generalization, or a stable researcher
success rate. The [evaluation design](../../../docs/ladon_v2_experiments.md)
defines reliability, proposal validity, paired solver cost/coverage and total
resource use with their distinct denominators.

- [Machine-readable summary](80f201df164f0a45/summary.json),
  [readable summary](80f201df164f0a45/summary.md),
  [all 78 registered cells](80f201df164f0a45/cells.csv),
  [consumption table](80f201df164f0a45/consumption.csv).
- [Consumption figure (PDF)](80f201df164f0a45/consumption.pdf),
  [SVG](80f201df164f0a45/consumption.svg),
  [export hashes](80f201df164f0a45/manifest.json).
- [Initial mechanism audit](guidance-audit-66ae0438edc0caa0.json),
  [expanded regression against the saved candidate](mechanism-regression-4b0cc687ddf16e3b.json).
- [Campaign registration](../../../experiments/campaigns/ladon_v2/pilot-login-20260928/study.json),
  [stop record](../../../experiments/campaigns/ladon_v2/pilot-login-20260928/stopped.json).
  The campaign directory includes registrations, exact source snapshots,
  proposal patches/provenance, native events, receipts, SQLite journals and
  readable exports, certificates, replay checks and quota observations.

From `examples/omphalos`, either harness can reproduce the report without
inference:

```bash
python -m ladon.v2 summarize pilot-login-20260928 \
  --output report/ladon_v2/pilot-login-20260928
```
