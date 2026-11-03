# Ladon research continuation R2

**R2 is closed; the approved study continues in
[R3](../research-continuation-20260928-r3/README.md).** Qualification passed
here, and research stopped on one unavailable usage receipt. The routine
gate repairs and original offline prover benchmark are complete. Guille
subsequently approved the
[accounting amendment](../../../docs/ladon_research_accounting_amendment.md).
This page preserves R2's stopped outcomes; current execution is tracked in R3.

The study ran on September 28, 2026, starting at 20:36 CEST.
[live.log](live.log) records progress; [summary.json](summary.json) and
[the final exports](exports/dba087779a4a8ed1/summary.md) retain the stopped
registration's results. The corrected gate audit below is separate from
those original failed gate outcomes.

## Measured results

| Stage | Outcome | Known normalized usage |
|---|---|---:|
| Typed diagnostics | 4/4 pass, complete receipts | $0.00445820 |
| Qualification | 12/12 complete; 10 proofs; all 6 easy proofs; 12 exact replays | $0.31825528 |
| Research | 6/8 issued; 5 retained; one interrupted with unknown usage; two unstarted | At least $3.10158600 |
| Training / validation | Unstarted | $0 |
| Logical study | 145 admissions; 144 known, one unknown | **At least $3.42429948** |

These totals already include the first continuation's 50 receipts. They
are subscription usage normalized to the registered API tariff, not cash
charges. API charges are **$0**. The separate earlier cancellation diagnostic
has another unknown receipt; complete discovery cost and full-pipeline
break-even remain unknown.

### Research cancellation and recovery audit

The sixth request, `h143_p2`, emitted only 2,077 visible bytes before the
registered 180-second generation limit. Its interrupt was acknowledged and
the native turn ended `interrupted`. No usage update arrived during the
following 60 seconds; no text events were dropped. This is a real research
failure, distinct from the earlier intentional cancellation diagnostic.

The upstream cause of the stream stall is not established. Its final quota
observation was 12%, with quota allowed. No authentication failure is shown.
Read-only recovery found no persistent record for the ephemeral thread in
either local history database. `thread/read` returned “thread not loaded”.
The 30 matching diagnostic log entries contain no final usage. See
[local recovery evidence](receipt-recovery-local.json) and
[RPC recovery evidence](receipt-recovery-rpc.json). The request remains
consumed and unpriced; it has not been retried. The stopped attempt is marked
censored in both ledgers, while its original unknown receipt is retained.

The [official app-server documentation](https://learn.chatgpt.com/docs/app-server)
describes interrupted turn status and stored-thread reads. It does not
establish a final per-turn usage receipt for this interrupted ephemeral call.
Account-level daily activity cannot reconstruct its input/cache/output split.

### Corrected candidate checks

All five completed proposals pass the repaired mechanism checks, without
changing any candidate code:

| Candidate | Contract checks | Result |
|---|---:|---|
| #127 proposal 1 | 7 | Pass |
| #127 proposal 2 | 7 | Pass |
| #109 proposal 1 | 5 | Pass |
| #109 proposal 2 | 5 | Pass |
| #143 proposal 1 | 12 | Pass |

Two harness defects caused the original gate results. File-only candidate
repositories lacked empty sandbox mount points. The #143 check also rendered
Jinja directly, bypassing Delphyne's `generate_prompt` override. Corrected
checks use the actual rendering call and preserve raw-history and hash tests.
A sandbox startup failure now raises a host error instead of discarding the
proposal as invalid. Tests cover file-only repositories, real retained
repository startup, both permitted rendering implementations, and host errors.

Original gate records remain unchanged. The [post-repair review](post-repair/review.json)
links candidate and gate hashes. Five valid mechanisms among six issued
opportunities is descriptive; no proposal has a measured solver-economics
benefit yet. Two #146 opportunities are unissued and are not model failures.

### Saved #64 offline benchmark

Completed the original fixed corpus: six proof inputs on three easy theorems,
five AB/BA repeats, cold and warm Rocq, **120 measurements**. All paired
feedback/proof outcomes match, independent proof certificates pass, and
20 redundant tactic executions are removed. Median paired runtime ratios
are **1.00471 cold** and **0.98776 warm**. This corpus does not show the
targeted 10% runtime gain. Mechanism correctness passes; live solver value
remains unmeasured. No candidate is promoted.

![Offline prover runtime](post-repair/prover-time.png)

The points are repeated measurements of six proof inputs, not independent
theorems or confidence intervals. Exportable [PDF](post-repair/prover-time.pdf),
[SVG](post-repair/prover-time.svg) and [paired CSV](post-repair/runtime-pairs.csv)
are included. Both harnesses can verify/rebuild the review with
`python -m tools.reports.ladon_continuation_review`.

## Repair and live recovery

The parent hit a read-only quota HTTP 503 before its next inference admission.
The classifier now recognizes the pinned RPC's explicit HTTP error envelope,
using the existing bounded retry policy. It does not retry admitted inference.

The registered fork carries **50 known receipts and three consumed attempt
slots**, including two complete qualification cells. Its third cell resumes
after exactly **eleven saved decisions**. Both the offline check and live
reconstruction matched **58 worker events** and the pending twelfth request.
The paid prefix caused **zero fresh inference**. Only the remaining original
decision, cost and active-time budget is available.

Protocol: [readiness continuation](../../../docs/ladon_readiness_continuation.md).
The [sealed parent report](../research-continuation-20260928/README.md) retains
the HTTP failure. Its ledger is inherited here and must not be added again.
The parent has $0.12305348 known normalized usage. The earlier cancelled
diagnostic still has unknown preparation usage, so full pipeline cost remains
unknown even if this continuation completes.

## Verification before launch

- The actual failed transcript reconstructed eleven calls and 58 worker events
  with provider startup forbidden; all 50 receipts and three slots survived
  the migration unchanged.
- A real isolated worker resumed from a paid prefix and completed a checked
  proof without generating the prefix again. Its full result replayed exactly.
- Mismatching requests or worker events block provider startup.
- 187 scoped unit tests are covered by passing checks: 186 in the full run,
  with its one outdated mock corrected and passed in the focused rerun.
  Twelve focused tests and 28 permitted legacy tests passed.
- Scoped Pyright 1.1.406: zero errors. Ruff and instruction-link checks pass.

The original twelve-cell qualification, eight proposal opportunities, training
screen and conditional validation remain the intended schedule. Qualification
is now complete. No replacement draws, paid API fallback, closed-data access
or default promotion are introduced.
See the [thesis evaluation framework](../../../docs/ladon_thesis_evaluation.md).

## Checks after the gate repairs

- Full permitted Ladon suite: 189 tests pass; 28 legacy checks pass and four
  closed-data checks are excluded. The later shared-state correction passes
  its focused regression and the existing unknown-receipt regression.
- Seven gate/sandbox integration checks pass, including the real rendering
  override and file-only candidate layout.
- Scoped Pyright 1.1.406 and Ruff pass on the final changes. Root Pyright
  still reports 17 existing Why3 typing errors outside the permitted scope.
- The main checkout remains uncommitted. Closed partitions remain untouched.

The stopped campaign is sealed with 2,368 files. Its archive manifest hash is
`20e97f06cd42f159d5ad48c799dea0d44674a9c81fa401eb0b1358183453a9cf`.
The earlier readiness, output-control and continuation manifests verify
unchanged. Gate repairs and the completed offline benchmark are archived in
this report, separately from the frozen live source.

## Subsequent authorization

Guille approved the accounting exception after this archive was sealed.
[R3](../research-continuation-20260928-r3/README.md) carries all 145 admissions
once, preserving the unknown bill and consumed slot. This stopped archive
and its original outcomes remain unchanged.
