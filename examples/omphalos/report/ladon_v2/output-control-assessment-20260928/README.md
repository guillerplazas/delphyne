# Ladon generation failure: investigation and proposed plan

September 28, 2026. This is an investigation and implementation proposal for
hint #153. No production patch or new Ladon inference was run during this
assessment. Existing registrations and evidence remain unchanged.

## Conclusion

The observed failure has three layers:

1. The provider streamed an unfinished `SearchRocq` action containing
   **116,764 consecutive backslashes**. The run started where the model was
   writing Rocq's `/\` conjunction inside a JSON-encoded argument string.
2. The host imposed no total response or repetition bound. Its only active
   limit was the remaining cell time plus settlement grace. It kept reading
   for **532.042 seconds**, then killed the process without `turn/interrupt`.
3. No completion or usage notification arrived for that request. Its thread
   was ephemeral, and the later read-only lookup could not recover it.
   The study correctly retained unknown usage and stopped.

JSON inside a JSON string is a plausible contributor to the generation
failure. The saved events cannot establish the model's internal cause or
prove that a different schema eliminates every runaway. The absence of
host containment and graceful settlement is established by the code and
offline reproduction.

The recommended repair combines typed tool arguments, bounded streaming and
an explicit interruption/settlement state machine. Cancellation accounting
is the main feasibility question; it must be answered before a large study.

## Exact reconstruction

The failing cell was the second draw of `amc12b_2002_p11`, seventh in the
twelve-cell qualification. Its first twelve requests completed normally;
each asked `SearchRocq` for information. The tool returned actual definitions
and lemmas as well as empty search results. Its final four searches returned
no output. No proof was proposed in this draw before the failure.

The first draw of the same theorem completed unsolved after **32 searches
and no proof proposal**. This supports investigating the already registered
#127 search-control candidate. It does not justify changing the control
solver to conceal the transport failure.

### Timeline of request 13

Times below use the journal and the native `emittedAtMs` timestamps.

| Event | Time from request admission |
|---|---:|
| Admitted at 15:15:30.101 UTC; 472.015 seconds of work time remain | 0 s |
| `turn/started` | 0.113 s |
| First final-answer text delta | 6.721 s |
| 256 consecutive backslashes observed; 337 visible characters so far | 7.731 s |
| Work deadline at 15:23:22.116 UTC; 103,509 characters emitted | 472.015 s |
| Last captured delta | 532.034 s |
| Host timeout at 15:24:22.143 UTC | 532.042 s |

The entire attempt lasted 660.127 seconds. The failed request had ample
time when admitted. The earlier follow-up's separate failure admitted a
request with about five seconds left; that is a different mechanism.

The final stream contains 29,209 text-delta notifications and 116,845 visible
characters. A single uninterrupted run accounts for 116,764 backslashes.
The largest serialized delta was only 272 bytes, so the existing 4 MiB
**per-message** limit could not catch it. Median inter-delta time was 19 ms;
the largest gap was 1.699 seconds. An idle-stream timeout would not detect
this steadily producing response. The last captured native emission was
only 8 ms before the host timeout, which argues against a large host logging
backlog as the cause of the 532-second duration.

The archived input exactly matches the saved intent: 22,134 payload bytes,
22,300 bytes including the adapter instruction. It contains no comparable
escape run; its largest consecutive backslash count is two. This was not an
already corrupted input being replayed verbatim.

### Where the encoding gets awkward

The adapter asks the model for an outer action object whose `arguments`
field is another JSON document encoded as a string. A Rocq conjunction
therefore needs four consecutive backslashes on this wire representation:

```json
{"name":"SearchRocq","arguments":"{\"command\":\"SearchPattern (prime _ /\\\\ _).\"}"}
```

Typed arguments remove one encoding layer:

```json
{"name":"SearchRocq","arguments":{"command":"SearchPattern (prime _ /\\ _)."}}
```

The current schema permits arbitrary strings and an unbounded tool-call
array. The eight-call check runs only after a complete response has arrived.
Neither that check nor the 32-decision/$0.10 stopping rules bounds the
currently generating response.

There is an earlier finite escaping error too. Follow-up 2, training
decision index 5, emitted eight consecutive backslashes on the outer wire.
After both JSON decodes, the `SearchPattern` command still contained two
backslashes after `/`, and Rocq returned `Lexer: Undefined token`. The
recorded tool command exactly matches the native decoded command, so the
host did not introduce that extra slash. This supports testing the simpler
encoding, while falling short of proving it prevents the later runaway.
See [escaping-evidence.json](escaping-evidence.json).

## Comparison with completed evidence

I inspected **235 recorded turns** across the first pilot, its four
follow-ups and the latest qualification: 233 with known receipts, two with
unknown usage. The older unknown request emitted no answer text in its
4.909 seconds; it was not another backslash loop.

| Completed corpus | Solver | Researcher |
|---|---:|---:|
| Turns inspected | 228 | 5 |
| Largest streamed answer | 1,374 characters | 3,276 characters |
| Largest consecutive backslash run | 8 | 1 |

Across all 233 completed turns, the largest repeated single-character run
was 20 and the longest measured request took 61.205 seconds. A detector for
256 consecutive backslashes would flag the failed trace at the observed
7.731-second point and flag none of these completed traces. This is an
offline sensitivity result on a small, selected corpus, not an estimate of
future false-positive probability or measured time/cost saved.

Two turns emitted both commentary and a final answer. Nine emitted two
usage updates whose totals accumulated across internal work. Therefore:

- Track stream limits per item and for the whole turn; do not deduplicate
  equal text chunks or join different items into one repetition run.
- The most recent usage update during an unfinished turn may be partial.
  It cannot automatically settle the full turn after cancellation.
- Report host-admitted turns separately from provider-internal work. The
  current request counter is not proof of one provider call per turn.

## Code and offline probes

Relevant implementation:

- `ladon/v2/inference.py`: `action_schema`, `action_output`, `Broker.request`
  and `_ready_login` define the string envelope, admission and deadlines.
- `ladon/v2/codex.py`: `AppServer.complete` ignores text deltas for control,
  accepts only successful terminal status and stops reading immediately at
  `turn/completed`. `__exit__` kills the process group.
- `ladon/v2/recovery.py`: `native_usage` requires a successful completion,
  but fails to bind that completion to the usage event's thread and turn.
- `ladon/v2/runner.py`: an unresolved receipt prevents an attempt from
  being finished; `study_budget.py` then prevents further admissions.

Local probes used the existing event-loop code with an in-memory event
source. No provider process was started.

| Probe | Observed current behavior | Required behavior |
|---|---|---|
| Feed the actual failing stream | Consumes all 29,209 deltas, sends no interrupt, reaches timeout | Detect the registered limit early and interrupt once |
| Usage event followed by `interrupted` or `failed` | Raises before returning a provider outcome | Preserve status and usage evidence separately; settle only if finality is established |
| Successful completion before usage event | Raises immediately, leaving usage unread | Allow bounded settlement of the matching terminal event and usage |
| Usage for one thread/turn, completion for another | Recovery helper accepts the mismatched pair | Reject the pair; retain unknown usage |

The ID mismatch is a reproduced recovery defect. It was not the cause of
this incident: this request has no usage event to misattribute. Likewise,
no reordered terminal/usage pair was observed in the 233 completed traces.
These are adjacent correctness gaps exposed by the planned repair.
All 233 known receipts match their last native counters and their recorded
thread/turn identities. This audit found no misattributed settled receipt.

## What the provider interface establishes

The installed CLI still matches the registered **0.158.0** pin. Its locally
generated `TurnStartParams` has `outputSchema`, but no output-token-limit
field. The current configuration reference contains no documented
`max_output_tokens` setting. Do not transfer that API parameter to the
login adapter by inventing a configuration key.

The official [app-server documentation](https://learn.chatgpt.com/docs/app-server)
supports `turn/interrupt` and an `interrupted` terminal status. It does not
establish that cancellation yields a final, complete usage receipt.
Generated usage notifications contain `last` and `total`, without a finality
flag. `ThreadReadResponse` has no token-usage field in this version.
The generated fields and definitions are recorded in
[schema-observations.json](schema-observations.json).
Persisting threads might retain more debugging history; it would not by
itself create a missing receipt.

The [Structured Outputs documentation](https://developers.openai.com/api/docs/guides/structured-outputs)
describes nested `anyOf`, strict objects and array bounds. Support for the
chosen string bounds must be checked through the pinned login path. API
documentation alone is insufficient evidence for this adapter/model pair.
The [configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
also documents provider retry settings. Disabling unbounded retries is not
evidence that all internal retries are disabled; record that distinction.

## Proposed implementation plan

### 1. Freeze reproductions and the new contracts

Create a new protocol version and a new campaign registration. Retain the
failed study, original receipts, failed denominator and lower bound. Capture
the failed stream, all permitted completed traces and the four offline
probes as regression fixtures with hashes. Keep old replay behavior tied to
its original protocol.

Define one shared outcome contract: provider terminal status, stop reason,
thread/turn IDs, authoritative usage or explicit partial/missing usage, and
an optional validated decision. A missing decision and a missing receipt
are different states. Completion, failure and interruption all preserve
their evidence before the broker decides what can be delivered.
Reuse Delphyne's existing between-decision budgets. Stream containment
belongs in the trusted Omphalos transport; no framework change is required.
Character/time bounds cannot be described as a hard monetary or provider
token cap, particularly when reasoning usage is not visible while streaming.

### 2. Remove the extra JSON encoding layer

Build tool branches from the existing Delphyne tool schemas. `arguments`
becomes a typed object. Each branch names exactly one advertised tool and
uses strict properties; a nested union avoids an unsupported root union.
Keep the eight-call maximum, mutually exclusive proof/tool behavior and
existing tools. Preserve optional-field defaults when converting back to
`ToolCall`; do not silently convert omitted values to different semantics.

Add supported field/array bounds to solver and research schemas. Keep
provider-side bounds and host enforcement separate: unsupported bounds
fail the compatibility gate. Do not alter theorem prompts, proof tactics,
search policy, models or process reuse as part of this infrastructure patch.

### 3. Add streaming containment and settlement

Proposed initial limits, to freeze before live testing:

- Interrupt at 256 consecutive backslashes in one streamed text item.
- Bound aggregate visible output to 64 KiB for a solver turn and 256 KiB
  for a researcher turn, measured as UTF-8 bytes.
- Bound active generation to 120 seconds for a solver turn and 180 seconds
  for a researcher turn, further limited by the cell work deadline.
- Preserve the 600-second cell clock, 60-second admission reserve and at
  most 60 seconds of settlement. Settlement after an early interruption
  ends at the earlier of interruption + 60 seconds and cell deadline +
  60 seconds. It never grants more solver work.

The historical corpus supports trying these generous output/time margins;
it does not validate them for unseen requests. Test boundaries and normal
long responses explicitly. Freeze any revised constants before paid work.

Use one event dispatcher so interrupt acknowledgements, text, terminal
status and usage can arrive in different orders. Persist the stop event,
send `turn/interrupt` once, then drain within the settlement deadline.
Apply bounded buffering without blocking control/receipt handling. Kill
the process only after this settlement path ends or the connection dies.

An interrupted response never executes partial tool calls or earns proof
credit. If a final authoritative receipt is available, record its full
cost and end the attempt with the registered controlled-stop reason. If
usage is partial, missing, contradictory or from another turn, retain
unknown usage and stop the study. No admitted inference is retried.

Update recovery to require the registered thread/turn identities and a
qualified finality condition. Handle late usage and genuine final usage
independently of successful action parsing. Do not simply relax the
current `status == completed` check or treat the last counter as final.

### 4. Prove behavior offline, then use a small live gate

Offline acceptance:

- The saved failing stream triggers at the expected chunk; all 233 normal
  traces retain their accepted decisions and incur zero guard hits.
- Old-to-new argument conversion round-trips every known solver action.
  Add conjunctions, disjunctions, quotes, Unicode, code fences, multiple
  calls, optional defaults and zero-tool schemas.
- Fault fixtures cover interruption before/during output, terminal/usage
  order changes, intermediate counters, duplicate terminal events, foreign
  IDs, counter regression, silence, oversized chunks, process death and
  late completion. Assert one admission, at most one interrupt, bounded
  cleanup, no partial dispatch, and no fabricated usage.
- Replay includes controlled stops, preserves all charged late work and
  never calls the provider. Historical replays remain unchanged.
- Run scoped Ladon tests, pinned typing, Ruff and harness invariants.
  Use permitted Rocq parity checks for argument conversion; keep closed
  datasets out of aggregate targets. Report existing unrelated typing
  failures separately.

Run 32 registered read-only readiness checks on the frozen transport, using
per-request processes. Require all checks to pass and preserve the source
and runtime identities. Then register at most **12 diagnostic turns**,
stopping on the first unresolved receipt or infrastructure fault:

1. Two short normal-completion checks, one per model role.
2. Two intentional-interruption checks, one per role, covering interruption
   before visible output and during output. Require the interruption path
   to be exercised; a completion that wins the race does not pass that check.
3. Four fixed permitted payloads under both old and typed envelopes, with
   the same new containment policy: eight turns. Include the failed context,
   nested escaping, a proof response and a batch of tool calls. Freeze the
   payloads and order before launch. These are fresh diagnostic comparisons,
   not replacement outcomes for the old study.

Apply a $2 normalized diagnostic stopping allowance as well as the turn
ceiling; a final admitted turn can overshoot. Neither is a hard cash cap.
Keep diagnostic calls outside research-productivity denominators and include
their usage in total preparation cost.

The typed envelope must satisfy all four new-format fixtures. Every live
turn must have a complete, correctly bound receipt. Interrupted checks
must establish authoritative full usage, not merely a positive counter or
an interrupt acknowledgement. If the interface cannot establish finality,
the cancellation-accounting gate fails even if the visible task stops.
These checks establish compatibility and exercised mechanisms, not a
statistically demonstrated reliability gain.

**Contingency:** retain a correct emergency-stop guard if interruption
receipts are unavailable, but stop further live expansion. The next decision
would concern a supported completion limit/receipt facility or an explicitly
authorized API comparison. Raising deadlines, estimating token counts,
changing ephemeral storage, or signing in again does not resolve that gap.
No automatic API fallback is included in this plan.

### 5. Qualify once, inside the renewed study

After the diagnostic gate passes, recheck the recorded source/runtime hashes
without repeating the smoke. Integrate its result with the study runner:
the current `prepare`
expects the old lifecycle-comparison result and cannot simply consume the
new qualification command's saved outcome.

Register the study's twelve qualification cells once: the same six permitted
training theorems, two draws, 32 decisions/$0.10 normalized stop/600 seconds
per cell. Require **12 complete, accounted, exactly replayable attempts**
and **six independently verified easy proofs** within the stopping allowance.
Hard cases may end unsolved under registered budget/control limits with
known usage. Unknown usage, missing cells or replay divergence fail the gate.

This qualification belongs to the renewed study; do not buy another identical
qualification before the research stage. Any source change after freezing
invalidates prospective continuation under that identity.

### 6. Continue the original AutoResearch purpose

On qualification success, continue under the same frozen study and shared
allowance without another permission checkpoint:

- Eight new proposals: two each for #127, #109, #143 and #146. Reuse saved
  #64 and #79 after their mechanism checks; failed proposals consume their
  opportunity. Deduplicate identical patches without removing opportunities
  from the productivity denominator.
- Training: the existing 12-problem panel, two draws, one shared control
  plus at most ten candidates: **at most 264 attempts**.
- Development evaluation: 40 validationX problems, two draws, control plus
  at most two finalists from different hints: **at most 240 attempts**.

Including qualification, that is **516 solver attempts**, at most 16,512
solver turns and eight research turns. With the twelve diagnostic turns,
the proposed new total ceiling is **16,532 host-admitted turns**. Conditional
stages are ceilings, not spending targets. A shared authorization ledger
must enforce the diagnostic allocation too; separate directories cannot
refill allowances. All previous studies remain closed. This plan itself
does not launch or authorize its proposed future calls.

Apply the original practical rules unchanged: at least 10% lower cost
without pooled coverage loss; or at least 20% lower cost with at most 5 pp
coverage loss and at least 10% lower cost per solve; or more solves at at
most 110% of control cost. #64 retains its independent parity/runtime gate.
Use paired theorem clusters, 90% intervals and alpha 0.10, with Holm
adjustment across finalists. Keep practical eligibility separate from
statistical support. No automatic default promotion.

## Keep, rework or discard

| Component | Keep when | Rework / reject when |
|---|---|---|
| Typed action schema | Semantic parity, supported schema and all new-format live fixtures pass | Defaults change, tools broaden, valid actions fail or the login schema is unsupported |
| Stream guard | Saved runaway caught early, completed corpus unchanged, runtime/buffering bounded | False interruptions or blocking cleanup; missing usage still blocks live expansion |
| Settlement/recovery | Correct IDs and complete authoritative usage; late events charged; exact stop replay | Partial or foreign counters accepted, admitted work retried, or late output gets proof credit |
| Study continuation | Full qualification gate passes on the frozen implementation | Missing receipt/cell, unexercised required mechanism or replay failure |
| Research candidate | Complete paired evaluation satisfies a practical route; retain for review | Incorrect implementation is discarded; incomplete or uncertain effects remain inconclusive |

## Thesis interpretation

Report readiness, output validity, guarded stops, receipt completeness and
replay separately. This incident passed readiness but failed accounting.
Report synthetic faults and the selected historical corpus separately from
fresh live measurements. Historical/new format comparisons are diagnostic;
they do not prove a population-wide reliability gain.

For the eventual research study, preserve proposal-to-mechanism-to-finalist
counts, qualified coverage, all-attempt cost, cost per solve, latency and
discovery overhead. The abandoned studies remain preparation cost and
failure evidence, including their unknown lower bounds. validationX is
exposed development data; testX and the protected challenge remain closed.

The detailed machine-readable measurements are in [analysis.json](analysis.json).
The per-turn measurements are in [turns.csv](turns.csv). All **4,989** files
in the seven existing campaign manifests match their recorded hashes, and
all 170 current production source files match the latest registration.
The original closed result is in the
[readiness-repair report](../readiness-repair-20260928/README.md).
