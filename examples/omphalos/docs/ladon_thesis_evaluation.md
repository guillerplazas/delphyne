# Evaluating Ladon in the thesis

Evaluate four questions separately: reliable execution, time to usable
evidence, research productivity and solver performance.

| Question | Unit and denominator | Main evidence | Decision |
|---|---|---|---|
| Does the controller enforce the intended experiment? | Every registered readiness check, admitted request and theorem attempt, including failures | Dispatch/receipt identities, consumed admissions, bounded fault tests, independently checked proofs, exact replay | Keep operational repairs when their mechanism is exercised and ordinary behavior is preserved; disclose unsupported cases |
| How quickly does it produce usable evidence? | Complete matched pairs and complete candidate screens per registered live window | Pairs per wall-clock hour; time from research admission to a complete screen; qualification and repair time | Keep a scheduler change only after its correctness and registered throughput gates pass; measure elapsed time separately from accumulated worker time |
| Does the research loop produce useful changes? | All eight registered proposal opportunities, grouped by four tasks | Valid proposal → correct implementation → mechanism exercised → benchmarked → finalist → useful validation result | Report every transition and rejection; do not count an unissued proposal as a model failure |
| Do selected changes improve proof search economics? | Complete paired theorem–replicate cells, with the same contemporary control | Qualified coverage, all-attempt normalized cost, cost per qualified solve, prover time where applicable | Apply the frozen practical rules, then report statistical support separately |

## What this evaluates about Delphyne

Separate the framework contribution from the experiment harness:

| Component | Role in this implementation | Evidence to report |
|---|---|---|
| Delphyne strategy and policy | `prove_theorem_agentic` describes proof search; `solver_policy` combines DFS with one-request prompting | Saved strategy traces and exact decision replay |
| Delphyne resource accounting | `RunStrategyArgs.budget` sets request and normalized-price limits; each host response supplies a `dp.Budget` | Report consumed resources, stopping boundaries and final-request overshoot |
| Ladon host | Reserves campaign opportunities, isolates generated code, checks login readiness, handles cancellation and records receipts | Fault tests, reservation continuity and all terminal failures |
| Independent Rocq verifier | Compiles the proof against the original statement and checks the resulting constant and assumptions | Proof certificates, compiler/kernel identities and rejected candidates |

The paired arms all use Delphyne. Their differences therefore measure the
candidate changes within that framework; they do not establish that Delphyne
outperforms an imperative implementation or another agent framework. The
thesis can support a case study of explicit control, auditability and measured
optimization, while identifying the host machinery needed beyond per-attempt
Delphyne budgets. In particular, missing provider usage is an unresolved
measurement limitation, even when local dispatch limits behave correctly.

## Fixed design and accounting

The [strengthening protocol](ladon_v2_strengthening.md) defines the panels,
eight task opportunities and candidate decision rules. The
[continuation amendment](ladon_research_continuation.md) changes the diagnostic
gate before the research study starts. Describe both chronologically in the
methods section: the initial gate failed, its evidence was preserved, and the
revised gate separates deliberate cancellation from normal-call accounting.
It was an engineering amendment, not a successful replication of the old gate.

Use trainX for candidate development and the registered training screen.
Freeze finalists before their validationX comparisons. ValidationX is reused
development data, so results support development decisions and cannot establish
performance on unseen problems. testX and the protected challenge stay closed.

Keep five distinct quantities in every result table:

1. Registered, attempted, completed and missing cells.
2. Kernel-certified proofs within the normalized $0.10 scoring threshold.
3. Total inference cost across **all** attempts, including unsolved attempts
   and the full request that crosses a stopping threshold.
4. Cost per qualified solve, undefined when there are no qualified solves.
5. Research/qualification/diagnostic preparation overhead, separate from the
   cost of deploying the candidate on the benchmark.

Token-based costs use frozen dated API tariffs to normalize login usage.
They are neither cash charges nor a model of subscription quota consumption.
Report the underlying input, cached-input, output and reasoning-token counts.
An unknown receipt is missing data; it is never zero and never replaced by
an estimate. In-flight requests are pending until settlement, distinct from
terminal unknown receipts.

The resource totals cover instrumented Ladon model requests. External
development/debugging assistant usage, human working time and machine costs
are unmetered. Record external interventions, and keep that accounting scope
explicit when discussing pipeline economics or amortization.

The deliberate cancelled diagnostic has unknown usage. Therefore combined
preparation cost is a lower bound, full-pipeline cost is unknown, and there is
no point estimate for full-pipeline break-even. Complete new benchmark panels
can still support their own paired cost comparisons. Any amortization figure
for only new discovery work must explicitly exclude historical preparation
and be labelled as such.

Timing needs its own definition. The registered live prover-time endpoint
sums host-observed proof-check operations in the worker. It is not total
elapsed time: model generation, readiness checks and the independent final
compiler/kernel audit are outside that endpoint. Report those elapsed-time
components separately when discussing throughput. A smaller prover-time
ratio alone does not establish the same reduction in end-to-end latency.

## Practical decisions

Preserve the registered rules; do not choose a new threshold after seeing an
unfavorable result. A candidate may qualify through these routes:

| Route | Registered requirement |
|---|---|
| Efficiency | At least 10% lower all-attempt cost and no pooled coverage loss |
| Accepted trade-off | At least 20% lower cost, at most five percentage points coverage loss, and at least 10% lower cost per qualified solve |
| Coverage | More qualified solves at no more than 10% extra cost |
| Prover runtime (#64) | Correctness parity, exercised mechanism, at least 10% lower measured prover time, no pooled coverage loss, and at most 5% extra inference cost |

A practical pass means **keep for review**, not automatic default promotion.
A correct candidate that misses these routes may be inconclusive. Discard a
broken implementation, and distinguish that from disproving its research
idea. An observed trade-off and statistically supported improvement are
reported separately. Choose at most two finalists from different task hints,
using the frozen selection rule; do not add samples because significance
is close to the threshold.

## Uncertainty and selection

Pair each candidate with the same control on the same theorem and replicate.
Repeated draws and sibling formulations are not independent problems. Use
the registered theorem clustering and theorem-family sensitivity analysis.
Show 90% confidence intervals for coverage and paired cost effects. Apply
the registered Holm adjustment to the primary tests of at most two validation
finalists, with two-sided alpha 0.10. Preserve the uncertainty when intervals
are wide; a small development panel is not a powered population study.

A useful best-case check explains why this remains exploratory. With five
independent discordant theorem clusters all favoring one arm, a two-sided
exact sign test gives 2/2^5 = 0.0625. It passes an unadjusted 0.10 threshold,
but not the first Holm threshold of 0.05 when there are two finalists. Six
all-favorable clusters give 0.03125. These are significance minima under ideal
discordance, not power calculations or permission to buy more observations.

Proposal yield is descriptive: eight curated opportunities across four tasks
cannot establish a general success probability for AutoResearch. Both sibling
proposals and selected finalists introduce dependence/selection. Keep saved
#64/#79 candidates separate from freshly generated proposals in yield counts,
and show their historical preparation costs separately.

## Suggested results presentation

- **Reliability table:** each historical run, stage reached, observed cause,
  attempts, full/unknown receipts, verified proofs, replays and known cost.
- **Proposal table:** all eight slots, task, mechanism gate, benchmark outcome,
  practical decision and rejection reason. Include unstarted slots.
- **Paired performance table:** control and candidate coverage, total cost,
  cost per qualified solve, paired effects with intervals, adjusted primary
  p-value, and decision. Include the full denominator.
- **Preparation table:** diagnostics, qualification, research, training and
  validation consumption, plus historical preparation and unknown receipts.
- **Cost–coverage plot:** one point per complete arm, with uncertainty where
  available. Label a partial panel as incomplete instead of plotting it as a
  comparable complete arm.

Include an intervention log in the reliability table: the observed failure,
what the external operator changed, whether a generated candidate changed,
which evidence was reused, and whether an accounting decision was required.
These are supervised development episodes. A continuation after an external
repair is not an additional independent run or an uninterrupted autonomous
success. R2 and R3 belong to one logical study for admissions and costs.
The bounded research loop explores four supplied tasks; it does not test
unrestricted autonomous hypothesis discovery.

The canonical data come from immutable registrations, ledgers, native event
streams, proof certificates and replay results. Export with
`python -m ladon.v2 summarize-study CAMPAIGN --output REPORT_DIRECTORY`.
The same command works from both agent harnesses. Retain source/runtime hashes
and the export manifest so every table is traceable to its measured run.

When inspecting model behavior, distinguish the native action, the host's
decoded response and the proof checker. A schema-valid empty action may be
rejected by host semantics, then rendered as nonempty parsing-feedback text.
That text is not a proof submission. Report schema errors, semantically
invalid actions, script parsing errors and failed verification separately.
The first #127 audit illustrates this reporting hazard; its original record
and corrected interpretation are retained in the R3 report.
Likewise, a usable action containing nonempty prose does not establish that
a proof block parsed. The September 30 audit counts nonempty content and
checks proof-block parsing separately for the seven forced submissions.

## Available evidence after the September 28 continuation

The [R2 report](../report/ladon_v2/research-continuation-20260928-r2/README.md)
now supplies twelve completed qualification cells, ten certified proofs and
twelve exact replays. It also contains five completed proposals, one cancelled
proposal with unknown usage, and two unissued opportunities. Corrected
offline gates pass all five completed proposals. Preserve the original
false rejections and report the sandbox/rendering corrections as evaluator
repairs; they are not manual improvements to the generated candidates.

The fixed saved-#64 microbenchmark has 120 measurements with exact parity and
20 fewer tactic executions. Median paired time ratios are 1.00471 cold and
0.98776 warm. This supports the mechanism's correctness on that corpus; it
does not show the targeted 10% runtime reduction or a solver-economics gain.
Repeated timings of six proof inputs on three theorems are not 120 independent
problems. CSV and standalone PDF/SVG/PNG figures are linked from the report.

At the R2 stop, training and validation were unstarted. The subsequently
approved [accounting exception](ladon_research_accounting_amendment.md) does
not make full discovery cost or break-even known.

## Approved continuation after missing research usage

Guille approved the one-request accounting amendment on 2026-09-28. R3
carries the R2 ledger once, preserves the failed sixth proposal in the
eight-opportunity denominator, and issues only the two remaining proposals.
Qualification and fixed offline timing are reused with provenance. The paired
solver comparisons still require complete receipts; full preparation cost
and end-to-end break-even remain unknown. See
[the registered amendment](ladon_research_accounting_amendment.md).

R3 then completed the final two proposals, both with full receipts and passing
parser/correctness checks. The training screen contains nine distinct candidate
patches plus a shared control: 12 theorems × 2 replicates × 10 arms = 240
attempts. Seven valid proposals out of eight original opportunities is a
descriptive yield; solver usefulness awaits the completed paired panels.

### R3's subsequent training interruption

R3 stopped after 53 completed cells and 39 certified proofs, with one
unknown-usage solver attempt and 186 unstarted cells. All 53 completed
trajectories replay exactly. No full-panel economic decision or finalist
is available. The logical study contains 909 admissions, 907 known receipts
and two unknown costs; $6.68525068 is a lower bound, not the full cost.
Keep the already inherited R2 receipts in this total exactly once.

The failed native response repeated closing braces until the work deadline.
Cancellation completed, but final usage was absent. The versioned periodic
guard catches the observed trace earlier and flags none of 903 completed
responses in the inspected corpus. This supports an engineering containment
claim only; it does not show restored accounting, future false-positive
probability or measured economic savings. See the
[investigation](../report/ladon_v2/research-continuation-20260928-r3/INTERRUPTION.md).

This is a useful limit to explain in the thesis: explicit budgets can stop
work without guaranteeing that the inference provider returns the measurements
needed to evaluate cost. The exception for continuing other cells was
[separately approved on September 29](ladon_solver_accounting_amendment.md).
An affected paired economic verdict remains incomplete. Never
remove the failed theorem from both arms to create a smaller successful panel.

### R4 continuation and interpretation

R4 preserves all 909 earlier admissions once and completes only unstarted
registered cells. It adds no research opportunities or replacement draws.
The original candidate edits, cell order, runtime, prices and limits remain
fixed. Its host uses the versioned periodic-output guard. A confirmed native
interruption without authoritative usage closes a consumed cell with missing
cost; uncertain terminal state or unrelated faults still stop the driver.
The offline transfer rehearsal passed all nine candidate gates with provider
calls disabled and reused the 120 existing microbenchmark measurements.

Report three different denominators: registered cells, attempted cells and
cells with complete cost measurements. Report certified proofs separately
from proofs qualified under the registered normalized-cost cutoff. For each
arm, give its operational completion rate, proof coverage, number of unknown
receipts and known cost lower bound. These descriptions retain censored cells
and do not support a paired economic verdict by themselves.

Selection continues to require a complete paired panel. A candidate with an
unknown cost is ineligible because its measurement is incomplete; its idea
has not thereby been disproved. An unknown control cost prevents every
cost comparison using that panel. If validation is reached, a finalist with
an unavailable primary test retains its place in the original Holm family:
use a neutral p=1 slot only for correcting the other tests, and publish its
own p-value as unavailable. No theorem is removed and no cost is imputed.

The host amendment is an intervention after an observed failure. Report
its chronology and the retrospective guard audit; do not interpret later
operability as a randomized estimate of the guard's effect. Final keep,
discard or further-study recommendations still depend on the registered
mechanism, practical value and complete-panel evidence.

## Faster-cycle evidence (September 30)

The separate [bounded-cycle protocol](ladon_cycles.md) adds a measured
throughput comparison and three model-authored implementations. It does
not restart the original study or replace its consumed failures. The
[cycle review](../report/ladon_v2/cycles-20260930/THESIS_REVIEW.md) contains
the results, standalone figures and source-linked audits.

The serial/four-worker qualification consumed 24 attempts, with complete
receipts and exact replay for every attempt. Both profiles solved all six
easy proof checks. Four workers produced 2.258 times the attempts per active
hour and passed the registered twofold gate. This compares two small
stochastic workloads in a counterbalanced order; it is not an estimate of
speedup for identical fixed work. A 45.56-minute startup repair is excluded
from that active scheduler comparison but remains in the live batch time.

All three proposal opportunities and 104 of at most 120 solver attempts
finished in 3 hours 17 minutes 30 seconds. The batch produced 40 complete
matched pairs, or 12.15 per live hour, and all 1,183 usage receipts are known.
Normalized model usage was $4.90435464; API charges were zero. First training
screens took 19.2–24.4 minutes from their research admissions. Initial
engineering, external supervision and later offline verification are outside
these timing and model-usage totals. The unused conditional validation slot
was not spent after its training gate failed.

This batch exposes two evaluation limits that should appear in the thesis:

- **A numerical pass can occur without the intended treatment.** The new
  #109 candidate passed its practical validation rule, but trimmed history
  on zero recorded decisions. The parser candidate also produced identical
  extracted proof bodies on every observed response. Report their fixture
  correctness, live exposure and numerical outcomes separately. Do not
  attribute a cost change to a mechanism that did not activate.
- **Small screens can vary substantially without a solver change.** In a
  retrospective diagnostic, one adjacent pair of unchanged controls would
  pass the practical rule: two more proofs and 29.45% lower cost. Three
  dependent control contrasts cannot estimate a false-positive rate. Their
  role is to illustrate uncertainty, not change the registered results.

The proof-submission candidate activated on seven decisions and obtained a
nonempty parsed proof on all seven. Its validation panel tied at seven of
eight proofs and used 9.34% less inference, narrowly missing the fixed 10%
gate. Preserve it as an exploratory lead. None of the three new primary
hypotheses gained statistical support after the registered Holm correction,
and no solver default changed.

For future registrations, report mechanism exposure before interpreting an
efficacy result. A training-only exposure audit can inform whether a targeted
diagnostic is worthwhile; it cannot authorize new cells, select favorable
validation examples or rewrite a completed gate. Keep the representative
paired comparison and the targeted mechanism diagnostic distinguishable.
Also record whether research directions were supplied or independently
proposed: these three directions were supplied to Ladon, which authored
their implementations.

### Completed original validation (October 1)

The [original continuation](../report/ladon_v2/validation-continuation-20260930/README.md)
finished all 229 remaining opportunities in 4 h 37 min 53 s: 226 completed
and three censored with unknown usage. Including inherited results, there
are 236 completed and four censored attempts in the full 240-cell panel.
Control, historical #109 and saved #64 achieved 42/80, 43/80 and 44/80
qualified proofs. Both candidates have two unknown receipts; their lower
cost bounds cannot establish savings, and their full primary tests remain
unavailable. No failed opportunity was replaced or removed.

Fresh throughput was 48.80 completions per live hour. New parallel requests
averaged 15.35 seconds, so the gain came from overlapping attempts. One
repetition interruption and two confirmed provider-capacity failures were
contained automatically. Their audits verify the bounded settlement and
cooldown behavior, but three observed recoveries cannot establish a precise
reliability rate. Missing provider usage remains unresolved. The original
logical study totals 7,592 admissions, seven unknown receipts and at least
$24.20410716 normalized usage, with inherited costs counted once.

Historical #109 did exercise its mechanism: 39 decisions across 12 of 78
completed attempts omitted history. That differs from the inactive new
#109 implementation and still does not establish efficacy. The
[six-idea catalogue](../report/ladon_v2/cycles-20260930/ideas-reviewed.json)
keeps each patch identity, observed exposure, practical outcome and limits
together. This is the basis for retaining promising ideas without claiming
an improvement that the data cannot support.

Post-run host repairs passed 331 permitted tests and scoped static checks:
consistent history-size encoding, precise report labels, separate host and
worker source manifests, and an opt-in transport that hides the opaque cache
namespace from the model while preserving raw audit records. The transport
option still needs a prospective live qualification. These engineering
checks do not count as additional solver experiments or efficacy evidence.

Final strict replay checked 340 completed trajectories: all 104 cycle
trajectories and 235 of 236 original validation trajectories pass. One
unsolved attempt reproduced different prover-failure feedback (stack
overflow versus connection loss) and remains a failed replay. The
[investigation](../report/ladon_v2/cycles-20260930/replay-investigation/README.md)
preserves the initial audit failure, the instrumented reproduction and the
remaining uncertainty about the prover's process exit. This exposes a
boundary between replaying recorded model decisions and reproducing every
external tool outcome. Report the incomplete reproducibility alongside
independent proof certificates; neither measure substitutes for the other.

## References for the methods chapter

The [bibliography](ladon_evaluation_references.bib) contains three primary
references, verified on September 29, 2026:

- **Framework:** Laurent and Platzer describe the separation of strategies,
  policies and demonstrations underlying Delphyne. Cite this for the
  architecture, then use this study's artifacts for claims about Ladon.
  [Laurent and Platzer, 2025; version 5, 2026](https://arxiv.org/abs/2502.05310v5).
- **Paired inference:** Dror and colleagues discuss choosing tests to match
  evaluation metrics and assumptions, including paired resampling and
  difficulties caused by dependent examples. Our theorem clustering and
  family sensitivity are the study's application of that concern; repeated
  solver draws are not separate independent theorems.
  [Dror et al., 2018, sections 3 and 5](https://aclanthology.org/P18-1128.pdf).
- **Multiple comparisons:** Holm supplies the correction used across the
  selected primary validation tests. This controls multiplicity when the
  underlying individual tests are valid; it cannot repair data reuse,
  unmodelled dependence or biased candidate selection.
  [Holm, 1979, section 2, Theorem 1](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf).

The 0.10 significance level, 90% descriptive intervals, cost/coverage
thresholds and panel sizes are registered choices for this study. Do not
attribute those numerical choices to the papers or change them after
observing results. The intervals remain descriptive, without simultaneous
coverage adjustment; report them alongside the corrected primary p-values.
