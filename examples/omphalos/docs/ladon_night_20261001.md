# Ladon: October 1 night campaign

Guille approved this protocol on October 1 after choosing a midnight finish
(Europe/Berlin) and a balance of stronger evidence with two fresh proposals.
It supersedes no sealed experimental record. Both harnesses use the same CLI.

## Limits and accounting

The read-only account observation at 09:28:56 UTC reported 39% weekly usage.
The authorized additional allowance is at most 40 percentage points, while
leaving at least 20% remaining. Freeze 79% as this campaign's ceiling and
stop new admissions at 77%, leaving two points for outstanding requests and
meter lag. Account activity outside Ladon consumes the same shared allowance;
percentages are rounded and cannot guarantee an exact final balance.
Unknown quota, changed weekly reset identity and rejected usage stop admission.
Each owner needs a fresh successful read; notifications can stop admission
but cannot grant it. Already admitted requests retain bounded settlement.

The live deadline is October 1, 23:00 Berlin, with a 720-second launch reserve.
The report/audit deadline is October 2, 00:00 Berlin. Qualification, proposals,
benchmarking, cooldown and repair all consume the same clock. There are four
isolated workers, Luna/medium solvers and Astra/high research, through the
cached ChatGPT login. Each solver retains 32 decisions, 600 seconds and a
$0.10 normalized stopping allowance. Actual last-request overshoot is retained.
No API fallback or replacement of consumed opportunities is allowed.

## Finite schedule and hypotheses

| Stage | Design | Maximum attempts |
|---|---|---:|
| Qualification | Six training theorems, two draws | 12 |
| Training | Sixteen training theorems, control plus two proposals, one draw | 48 |
| Validation | Forty validation theorems, up to four arms, two draws | 320 |

The total ceiling is 380 solver attempts, two one-request research slots and
12,162 model admissions. Unused opportunities expire at closure.

Existing arms are the original h109_p1 history implementation and the
September 30 submission implementation. The latter is prospectively ported
to remove its incidental ordinary-prompt blank line. Their old patches and
results remain intact; these are new comparisons on a common frozen host.
The host uses typed-actions-3 to hide opaque cache namespaces from prompts.
Offline actual worker captures must show identical initial provider payloads.

Fresh proposals implement exactly two supplied hypotheses: a 16,000-character
history target, retaining two recent complete rounds and the current round;
and proof submission after three consecutive tool-only decisions, retaining
the final-decision rule. The researcher receives only supplied contracts,
frozen code and historical training diagnostics. It receives no validation
feedback. Credit the model for implementation, not invention of the direction.

Select sixteen training theorems by the registered hash with eight Mathd and
eight competition problems. Before validation, freeze the candidate hashes
and choose the largest schedule fitting the remaining live time: four arms
and two draws (320), three arms and two draws (240), then three arms and one
draw (120). Four arms requires an eligible fresh finalist. Use the slower of
40 attempts/hour and qualification-plus-training measured throughput. This
decision uses no validation outcomes. Arm order rotates by theorem and draw.

Fresh expansion requires all correctness/format/scope gates, a complete
economic panel, actual activation on at least two training theorems and the
existing practical rule. Rank eligible finalists by cost per qualified solve,
then higher coverage, then ID; expand at most one. Invalid proposals consume
their slots without manual repairs. Record every outcome, including unissued
slots, without calling unissued proposals model failures.

## Evaluation and decisions

History's primary endpoint is all-attempt normalized inference cost;
submission's is qualified coverage. Use paired theorem clusters, two-sided
alpha 0.10 and 90% intervals, with proof-family sensitivity. Holm corrects the
three validation slots: existing history, existing submission and the selected
fresh finalist. Absent endpoints retain p=1. Draws are repeated measurements.

Practical retention follows task_contracts.practical: at least 10% lower cost
without coverage loss; or at least 20% lower cost with at most five percentage
points lost and at least 10% better cost per solve; or higher coverage at no
more than 10% extra cost. Keep practical promise separate from statistical
support. Unexposed mechanisms cannot earn causal credit. Apply the existing
harmfulness rule for discard; otherwise retain an inconclusive result.
No automatic default promotion is authorized.

All expected cells remain in denominators. Unknown receipts are missing data,
never zero or estimated tokens. An incomplete panel cannot earn a complete
economic verdict. ValidationX is reused development data; testX and protected
challenge remain closed, including hashes and mixed reports.

Report pipeline productivity (complete matched comparisons/hour), proposal
validity, mechanism activation, receipt completeness, recoveries, interventions
and replay outcomes separately from candidate coverage, normalized cost,
cost per qualified solve and time. Subscription percentages do not measure
Ladon's own cost. External coding-assistant supervision is unmetered.

## Supervision and verification

Capacity failures retain native terminal evidence, consume their opportunity
and permit 60/120/240-second cooldown. Three within fifteen minutes stop new
admission. At most two tested host repairs retain the original deadline and
all consumed opportunities. A repair changing model-visible behavior ends
the affected comparison. Escalate soundness, isolation, accounting integrity
or persistent provider availability failures; routine repairs need no new
permission. No code patch can excuse an unresolved admission.

The host preserves worker/prover log tails with full-file hashes, generation
and process-exit observations, and exact replay divergences. A signal alone
does not identify the cause of a process death. Strict fresh-prover replay
remains distinct from proof certification. The larger transcript-replay
redesign is deferred. Failed replays remain failures; unrun audits stay unrun.

Run the permitted Ladon suite, Rocq lifecycle tests, pinned scoped Pyright,
Ruff and instruction-symlink checks. Live qualification requires twelve known
attempts, all six easy proofs and twelve exact replays. Deliver a methods
record, all-proposal catalogue, paired tables with uncertainty, figures,
failure timeline, proof certificates, replay audit and sealed artifact hashes.
Stage deliverables uncommitted; local tracking remains unstaged.

Commands from examples/omphalos after sourcing ~/.config/omphalos/env.sh:

```bash
python -m ladon.v2 prepare-night night-20261001
python -m ladon.v2 check-night night-20261001
python -m ladon.v2 run-night night-20261001
python -m ladon.v2 report-night night-20261001 --audit
```

Pin the registered Codex 0.159.2 binary before preparing and running. The
launch script checks the exact offline verification manifest before inference.

## Operational revision 1: notification timestamp jitter

At 10:57:57 UTC, a single quota notification reported the registered weekly
reset two seconds later than its anchor. All 143 full reads retained the
original reset; the next full read at 10:57:58 also reported 42% usage. The
strict guard stopped the twelfth qualification attempt before its next
admission. Eleven attempts completed, and all 23 prior responses in the
interrupted attempt have known receipts. No model request was dispatched at
the stopped boundary.

The host repair tolerates at most five seconds of reset-time offset in an
asynchronous notification. Full account reads still require the exact
registered reset and every owner still needs a fresh full read. Notifications
never grant permission and their usage percentages still enforce the 77%
stop. A larger offset, changed full read, missing quota or rejected usage
continues to stop admission. The allowance anchor and deadlines remain fixed.

The same qualification attempt continues after exact offline replay of its
23 responses, with 240.984741 seconds already consumed. Its next request must
match byte for byte; no attempt, receipt or elapsed time is replaced. The
pre-admission archive preserves both journals, raw events and the original
stop. Regression checks reject missing receipts and evidence of dispatch.
The operational revision records exact verified sources before continuation.

## Operational revision 2: full-read timestamp jitter

At 12:50:07 UTC a full quota RPC reported the weekly reset two seconds after
the anchor. The other 208 full reads in validation retained the anchor,
including three from separate workers immediately after the discrepant read.
The strict full-read comparison introduced in revision 1 therefore stopped
otherwise admissible work. Usage was 46%; all 205 validation requests settled
with known receipts. Fifteen attempts completed and four stopped before
their next admission, after 26, 21, 1 and 1 responses respectively.

Revision 2 applies the same absolute five-second timestamp tolerance to full
RPC reads. Every comparison remains against the original anchor, never the
preceding reading. The weekly bucket, seven-day window, 77% admission stop,
79% ceiling, high-water accounting and fresh owner-read requirement remain.
Notifications still cannot authorize admission. This replaces revision 1's
exact-equality rule for full reads; raw discrepant telemetry stays preserved.

The four continuations share a new immutable stop archive, while revision 1's
archive remains intact. Each requires contiguous known receipts, no pending
turn dispatch, an exact next payload, and unused original time. Two distinct
workers must have confirmed the exact original reset after the anomaly.
Spent seconds are 348.985006, 324.494199, 14.871270 and 14.059623. No attempt,
request allowance or deadline is replenished. Exact fresh-prover prefix tests
must pass without provider dispatch before registration and resumption.

The repair also prevents a consumed older recovery record from clearing
quota state during an unrelated later repair. This is the second and final
authorized live host revision. Training decisions, the frozen 240-attempt
validation schedule, candidate code and model-visible requests stay fixed.

## Explicit amendment: third operational revision

After reviewing the isolated patch and passing checks, Guille selected
“Apply the tested third repair and continue (Recommended)” on October 1.
This grants exactly one additional live host revision. The original study
registration remains unchanged; operational-extension.json binds the
exception to the study identity, second revision, third stop and original
deadline. A fourth repair remains unauthorized.

At 14:27:54 UTC a local `codex --version` subprocess had 0.00767 seconds left
before the attempt's 60-second admission reserve. Its TimeoutExpired did
not inherit from TimeoutError and escaped the broker's normal budget stop.
Revision 3 normalizes this pre-inference exception into the existing timeout
contract, preserving the cause. Earlier startup failures still use the
bounded readiness policy; missing/wrong binaries and unknown usage still
stop admission. Candidate code and model-visible requests are unchanged.

The failed control attempt remains failed and consumed with fourteen known
responses. The three collateral prefixes resume only after exact replay of
nine, six and three known responses, with original remaining seconds
506.999994, 548.206177 and 571.348466. A new immutable archive preserves the
four original attempts and both journals. Dispatch checks recognize the
native RPC marker's operation field. No attempt or budget is replenished.
Continue the remaining 184 unstarted validation cells in the frozen order,
with the same 240-cell schedule, 77% admission stop, 79% quota ceiling,
four workers and 23:00/midnight Berlin deadlines.

The reviewed isolated package passed 393 distinct permitted Ladon tests,
twelve Rocq lifecycle tests, scoped strict Pyright/Ruff and instruction
checks. All three real prefixes reached the exact pending request with
zero fresh inference. See report/ladon_v2/night-20261001/offline-timeout-repair
for the proposal and report/ladon_v2/night-20261001/repair-3 for application
and registration evidence. The diagnosis and approval pause remain part of
campaign wall time; this supervision is an external engineering contribution.

## Explicit amendment: fourth repair and extended execution

On October 1 Guille requested: “No we need data for a report” and “please
start running things now reliably and with the most parallelisation possible”.
He then selected “Finish the remaining cells within three hours (Recommended)”.
This authorizes the fourth input-limit repair and supersedes the earlier
cutoff. The original study registration and prior amendments are preserved.

The separately bound execution-extension.json sets sixteen isolated workers,
an October 2 01:56:36 Berlin live cutoff and a 02:56:36 reporting cutoff. Its
hashes bind the original validation registration, quota policy, attempt and
request ceilings, third host revision and fourth stopped state. It does not
renew per-attempt budgets, add cells, rebase the quota window or change any
model-visible behavior. The 77% admission stop and 79% weekly ceiling remain.
No further research proposals are part of this continuation.

The original 512 KiB input limit remains. An oversized known-cost request
uses local CandidateFailure containment instead of stopping unrelated workers.
Four exactly reconstructed prefixes are resumed; the oversized prefix must
end at the identical rejected request without another model call. The other
three retain their original remaining time and decision allowance. Then the
149 unstarted cells run in their original frozen order. Both original failures
remain in the 240-cell denominator.

The sixteen-worker amendment is tested for concurrent ownership, atomic
accounting, per-worker fresh quota checks, unchanged allowances and rejection
of altered scope. The complete verified host identity and both approval
records are bound to operational revision 4 before dispatch. Original and
extended execution are reported as separate operational strata; the faster
regime is not a randomized throughput experiment. No default promotion or
held-out generalization claim follows from this reused development panel.

## Operational revision 5: provider retry notifications

At 21:25 UTC the host rejected nine `willRetry:true` provider notifications
and interrupted the affected turns. Each native stream-error notice carried
403; the evidence does not establish the upstream cause. Those consumed
opportunities ended without authoritative usage. Five other workers stopped
before their next admission with fully known prefixes. The original stop,
all fourteen histories and both journals were preserved before recovery.

Standing routine-repair autonomy and Guille's explicit instruction to continue
overnight support the separately bound operational-extension-5.json. This is
not a separately selected fifth-repair approval. The repair accepts a valid
matching retry notice only before output/usage, under the original deadline,
with no new host dispatch. The nine unknown costs remain unknown; five known
prefixes may continue only with their original remaining budgets. One original
unstarted cell serves as a canary before sixteen-worker execution resumes.
The 240-cell schedule, 01:56:36 live cutoff, quota anchor and 77/79% limits
remain unchanged. Offline verification passed 437 distinct Ladon tests and
twelve Rocq tests, plus scoped strict type/lint and instruction checks.

## Final outcome and reporting correction, October 2

Live work finished at 01:36 Berlin: qualification 12 complete, training 48
complete, validation 229 complete, two failed and nine censored with unknown
costs. All 240 validation opportunities are consumed; none remain unstarted.
The final continuation completed 97 additional cells. All 39 requests that
encountered native retry notices after revision 5 completed with known usage.
Four known prefixes reached the exact next request; the fifth exhausted its
original remaining prover time with no new model call. Nothing was replaced.

There are 4,523 total admissions, nine unknown costs, zero pending receipts,
and $12.86976432 known normalized usage, with zero API charges. Final weekly
high-water is 59%; the ceiling is a limit, not a spending target. Validation
qualified proofs are 43/80 control, 43/80 existing history and 41/80 existing
submission. Missing costs prevent complete economic verdicts. The fresh
earlier-submission finalist has training-only evidence. No default promotion,
held-out claim or further paid run follows from this completed study.

All 289 individual completed-trajectory replays finished: 286 exact, three
failed. The aggregation then stopped because an exception handler tried to
overwrite an immutable failed comparison. A post-run reporting correction
preserves that file and saves the exception separately; rebuilding uses the
existing results without model or prover calls. The favorable-direction
condition for statistical support is also corrected. Fourteen focused checks
and scoped strict static checks pass. Frozen live sources are retained;
night_report.py is the only host source changed after live closure. The
morning finalization missed the registered reporting deadline, which remains
unchanged in the historical protocol.

The campaign is sealed at 26,394 files and all hashes verify. All unused
allowances are retired. The final methods, tables, figures, candidate records,
repair timeline, uncertainty and replay diagnostics are linked from
[the morning report](../report/ladon_v2/night-20261001/MORNING_REPORT.md).
The subsequent user-supplied hypotheses are backlog #163, #64 and #26;
they were assessed only after closure and add no paid-run authorization.
