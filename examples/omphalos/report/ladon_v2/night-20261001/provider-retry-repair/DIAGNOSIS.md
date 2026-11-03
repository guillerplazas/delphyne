# Retry notification failure, October 1–2

## Observed boundary

The sixteen-worker continuation stopped at 21:25:42 UTC, with 132 of 240
validation cells complete, two failed, five fully accounted collateral
prefixes censored, and nine requests with unknown usage. Ninety-two cells
were unstarted. The original schedule remains the denominator.

Nine native notifications reported `responseStreamDisconnected` with HTTP
403 and `willRetry: true`. Ladon rejected the boolean retry state because
output-control-3 required `willRetry: false` on every error notification.
It then sent an interrupt. Each native history records an acknowledged
interrupt, terminal `interrupted`, zero visible output and no final usage.
The subsequent terminal classifier incorrectly attempted to interpret these
records as provider capacity failures. This is a demonstrated host parsing
and classification defect. The reason for the upstream 403 is unknown;
the evidence does not establish that sixteen workers caused it.

## Repair and evidence boundaries

Accept a correctly identified, pre-output native retry notification under
the original request deadline. It does not authorize host redispatch or
reset any clock. Completed turns still need authoritative final usage.
Foreign identities, malformed flags, retry after output/usage, terminal
access failures and inconsistent receipts remain rejected.

For this stopped batch only, validate all nine captured cancellations,
preserve them as consumed with null cost, and resume the five other exact
fully priced prefixes. Archive both journals and all fourteen histories
before mutation. Offline replay reaches four exact boundaries. The fifth
expensive prover prefix consumes its 181 remaining seconds before the next
admission and must end under the original time limit; it gets no renewed
allowance. The five continuations retain their previous decisions,
requests and elapsed active time. No cancelled request can be rerun.

After passing verification and source registration, check one original
unstarted validation cell using the same model and budget. Only a normal
completion with known usage reopens the sixteen-worker queue. An ongoing
access failure is an external blocker; there is no alternate endpoint,
credential, API fallback or extra opportunity. The existing 23:56:36 UTC
live deadline and 77/79 percent quota boundaries remain fixed.

The fifth operational record is based on Guille's standing routine repair
autonomy and explicit instruction to continue the approved workflow overnight.
It does not claim a separate explicit fifth-repair approval or a new study.

## Protocol evidence

The installed Codex 0.159.2 JSON schema declares ErrorNotification.willRetry
a required boolean. A read-only login/model/quota preflight passed at
21:46:08 UTC with 56 percent weekly usage; that check does not prove model
inference access. The generated schema and native records are preserved
alongside this diagnosis. OpenAI's [app-server documentation](https://learn.chatgpt.com/docs/app-server)
describes generating schemas for the installed version; its error overview
does not specify every retry transition.

## Reporting limits

All nine unknown costs remain unknown. Full-panel economic comparisons
cannot pass while those costs are unresolved. Coverage, qualified proofs,
completed-attempt costs and infrastructure failures can still be reported
with complete denominators and explicit censoring. Four-worker and
sixteen-worker periods are descriptive execution strata, not a randomized
throughput comparison. Preserve the earlier stopped snapshots and failed
verification logs.

## Live verification after the repair

The original-cell canary passed. At the 23:32 UTC snapshot, 39 new requests
had encountered 120 native retry notices and subsequently returned completed
turns with authoritative usage. No new unknown receipt had appeared. This
exercises the repaired notification path on real traffic; the source records
are in live-retry-receipts.json. It does not establish the cause of upstream
403 responses or a causal effect of concurrency.

All five known continuations have finished. Four matched their exact saved
request, two produced independently certified proofs, and the expensive fifth
stopped at 600.074 total active seconds with its ten original admissions
unchanged. live-continuations.json records the outcomes and original budgets.
