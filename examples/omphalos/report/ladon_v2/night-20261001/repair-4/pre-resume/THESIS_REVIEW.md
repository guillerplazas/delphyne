# Ladon night: thesis evidence

Campaign status: **stopped**. 151 solver opportunities and 2 research requests consumed; 0 terminal receipts have unknown cost.

## What this study can establish

The study tests whether Ladon can produce and evaluate small control changes under a fixed resource and time allowance. The two fresh directions were supplied by the researcher supervising Ladon; the model authored their implementations. Both successful and rejected proposals are retained in ideas.json. ValidationX has been used repeatedly for development, so these results do not establish held-out generalization.

Each comparison uses the same registered theorems, repeated draws, solver model, budgets and frozen host. Four workers use isolated prover processes. The source and timing records separate experiment results from engineering work. Qualification, proposal generation and training costs are part of discovery cost and should be reported separately from validation cost.

## Candidate results

| Phase / candidate | Proofs candidate/control | Cost ratio (90% CI) | Coverage difference, pp (90% CI) | Practical decision |
|---|---|---|---|---|
| Training / h109_earlier | 7/8 of 16 | 0.934 [0.829, 1.051] | -6.25 [-18.750, 0.000] | inconclusive |
| Training / h127_earlier | 9/8 of 16 | 1.019 [0.890, 1.173] | +6.25 [0.000, 18.750] | keep_for_review |

| Phase / candidate | All-attempt cost candidate/control | Cost per qualified solve candidate/control |
|---|---|---|
| Training / h109_earlier | $0.677087 / $0.724976 | $0.0967 / $0.0906 |
| Training / h127_earlier | $0.738637 / $0.724976 | $0.0821 / $0.0906 |

Intervals are descriptive paired bootstrap intervals with repeated draws clustered by theorem; method-family sensitivity is retained in summary.json. Identical observed outcomes can produce a degenerate bootstrap interval and do not establish equivalence. Coverage inference uses a two-sided clustered test. History's primary endpoint is cost; submission's is coverage. The three planned validation slots use Holm correction, including absent slots with p=1.

| Validation candidate | Exposed theorems | Primary adjusted p | Supported favorable primary direction |
|---|---:|---|---|

Practical value, statistical support and default promotion are separate decisions. An unexposed mechanism receives no attribution for favorable random variation. Missing costs or unstarted cells prevent a complete economic verdict. No candidate is promoted automatically; an inconclusive result retains the idea for review without asserting a benefit.

Training finalist: h127_earlier. Included in validation: False. The frozen validation schedule contains 240 attempts and 2 draws, planned at 34.48 attempts/hour. It was chosen before validation outcomes. A fresh finalist excluded by the time-fitting schedule retains training-only evidence; its absence is not a failed validation result.

## Pipeline productivity and reliability

Measured campaign wall time: 5.148 hours. Complete matched candidate/control problem-draw pairs: 90; pairs per measured hour: 17.484015197940796. Shared controls can contribute to more than one pair. These are throughput units; inference still clusters repeated draws by theorem. The time denominator includes qualification, proposal generation, gates, cooldown and completed operational interruptions. A stopped snapshot ends at its recorded stop; subsequent repair or approval time enters the denominator after continuation.

Known normalized usage: $7.21578404, with 2365 admissions and 0 pending receipts. API charges: zero. Normalized dollars price recorded tokens at the frozen tariff; they are not subscription charges. Shared quota also includes activity outside this experiment. Coding-assistant supervision is not measured by the research/solver ledger.

Measured model request latency: mean 15.739769049716944, median 11.261623258702457, p90 32.58772635906934 seconds. Concurrent request durations overlap; their sum is not wall time. See requests.csv and the pipeline timing figure.

Observed provider-capacity events: 0. Native terminal events, unknown usage and all consumed failures remain in the archive. First provider requests are compared byte for byte after removing only the opaque cache namespace; summary.json retains every comparison.

| Stage | Admissions | Known normalized cost | Unpriced admissions |
|---|---:|---:|---:|
| qualification | 150 | $0.34983664 | 0 |
| proposals/h109_earlier | 1 | $0.63852000 | 0 |
| proposals/h127_earlier | 1 | $0.60906600 | 0 |
| train | 798 | $2.14069968 | 0 |
| validation | 1415 | $3.47766172 | 0 |

A stage with unpriced admissions has only a cost lower bound. These are measured model costs; engineering supervision, server compute and subscription billing are separate. Qualification, both proposals and all training arms remain part of the study's cost even if a candidate is rejected.

Supervised host repairs: 3. Eventual completion is reported separately from uninterrupted execution; the coding assistant's diagnosis and patch are not an autonomous researcher result. operational-repairs.json preserves each original stop, verification identity, consumed prefix and remaining allowance.

Repair 1: One notification shifted the weekly reset by two seconds; the next strict quota RPC confirmed the frozen window. Bound notification jitter, preserve strict full reads, and continue the same fully accounted 23-response prefix with its original remaining time. Recorded delay to first continuation: 859.9170730113983 seconds. Resumed workers recorded: 1. The original failure remains in the archive and in the campaign wall-clock denominator.

Repair 2: One full quota RPC shifted the weekly reset by two seconds; three subsequent full reads confirmed the original anchor. Apply the same fixed five-second timestamp tolerance to full reads, retain the original quota high-water and limits, and continue four exactly replayed known prefixes with their consumed time and admissions intact. Recorded delay to first continuation: 2229.7338659763336 seconds. Resumed workers recorded: 4. The original failure remains in the archive and in the campaign wall-clock denominator.

Repair 3: Explicitly authorized third repair: normalize the local version-check timeout into the existing readiness timeout contract so an exhausted admission reserve ends one attempt. Preserve the triggering failed opportunity and continue only three exactly replayed collateral prefixes with known receipts, no dispatch, and original remaining time. The original study, quota limits, schedule and deadlines remain fixed. Recorded delay to first continuation: 3291.3760430812836 seconds. Resumed workers recorded: 3. The original failure remains in the archive and in the campaign wall-clock denominator.

Strict fresh-prover replay: 144 passed, 2 failed, 0 unrun. This check is separate from independent kernel certification of a successful proof. Divergence remains a failed replay; the retained prover logs and process exits support diagnosis without normalizing distinct failures.

## Reproducible artifacts

The campaign contains the preregistration, immutable source snapshots, isolated proposal repositories, raw model traffic, both accounting journals, independent certificates and replay diagnostics. attempts.csv and requests.csv expose denominators and timing. ideas.json records every candidate and forced-submissions.json distinguishes nonempty text from a parsed proof. verification.json identifies the tested implementation. Earlier studies are separate historical evidence and are not pooled into this campaign's headline estimate.
The campaign archive is not sealed. This is an interim report.
