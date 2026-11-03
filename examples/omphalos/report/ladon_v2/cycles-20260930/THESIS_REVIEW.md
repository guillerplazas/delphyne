# Ladon: throughput and three bounded research cycles

The batch completed on September 30, 2026 at 19:40 UTC. Four workers passed
the registered qualification at **2.26 times the observed serial throughput**.
All three model-generated implementations passed their correctness and
mechanism fixtures. Two reached conditional validation. No solver change
has an established benefit or has been promoted.

The original validation continuation also finished, on October 1 at
00:18 UTC. All 229 remaining opportunities were consumed: 226 completed
and three ended with unknown usage. Its results belong to a separate
ledger and report:
[original validation](../validation-continuation-20260930/README.md).
There is no live inference left in either schedule.

## What became faster

| Qualification profile | Attempts | Qualified proofs | Requests | Active wall time | Attempts per hour |
|---|---:|---:|---:|---:|---:|
| One worker | 12 | 9 | 137 | 37.70 min | 19.10 |
| Four workers | 12 | 10 | 140 | 16.70 min | 43.13 |

Both profiles passed all six easy-proof checks, complete usage accounting
and twelve exact trajectory replays each. Mean request latency was almost
unchanged: 13.92 versus 14.06 seconds. Overlapping independent attempts
supplies the throughput gain. The trajectories are stochastic and differed
in request count and outcome, so this is an observed operational comparison,
not an identical-workload measurement.

The original training study had run serially. Its 3,830 requests consumed
17.64 aggregate request hours, with unsolved completed attempts averaging
488.9 seconds. That workload and administrative interruptions explain the
long turnaround. It was not waiting for the 90% quota threshold. The latter
means 90% used; the old provider-capacity failure occurred near 21% used.
Account percentages are shared, rounded telemetry and cannot measure Ladon's
own resource consumption.

The new batch took **3 h 17 min 30 s**, including qualification and a
45.56-minute supervised startup repair. Its complete development comparisons
contain **40 matched pairs**, or **12.15 pairs per live hour**. Training
screens became reviewable about **20.0, 24.4 and 19.2 minutes** after their
respective research admissions. These timings answer different questions:
the first includes startup costs; the latter measures individual cycle
turnaround after qualification.

See the [cost and exposure figure](cycle-evaluation.pdf), the
[paired #109 validation plot](cycle1-validation-pairs.pdf),
[scheduler analysis](scheduler-analysis.json), the
[standalone figure](scheduler-qualification.pdf), and
[original timing audit](r4-timing-audit.json). Their scripts record source
hashes and make no model requests.

## What the generated implementations achieved

All values below compare each candidate with its contemporaneous control.
Costs include unsuccessful attempts and use the registered API-equivalent
tariff for subscription usage. These are reused development panels of eight
theorems, with one draw per arm.

| Candidate | Train proofs, candidate/control | Train cost change | Validation proofs, candidate/control | Validation cost change | Registered final screen |
|---|---:|---:|---:|---:|---|
| #109: trim stale rendered history | 7/6 | −24.55% | 7/7 | −12.86% | Keep for review |
| #127: reserve proof submission | 6/5 | −22.41% | 7/7 | −9.34% | Inconclusive |
| #146: parse complete typed blocks | 7/7 | −7.87% | Not run | Not measured | Inconclusive |

The unused sixteen-attempt validation allowance was not spent: #146 missed
its training expansion gate. The batch consumed **104/120 solver attempts,
3/3 research requests and 1,183/3,843 admissions**. All 1,183 receipts are
known, with zero terminal unknowns or pending requests. Normalized usage
totals **$4.90435464**: $3.03593464 for solver requests and $1.86842000 for
research. API charges are zero. The three directions were supplied to Ladon;
the model authored their implementations. This batch does not measure
autonomous invention of new research directions.

### #109: numerical screen passed; the treatment never activated

Across 153 candidate decisions, no history was omitted. The actual maxima
were 17,868 characters in training and 19,762 in validation, below the
24,000-character trigger. The validation cost ratio was 0.871, with a
theorem-clustered 90% interval of 0.625–1.035 and raw cost p=0.344.
Holm-adjusted p=1. In validation, three theorem pairs were cheaper and five
were dearer; the positive median cost difference shows that a few larger
savings drove the aggregate.

Preserve the numerical `keep_for_review` decision, but do not attribute
the saving to trimming. This is direct evidence that a small numerical
screen can select an inactive treatment. A future investigation must
establish exposure on training evidence before spending on efficacy; it
must retain a representative comparison and avoid selecting only favorable
outcomes. The historical #109 implementation remains a separate lead; its
completed original validation is described below.

The reporter initially used a different JSON encoding from the candidate.
The corrected maxima above and original values are both preserved in the
[training interpretation](review-checkpoints/cycle-1-train-interpretation.json)
and [validation interpretation](review-checkpoints/cycle-1-validation-interpretation.json).
Both conventions remain below threshold and actual omission is independently
zero. The host fix is now implemented and verified. The
[derived report audit](reporting-repair-validation.json) checks all five
completed panels without altering the original reports or gates.

### #127: useful mechanical behavior; efficacy remains inconclusive

All seven tool-suppression responses across training and validation
contained nonempty proof blocks under the unchanged parser. There were no
empty actions. In training, the extra solved theorem was `imo_1963_p5`,
where suppression activated twice. On `mathd_algebra_224`, more proof checks
did not produce a solve. A submission opportunity therefore does not
guarantee progress.

Validation tied at seven proofs each, with 9.34% lower cost. That narrowly
misses the registered 10% rule; retain the inconclusive decision. The cost
ratio's 90% interval is 0.705–1.192, raw cost p=0.594. The primary coverage
endpoint has p=1 and Holm-adjusted p=1. The implementation is an exploratory
lead, with no default promotion. Its full patch also adds one ordinary
system-prompt blank line, documented in the
[first-request audit](review-checkpoints/cycle-2-first-request.json).

The stronger no-tools action schema is a shared host repair; the model's
tool-suppression rule and submission wording are the candidate treatment.
The old and new empty-response examples are observational evidence from
different campaigns, not a randomized estimate of the schema repair.

The original machine report labels usable actions with nonempty text as
`usable_proof_submission`. That field alone does not test the proof-block
parser. The seven-response finding above includes the separate parser check.
New reports use `nonempty_action_content` and
`nonempty_actions_after_trigger`. The implemented reporting repair changes
these labels while preserving the original measurements.

### #146: fixtures passed; live extraction was unchanged

All ten parser mechanism fixtures passed, including foreign languages,
multiple blocks, incomplete trailing blocks and ordinary tool actions.
Training tied at seven proofs and reduced cost by 7.87%, below the expansion
rule. Its cost ratio's 90% interval is 0.744–1.207, raw cost p=0.641;
the primary coverage p-value is 1.

A conservative offline audit covers all 208 recorded actions: 69 proof
responses have one complete eligible fence and byte-identical extracted
bodies under the reviewed old and new algorithms; 139 actions use the
unchanged tool path. No response remains unassessed. Thus this screen does
not exercise the parser's intended difference. Preserve the patch and its
fixture evidence, with live efficacy unresolved. The source-hashed
[parser audit](review-checkpoints/cycle-3-train-parser-exposure.json) does
not execute candidate code or purchase new responses.

## Robustness and limits

### Repeated controls show the screening uncertainty

The same frozen control solved 6/8, 5/8 and 7/8 training theorems in the
three cycles. All available adjacent chronological control comparisons
give the following retrospective diagnostic:

| Repeated control comparison | Proofs, earlier → later | Cost change | Hypothetical practical screen |
|---|---:|---:|---|
| Training, cycle 1 → 2 | 6 → 5 | +32.66% | Inconclusive |
| Training, cycle 2 → 3 | 5 → 7 | −29.45% | Keep for review |
| Validation, cycle 1 → 2 | 7 → 7 | +28.59% | Inconclusive |

The second comparison would pass the practical rule even though the solver
source and configuration did not change. Its raw cost p=0.188 and coverage
p=0.5 provide no statistical support. This illustrates variation in a small
screen; three dependent, retrospective contrasts cannot estimate a
false-positive rate. Live time and the opaque cache namespaces also differ.
No candidate outcome or gate was changed by this diagnostic. The
[control-variation audit](control-variation.json) contains full denominators,
source identities and descriptive intervals. Its percentile intervals and
exact randomization p-values come from different procedures and need not
give matching threshold decisions on these tiny panels.

### Operational evidence

There was one supervised operational repair, before any model admission.
The installed Codex client had moved from 0.158.0 to 0.159.2. A tested,
explicit version allowlist and pinned launch binaries repaired startup;
the same exact unadmitted request resumed with elapsed time and allowances
preserved. The 45.56-minute repair remains inside the four-hour live window
but is excluded from the active scheduler comparison.

After that repair, all 104 solver attempts completed without a new capacity
failure or unknown usage. The batch therefore supplies no live estimate of
the new capacity-recovery policy's success rate. Its evidence is offline
fault testing and exact preservation of the earlier native failure. Report
manual repair separately from automatic recovery. All **104 cycle
trajectories now pass exact replay**, including the twenty-four qualification
replays available when the live summary was emitted. The final combined
audit covers 340 completed trajectories: **339 pass and one original
validation trajectory fails**, as described below.

The first-request audit found another implementation issue: the legacy
login prompt contains the worker's opaque cache namespace in
`options.model`, although the actual provider model comes from the separate
registration. Every one of the forty paired first requests therefore
differs in that identifier. Removing it hypothetically makes all #109/#146
first requests identical; #127 additionally changes one blank system line.
The [complete audit](review-checkpoints/all-first-requests.json) preserves
these raw differences. Do not claim that the provider saw identical initial
inputs. This shared bookkeeping difference is another source of variation;
its effect on outputs or cache reuse has not been measured.

After both live schedules finished, the host repairs were integrated:

- Opt-in `typed-actions-3` removes only `options.model` from a deep copy of
  the provider input. Raw requests, cache isolation, receipts and legacy
  replay remain intact. Existing registrations and the default contract
  remain unchanged. This option has offline verification, with no live
  qualification or measured benefit yet.
- Future #109 tasks and numeric gates explicitly use the candidate's typed
  Unicode JSON encoding. The reporter uses that encoding independently of
  the action schema. Unicode boundary fixtures cover 24,000/24,001 characters.
- Host source identity now includes the report dependency. The full suite
  exposed two places that compared this expanded host manifest against a
  worker snapshot. The repair checks the full host identity separately from
  the permitted worker files, preserving worker isolation. Diagnostic and
  continuation staging regressions pass.
- Action-content labels now describe the measured format. Actual proof
  parsing remains a separate check.

The final permitted suite passed **331 tests**, pinned Pyright 1.1.406 with
zero errors or warnings, Ruff and agent-instruction checks. See
[verification](postrun-verification/verification.json) and the
[host/worker repair record](postrun-verification/host-worker-repair.json).
These checks made no model requests and did not alter frozen live sources.

All claimed solves have independent kernel certificates. Verification before
launch passed 316 tests; the final suite above adds the repair regressions.
Root Pyright still reports 27 errors in two
unchanged ACE files, documented in `verification-scope.json`. Closed testX
and protected challenge data were excluded.

### Original validation: completed schedule and incomplete economics

The separate continuation took **4 h 37 min 53 s** to consume its 229
remaining opportunities. Including ten inherited completions and one
inherited censored attempt, the original validation contains 236 completed
and four censored attempts, retaining all 240 registered opportunities.

| Arm | Qualified proofs / 80 | Coverage | Known normalized cost | Unknown receipts |
|---|---:|---:|---:|---:|
| Control | 42 | 52.50% | $3.20621000 | 0 |
| Historical #109 (`h109_p1`) | 43 | 53.75% | at least $2.88536548 | 2 |
| Saved verifier reuse (`saved_64`) | 44 | 55.00% | at least $3.00559072 | 2 |

All 129 claimed proofs have independent kernel certificates. Both candidate
economic comparisons and their primary tests remain unavailable; neither
candidate earns a complete-panel verdict or promotion. Their lower cost
bounds are not measured savings. The tiny inherited serial #64 stratum has
four complete pairs, tied proofs and 18.60% lower cost (raw cost p=0.375);
it cannot replace the full comparison. See the
[validation figure](../validation-continuation-20260930/original-validation.pdf)
and [accounting audit](../validation-continuation-20260930/accounting-and-performance.json).

The 226 fresh completions give **48.80 completions per live hour**. New
parallel requests averaged 15.35 seconds (median 11.40, p90 31.01), while
all 228 parallel attempts averaged 282.41 seconds. Fresh request time
totals 14.88 aggregate worker hours and accounts for about 82.7% of the
17.98 aggregate attempt hours. These overlapping durations must not be
added to elapsed wall time. Concurrency reduces waiting between completed
experiments; it does not reduce the duration of an individual model request.

Unlike the new cycle's inactive #109 implementation, the historical #109
candidate omitted history on 39 of 1,159 recorded decisions, across 12 of
78 completed attempts. This establishes observed exposure, with economic
benefit unresolved. The complete-action audit covers 3,580 decisions with
zero empty or invalid native actions; the four censored opportunities stay
in the trial denominators. That prompt audit does not measure #64's verifier
mechanism.

The continuation added 3,501 admissions and at least $8.85133272 normalized
usage. The logical original study therefore has 7,592 admissions, seven
unknown receipts and at least $24.20410716 known usage. Inherited admissions
are counted once. Full discovery cost and subscription consumption remain
unknown; API charges are zero. All three fresh failures below were contained
without an operator repair, retry or replacement.

### Separate original validation: a contained interruption

At 21:10 UTC, the continuing original study encountered a repetitive
generation on `saved_64 / imo_1960_p2 / draw 0`, decision eight. The output
guard stopped at 52.458 seconds after 512 trailing spaces in an incomplete
JSON response. The provider acknowledged the interruption but returned no
usage in the subsequent 60-second settlement window. The controller consumed
the failed opportunity and continued other registered cells automatically.

The [independent audit](../validation-continuation-20260930/interruption-1.json)
reproduces the exact 1,371-byte guard trigger, verifies the native terminal
identity and reconciles all eight local/shared admissions with no retry.
The first seven requests cost $0.01139976; the eighth remains unknown. Quota
checks allowed ordinary use at 31% used. No operator repair was required.

This supplies one live observation of containment and continued execution;
it does not establish a recovery rate or a counterfactual time saving.
Cancellation accounting remains unresolved. The original logical study now
had five unknown costs after this event, and both finalists lacked complete
full-panel economic comparisons. Those failures remain in the full
eighty-attempt denominators.
These facts concern the separate original continuation; the bounded
three-cycle batch above still has complete accounting.

### Separate original validation: automatic capacity recovery

At 23:02 UTC, `saved_64 / amc12a_2020_p21 / draw 1`, decision seventeen,
received a non-retrying `serverOverloaded` error and a matching failed native
terminal. Quota allowed ordinary work at 34% used. There was no generated
text or usage update. The controller preserved the failed request as unknown;
the preceding sixteen requests cost $0.04081160.

The [capacity audit](../validation-continuation-20260930/capacity-1.json)
verifies both ledgers, the exact terminal identities and automatic recovery.
The controller processed the terminal failure in 1.965 seconds without an
unnecessary interrupt. It blocked new attempt launches for sixty seconds,
then launched the next trial 0.856 seconds after the cooldown ended. That
worker settled a normal known receipt. Already-owned attempts could continue
during the launch cooldown. No operator repair, retry or replacement occurred.

This is one live observation of the registered capacity-recovery behavior.
Together with the earlier repetition interruption, it raises the original
logical-study unknown-cost count to six. It supplies no estimate of recovery
probability or causal time saved. All eighty opportunities per arm and both
incomplete economic verdicts are preserved.

A second capacity failure occurred on October 1 at 00:01 UTC:
`h109_p1 / induction_prod1p1onk3le3m1onn / draw 1`, decision four. The
preceding three requests cost $0.00410632; the fourth has unknown usage.
Quota allowed work at 36% used. The [second capacity audit](../validation-continuation-20260930/capacity-2.json)
confirms matching terminals, no redundant interrupt or retry, and another
sixty-second launch cooldown. A new trial started 0.821 seconds after the
cooldown and settled known usage. The two capacity events were about
59 minutes apart, with known settlements between them.

The original logical study now has seven unknown costs. Four original
validation opportunities are censored, two per candidate. Both full-panel
comparisons and both candidates' new parallel strata have incomplete costs.
These three fresh failures were contained automatically; they do not supply
a precise reliability estimate or resolve missing provider usage.

### Offline replay: a retained reproducibility failure

Original validation passes strict replay on **235/236** completed attempts.
The unsolved `saved_64 / mathd_numbertheory_37 / draw 1` trajectory differs
after fourteen saved responses and 72 matching worker events. The same
`vm_compute.` tactic produced a Coq stack-overflow response in the live run
and a closed prover connection in diagnostic replay. Error text, probe data
and remaining goals differ. This changes model-visible feedback and correctly
fails exact replay. Live logs show repeated out-of-memory exits; the precise
replay-side process exit cause was not retained by temporary worker cleanup.

The first offline pass stopped after reporting 322 successes. Its log is
preserved. The audit now captures differing events and checks all independent
trajectories while retaining failure status. Reusing 326 saved successes,
including four that finished during the initial shutdown, the resumed audit
adds thirteen passes and reproduces the one failure. It makes no model calls
and exits nonzero. No comparison was relaxed and no original result changed.

See the [failure investigation](replay-investigation/README.md),
[source-hashed assessment](replay-investigation/assessment.json) and
[complete replay audit](postrun-replays.json). All claimed proofs retain their
independent certificates. Full deterministic reproduction of the original
validation is not established. Both campaigns are archived with this explicit
limitation; the [archive summary](archive-summary.json) also records verified
restoration of the three isolated candidate Git histories.

## What to retain

| Change or idea | Evidence | Current decision |
|---|---|---|
| Four-worker scheduler | Passed correctness, receipts, replay and the registered twofold throughput gate | Keep for the qualified execution profile |
| Bounded output and capacity recovery | Three fresh failures contained; both capacity cooldowns resumed automatically | Keep the tested behavior; provider usage remains unresolved |
| Nonempty submission schema | All seven forced responses parsed; ordinary actions preserved by regressions | Keep the mechanical repair; separate candidate efficacy from schema correctness |
| History-size and action-report repairs | Unicode boundary fixtures and all five derived panel audits pass | Keep; preserve historical measurements alongside corrected reports |
| Cache-namespace removal | Offline adapter, registration and replay checks pass | Keep opt-in; live qualification and any benefit remain unmeasured |
| Replay audit diagnostics | Captures the reproduced prover mismatch and completes all 340 checks | Keep; retain one failed replay and investigate a future prover-transcript design |
| New #127 submission rule | Seven exercised submissions; validation tied proofs at 9.34% lower cost | Retain as an exploratory lead; no promotion |
| Historical #109 trimming | Exposed on 39 decisions; 43/80 proofs versus 42/80 | Retain the lead; missing cost prevents an economic verdict |
| Saved #64 verifier reuse | 44/80 proofs versus 42/80; prior fixed timing did not corroborate the live training speedup | Preserve the patch and conflicting evidence; no runtime-benefit claim |
| New #109 and #146 implementations | Fixtures pass, intended live effects unexposed | Preserve as implementation references; numerical savings do not establish efficacy |
| Historical #146 second proposal | 18/24 versus 17/24 training proofs at about 11% greater cost | Preserve a trade-off lead; it missed its expansion gate and has no new validation |

The [six-idea catalogue](ideas-reviewed.json) records the exact candidate
identities. A later finite protocol should qualify the new transport and
establish mechanism exposure using training evidence before purchasing an
efficacy comparison. Preserve representative matched panels, complete cost
accounting and fixed keep/discard rules. This recommendation does not change
completed gates or authorize additional attempts.

## Evaluation structure for the thesis

Use four distinct questions, with denominators and evidence attached:

1. **Can the pipeline finish trustworthy experiments?** Report receipt
   completeness, consumed failures, independent proof certificates, exact
   replay results, supervised interventions and recovery downtime.
2. **How quickly does it produce reviewable evidence?** Report complete
   matched pairs per wall-clock hour and time from research admission to a
   complete screen. Keep qualification, repair and engineering time visible.
3. **What research work does it produce?** Count proposals, valid patches,
   mechanism passes, actual treatment exposure, completed screens and useful
   validation outcomes. Distinguish supplied directions from model-authored
   implementations and autonomous discovery.
4. **Does a solver change help?** Report qualified coverage, all-attempt
   normalized cost, cost per qualified solve and prover time on complete
   matched panels, with theorem-clustered 90% intervals and the registered
   multiplicity correction. Exposure establishes that a treatment happened;
   it does not establish benefit.

Keep practical screening, statistical support and changing the default as
separate decisions. On eight theorems, one lost proof is 12.5 percentage
points: the registered five-point allowance permits no proof loss here.
Zero observed coverage differences do not imply certainty of equivalence;
the degenerate descriptive bootstrap interval must be read alongside the
conservative bound and the small sample. All three primary hypotheses remain
in the Holm family, including the unrun third validation slot. None gains
statistical support.

These development results cannot establish generalization. Normalized
usage includes Ladon's model requests; supervising coding-assistant usage
and initial implementation effort were not measured. The live clock starts
at qualification, after initial implementation and offline checks. These
boundaries matter when discussing full-method research productivity.

The preregistered details remain in
[the protocol](../../../docs/ladon_cycles.md). Review snapshots and
interpretations live in `review-checkpoints/`; raw outcomes and gates remain
unchanged. The [reviewed idea catalogue](ideas-reviewed.json) records all
three new implementations and three historical leads, with patch identities,
mechanism evidence and explicit reasons to retain each for review or treat
it as inconclusive. Further experiments would need their own finite registration;
unused allowance from this batch does not authorize them.
