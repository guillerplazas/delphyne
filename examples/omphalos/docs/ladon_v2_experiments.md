# Ladon experiments and thesis presentation

The current [continuation amendment](ladon_research_continuation.md) preserves
the failed cancellation diagnostic, reuses passing readiness evidence and
continues the original research schedule after four typed compatibility
checks. The [thesis evaluation framework](ladon_thesis_evaluation.md) separates
controller reliability, proposal productivity and candidate cost/coverage.
The [live report](../report/ladon_v2/research-continuation-20260928/README.md)
tracks its outcome. Historical gates and verdicts below are unchanged.

The subsequent approved strengthening study is described in
[`ladon_v2_strengthening.md`](ladon_v2_strengthening.md): repaired execution
and replay, an ABBAABBA readiness comparison, eight proposal opportunities,
shared controls, up to two finalists and explicit cost/coverage trade-offs.
Its first execution stopped at readiness after 157/256 checks, with no model
inference. The earlier protocols and outcomes below remain historical.

The four September 28 follow-up opportunities are finished. Their
[report](../report/ladon_v2/followup-20260928/README.md) records 24 qualification
proofs/replays, four proposals, three incomplete training panels, and no
validation. New usage is at least $1.76291280 with one unknown receipt.
The protocol below is preserved; its four-run allowance is fully consumed.

## Four-run follow-up — authorized September 28, 2026

After the first stopped pilot's consumption report, Guille authorized four
additional runs. Each uses the same fixed hint pair (reused #64 and one fresh
#79 proposal), solver/research models, login backend, panels, limits and
selection rule. The total ceiling is **952 new benchmark attempts and four
fresh research requests**. Rejected proposals and failed campaigns consume
their opportunities; there are no replacement cells or fifth campaign.
Operational fixes may be made between runs, with each next source snapshot
registered before inference. Log those version differences alongside outcomes.

The stopped first pilot is a separate engineering episode. The four follow-up
results form a fixed development cohort, with all outcomes reported. Repeated
hint proposals and reused theorem panels are dependent: do not describe this
as a random sample of research tasks or multiply the theorem sample size by
four. Report each complete solver comparison and its uncertainty separately;
show fresh proposal yield and cumulative consumption across all four. The
one original #64 research cost is historical preparation shared by the cohort,
not four new charges. No API fallback or automatic default promotion.

Batch manifest: `experiments/campaigns/ladon_v2/followup-20260928/authorization.json`.
The original pilot's stop record and source snapshots remain unchanged.

### Operational amendment before follow-up 3

Run 2 admitted its 29th training request with about five seconds remaining
and timed out without a final token receipt. It remains incomplete, with
that usage unknown. Runs 3 and 4 use fresh registrations which reserve 60
seconds before another request, checked again after app-server startup.
The reserve is an admission heuristic, not a worst-case latency guarantee.
Expected time exhaustion with all admitted receipts known counts as a
terminal unsolved attempt. Provider timeouts or unknown receipts still stop
the trial, and administrative interruptions remain censored. Keep the
600-second, 32-decision and $0.10 normalized limits unchanged for both arms.
Budget-stopped decisions are retained, but full replay of that termination
is not implemented; qualification requires full replay and cannot accept it.

This changes the operational protocol prospectively; it cannot turn Run 2
into a complete observation. Each new trial has its own matched control.
Run 2 is permanently closed, and the cohort cost remains a lower bound
unless authoritative usage is recovered. No unresolved request is retried.
This follows Delphyne's distinction between admitting a computation and
recording its actual resource use; an accurate reservation bound is needed
for a hard resource guarantee ([Delphyne paper, section 2.2.1](https://arxiv.org/pdf/2502.05310)).

### Operational amendment before follow-up 4

Run 3 passed qualification and both candidate gates, then its first control
was censored when the read-only quota lookup stalled before a fourth model
request. All 13 requests are accounted for ($0.41693052 normalized); there
is no new unknown receipt. Run 4 limits each initialization/readiness
attempt to 30 seconds, allowing at most two attempts within the same
cell clock. Only timeout before inference admission permits this retry.
Quota rejection or model/auth mismatch halts; a timed-out admitted request
is never repeated. The 60-second admission reserve and all solver budgets
remain unchanged. Preserve Run 3 as an incomplete opportunity, and record
the new policy and source hashes before the fourth run's inference.

## Authorized first optimization pilot — 2026-09-28

Run exactly one login-only campaign before deciding on more. Reuse the
sealed #64 single-goal automation proposal and request one fresh #79 delayed
guidance proposal. New usage is bounded by one researcher request and the
238-attempt protocol below. Each registered cell has one attempt. A missing
receipt, integrity failure or incomplete panel stops the run; a failure is
not replaced. Fixes requiring changed frozen sources need a newly authorized
registration. Neither an early stop nor an unfavorable result replenishes
the allowance. Keep testX and protected challenge data closed.

The source checkpoint is `8349f949`; the new pilot additionally freezes
client compatibility, candidate reuse and reporting changes by full source
and runtime hashes. Codex and Claude Code use the same `python -m ladon.v2`
commands. The exact live identity belongs in its registration, not this
editable methodology text.

### Endpoints and units

The primary economic endpoint is the **finalist/control ratio of total
all-attempt normalized inference cost on validationX**. Report the paired
qualified-coverage difference alongside it. A practical cost win requires
at least 10% lower cost and no observed decrease in pooled qualified solves.
That observed constraint is not a statistical equivalence or noninferiority
claim. Increased coverage at no more than 110% of control cost is a secondary
practical outcome. Candidate selection remains the fixed training rule below;
statistical significance is not required to purchase the one validation panel.

Each arm has 80 validation attempts: 40 theorems and two repeated draws.
The coverage denominator is all 80 attempts, with independent kernel-checked
success at the $0.10 cutoff. Repeated draws do not make 80 independent
theorems, and this rate is not pass@2. Theorem blocks define paired tests and
descriptive 90% bootstrap intervals, with proof-method-family sensitivity.
Use two-sided alpha=.10 for the primary endpoint; secondary p-values are
exploratory. Do not extend sampling to obtain a smaller p-value.

Reliability is measured by completed/expected cells, proof certificates,
exact decision replay, explicit unknown usage and categorized failures.
Synthetic fault tests cover theorem substitution, admissions, shared evars,
stale states, unavailable goals, timeouts, final-Qed rejection, quota stops
and duplicate dispatch. These tests support specific engineering properties;
their pass rate does not estimate failures under arbitrary adversarial code.

Research productivity uses **one fresh proposal opportunity** as its
denominator. Record retention, correctness gates, selection and validation
outcome. Show reused #64 separately, including its original request and cost;
it is not a new successful proposal. One campaign and one fresh proposal
cannot establish a stable discovery success rate or a comparison with human
researchers. Additional independent campaigns require the next authorization.

Mechanism validity is separate from syntax and proof soundness. For #79,
render the unchanged guidance against real `FeedbackMessage` histories:
initial, tool-only, parse feedback, failed proof, incomplete proof, both
rejection cases followed by another tool turn, and failure followed by parse
feedback. Successful verification returns the proof and has no next query;
it must not be simulated as a successful `FeedbackMessage` eligibility case.
Require omission before rejection and exact restoration afterward; compare
the rest of the rendered prompt too. Run this gate before registering a
training panel. The first pilot exposed this missing check after training
had begun; its original passing synthetic gate remains historical evidence.

### Resource accounting and thesis outputs

The study summary reports new researcher and solver resources separately by
phase: native input/cached-input/output counts, dated API-equivalent cost,
request and stage time, qualified coverage and cost per qualified solve.
All failed attempts contribute their known costs. Unknown bills remain null,
with a separate recorded lower bound. Reasoning is a subset of output and is
never added a second time. Report historical preparation cost separately;
any future amortization calculation needs a positive measured serving saving
and a stated deployment volume.

Subscription quota snapshots include the metered window and reset time.
They describe account-wide observations, not marginal cash charges or an
exact measure attributable to Ladon. A reset or concurrent account use must
not be interpreted as negative pilot consumption. Model-requested tool counts
are descriptive; they are not a trusted count of executed Rocq commands.
For #64, the synthetic control/candidate traces additionally establish whether
the intended duplicate closer call was removed while final verification stayed.

`summarize CAMPAIGN --output DIRECTORY` exports a hashed JSON/Markdown report,
complete registered-cell CSV, resource CSV, phase consumption figure,
cost/coverage scatter and paired-effect plot with descriptive intervals when
a complete comparison exists. Link these to proposal provenance, source/runtime
identities, journals, certificates and replay evidence in the thesis appendix.
Keep training selection, exposed validation evidence and engineering tests
distinct in the written conclusions. No untouched-data generalization claim
or Delphyne-versus-monolithic causal claim follows from this pilot.

## Research claim

The thesis contribution is an executable boundary between model-proposed
changes and trusted experimental decisions: Delphyne keeps proof-search
control, the host controls resources, and independent Rocq checks determine
success. Test whether this boundary supports useful, economical autonomous
improvement. Do not treat implementing the loop, passing smoke tests, or
finding the best training candidate as evidence of improved generalization.

Present three layers separately:

1. **Engineering validity:** original-statement verification, isolation,
   bounded admission, complete accounting, exact decision replay and recovery.
2. **Research productivity:** proposals produced, valid candidates, useful
   candidates per research request and total resource use, including failures.
3. **Solver effect:** qualified coverage, all-attempt cost, latency and their
   uncertainty on a frozen development evaluation panel.

## Architecture figure

```mermaid
flowchart LR
    H[Hint and bounded hypothesis] --> R[Research model: login or API]
    R --> P[Host validates exact edits]
    P --> S[Sealed candidate repository]
    S --> G[Synthetic correctness gates]
    G --> D[Sandboxed Delphyne strategy]
    D --> B[Trusted admission and inference broker]
    B --> M[Solver model: matched backend]
    M --> B
    B --> D
    D --> K[Original-source compiler and kernel check]
    B --> J[Transactional receipts and traces]
    K --> E[Complete paired evaluation]
    J --> E
    E --> A[Retained patch and review report]
    A --> U[Human default-promotion decision]
```

Mark the researcher and strategy boxes as untrusted proposal/execution
surfaces. The broker, registered panel, independent verifier and evaluator
belong to the trusted host. Show credentials and quota checks attached only
to the broker. This makes Delphyne's control contribution concrete.

## Implemented bounded pilot

The CLI writes `study.json` before inference, then registers each complete
stage before running it. No additional draws are purchased to rescue a
weak p-value. No failed or interrupted measurement is replaced.

| Stage | Panel | Maximum benchmark attempts | Purpose |
|---|---|---:|---|
| Qualification | Three permitted training theorems, two replicates, control | 6 | Demonstrate live login decisions, real tools/proofs, receipts and unpaid exact replay. |
| Research | Two fixed hint slots, one structured proposal per slot | 0 | Retain bounded patches and falsifiable mechanisms. Count research usage separately. |
| Training | Fixed 12 training theorems × two replicates × control plus two candidates | 72 | Select at most one candidate under the registered practical rule. |
| Validation | All 40 reused validationX theorems × two replicates × control plus finalist | 160 | One frozen development comparison. |
| Total | Stopping early is permitted | **238** | A ceiling, not a target. |

The training panel is fixed by a published hash key in `pilot_train()`, with
six competition and six Mathd cases, independently of outcomes. Arm order
rotates by theorem and replicate to reduce chronology confounding. There is
one attempt per registered cell, at most 32 model decisions, a 600-second
cell deadline and a $0.10 normalized stopping allowance. Final-response
overshoot is recorded; the evaluation's coverage cutoff is explicit.

Use hint #64 only for a well-defined automation-work hypothesis after the
correctness repair. Hint #79 is a concrete prompt-delivery alternative.
Hint #80 is primarily an offline-analysis task and should not automatically
consume a paid optimization slot. The initial implementation qualification
registered slots 64/80; only the #64 research transport example was run.
Its old registration is preserved. Choose the pair explicitly when preparing
the actual optimization pilot; do not edit a registered study in place.

Selection accepts a candidate with at least 10% lower total cost and no
lost qualified solves, or improved coverage at no more than 110% of control
cost. Eligible candidates are ranked by extra solves, then total cost, then
fixed arm name. These are exploratory purchase/review rules, not automatic
default-promotion criteria or confirmatory significance requirements.
All patches survive selection, including invalid and inconclusive ones.

## Measurement and inference

Report every expected cell, including unsuccessful, crashed and censored
ones. Missing usage is not zero. A panel with missing, unresolved or censored
cells is incomplete and receives no improvement verdict. Separately report
any lower bound on recorded cost and outstanding liability.

For complete paired panels, the primary sampling unit is the **theorem**.
Swap both replicates together in paired sign-flip tests and resample theorem
blocks for descriptive 90% confidence intervals. Replicate numbers index
repeated provider draws; neither login nor the API adapter promises common
random seeds. Use alpha=.10 for v2 exploratory comparisons. Preserve legacy
.05 labels unchanged. Broad proof-method families supply a more conservative
sensitivity analysis; do not describe every family as literal duplicates.

Report at least:

- Qualified solves and attempt denominators, plus successes before the
  registered cost cutoff if a separate overshoot analysis is useful.
- Total tokens, cached input, reasoning/output, all-attempt cost and cost per
  qualified solve. Include failures rather than conditioning on joint solves.
- Paired coverage difference and cost ratio with clustered intervals and
  p-values; practical signal and statistical support in separate fields.
- Parent wall time, tool/Rocq work where instrumented, infrastructure failures,
  unknown receipts, proof-check failures, replay mismatches and quota stops.
- Researcher, evaluation and serving resource use separately; preparation
  amortization only after estimating a positive per-solve saving.

Login tariffs define API-equivalent compute. They are not subscription cash
charges, and quota cannot be assumed linear in those tokens. Native Codex
instructions and caching also make login/API efficiency comparisons partly
backend comparisons. Fresh matched controls are mandatory; archived API
baselines cannot substitute for a login control. Freeze dated rates, client,
adapter, model/effort, source, expected cells, standard-axiom policy and runtime
identity before each trial. Preserve raw receipts so normalization is auditable.

ValidationX has been used repeatedly during development. Describe the pilot
as an exposed development comparison, not an untouched test. testX and ACE
challenge remain closed, including mixed reports and statement reads. A
future generalization study would require separate authorization and an
actually unexposed evaluation design.

## Evaluation system for the thesis

The unit under study is this AutoResearch pipeline. A researcher-method
comparison is outside the present design. The first pilot supports an
engineering case study; the number of later campaigns is decided after
reviewing its consumption. Register their number and hints before launch,
including a stopping rule and all unsuccessful opportunities.

| Research question | Measurement | Denominator and evidence |
|---|---|---|
| Does execution preserve its contracts? | Completed cells, kernel certificates, exact replays, known usage, stops and recovery outcomes | Every registered cell and admitted request; receipts and journals. Synthetic injected faults have their own fixed case list. |
| Does research produce a valid intervention? | Retained patches, syntax/soundness gate passes, mechanism gate passes | Every fresh proposal opportunity, including malformed and rejected proposals. Reuse is a separate category. |
| Does a valid proposal help the solver? | All-attempt cost ratio, qualified coverage difference, cost per qualified solve, latency | A complete fresh matched control/candidate panel, with theorem-clustered uncertainty. Training chooses; validation evaluates. |
| What does obtaining the improvement cost? | Research, qualification, selection and validation resources, failed work included | Entire campaign, with historical preparation separate and unknown liability explicit. |

Record candidate-level outcomes as a funnel: requested → retained → gates
passed → selected → validation completed → practically useful. Keep the
reason for each rejection. A retained patch is not yet a valid intervention;
a valid intervention is not necessarily useful. Report stage counts with
their denominators, rather than collapsing everything into a KEEP rate.

Campaigns sharing a starting artifact, hints or adaptive descendants are
dependent. Do not pool their theorem replicates into an apparent sample of
independent discoveries. For a small thesis cohort, use a per-campaign table
and cumulative cost versus best validated result; describe proposal yields
as observed counts. Any later population success-rate claim needs an explicit
hint-sampling design and an uncertainty analysis at that sampling unit.

The primary paired endpoint and 90% intervals above assess each complete
solver panel. They cannot rescue an incomplete panel, establish unseen
generalization on reused validationX, or measure the causal value of Delphyne
against another programming framework. Keep those limits in the conclusion.

Useful bounded ablations, when separately budgeted:

| Question | Comparison | Interpretation |
|---|---|---|
| Does evidence improve proposals? | Same proposal budget with vs without allowed prior training feedback | Research productivity, not solver-model strength. |
| Does #64 save work safely? | Original vs single-goal state reuse, matched ToolLimits | Tactic calls and latency; shared-evar, timeout and stale-state regressions first. |
| Is guidance delivery economical? | Fixed full guidance vs registered delayed guidance | Saved input versus new errors and extra turns; count all attempts. |
| Does the backend change the result? | Separately qualified login and API, fresh controls in each | Backend-by-treatment interaction; never pooled as exchangeable cells. |
| Are the safeguards necessary? | Synthetic injected faults, no benchmark spending | Detection of wrong theorem, modified evaluator, missing usage, duplicates and partial panels. |

Keep safety ablations synthetic: never disable isolation or kernel checking
on live candidate code. Do not turn the larger study into an indefinite
search until a favorable candidate appears.

### First pilot outcome

The September 28 campaign stopped after 6/6 qualification proofs and exact
replays, one fresh research proposal, and one censored training control cell.
The #79 proposal used `Error` where the runtime supplies `FeedbackMessage`,
so it permanently omitted guidance instead of delaying it. Its generic
correctness gate passed; a later mechanism audit failed. No candidate
benchmark or validation attempt ran. This is a pipeline defect and an invalid
proposal outcome, with no solver-effect estimate. The offline repair adds
framework context and a pre-benchmark mechanism gate; it does not revise the
saved proposal or complete its interrupted panel.

New recorded usage was $0.46609328 API-equivalent, with zero API charges and
no unknown receipts. The [pilot report](../report/ladon_v2/pilot-login-20260928/README.md)
contains the complete cell and consumption exports. Further live work needs
the next run decision and a new source registration.

## Thesis artifacts

Use the architecture figure above, a threat/response table from the audit,
the exact expected-cell table, a candidate lineage graph, and a cumulative
resource-versus-best-validated-result plot. A paired cost/coverage scatter
with uncertainty shows trade-offs better than a single KEEP count. Include
negative and invalid proposals and show research overhead on the same scale.

The reproducibility appendix should link registrations, source and runtime
identities, patches, action traces, receipts, replay checks, named-theorem
kernel certificates, complete-panel reports and the hint reassessment table.
State which checks were run and any environmental failures. The current
engineering evidence belongs in [`ladon_v2_validation.md`](ladon_v2_validation.md);
it does not constitute a measured optimization improvement.
