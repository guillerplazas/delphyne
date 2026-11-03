# Ladon output control and diagnostic protocol

Approved on 2026-09-28 after the sealed output-control assessment. Both
harnesses use `python -m ladon.v2 output-study output-control-20260928`
from `examples/omphalos`, after sourcing `~/.config/omphalos/env.sh`.
Install the host validator with `python -m pip install -r
ladon/v2/requirements.txt` if needed. The command holds the campaign and
login locks and never retries an admitted inference request.

## Implementation and accounting

`ladon-v2.3` uses `typed-actions-1`: each tool's existing argument schema
becomes a strict object branch. Optional arguments have explicit omission
variants, preserving defaults without interpreting null as absence. The
host enforces proof/tool mutual exclusion, registered names, types and
at most eight calls. Strings are bounded at 16,384 solver characters or
65,536 researcher characters, arrays at 64 elements. No theorem prompt,
proof tactic, model, effort or solver search policy is changed.

`output-control-1` stops generation at 256 consecutive backslashes within
one message item, 64 KiB visible solver output, 256 KiB researcher output,
or 120/180 seconds respectively. The cell retains its 600-second clock
and 60-second admission reserve. UTF-8 bytes are counted across items;
repeated completed-item text is not charged twice. The text and control
queues have independent finite bounds. Dropped text causes interruption;
a lost control event leaves usage unknown.

One dispatcher receives the turn-start reply, streamed output, interrupt
acknowledgement, terminal event and usage. An interruption is sent at most
once. Settlement ends at the earlier of interrupt time plus 60 seconds
and cell deadline plus 60 seconds. Thread and turn IDs must agree, cumulative
counters cannot regress, and a usage update preceding the final text item
cannot stand in for that item's receipt. No partial action or late proof is
delivered. A completed response that loses the race with a guard is charged
in full and produces an unsolved controlled stop, with an exact replay
boundary and no invented LLM response.

The pinned Codex 0.158.0 schema has no explicit finality marker for cancelled
usage. An `interrupted` or `failed` terminal status plus a cumulative counter
is therefore insufficient: it remains unknown and blocks the entire study.
This is deliberate. A cancellation acknowledgement confirms acceptance of
the interrupt, not final accounting. The live cancellation checks may expose
this limitation and close the campaign before qualification.

Older trial serialization and action parsing remain versioned. Historical
archives are immutable. Recovery now requires a matching thread/turn pair,
consistent cumulative usage and a completed provider turn.

## Frozen sequence and limits

1. Offline fault tests, saved-stream audit, scoped tests/type checking,
   Ruff, instruction-link checks and development-only Rocq checks.
2. Freeze sources, runtime, tariffs, fixtures, order and authorization in
   a new campaign. Run 32 read-only readiness checks, alternating roles,
   with the original per-request process lifetime.
3. Run at most twelve diagnostic turns: normal solver and researcher;
   interruption before solver output and during researcher output;
   then four fixed fixtures in old/typed pairs (saved failed context,
   escaping, fenced proof, batch). One $2 normalized stopping allowance
   covers all diagnostics; retain last-call overshoot. Every started turn
   requires authoritative usage. Both interruptions must actually occur;
   a completed-turn race is unexercised, with no replacement. Normal and
   typed fixture outputs must validate. Old-envelope parsing failures are
   observations. Stop on the first infrastructure or unknown-usage fault.
4. If all gates pass, run one qualification: the fixed six training
   theorems twice, twelve complete known-usage exact replays and six easy
   kernel-certified proofs within the normalized $0.10 scoring threshold.
5. If qualification passes, continue automatically with the original study
   in `ladon_v2_strengthening.md`: eight proposals (two per hint), saved
   #64/#79, at most 264 training and 240 validation attempts, contemporary
   shared controls and at most two finalists from different hints.

The shared ceiling is 516 solver attempts × 32 decisions + 8 proposals +
12 diagnostics = **16,532 host-admitted turns**. Admission happens before
provider dispatch; every consumed opportunity stays consumed. No API fallback,
resampling, requalification duplicates, default promotion or main commit.
Missing receipts are never estimated or assigned zero cost.

## Empirical decisions and thesis use

Keep containment if the saved failure is caught, normal saved actions remain
unchanged and fault tests establish bounded cleanup and conservative
accounting. Qualify typed actions only after the live compatibility fixtures
pass; the offline conversion establishes semantic preservation, not a change
in model error rate. An interruption with unknown final usage blocks live
expansion even when the guard demonstrably stopped output. This distinguishes
output containment from accounting completeness.

Report readiness as completed/registered, receipt coverage, controlled-stop
frequency, latency and all known normalized usage with unknown bills explicit.
Keep unstarted opportunities in the registered denominator. Twelve diagnostics
are engineering checks, not evidence of a reliable population error rate.

Candidate decisions retain the registered cost, coverage, cost-per-qualified-
solve and prover-time routes. Practical value, statistical support and default
promotion are distinct decisions. Use paired complete panels, theorem-family
clustering, 90% confidence intervals and the registered Holm correction for
at most two validation finalists. Validation is reused development data;
testX and the protected challenge remain closed. Include researcher and
qualification overhead separately and show amortization over solved tasks.

## Provider references

The implementation uses the documented [app-server protocol](https://learn.chatgpt.com/docs/app-server)
and the supported subset of [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
Neither source establishes final cancelled-token accounting for this pinned
client. Local generated-schema observations are retained in the assessment.
