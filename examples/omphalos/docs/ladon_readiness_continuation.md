# Recover a read-only quota failure without replacing the attempt

## Observed failure and patch

`research-continuation-20260928` passed its four typed diagnostics, then
completed two qualification cells: a 32-decision unsolved hard case and one
kernel-certified proof. Its third cell completed eleven model decisions
before a quota preflight returned HTTP 503. All **50** model admissions
(four diagnostics and 46 solver decisions) have final receipts. The failed
preflight admitted no inference. Known normalized usage is **$0.12305348**.

The pinned client encoded the HTTP status in its quota error message rather
than the structured discriminator. The classifier now recognizes the exact
quota GET failure envelope for HTTP 502/503/504, still only before admission.
An arbitrary mention of a status code, authentication/access/quota rejection,
or an error from an inference method cannot authorize retry. The existing
two-attempt, 60-second total readiness policy remains in force.

## Continuation registered before new inference

The current user instruction authorizes repair and continuation of routine
failures. Both harnesses use:

```sh
python -m ladon.v2 resume-study research-continuation-20260928-r2
```

Seal the stopped parent, then make one registered fork. Carry its entire
request and attempt ledger forward, including all costs and consumed slots.
Carry both completed cells unchanged; no model is asked to regenerate them.
Only explicitly listed host files may change. Solver code, prompts, models,
efforts, tariffs, cell identities and proof checks remain fixed.

For the interrupted cell, start the isolated worker and supply its eleven
saved responses. Match every request and worker event, then require an exact
match to the saved **unadmitted** twelfth request before enabling inference.
A mismatch blocks dispatch. No paid prefix call is repeated.

The same attempt reservation is reactivated in the new ledger. It retains
its previous decisions and costs. Its original 216.227449 seconds count
against the 600-second active-time budget; only 383.772551 seconds remain.
Restart and replay overhead consume that remainder. Administrative repair
downtime is excluded and disclosed. There is no additional decision, cost
or solver-attempt allowance. Original evidence remains in the sealed parent;
the fork records original terminal state, hashes and continuation events.

After the resumed case finishes, execute the remaining nine qualification
cells and the original conditional research, training and validation stages.
All twelve qualification cells still need exact replays and known receipts;
all six easy cells still need qualified independently checked proofs.

## Reporting

The fork's ledger includes inherited usage once. Do not add the parent's
50 receipts again. Report fresh requests and usage since the amendment
separately from the logical study total. Its admission ceiling remains
16,524, including carried requests; the preceding deliberate cancellation
study adds three consumed admissions and one unknown preparation receipt.
Full pipeline preparation cost is still unknown. The new operational failure
has no unknown model receipt.

This is an explicitly amended continuation, not an uninterrupted run or a
replacement draw. Keep the original HTTP failure in reliability statistics.
No API fallback, default promotion, main commit, testX or protected challenge
access is introduced.
