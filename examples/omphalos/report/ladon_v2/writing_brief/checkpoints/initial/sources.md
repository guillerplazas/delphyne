# Ladon brief: evidence and reproduction

The PDF has four sections. This source index is separate from its narrative.
All amounts, counts and plotted coordinates are exported in figure_data.json.
cells.csv contains 896 unique Ladon solver opportunities and the 160 separate
API baseline attempts used for automatic completion. It contains no new runs.

## Accounting boundaries

- Original study: 12 qualification + 240 training + 240 validation = 492.
  The R4 report supplies qualification/training; the final continuation's
  audited CSV replaces its partial validation snapshot. Inherited admissions
  are counted once: 4,091 + 3,501 = 7,592. Its cost includes four diagnostic
  requests. Earlier pilot costs, historical patch preparation and the three
  previous output-control diagnostics are outside this row.
- Three cycles: 24 qualification + 48 training + 32 validation = 104.
  The unrun final 16-cell validation allowance is not an executed experiment.
- October 1 night: 12 qualification + 48 training + 240 validation = 300.
  Two research requests are excluded from the solver denominator.
- Combined selected scope: 896 solver opportunities, 879 complete,
  15 censored and two failed; thirteen research requests and twelve accepted
  implementations. These are repeated uses of development problems.
- Normalized login costs and API charges are different resources. All quoted
  costs include unsuccessful attempts within their stated scope. A missing
  receipt is never imputed. A lower-bound cost cannot produce a saving claim.
- The replay audit rows cover 104 cycle attempts, 236 completed original
  validation attempts and 289 completed night attempts. They do not claim
  complete replays for all 896 opportunities. Four mismatches remain.

## Interpretation

The original ideas were supplied to the researcher. Proposal authorship,
mechanism activation, practical retention, statistical support and default
promotion are separate claims. An inactive mechanism earns no attribution
for a cheaper stochastic trajectory. None of the recent candidates is promoted.
The chapter's relative coverage change is (candidate/control - 1) × 100;
spending saved is (1 - candidate/control) × 100. Coverage percentage points
are explicitly named. Cost intervals use the archived analysis, unchanged.

The automatic-completion comparison is B0 versus A0 from the independent
ACE audit. It contains forty validationX theorems, two draws and the same
core tools. Checker assistance and its instructions change together. Costs
are the audit's reconstructed cache-write-aware API fees. Each selected
successful cell belongs to its independent kernel certificate. The exporter
reconciles all 160 cell costs against their saved ledgers and the reference
report. These are reused empirical model runs, not new repetitions.

The October 1 fresh finalist has training evidence only. Existing candidates
were ported onto the night's common control. Cross-campaign differences are
not paired effects. The qualified serial/four-worker profile uses independent
stochastic trajectories. The wall-time figure partitions recorded stop-to-
first-resumption intervals from other elapsed time; the latter is not a CPU
or provider-service measurement. Engineering supervision is not in model cost.

## Provenance and reference style

The original repository comparison uses Karpathy's program.md at commit
228791fb499afffb54b46200aca536f79142f117:
https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md
Its five-minute training loop, editable train.py, fixed prepare.py and scalar
keep/revert rule were checked against the primary source on October 2, 2026.

The early informal AutoResearch origin of automatic completion is supplied
by Guille and recorded in the requested ACE evidence-review PDF. It is not
inferred from a named Ladon commit. Predecessor implementations:
https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f
https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md

The presentation follows ACE-V2-evidence-review-2026-10-02.pdf: Caladea,
dark-gray prose, bold black conclusions, restrained gray/teal figures,
configuration boxes and tables next to their plots. style.tex and layout.lua
are copied from that report; neither the ACE report nor any experiment is
modified. No testX list, statement, result or protected challenge is opened.
The reference figure-data file contains previously authorized composition
counts; this exporter only uses its completion panels and cost uncertainty.

## Source hashes

Paths are relative to examples/omphalos. source_manifest.json pins every
input below. Rebuilds refuse drift and preserve the manually edited prose.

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
- `report/ace_independent_audit/writing_brief_v2/figure_data.json` — `2acbee827541a932d7e0a31e33b1ff55c79f6946ecbea294f6b55e1fa3b95fc7`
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
