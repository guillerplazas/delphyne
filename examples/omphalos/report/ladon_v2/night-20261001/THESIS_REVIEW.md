# Ladon night: thesis evidence

Campaign status: **finished**. 300 solver opportunities and 2 research requests consumed; 9 terminal receipts have unknown cost.

## What this study can establish

The study tests whether Ladon can produce and evaluate small control changes under a fixed resource and time allowance. The two fresh directions were supplied by the researcher supervising Ladon; the model authored their implementations. Both successful and rejected proposals are retained in ideas.json. ValidationX has been used repeatedly for development, so these results do not establish held-out generalization.

Each comparison uses the same registered theorems, repeated draws, solver model and attempt budgets. Registered host revisions retain their source snapshots. Workers use isolated prover processes; the original four-worker execution and explicitly authorized sixteen-worker continuation are reported separately. Qualification, proposal generation and training costs are part of discovery cost and should be reported separately from validation cost.

## Candidate results

| Phase / candidate | Proofs candidate/control | Cost ratio (90% CI) | Coverage difference, pp (90% CI) | Practical decision |
|---|---|---|---|---|
| Training / h109_earlier | 7/8 of 16 | 0.934 [0.829, 1.051] | -6.25 [-18.750, 0.000] | inconclusive |
| Training / h127_earlier | 9/8 of 16 | 1.019 [0.890, 1.173] | +6.25 [0.000, 18.750] | keep_for_review |
| Validation / h109_existing | Incomplete | Unavailable | Unavailable | Inconclusive |
| Validation / h127_existing | Incomplete | Unavailable | Unavailable | Inconclusive |

| Phase / candidate | All-attempt cost candidate/control | Cost per qualified solve candidate/control |
|---|---|---|
| Training / h109_earlier | $0.677087 / $0.724976 | $0.0967 / $0.0906 |
| Training / h127_earlier | $0.738637 / $0.724976 | $0.0821 / $0.0906 |

Intervals are descriptive paired bootstrap intervals with repeated draws clustered by theorem; method-family sensitivity is retained in summary.json. Identical observed outcomes can produce a degenerate bootstrap interval and do not establish equivalence. Coverage inference uses a two-sided clustered test. History's primary endpoint is cost; submission's is coverage. The three planned validation slots use Holm correction, including absent slots with p=1.

| Validation candidate | Exposed theorems | Primary adjusted p | Supported favorable primary direction |
|---|---:|---|---|
| h109_existing | 10 | 1.0000 | False |
| h127_existing | 25 | 1.0000 | False |

Practical value, statistical support and default promotion are separate decisions. An unexposed mechanism receives no attribution for favorable random variation. Missing costs or unstarted cells prevent a complete economic verdict. No candidate is promoted automatically; an inconclusive result retains the idea for review without asserting a benefit.

### Observed validation yield

| Arm | Qualified proofs / registered cells | Complete | Failed | Censored | Unstarted | Known cost lower bound | Cells with unknown cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| control | 43/80 (53.75%) | 76 | 1 | 3 | 0 | $2.932174 | 3 |
| h109_existing | 43/80 (53.75%) | 77 | 1 | 2 | 0 | $2.979134 | 2 |
| h127_existing | 41/80 (51.25%) | 76 | 0 | 4 | 0 | $3.220334 | 4 |

These are observed outputs of the whole pipeline on its registered panel. Censored opportunities remain in the denominator. The table provides useful proof and reliability data even when a matched economic comparison is unavailable; it does not turn missing costs or administrative censoring into evidence of candidate quality. validation-yield.csv preserves the counts.

Training finalist: h127_earlier. Included in validation: False. The frozen validation schedule contains 240 attempts and 2 draws, planned at 34.48 attempts/hour. It was chosen before validation outcomes. A fresh finalist excluded by the time-fitting schedule retains training-only evidence; its absence is not a failed validation result.

## Pipeline productivity and reliability

Measured campaign wall time: 12.816 hours. Complete matched candidate/control problem-draw pairs: 183; pairs per measured hour: 14.278750425963972. Shared controls can contribute to more than one pair. These are throughput units; inference still clusters repeated draws by theorem. The time denominator includes qualification, proposal generation, gates, cooldown and completed operational interruptions. A stopped snapshot ends at its recorded stop; subsequent repair or approval time enters the denominator after continuation.

Known normalized usage: $12.86976432, with 4523 admissions and 0 pending receipts. API charges: zero. Normalized dollars price recorded tokens at the frozen tariff; they are not subscription charges. Shared quota also includes activity outside this experiment. Coding-assistant supervision is not measured by the research/solver ledger.

Measured model request latency: mean 16.07683535403091, median 11.31416747532785, p90 33.30266786590219 seconds. Concurrent request durations overlap; their sum is not wall time. See requests.csv and the pipeline timing figure.

Observed provider-capacity events: 0. Native terminal events, unknown usage and all consumed failures remain in the archive. First provider requests are compared byte for byte after removing only the opaque cache namespace; summary.json retains every comparison.

| Stage | Admissions | Known normalized cost | Unpriced admissions |
|---|---:|---:|---:|
| qualification | 150 | $0.34983664 | 0 |
| proposals/h109_earlier | 1 | $0.63852000 | 0 |
| proposals/h127_earlier | 1 | $0.60906600 | 0 |
| train | 798 | $2.14069968 | 0 |
| validation | 3573 | $9.13164200 | 9 |

The original cutoff was extended after an explicit user request to complete the remaining data. The three-hour continuation preserves the 240-cell schedule and original quota bounds. The stopped interval, repair work and preparation remain part of end-to-end time. Execution-strata.json assigns every request exactly once and identifies resumed attempts that span both worker regimes.

| Execution regime | Admissions | Known normalized cost | Mean request seconds |
|---|---:|---:|---:|
| extended_sixteen_after_retry_repair | 1453 | $3.87351260 | 16.01843977886645 |
| extended_sixteen_workers | 696 | $1.75768332 | 17.297907229637374 |
| original_four_workers | 2365 | $7.21578404 | 15.739769049716944 |
| retry_canary_one_worker | 9 | $0.02278436 | 19.648452575628955 |

Workloads differ between execution regimes. Their throughput and request latency are descriptive; they do not establish a causal benefit from changing concurrency. Candidate comparisons retain the full registered panel, including original failures.

A stage with unpriced admissions has only a cost lower bound. These are measured model costs; engineering supervision, server compute and subscription billing are separate. Qualification, both proposals and all training arms remain part of the study's cost even if a candidate is rejected.

Supervised host repairs: 5. Eventual completion is reported separately from uninterrupted execution; the coding assistant's diagnosis and patch are not an autonomous researcher result. operational-repairs.json preserves each original stop, verification identity, consumed prefix and remaining allowance.

Recorded intervals from each operational stop to its first resumed prefix total 8.598 hours. These include diagnosis, testing, approval/preparation and, for the last repair, the single-cell canary. They are not waiting periods imposed by the subscription limit. The final quota high-water mark was 59% against the 77% admission stop. These intervals explain much of the 12.816-hour end-to-end duration; ordinary model request latency averaged 16.08 seconds.

The retry-notification repair was exercised by 39 live requests containing 120 retry notices. Every listed request subsequently completed with authoritative usage: True. The nine earlier host-cancelled receipts remain unknown. This demonstrates recovery on observed traffic; it does not identify the cause of upstream HTTP 403 responses or establish a causal concurrency effect.

The post-run audit reporter also needed a correction: replay_cell had already written a failed immutable comparison before raising, and the summary handler tried to replace it with a different error object. The corrected reporter preserves the original comparison and records errors separately. A regression checks that unrelated trajectories finish and the audit can resume after its original reporting cutoff using saved results. All 289 individual replay results were already present; rebuilding the aggregate issued no new model or prover calls.

Repair 1: One notification shifted the weekly reset by two seconds; the next strict quota RPC confirmed the frozen window. Bound notification jitter, preserve strict full reads, and continue the same fully accounted 23-response prefix with its original remaining time. Recorded delay to first continuation: 859.9170730113983 seconds. Resumed workers recorded: 1. The original failure remains in the archive and in the campaign wall-clock denominator.

Repair 2: One full quota RPC shifted the weekly reset by two seconds; three subsequent full reads confirmed the original anchor. Apply the same fixed five-second timestamp tolerance to full reads, retain the original quota high-water and limits, and continue four exactly replayed known prefixes with their consumed time and admissions intact. Recorded delay to first continuation: 2229.7338659763336 seconds. Resumed workers recorded: 4. The original failure remains in the archive and in the campaign wall-clock denominator.

Repair 3: Explicitly authorized third repair: normalize the local version-check timeout into the existing readiness timeout contract so an exhausted admission reserve ends one attempt. Preserve the triggering failed opportunity and continue only three exactly replayed collateral prefixes with known receipts, no dispatch, and original remaining time. The original study, quota limits, schedule and deadlines remain fixed. Recorded delay to first continuation: 3291.3760430812836 seconds. Resumed workers recorded: 3. The original failure remains in the archive and in the campaign wall-clock denominator.

Repair 4: Explicitly authorized fourth repair and execution extension: contain an oversized known-cost request within its original failed attempt, replay four exact prefixes without renewed budgets, and continue the 149 unstarted cells. Guille requested reliable maximum parallelism and approved a three-hour extension; a separately bound record sets sixteen workers and the new deadline. Candidate behavior, the fixed 240-cell schedule, paid opportunities, and original 77/79 percent quota limits remain unchanged. Recorded delay to first continuation: 18819.277024269104 seconds. Resumed workers recorded: 4. The original failure remains in the archive and in the campaign wall-clock denominator.

Repair 5: Routine repair under Guille's standing repair autonomy and approved three-hour continuation: accept valid pre-output native retry notices without renewing the admission clock. Preserve nine strictly verified host-interrupted calls as consumed with unknown cost; resume only five fully accounted exact prefixes and 92 original unstarted cells. Check one original unstarted cell before reopening sixteen workers. Keep the existing execution cutoff, quota ceiling, models, candidates and cell budgets unchanged. Recorded delay to first continuation: 5753.894304037094 seconds. Resumed workers recorded: 5. The original failure remains in the archive and in the campaign wall-clock denominator.

Strict fresh-prover replay: 286 passed, 3 failed, 0 unrun. This check is separate from independent kernel certification of a successful proof. Divergence remains a failed replay; the retained prover logs and process exits support diagnosis without normalizing distinct failures.

## Reproducible artifacts

The campaign contains the preregistration, immutable source snapshots, isolated proposal repositories, raw model traffic, both accounting journals, independent certificates and replay diagnostics. attempts.csv and requests.csv expose denominators and timing. ideas.json records every candidate and forced-submissions.json distinguishes nonempty text from a parsed proof. verification.json identifies the tested implementation. Earlier studies are separate historical evidence and are not pooled into this campaign's headline estimate.
The archive is sealed; archive-manifest.json hashes its evidence and proposal bundles.
