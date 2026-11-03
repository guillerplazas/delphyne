# Ladon: evidence, history and reproduction

The main PDF has four sections and three figures. Dates, archive identifiers
and operational detail remain here. This is a revision of the five-page
brief preserved under checkpoints/initial; the original dated PDF is unchanged.
No model calls, prover runs or new statistical analyses are added.

## Scope of the expanded inventory

The recovered count is **1,233 solver attempts**: 289 early automated attempts,
48 qualification/pilot attempts and 896 later comparative-study attempts.
This includes smoke tests, qualifications and consumed failures. It is an
activity count, not a count of unique problems or independent experiments.
Informal AutoResearch preceded the named loop. Its complete ledger was not
recovered, so it is described qualitatively and excluded from numeric totals.
Its automatic-completion idea is attributed to Guille's account of that work.

The 944 subscription-backed attempts have row-level exports in cells.csv.
The same CSV includes 160 separately labelled ACE baseline attempts, giving
**1,104 rows**. The 289 early automated attempts are reconstructed from
night/arm/verdict metadata, not represented as newly certified cell records.
Blank request counts in the five pilot exports mean the source did not
provide a per-cell request count; their aggregate request ledgers remain known.
No archived result is re-certified by this report.

### Early automated research

The five completed non-dry nights are 2026-09-03, 2026-09-04, 2026-09-04b,
2026-09-04c and 2026-09-04d. The ledger records nine hint outcomes: six offline
analyses and three benchmarked candidates; seven INSPECT and two DISCARD.
All five nights refer to the same completed 80-attempt baseline directory.
That baseline is counted once, then 200 candidate attempts and nine separate
smoke attempts are added. Skipped hints, repeated baseline references and
unstarted allowances add no attempts.

| Historical candidate | Attempts | Additional smoke | Proofs: control → candidate | Original outcome |
| --- | --- | --- | --- | --- |
| Hint 64 | 80 | 3 | 56 → 53 | INSPECT |
| Hint 17 | 40 | 3 | 29 → 25 | DISCARD |
| Hint 77 | 80 | 3 | 56 → 54 | DISCARD |

Historical rules used different statistical grouping and jointly solved
cost subsets. The old outcomes are preserved as history and are not treated
as current evidence of statistical support. Some generated historical prose
reverses the hint 64 proof counts; the structured verdict and ledger agree
on 56 control versus 53 candidate. The report uses those structured records.
Historical Claude estimates and API bills are not pooled with normalized
login costs. The corrected shared-baseline API cost is $1.74689016.

### Earlier subscription-backed qualification and pilots

| Component | Solver attempts | Fresh proposals | Known normalized $ | Unknown receipts |
| --- | --- | --- | --- | --- |
| Initial qualification | 6 | 1 | 0.42425480 | 0 |
| First optimization pilot | 7 | 1 | 0.46609328 | 0 |
| Four follow-up pilots | 28 | 4 | ≥1.76291280 | 1 |
| Readiness qualification | 7 | 0 | ≥0.18108164 | 1 |

These seven registrations contribute 48 consumed attempts: 43 complete,
three censored with known costs and two with unknown usage. There are six
fresh implementation requests. Reused hint 64 preparation is charged once
in the initial qualification study. The first optimization pilot retained
an implementation that later failed its intended-mechanism audit. Three
of four follow-ups passed their original gates; the fourth was subsequently
identified as a host false rejection. Original and later judgments remain
separate. None completed an optimization comparison.

Additional output-control diagnostics consumed three requests, with a
$0.04963120 known lower bound and one unresolved receipt. They are diagnostics,
not solver attempts or implementation proposals. The stopped strengthening
readiness study dispatched no model request and contributes zero attempts.

### Later comparative studies

| Study | Qualification / training / validation | Research | Known normalized $ | Unknown receipts |
| --- | --- | --- | --- | --- |
| Broad candidate study | 12 / 240 / 240 | 8 | ≥24.20410716 | 7 |
| Focused research cycles | 24 / 48 / 32 | 3 | 4.90435464 | 0 |
| Scaled validation study | 12 / 48 / 240 | 2 | ≥12.86976432 | 9 |

- Broad candidate study: research-continuation-20260929-r4 supplies the
  qualification/training records. validation-continuation-20260930 supplies
  the final 240-row validation export, replacing the partial snapshot.
  Inherited admissions count once: 4,091 + 3,501 = 7,592. Costs include four
  new diagnostic requests and exclude previously paid patch preparation.
- Focused cycles: cycles-20260930 contains 104 consumed attempts. Its unrun
  conditional validation allowance is not included.
- Scaled validation study: night-20261001 contains 300 solver attempts and
  two separate research requests. Its fresh earlier-submission finalist was
  excluded from validation by the registered time-fit rule.

The three later studies contain 896 opportunities: 879 complete, fifteen
censored and two failed. They issued thirteen implementation requests;
twelve passed their gates and one ended with unknown usage. Together with
the earlier pilots, the login records contain nineteen fresh implementation
requests. These counts exclude legacy Claude planning/evaluation sessions
and diagnostic prompts. They do not estimate a researcher success rate.
Unknown costs are never imputed. All displayed cost comparisons include
unsuccessful attempts within their stated scope.

## Audit and operational details

| Archived audit | Exact | Mismatched | Unrun |
| --- | --- | --- | --- |
| September 30 cycles | 104/104 | 0 | 0 |
| Original study: validation | 235/236 | 1 | 0 |
| October 1 night | 286/289 | 3 | 0 |

The exact-replay audit covers 629 trajectories, with 625 exact and four
retained mismatches. It does not cover every historical attempt. Replay
uses saved model responses with a fresh prover; independent proof certification
is a separate check. The mismatches concern prover failure feedback or a
resumed time boundary. They remain failed audits, not discarded records.

Scaled-study validation consumed all 240 opportunities: 229 complete, two
failed and nine censored with unresolved costs. After the retry-notification
repair, all 39 requests with 120 retry notices completed with authoritative
usage. The earlier nine unknown costs remain. This is evidence that the
repaired path ran, not a general reliability estimate.

The scaled study lasted 12.816 hours. Five stop-to-first-resumption intervals
totaled 8.598 hours, including diagnosis, verification, approval/preparation
and the canary. Other elapsed time is not a measurement of pure computation.
The qualification comparison observed 19.10 versus 43.13 attempts per active
hour with one and four workers, respectively: 2.258 times throughput. It used
six problems and two draws per profile, with different sampled trajectories.
Human supervision and server compute are outside the model cost ledgers.
The timing figure is retained only in the initial report checkpoint.

## Interpretation and automatic completion

Research directions in the later studies were supplied to the model. Code
proposals, mechanism activation, practical retention, statistical support
and default promotion are separate claims. Inactive history removal receives
no credit for a cheaper stochastic trajectory. No recent candidate is promoted.
Current analyses use 90% intervals, two-sided alpha 0.10, theorem grouping,
family sensitivity and the registered Holm correction. Historical gates
remain historical; reused validation data are development evidence.

The completion comparison uses B0 versus A0 from the independent ACE audit:
forty validationX theorems, two draws, Luna-medium and matched core tools.
Checker assistance and instructions change together. Costs are the audit's
reconstructed API fees, including cache-write accounting. All selected
successful cells belong to the saved independent kernel certificates.
The 160 attempts are separate from Ladon's activity count.
Relative coverage change is (candidate/control - 1) × 100. Spending saved is
(1 - candidate/control) × 100. Percentage-point coverage changes are named.
All prior cell values, candidate comparisons and completion uncertainty are
checked against the initial Ladon export. The ACE report's mutable latest
figure-data file is no longer a live dependency; its selected evidence was
already frozen in that export. The original source hash remains in the
checkpoint's source manifest.

## Method and subscription references

Karpathy's reference loop uses a fixed training-time budget, editable train.py,
fixed preparation/evaluation, and scalar keep/revert decisions:
https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md

Automatic-completion predecessors:
https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f
https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md

The subscription explanation describes Ladon's existing codex.py adapter,
not a new integration. The trusted controller uses the installed Codex app
server with cached ChatGPT-managed authentication. Model actions are returned
as structured data; Delphyne owns strategy/tool execution. Quota checks use
the provider's reported windows. Thresholds are study-specific. Token receipts
supply normalized research costs, not subscription invoices. Native Codex
tools are disabled. API fallback is explicit, separately qualified and was
not used by these login studies. Legacy nights used Claude subscription-backed
research sessions and API-backed proof solving; the current two-role login
adapter must not be retroactively attributed to them.

Official authentication and app-server documentation, checked October 2, 2026:
https://learn.chatgpt.com/docs/auth
https://learn.chatgpt.com/docs/app-server

## Presentation and source hashes

Caladea typography, dark-gray body text, bold conclusions, configuration
boxes and vector cost/coverage figures follow the requested ACE evidence
review. Its style.tex and layout.lua are unchanged. No testX statements,
results or protected challenge data were opened. Existing experiments,
protocols, budgets and the reference PDF are preserved.

Paths below are relative to examples/omphalos. source_manifest.json pins
inputs; checkpoint_manifest.json protects the original report and evidence.

- `ladon/ledger.tsv` — `c8fb74d95599d1bbd8d4bdbb9cc13386b943b0f9345dce0a4d2bf8f657219b7d`
- `report/ladon_v2/research-continuation-20260929-r4/development-summary.json` — `8110318a75fc97e34b7ff20b2b233e3af893b8c21029442e447b26a4ebda9cc5`
- `report/ladon_v2/validation-continuation-20260930/summary.json` — `3783fda4fb0fae813c99ddeae015647dcff2ecc0baa0bceb70608ae04e8445d9`
- `report/ladon_v2/validation-continuation-20260930/accounting-and-performance.json` — `77e74cd0220090c0c581672971a1eda524ba8c66a79f0b5ee318eacef92dd3e7`
- `report/ladon_v2/validation-continuation-20260930/audited-attempts.csv` — `96fa0bceeb734cfb53ea47dbcc40b8c9db3f7c0ea9090921494473cb82dc1755`
- `report/ladon_v2/cycles-20260930/summary.json` — `dd978b2b7f033ad8ceab0faa6d97271cdfe4df7d4715fc86e6dd0274b61395bc`
- `report/ladon_v2/cycles-20260930/scheduler-analysis.json` — `a25bb244cf8270344d6339f389199e1b10acdafbedf293907b30ddccd4f5a7fc`
- `report/ladon_v2/cycles-20260930/postrun-replays.json` — `cfaf2b7e411135c8261cd568f158c1a7962afa034b61a96c50d9fdf6549df551`
- `report/ladon_v2/cycles-20260930/control-variation.json` — `50fafb3b922021c256ba5f7139625424fafe3021f0f066f5806141dd16267583`
- `report/ladon_v2/night-20261001/summary.json` — `4a4f81bd604691fd6f643f1d7c40688b99b3e6cc4cfe5de2b279e9d2100c75b5`
- `report/ladon_v2/night-20261001/validation-yield.json` — `ec448b160a942f552889a54d98a5cf4c26c338aad7e62f3a9d103bb477c65285`
- `report/ladon_v2/night-20261001/operational-repairs.json` — `d964898cafd73cc2cdc496cfbc260eac3a1ac3c6e804a5fc1c15647c60acc9fe`
- `report/ladon_v2/night-20261001/request-timing.json` — `2bd6d38138540265eb7ffc93da8acc52153cb8c081a95c09ccc014cb672f0e2d`
- `report/ladon_v2/night-20261001/provider-retry-repair/live-retry-receipts.json` — `860699a7bb0e7d187005940c15b21fb6ee25dd63963089ac9a2627544a336ad3`
- `report/ace_independent_audit/fresh_cells.json` — `e0ff04dcb43e4d5231db1ed7046213d3060160f56faa8399ba67b530c9fb9395`
- `report/ace_independent_audit/study_certification.json` — `6d9eacc398215a3dae33bb97c4e5de953a7ed307bcbc990184fa6b45ce3660de`
- `report/ladon_v2/writing_brief/checkpoints/initial/figure_data.json` — `cc4ac5229d8aea0f1fc8bb92e66f5d0ee784d000da1804db41c3df4dac33f341`
- `report/ace_independent_audit/writing_brief_v2/ACE-V2-evidence-review-2026-10-02.pdf` — `f7313bed7c2f1904415375d836e6e62055c4519066dd80bc33b4b2e983d14811`
- `report/ace_independent_audit/writing_brief_v2/style.tex` — `4e55eb0cd4db40acc0bf55a63082bed139e8686e5d126560af8cd9278f72e64d`
- `report/ace_independent_audit/writing_brief_v2/layout.lua` — `69f6a4aa8497ebd02c6dd3a3ab037e343ad7cb3eafa732ea9c964157db6df81b`
- `experiments/campaigns/ladon_v2/cycles-20260930/study.json` — `84c97b34ffa1f55e175ed2526a536b6e6cb5b90687fb321385d2de054cde5773`
- `experiments/campaigns/ladon_v2/night-20261001/study.json` — `f72f871cbe08c3dae0a5a16e8bffd551729c3348cd8bc52c7e0771d207c7a3f5`
- `experiments/campaigns/ladon_v2/research-continuation-20260929-r4/study.json` — `eeaa1291920c48c351b15e04cc7de2cb7a4066eecb92ef9e5d64e059be828083`
- `docs/ladon_v2_audit.md` — `c92c2d861e1d34ac515e8677a72dd925fad131e3dd21e777d8b6b5eefc11a85f`
- `docs/ladon_cycles.md` — `b5ec70eae3a882642d2afa533c15e6ff8b474f22b07e8d48d1cee650708d0f2e`
- `docs/ladon_night_20261001.md` — `3bcd233c5da50cfb207c3dcd466da634487797d76752632122134c881263c78a`
- `ladon/v2/candidates.py` — `efd9dd7893c29837eabc318e5c4562962153a9608fd73bf2faef9379f9a16d95`
- `ladon/v2/contracts.py` — `274b4982da374b6dd7debd4002e8ab6f053764ce1c1386be336f119911465e39`
- `ladon/v2/sandbox.py` — `9acb45eaa29453c7cfb5e38dc0b892a69b77ed0f0bdb5291ed3727dd0b87df53`
- `ladon/v2/verifier.py` — `f9d0d55366834081fa4e4ef626411fe9ee1a84068c3e84017705895634309a62`
- `ladon/v2/worker.py` — `c13ff6955b5eff7466b7b1b1c6ac2b447917cb670cadad542e3c46cb71b967f5`
- `ladon/v2/journal.py` — `f9dbe29f78393a9423b804b4aa6eadfd3812f2eecada7141812b17db9492612b`
- `report/ladon_v2/implementation-evidence.json` — `0a8050f7866dfb1132020d2e4e5ae1b475c66312e47ed1b3c7433eab2081a19f`
- `experiments/campaigns/ladon_v2/pilot-login-20260921-v2/qualification/journal-export.json` — `145508997d819e03a1f5e6e659de7132b937d754d22660afd426a5d3720f3085`
- `report/ladon_v2/pilot-login-20260928/80f201df164f0a45/summary.json` — `96a18fd09868670dc33b281284ca31157fab5ebe5ad5a8ece807caa6d44c5569`
- `report/ladon_v2/followup-20260928/6739937d8b28bf88/cohort.json` — `9a1810591ea59e54425a34c539fc9e8476eee759ac9fee23890d0b92b1c300fd`
- `report/ladon_v2/readiness-repair-20260928/summary.json` — `233f1d64438f25643a005895f26c0a4640776af78fe7f2e67a8eb47fe2cfa646`
- `report/ladon_v2/output-control-20260928/summary.json` — `9d4e78165bd342bb09b5c87253e0364278688121e041d09c49cf1c4fe4707466`
- `ladon/nights/2026-09-03/night.yaml` — `c8dbe5cf8a3016e2aced0bea229ac6a25df00818410fc7e140cbc3cf2bcd53cf`
- `ladon/nights/2026-09-04/night.yaml` — `1b19c2aa26b5301f36733c73d6ba38bda30d0e356c1925a56a844896d81eb5eb`
- `ladon/nights/2026-09-04b/night.yaml` — `bd602de625257ba8ef73f41ad7da234355bb9bf457a0e6bd2f7fda033b39a4b5`
- `ladon/nights/2026-09-04c/night.yaml` — `dc9986223425daae024e72a2f12b0a3642496e685579bdd17a845a34532e4f2b`
- `ladon/nights/2026-09-04d/night.yaml` — `d4fb2c787509c3424ee161deb664f9c053a7dbe6eff1a7b8b7235c01da656136`
- `ladon/nights/2026-09-04b/hints/h64/arm.yaml` — `596493de0d4bc83df8ceb24c248989728535c83855ddf09f77bdad9790af30a4`
- `ladon/nights/2026-09-04b/hints/h64/verdict.json` — `d21cb319f7606349a0acf5b8e85c9ef2f43fc3bb1f3299fe653ed2f142d011c6`
- `ladon/nights/2026-09-04b/hints/h17/arm.yaml` — `9be8b64f40b405b46fa0700764035562de5d6c87be55db725bfab9fdbc79b58e`
- `ladon/nights/2026-09-04d/hints/h77/arm.yaml` — `27cdb56423549415e1d2051b56c50c193424627da53e2201d1dcdf9f688eb5a2`
- `ladon/nights/2026-09-04d/hints/h77/verdict.json` — `0c91183068fd517477e38fb3041620ff974161df7265b75f459fda9527e36109`
- `ladon/v2/codex.py` — `9662254dbfe699a446ce2578d4e53e7a493161d124729366aad8ee68b66f1e67`
