# Ladon output-control repair: implementation and bounded live result

**The repair is implemented. The new campaign stopped at its cancellation
accounting gate. No Ladon experiment remains running.**

The 32-check readiness smoke passed. Normal solver and researcher decisions
also passed. Codex then acknowledged the deliberately requested solver
interruption and emitted `turn/completed` with status `interrupted`, but
sent no token-usage update. After the registered 60-second settlement window,
the host retained the request as unknown and stopped all further inference.
The original qualification and AutoResearch study did not start.

## Consumption and opportunities

| Measure | Result |
|---|---:|
| Read-only readiness checks | 32/32 passed; no retries |
| Readiness wall time | 52.626 seconds; p95 6.018 seconds |
| Registered diagnostic opportunities | 12 |
| Host-admitted diagnostic turns | 3 |
| Complete, matched usage receipts | 2 |
| Unknown receipts | 1 |
| Unstarted diagnostic opportunities | 9 |
| Qualification / proposals / train / validation attempts | 0 / 0 / 0 / 0 |
| Known new normalized usage | **$0.04963120 lower bound** |
| API cash charges | **$0** |
| Default candidate promotion | None |

The unknown receipt is additional to the known lower bound; it is never
assigned zero. The $2 diagnostic stopping allowance and 16,532 shared
admission ceiling were registered before the first live check. Neither an
unused allowance nor a failed opportunity authorizes replacement work.

| Diagnostic | Outcome | Input / output tokens | Known normalized usage |
|---|---|---:|---:|
| Normal solver, Luna/medium | Typed envelope valid; receipt matched | 2,494 / 77 | $0.00059120 |
| Normal researcher, Astra/high | Bounded proposal schema valid; receipt matched | 4,754 / 30 | $0.04904000 |
| Interrupt before solver output | Interrupted; no usage notification; study stopped | Unknown | Unknown |
| Interrupt during researcher output | Unstarted | — | — |
| Four old/typed fixture pairs | All eight unstarted | — | — |

The normal solver response had no tool calls. It does not qualify the
per-tool `anyOf` branches. No old-versus-typed model comparison was completed.

## What was implemented

- **Versioned typed arguments.** `ladon-v2.3` uses existing tool schemas,
  strict object branches, explicit optional-field omission variants and
  host validation. Arguments are no longer JSON inside JSON strings.
  The host accepts at most eight calls and requires a proof or calls
  exclusively. Older registrations retain their serialization and parser.
- **Stream containment.** The host detects 256 consecutive backslashes
  within one item, 64/256 KiB aggregate visible solver/researcher output,
  and 120/180-second active-generation limits within the cell clock.
  Text and control buffering have separate finite bounds.
- **Interruption and settlement.** One dispatcher processes output, usage,
  terminal events and interrupt acknowledgements. It sends at most one
  interrupt, checks thread/turn identity and counter monotonicity, retains
  unknown accounting and prevents partial actions or late proofs from
  reaching the worker. A fully accounted completion that loses a guard
  race becomes an unsolved controlled stop, with an exact replay boundary.
- **Shared admission and reporting.** Diagnostic admissions consume the
  same study ledger as future solver/research work. CLI summaries, CSVs and
  plots include their known costs and unknown receipt. The command works
  from either harness and refuses to redispatch a closed campaign.

No theorem prompts, proof tactics, models, effort settings or search policies
were changed. All code changes remain inside `examples/omphalos`.

## What the cancellation trace establishes

The admitted request is `diagnostic:2`, thread
`01a0e906-85ec-7af3-9c4b-cc1e7bc5af7e`, turn
`01a0e906-8619-7812-a44e-480c302c3138`.

1. The turn-start reply identified an in-progress turn.
2. The host sent interrupt RPC 7 at **0.129376 seconds** after beginning the
   decision. No visible text had been emitted.
3. The provider acknowledged RPC 7 with an empty result and reported an
   interrupted turn. Its recorded turn duration was **83 ms**.
4. There were **zero token-usage notifications** and zero text deltas.
5. Settlement ended at **60.129639 seconds**. The ledger retained a null
   cost and the campaign closed permanently. A subsequent invocation
   returned `fresh_inference: 0` and left the three admissions unchanged.

The host's interrupt and shutdown paths worked in this case. The trace does
not establish whether zero or nonzero provider inference occurred before
cancellation. A terminal cancellation status is not a usage receipt.
The missing receipt is a provider-interface limitation for this observed
case; no login failure or need to refresh credentials was observed.

The native trace and frozen controller are in the
[campaign archive](../../../experiments/campaigns/ladon_v2/output-control-20260928/).
Its manifest seals **269 files**. All **4,989 files** in the seven earlier
campaign archives still match their sealed hashes.

## Offline evidence and final polish

The positive-list saved corpus contains 233 known-usage turns. The guard
fires on none of them and catches the historical runaway at **delta 82**,
337 visible bytes, about **7.731 seconds** after admission. The original
failed request continued for about 532 seconds.

All 228 known solver turns were checked: **224 valid actions** convert to
identical Delphyne `ToolCall` values; **four historical malformed decisions**
remain parser rejections. There is no valid tool action to convert in those
four cases. Five researcher turns also pass the guard audit.

Verification includes schema/default/Unicode/batch tests, cancellation before
and during output, alternate event ordering, intermediate and regressing
counters, foreign identities, contradictory terminal events, oversized text,
silence, process death, late completion, shared budget exhaustion and exact
controlled-stop replay without a fake model response.

Before live execution, 167 scoped Ladon/accounting tests and 28 permitted
legacy tests passed; 85 targeted checks covered the final preflight freeze.
Rocq checks passed (one canonical live test, thirteen transport/focus tests),
and bridge parity was identical on all thirteen permitted calls. The scoped
pinned Pyright check, Ruff and instruction-link checks passed.

After the campaign closed, an additional fault test found that a **completed
turn with no usage at all** could start a second settlement window. The final
patch makes the first settlement deadline final. This was reproduced offline
(120 seconds before, 60 after) and did not occur in the live interruption,
which already closed after one 60-second window. The frozen live source is
unchanged. The report exporter was also completed after closure so diagnostic
usage appears in every total. These two production-file changes have offline
verification only; no further provider calls were made.

The final checks include 123 transport/study/time/readiness regressions and
43 focused output/report regressions. Scoped Pyright 1.1.406 and Ruff are
clean. Root typing still has seventeen existing Why3 errors; full Omphalos
has twenty-seven existing ACE errors. A legacy coverage test's eager
partition import was blocked during collection by the development-only
access guard. It was excluded, alongside four known legacy tests; testX
and protected challenge data remained closed.

## Keep, qualify, or defer

| Change or claim | Decision from this evidence |
|---|---|
| Output guard, receipt identity checks, conservative accounting, exact stop replay | Retain as engineering protections; tests support their intended behavior, and the live cancellation demonstrates bounded stopping |
| Typed argument format | Retain as an experimental implementation; offline semantics are preserved, but the four live compatibility fixtures remain unrun |
| Reliable unattended login-backed research | Gate failed; do not expand this campaign |
| Candidate cost/coverage/prover-time improvements | Unmeasured; no proposal or benchmark verdict is available |

The larger study can proceed only after a provider interface supplies
verifiable full accounting for the bounded stopping mechanism. A supported
output cap with complete final receipts is another possible route to test.
A bounded API comparison would need separate authorization because this
approved campaign was explicitly login-only. Increasing deadlines, estimating
missing tokens or relogging does not resolve the observed missing receipt.
No user credential action is indicated by this run.

## Thesis use and reproducibility

This is an engineering result about control and measurement: successful
readiness and ordinary completions did not establish cancellation accounting.
The pipeline stopped before it could treat an incomplete bill as an economical
failure. Report receipt coverage (2/3 admitted diagnostic turns), all twelve
registered opportunities, the unknown usage and the absence of benchmark
outcomes together. This small diagnostic campaign does not estimate a general
failure rate or demonstrate improved proof coverage/cost.

The original evaluation design remains in
[the strengthening protocol](../../../docs/ladon_v2_strengthening.md):
contemporary controls, paired complete panels, theorem-family clustering,
90% intervals, separate practical and statistical decisions, at most two
validation finalists, and explicit researcher/qualification overhead.
The [output-control protocol](../../../docs/ladon_output_control.md) records
the new gates and their stopping rules.

- [Machine-readable summary](summary.json)
- [Offline corpus audit](offline-corpus.json)
- [Pre-live verification](offline-verification.json)
- [Final verification and source differences](final-verification.json)
- [Reproducible CSV/PDF/SVG/PNG exports](exports/a7e66c2438b5f5bb/summary.md)

Reproduce the read-only export from either harness:

```bash
source ~/.config/omphalos/env.sh
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
python -m ladon.v2 summarize-study output-control-20260928 \
  --output report/ladon_v2/output-control-20260928/exports
```

Provider documentation: [app-server interruption and turn events](https://learn.chatgpt.com/docs/app-server),
[Structured Outputs schema rules](https://developers.openai.com/api/docs/guides/structured-outputs).
The documentation and pinned schema do not establish cancelled-usage finality;
the live trace provides the direct evidence of absent usage in this case.
