# Morning report guide — October 2

The live campaign finished at **01:36 Berlin**, before the 01:56 cutoff.
There are no live runs or pending usage receipts. All 240 validation
opportunities were consumed: 229 complete, two failed and nine censored.
Across qualification, training and validation there are 300 solver attempts
and two model-authored proposals. Weekly usage ended at 59% (ceiling 79%).

## Results to use

| Validation arm | Qualified proofs / 80 | Unknown-cost opportunities |
|---|---:|---:|
| Control | 43 | 3 |
| History control variant | 43 | 2 |
| Submission control variant | 41 | 4 |

These are observed development-panel yields. Nine missing costs prevent a
complete economic comparison. Known normalized usage is **$12.86976432**
plus those unknown costs; this is API-equivalent normalization, not a cash
charge. No candidate is promoted.

The fresh earlier-submission proposal remains promising for later review:
training produced 9/16 qualified proofs versus control's 8/16, with 1.9%
more total cost and 9.4% lower cost per proof. This is statistically
inconclusive training evidence. It was excluded from the frozen validation
schedule for time fit, so the older submission variant's result does not
validate or refute this fresh proposal. Earlier history removal produced
7/16 versus 8/16 at 6.6% lower cost and remains inconclusive.

## What improved in Ladon

Five supervised host repairs addressed quota timestamp jitter, a local
version-check timeout, oversized feedback and retry-notification handling.
The final repair was exercised by **39 live requests / 120 retry notices**;
all 39 completed with authoritative usage. The last continuation completed
97 additional cells, preserving every prior decision and budget. Four saved
prefixes reached their exact boundaries; another exhausted its original
remaining prover time without making another model call.

The final offline audit covers every completed solver trajectory:
**286/289 exact, three retained mismatches, zero unrun**. The audit aggregation
bug was fixed after live work: a saved failed replay is preserved when its
exception is recorded. Individual replay evidence was already complete.
The retry repair passed 437 Ladon and 12 Rocq tests; the later reporting
correction passed 14 focused checks and scoped strict type/lint checks.

## Why it took so long

The full campaign took 12.816 hours. Recorded stops to
first resumed prefixes total **8.598 hours**, including diagnosis,
testing, approval/preparation and the final canary. Ordinary request latency
averaged 16.08 seconds. The delay was dominated by interrupted operation and
repair work; it was not deliberate waiting to reach the weekly usage ceiling.
The final resumed sixteen-worker phase finished without another campaign
stop. Execution periods and workloads differ, so report their throughput
descriptively rather than claiming a randomized concurrency speedup.

## Files for writing

- [Full thesis evidence](THESIS_REVIEW.md): methods, denominators, candidate
  results, censoring, uncertainty, costs and operational history.
- [Validation table](validation-yield.csv) and [candidate figure](candidate-results.pdf).
- [Timing figure](pipeline-timing.pdf), requests.csv and attempt-timing.csv.
- ideas.json: every retained candidate and its provenance/evidence.
- [Retry diagnosis](provider-retry-repair/DIAGNOSIS.md) and live-retry-receipts.json
  in that folder; postrun-reporting preserves the later audit correction.

The three newly supplied hypotheses are future backlog work. They add no
paid-run authorization and were not introduced into this completed study.
