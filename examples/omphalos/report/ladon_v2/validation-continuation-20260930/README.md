# Ladon original validation: completed

**Finished October 1, 2026, at 00:18:37 UTC.** No live inference remains.
All **229 remaining opportunities** were consumed: 226 completed and three
failed with unknown usage. Together with the inherited eleven opportunities,
this preserves the full **240-attempt panel: 40 theorems × 2 draws × 3 arms**.
There are 236 completed attempts, four censored attempts and no pending receipt.

## Results

| Arm | Qualified proofs / 80 | Coverage | Known normalized cost | Unknown receipts |
|---|---:|---:|---:|---:|
| Control | 42 | 52.50% | $3.20621000 | 0 |
| Original history trimming, h109_p1 | 43 | 53.75% | At least $2.88536548 | 2 |
| Proof-check reuse, saved_64 | 44 | 55.00% | At least $3.00559072 | 2 |

These coverage counts retain every registered failure. Every claimed proof
has an independent kernel certificate and meets the $0.10 normalized-cost
cutoff. The candidates' lower bounds cannot be used as complete costs or
cost-per-proof estimates. **Both registered full-panel verdicts remain
inconclusive.** Both new parallel strata also have incomplete economics.
The four-pair serial saved_64 stratum is descriptive and cannot replace the
full comparison. No default was promoted and no trial was replaced.

The original history-trimming mechanism activated on **39 of 1,159 audited
candidate decisions**, across **12 of 78 completed attempts**. Its largest
raw prefix was 41,169 characters. The prompt audit does not measure the
saved_64 verifier mechanism. Across all 236 completed attempts, all 3,580
audited actions were usable and schema-valid, with no empty actions. The
four censored attempts remain in the experiment denominators.

See the [coverage/accounting figure](original-validation.pdf),
[registered comparisons](summary.json), [audited rows](audited-attempts.csv)
and [mechanism audit](mechanism-exposure.json).

## Time and accounting

The continuation took **4 h 37 min 53 s**, averaging **48.80 completed fresh
attempts per wall-clock hour**. The single remaining cell in a partly executed
block ran serially; the other 228 fresh opportunities used four workers.
Their request latency averaged 15.35 seconds, with a median of 11.40 and a
90th percentile of 31.01 seconds. Aggregate worker/request durations overlap;
they must not be added or treated as wall-clock savings.

The continuation admitted **3,501 fresh requests**: 3,498 have known usage and
three remain unknown. Fresh normalized usage is at least **$8.85133272**.
The logical original study carries R4's 4,091 admissions exactly once:
**7,592 total admissions**, at least **$24.20410716**, and seven unknown costs
(one research, two training and four validation). API charges are **$0**.
The [accounting and timing audit](accounting-and-performance.json) reprices
known token receipts with the frozen tariff and reconciles both ledgers.
Shared subscription percentages cannot measure this campaign's consumption.
The separate three-cycle ledger is not included in these totals.

## Three automatic recoveries

| Fresh failure, UTC | Recorded cause | Recovery |
|---|---|---|
| September 30, 21:10 | saved_64 repeated 512 spaces in unfinished JSON | Guard stopped generation at 52.46 s; no usage after 60 s settlement; other cells continued |
| September 30, 23:02 | saved_64 received serverOverloaded | Matching failed terminal; 60 s launch cooldown; new worker resumed with known usage |
| October 1, 00:01 | h109_p1 received serverOverloaded | Same bounded closure/cooldown; new worker resumed with known usage |

The [interruption audit](interruption-1.json) and both capacity audits
([first](capacity-1.json), [second](capacity-2.json)) reconcile exact native
identities and local/shared admissions. Neither capacity failure caused a
redundant interrupt or a retry. New launches resumed 0.856 and 0.821 seconds
after their cooldowns; existing workers could continue during each pause.
Quota allowed ordinary work at 31%, 34% and 36% used, respectively.

No operator repair was needed during this continuation. These are three
observed containments and two observed cooldown/resumption sequences; they
do not estimate a recovery probability or resolve missing provider usage.
R4 and earlier archives remain closed. testX and protected challenge data
were excluded.

## Verification and interpretation

Strict offline replay passed **235 of 236** completed trajectories. The
unsolved saved_64/mathd_numbertheory_37/draw1 attempt produced different
prover-failure feedback: a recorded Coq stack overflow versus a closed prover
connection during replay. The strict comparison remains failed. The
[investigation](../cycles-20260930/replay-investigation/README.md) preserves
the differing events and describes the remaining diagnostic limitation.

The combined [post-run audit](../cycles-20260930/postrun-replays.json) checks
340 trajectories across both campaigns, with 339 passes and one failure.
Provider access was disabled. Original live comparisons, time measurements
and independent proof certificates remain unchanged. The completed archive
explicitly retains this replay limitation.

Read the [three-cycle thesis review](../cycles-20260930/THESIS_REVIEW.md),
[reviewed idea catalogue](../cycles-20260930/ideas-reviewed.json) and
[thesis evaluation framework](../../../docs/ladon_thesis_evaluation.md)
for the practical decisions, uncertainty and limits of these reused
development panels.
