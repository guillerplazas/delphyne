# Proposed local handling of the input-size limit

Status: isolated patch verified. **A fourth live revision has not
been authorized.** The production host remains revision 3 and inference is
stopped. Original budgets, schedule and deadlines remain fixed.

## What failed

At 15:55:54 UTC on October 1, the retained history candidate on
amc12a_2008_p4, draw 0, attempted an oversized request. Its previous proof
specialized a product identity to 501 and ran `cbv in H`. The subsequent
`exact H` failed and printed the expanded expression in both the error and
the remaining goal. The final feedback item occupied approximately 4.2 MB.
History removal preserves the current round, so it could not remove that
new feedback.

The host's 524,288-byte limit correctly rejected the request. The failure
used global `Halt`, which stopped three unrelated workers before their next
admissions. Validation contains 86 completed, one prior failed and four
censored attempts; 149 cells are unstarted. All 1,415 responses have known
usage, totaling $3.47766172 normalized. Shared weekly usage was 52%.

Fresh-prover replay exactly reproduced the triggering trajectory: seventeen
responses, 88 progress events and a **4,256,477-byte request**. The replay
took 72.23 seconds and issued no inference. Its request hash, raw request and
original event hash are retained in reconstructed-boundary.json. The rejected
request never reached readiness or admission; its original missing next-intent
and next-native-event files agree with the location of the guard.

## Proposed patch

Keep the same byte limit and leave all model-visible feedback unchanged.
Use the existing `CandidateFailure` handling for an oversized candidate
request. That ends this known-cost opportunity and lets the other workers
continue. Save bounded metadata containing the request size, hash, decision
index and progress count. A prior unknown receipt still blocks completion.
Other integrity failures retain global `Halt`.

Recover the four original prefixes only through the existing exact-replay
path. The oversized prefix must reach the same rejected request and terminate
locally **without another model call**. Its original failure remains archived;
the normal resume/finish journal events record the known terminal outcome.
There is no manual journal reclassification. The other three prefixes must
match their exact next unadmitted payload before they may continue.

The isolated production patch touches inference.py, cycle_recovery.py and
cycle_repairs.py. No candidate, prompt, threshold, model, proof requirement,
quota limit or attempt allowance changes. A separate fourth-repair approval
record would bind the exception to this stop and revision 3. Revision 3's
approval record remains unchanged. A fifth revision is rejected.

## Continuing the frozen schedule

| Prefix | Paid responses | Intended next action |
|---|---:|---|
| h109_existing / amc12a_2008_p4 / draw 0 | 17 | Reproduce the identical input-limit rejection; no new inference |
| h127_existing / amc12a_2008_p4 / draw 0 | 21 | Resume the exact unadmitted request |
| control / amc12a_2008_p4 / draw 0 | 20 | Resume the exact unadmitted request |
| control / amc12b_2003_p6 / draw 0 | 4 | Resume the exact unadmitted request |

Then continue the 149 unstarted cells in the original frozen order. Replaying
each prefix consumes its remaining original time. The failed timeout attempt
from revision 3 remains consumed. All 240 expected validation cells remain in
the denominator; no draw or response is replaced. The 77% admission stop,
79% ceiling, four workers, October 1 23:00 Berlin live deadline and midnight
reporting deadline remain unchanged. Do not truncate the large feedback or
raise the input cap within this comparison.

## Verification and decision

Passed: 409 distinct permitted Ladon tests, twelve Rocq lifecycle tests,
scoped strict Pyright 1.1.406, Ruff and canonical-instruction checks. All four
real prefixes reach their exact boundaries with no new admissions. The
production host still matches the pre-repair manifest. verification.json
records the exact proposed source identity; proposed.patch is the reviewable
three-file change.

`../verify.sh offline-input-full` runs the isolated package against the full
permitted Ladon suite, Rocq lifecycle tests and scoped static checks. New
regressions test below/at/above the byte boundary, unknown prior usage,
containment across workers, all four real prefixes, corrupt reconstruction
and dispatch evidence, and the explicit fourth-repair allowance. A verification
record is written only after passing tests for the exact proposed manifest
and checking that the production host did not change.

The first focused run passed the four real prefix checks and 64 other tests;
one new containment test used the wrong argument order when invoking the
existing executor. That test call is corrected, and the full suite passes.
The initial failed test log is retained. It was a test harness error,
not an experiment outcome.

Apply only after verification passes and Guille explicitly approves the
additional live revision. The [approved third-repair amendment](../../../../docs/ladon_night_20261001.md)
granted exactly one extra revision and stated that a fourth remains
unauthorized. If approval is declined, retain the incomplete validation panel
and report it without an economic verdict.

## Audit evidence already available

All 146 completed solver trajectories were audited: 144 reproduced exactly
and the same two unsolved fresh-prover mismatches remain failures. No new
replay mismatch appeared among the 34 attempts completed after revision 3.
All three revision-3 continuations produced independently certified proofs.
These are supervised recovery results; credit the coding assistant's host
repair separately from Ladon's candidate-generation results.
