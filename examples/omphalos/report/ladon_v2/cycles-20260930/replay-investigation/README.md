# Strict replay: one retained prover mismatch

The completed audit covers all 340 finished trajectories: **339 pass and
one fails**. All 104 cycle trajectories pass. Original validation has 235
passes out of 236 completed attempts; its four censored opportunities remain
in the experiment denominators. No provider calls were made.

## Observed failure

The failing attempt is `saved_64 / mathd_numbertheory_37 / draw 1`, identifier
`74a906461eff6acd8346c21e93fbddcdf14537d6e85f5ff1fac83d3e51c446fb:0`.
The live attempt was unsolved and ended at its time budget after 21 known
model requests. Its original results, costs and source snapshot are intact.

The instrumented replay agrees through 72 worker events and 14 saved model
responses. The next raw-prefix event differs after the same `vm_compute.`
tactic on `9999 * 9091 = 90900909`:

| Field | Recorded execution | Diagnostic replay |
|---|---|---|
| Error | Coq stack overflow | Prover connection closed; server restarted |
| Probe | One unavailable probe | No probe result |
| Remaining goals | One recorded goal | No surviving prover state |

The proof prefix and failing tactic match. The feedback sent to the model
does not, so the strict replay correctly rejects it. This is external prover
reproducibility failure, not an LLM cache miss. Live prover logs independently
show repeated out-of-memory exits in this attempt. The exact replay-side
process exit cause is unavailable because temporary worker cleanup removed
its server logs; attributing that exit to a particular memory guard would
exceed the evidence. The original live time and all proof certificates remain
unchanged. This attempt never claimed a successful proof.

## Audit repair and retained evidence

The first audit stopped after reporting 322 passes. Its fail-fast loop did
not retain the differing events; four already-running checks also finished
successfully before exit. The original source, checkpoint and full log are
preserved in `initial/`.

The repaired audit reuses those 326 successes, captures expected/observed
events when strict comparison fails, and completes the 14 remaining checks.
It reproduces the mismatch, obtains 13 further passes and exits nonzero.
The final [replay report](../postrun-replays.json) keeps `passed: false`.
The [assessment](assessment.json) hashes the event comparison, original
records and preserved live prover logs. No equality rule, resource limit,
frozen source or benchmark outcome was relaxed or rewritten.

Archiving requires a completed audit and an explicit assessment of every
failure. Both archive manifests link this combined audit and record that
exact replay is incomplete. Archival closure therefore preserves a failed
check; it does not certify that all checks passed.

## Future implementation and evaluation

1. Preserve typed prover calls, responses, server generation and process-exit
   diagnostics at the external-operation boundary. Existing Delphyne compute
   caches provide a starting point, but need explicit provenance and coverage
   of tool feedback as well as proof checks.
2. Separate deterministic transcript replay from re-executing Rocq. Keep the
   latter as a reproducibility test, and keep independent kernel certification
   for every claimed proof. Transcript replay must not claim that a fresh
   prover execution matched.
3. Test stack-overflow, connection-loss, timeout and success fixtures. Require
   exact recorded inputs, outputs and budget charges, refusal of missing or
   altered records, and independent proof checks. Retain the change only if
   these gates pass and ordinary trajectories preserve their behavior.

This is a future versioned repair under local hint #160. No additional live
experiment, replacement draw or favorable-result replay loop was launched.
