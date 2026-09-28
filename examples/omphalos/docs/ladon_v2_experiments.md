# Ladon experiments and thesis presentation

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

## Larger thesis study, proposed rather than launched

After the engineering pilot, preregister **six paired research campaigns**,
each with three candidate opportunities per research method. Compare the
Ladon researcher with a matched fixed proposal queue or a human-specified
queue. Hold solver backend/model, editable surface, research allowance,
evaluation allowance, panels and retention rules constant. Pair campaigns
by starting snapshot and curriculum; randomize/interleave method order.

Three candidate opportunities in one campaign are adaptive descendants,
not three independent studies. The research-campaign pair is the primary
unit for comparing research methods. Report best *validated* improvement
versus cumulative total resources, valid/useful proposal yield and failures.
With only six campaign pairs, emphasize estimates and exact uncertainty;
power is limited. Preregister one primary economic endpoint and coverage
constraint, and keep other endpoints exploratory or adjust multiplicity.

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
