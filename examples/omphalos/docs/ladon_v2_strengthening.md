# Ladon strengthening study — September 28, 2026

The approved study is implemented as `ladon-study-1`, using new
`ladon-v2.2` trials. It stopped during readiness after **157/256 checks**
when `account/read` returned app-server error **-32603**. No lifecycle
qualified, so qualification, the eight research requests, and the solver
comparison remain unrun. New model usage and API charges are both **zero**.
The underlying provider cause is unknown. The stopped registration cannot
be resumed or replaced within this allowance.

The [study report](../report/ladon_v2/strengthening-20260928/README.md)
links the complete evidence and exports. The older
[four-run report](../report/ladon_v2/followup-20260928/README.md) and its
registrations retain their original outcomes, including the unknown bill.

## Implementation and transport decision

- Mechanism gates build ordinary histories using Delphyne's actual
  `interact` loop. A successful proof ends the loop; it never creates a
  subsequent successful-feedback query. Separate stress cases exercise
  large display payloads. Positive and negative controls check every gate.
- The host saves each request intent before readiness, raw worker histories
  and operation events, the native completion, immutable receipts, and
  terminal control events. Candidate telemetry cannot certify a proof or bill.
- The work deadline remains 600 seconds, with a 60-second admission reserve.
  An additional 60 seconds may settle an already admitted response. A late
  response is charged but never reaches the solver or earns proof credit.
  Missing usage stays unknown and blocks further work across the study.
- Exact replay checks requests, responses and worker events, ignoring only
  observed durations. It injects the recorded request/worker budget boundary;
  a late undelivered completion remains accounting evidence. It buys no
  inference and does not replay provider randomness or hidden reasoning.
- The transport supports one app-server process per request or per attempt.
  Both create a fresh ephemeral thread for every decision, retain all
  account/quota/model checks, and route events by thread and turn. Late events
  from retired threads cannot alter the active receipt. A duplicate message
  notification is ignored; malformed final JSON still retains known usage.
- A shared SQLite allowance reserves attempts and requests before the local
  journal writes. A crash between these writes consumes the reservation and
  blocks continuation. Recovery appends evidence-backed accounting corrections
  while preserving the original receipt and censored result. There are no
  inferred zero bills or replacement attempts.

The registered comparison is **ABBAABBA**, eight blocks of 32 read-only
readiness checks: 128 per lifecycle. Each check permits two 30-second
initialization/readiness attempts, with a fresh process after a timeout.
Other errors stop the schedule; admitted inference is never retried.

Reuse is eligible only after the entire schedule, with zero exhausted
checks, and at least one practical benefit: fewer exhaustions, at least half
as many first timeouts, or at least 20% lower p95 with no more first timeouts.
Otherwise use the safe per-request variant; neither safe means stop. The
selected lifecycle must subsequently pass live qualification.

| Lifecycle | Checks | First timeouts | Exhausted | Other errors | p95 seconds |
|---|---:|---:|---:|---:|---:|
| Per request | 93 | 3 | 0 | 1 | 10.623 |
| Per attempt | 64 | 3 | 0 | 0 | 5.636 |

All six timeouts recovered on the permitted retry. These unequal partial
samples cannot establish a benefit. The last check was block 4, cycle 28
(zero-based). Its failure is distinct from the earlier quota-read timeouts.
The exact source used for these checks is archived under
`login-diagnostics/source/`; the final study also hashes the later offline
repairs. Those repairs were not tested by another live readiness experiment.
After the stopped registration was sealed, offline review also tightened
#64 selection: a failed microbenchmark parity check excludes it from every
economic route. Its regression test and the before/after source identities
are archived under `offline-amendments/64-parity/`. The sealed registration
remains unchanged; the amended controller has no live qualification.

## Registered research design

Both roles use ChatGPT login: solver `gpt-5.6-luna`/medium, researcher
`gpt-6-astra`/high. No API fallback. A solver attempt has at most 32 decisions
and a $0.10 normalized stopping allowance; final-call overshoot is charged.
Qualified coverage uses that cutoff. The subscription normalization is not
a cash invoice or a model of account quota consumption.

| Stage | Fixed design | Ceiling |
|---|---|---:|
| Qualification | Three easy and three harder permitted training problems, two draws | 12 attempts |
| Research | Two single-call proposals each for #127, #109, #143, #146 | 8 requests |
| Training | Existing 12-problem panel, two draws, control plus up to ten candidates | 264 attempts |
| Development evaluation | All 40 validationX problems, two draws, control plus at most two finalists | 240 attempts |
| Total | Conditional stages remain closed until their gates pass | **516 solver attempts; 16,520 requests** |

The request ceiling is 516 × 32 solver requests plus eight researcher
requests. Saved #64 and the valid #79 proposal from follow-up 4 are reused
without regeneration. Their historical preparation costs are shown once,
separately from new usage. All six easy qualification cells must have a
qualified kernel-certified proof. All twelve cells must finish with known
usage and pass exact replay. A budget-exhausted hard case can qualify as a
complete unsolved result.

The fresh tasks have explicit contracts, frozen in `study.json`:

| Hint | Intervention | Primary endpoint |
|---|---|---|
| #127 | Disable advertised tools after six consecutive tool-only decisions and on the last available decision; count decisions, reset on a non-tool answer | Qualified coverage |
| #109 | Omit oldest complete rendered history rounds above 24,000 canonical JSON characters; preserve the two latest complete rounds and current round, even if they alone exceed the target | All-attempt inference cost |
| #143 | Bound each rendered failed/incomplete feedback to 16,000 characters, retaining diagnostic anchors and the hash of complete original feedback | All-attempt inference cost |
| #146 | Extract the last complete nonempty coq/rocq/untyped proof fence; ignore other languages and incomplete tails | Qualified coverage |
| Saved #79 | Delay unchanged pitfalls guidance until a failed/incomplete proof, then keep it | All-attempt inference cost |
| Saved #64 | Reuse the completed single-goal automation state while retaining final verification | Prover verification time |

Raw history and feedback remain complete; only rendering may be reduced.
Proposals receive source/interface context, one request, and bounded exact
edits. There is no manual repair or replacement of a rejected proposal.
Exact duplicate resulting patches share a solver arm, while both proposal
opportunities remain in the productivity denominator.

Every panel uses a shared contemporaneous control, alternating competition
and Mathd cases and rotating arm order. Known deterministic candidate failures
consume their cells and remain in the denominator. Host faults, unresolved
usage, or administrative interruption stop the study and prevent a complete
comparison. No candidate is automatically installed as the default.

## Selection, uncertainty and dispositions

A complete panel qualifies through any applicable practical route:

1. At least **10% less cost**, with no decrease in pooled qualified solves.
2. At least **20% less cost**, at most **5 percentage points** less coverage,
   and at least **10% lower cost per qualified solve**. This permits at most
   four lost solves out of 80 evaluation attempts, or one out of 24 training
   attempts. It is an observed trade-off, not a noninferiority claim.
3. More qualified solves at no more than **110%** of control cost.
4. For #64, at least **10% less prover verification time**, exact offline
   feedback/proof parity with measured removal of tactic work, no pooled
   coverage decrease, and no more than **105%** of control inference cost.

Choose at most two finalists from different hints. Rank eligible arms by
cost per qualified solve, then coverage, then fixed candidate ID. If the
control has zero qualified solves, rank by coverage and make no relative
cost-per-solve claim. Missing timing or an interrupted prover operation
cannot support the timing route.

Keep practical qualifiers **for review**; discard implementations that are
incorrect or convincingly harmful; retain the rest as **inconclusive**.
An incomplete panel cannot establish improvement or harm. Failed practical
thresholds alone do not establish that an idea is useless. Patches and
evidence survive every disposition.

Statistical support uses two-sided alpha **0.10**, with paired theorem
clusters and descriptive **90% intervals**; both draws move together.
Proof-method families provide a sensitivity analysis. Apply Holm correction
across the at-most-two finalists' preregistered primary tests. Report effect
direction, practical eligibility and statistical support separately.
Repeated provider draws are not additional independent theorems, and the
backend does not promise shared random seeds across arms.

The #64 offline benchmark uses every distinct original-source/proof pair
submitted during the four follow-ups' qualification traces. It fixes five
AB/BA paired repeats, cold and warm Rocq, with whole-check memoization off.
It records actual tactic executions, timing, full feedback, completed proofs
and independent compiler/kernel certificates. This small corpus tests the
mechanism and correctness; the live paired panels test solver usefulness.
The registered benchmark was not opened after this study's readiness stop.

## Thesis evaluation system

Present three linked questions, each with its own denominator:

- **Execution reliability:** every registered cell and admitted request;
  known receipts, expected budget stops, faults, certified proofs and replays.
  Report synthetic fault tests separately from live readiness/solver evidence.
- **Research productivity:** eight registered opportunities, issued proposals,
  valid mechanisms, distinct patches, finalists, and practically useful
  evaluated implementations. Report saved candidates separately. There are
  four curated hint groups and dependent sibling proposals.
- **Solver effect and discovery cost:** complete paired coverage, all-attempt
  cost, tokens/cache share, cost per qualified solve, verification work,
  latency, uncertainty, and total proposal/qualification/selection overhead.
  Break-even estimates require a positive measured future saving and state
  their assumptions. They do not erase a coverage trade-off.

`summarize-study` exports immutable JSON/Markdown, cells, requests,
opportunities and readiness CSVs; standalone PDF/SVG/PNG readiness and
consumption figures; and paired cost/coverage and effect figures when a
complete comparison exists. Unknown totals are lower bounds, and unopened
conditional panels are not represented as observed zero-cost cells.

The current result supports an engineering finding: read-only provider
readiness still prevents the registered optimization study from starting.
It supplies no estimate of candidate effectiveness. validationX is already
exposed development data; testX and the protected challenge remain closed.
This design does not establish unseen generalization, a population-wide
AutoResearch success rate, or a causal advantage over another framework.

## Shared commands

From either Claude Code or Codex, in the configured Omphalos environment:

```sh
python -m ladon.v2 diagnose-login CAMPAIGN
python -m ladon.v2 prepare-study CAMPAIGN
python -m ladon.v2 run-study CAMPAIGN --through validation
python -m ladon.v2 summarize-study CAMPAIGN --output report/ladon_v2/CAMPAIGN
```

`run-study` defaults to qualification if `--through` is omitted. Restarting
a closed campaign returns its stop record without dispatching inference.
These commands implement the finite protocol; a new directory does not
itself authorize another study. `make ladon-test` runs the scoped tests with
the development-only access guard installed before imports.
