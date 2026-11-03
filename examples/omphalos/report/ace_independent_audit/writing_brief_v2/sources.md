# ACE V2 evidence index

Main figures use the independent audit's completed fresh panels and certified controller replays. Appendices identify earlier implementations explicitly. Their archived behavior was replayed, and successful proofs were independently compiled by the audit; these are not fresh replications of model sampling.

## Costs and baselines

Every result includes failed attempts. Preparation is separate. Coverage Δ is relative: 100 × (treatment coverage / baseline coverage − 1); Saved is 100 × (1 − treatment cost / baseline cost). A zero denominator yields no percentage. Percentage-point changes are separately labeled. Each report table states its own baseline.

Independent census: standard US tariff dated 2026-09-19, including recorded cache reads and writes. Reconstructed costs are distinct from the older controller's allowance accounting.

The whole-pipeline comparison uses B0 at $0.10 versus O1 at $0.05 on each partition: train 61→63/80, $1.81116342→$1.31622431 (27.327137% saved); validation 49→55/80, $1.86279672→$1.47902182 (20.602082% saved). It combines automatic completion, the adaptive book and a lower allowance. The matched A0 comparisons remain separate. All 320 original B0/O1 attempts have checked raw hashes; 230 original successes have kernel certificates. The 160 O1/$0.05 certificates retain 118 of those proofs and exactly match the sealed replay rows. The extra training B0 panel is newly displayed, not newly run. These aggregate gains exclude O1's preparation cost; the primary validation cost test is inconclusive. Both cluster analyses appear below.

## Exact panel totals

| Panel | Evidence | Attempts | Proofs | Inference cost ($) |
| --- | --- | --- | --- | --- |
| train/B0/0.10 | paid model runs | 80 | 61 | 1.81116342 |
| train/A0/0.10 | paid model runs | 80 | 63 | 1.71479723 |
| train/A1/0.10 | paid model runs | 80 | 67 | 1.63620742 |
| train/A2/0.10 | paid model runs | 80 | 61 | 1.70933846 |
| train/S1/0.10 | paid model runs | 80 | 63 | 1.70358556 |
| train/R1/0.10 | paid model runs | 80 | 66 | 1.58172861 |
| train/O1/0.10 | paid model runs | 80 | 64 | 1.49239593 |
| train/A0/0.05 | controller replay | 80 | 61 | 1.43027771 |
| train/A0/0.075 | controller replay | 80 | 62 | 1.63883409 |
| train/A0/0.09 | controller replay | 80 | 62 | 1.70339228 |
| train/O1/0.05 | controller replay | 80 | 63 | 1.31622431 |
| train/O1/0.075 | controller replay | 80 | 64 | 1.47520136 |
| train/O1/0.09 | controller replay | 80 | 64 | 1.48851472 |
| train/R1/0.09 | controller replay | 80 | 66 | 1.52289570 |
| validation/B0/0.10 | paid model runs | 80 | 49 | 1.86279672 |
| validation/A0/0.10 | paid model runs | 80 | 56 | 1.75434101 |
| validation/A1/0.10 | paid model runs | 80 | 57 | 2.00053497 |
| validation/A2/0.10 | paid model runs | 80 | 52 | 1.91452169 |
| validation/P1/0.10 | paid model runs | 80 | 50 | 1.70540656 |
| validation/S1/0.10 | paid model runs | 80 | 55 | 1.95597527 |
| validation/B1/0.10 | paid model runs | 80 | 49 | 2.39744954 |
| validation/B2/0.10 | paid model runs | 80 | 52 | 1.80228558 |
| validation/O1/0.10 | paid model runs | 80 | 56 | 1.67463898 |
| validation/A0/0.05 | controller replay | 80 | 55 | 1.54628491 |
| validation/A0/0.075 | controller replay | 80 | 56 | 1.71198751 |
| validation/A0/0.09 | controller replay | 80 | 56 | 1.75434101 |
| validation/O1/0.05 | controller replay | 80 | 55 | 1.47902182 |
| validation/O1/0.075 | controller replay | 80 | 56 | 1.58575407 |
| validation/O1/0.09 | controller replay | 80 | 56 | 1.63852108 |
| budget/nonace/0.10 | reproduced earlier development run | 80 | 47 | 1.67325913 |
| budget/ace/0.10 | reproduced earlier development run | 80 | 46 | 1.63411179 |
| budget/nonace/0.20 | reproduced earlier development run | 80 | 53 | 3.64608320 |
| budget/ace/0.20 | reproduced earlier development run | 80 | 53 | 3.60115333 |
| demos/train/control | reproduced earlier development run | 40 | 28 | 0.76612941 |
| demos/train/package | reproduced earlier development run | 40 | 30 | 0.72748657 |
| demos/validation/control | reproduced earlier development run | 80 | 48 | 1.70587942 |
| demos/validation/package | reproduced earlier development run | 80 | 47 | 1.58958341 |
| reset/control | reproduced earlier development run | 80 | 50 | 1.86442142 |
| reset/ace | reproduced earlier development run | 80 | 50 | 1.65575289 |
| output/nonace/32768 | reproduced earlier development run | 80 | 46 | 1.67164672 |
| output/nonace/8192 | reproduced earlier development run | 80 | 51 | 2.35926838 |
| output/ace/32768 | reproduced earlier development run | 80 | 50 | 1.59180079 |
| output/ace/8192 | reproduced earlier development run | 80 | 45 | 2.38133537 |
| continuation/luna/E/0 | reproduced earlier development run | 8 | 3 | 0.23541657 |
| continuation/terra/E/0 | reproduced earlier development run | 8 | 3 | 2.13522760 |
| continuation/terra/C/0 | reproduced earlier development run | 8 | 4 | 1.93321700 |
| continuation/luna/C/0 | reproduced earlier development run | 8 | 4 | 0.24617105 |
| continuation/luna/E/1 | reproduced earlier development run | 8 | 3 | 0.61413120 |
| continuation/terra/E/1 | reproduced earlier development run | 8 | 7 | 4.38301660 |
| continuation/terra/C/1 | reproduced earlier development run | 8 | 6 | 4.37980180 |
| continuation/luna/C/1 | reproduced earlier development run | 8 | 4 | 0.53170634 |
| continuation/luna/E/2 | reproduced earlier development run | 8 | 3 | 0.63588827 |
| continuation/terra/E/2 | reproduced earlier development run | 8 | 7 | 4.38301660 |
| continuation/terra/C/2 | reproduced earlier development run | 8 | 6 | 4.74753100 |
| continuation/luna/C/2 | reproduced earlier development run | 8 | 4 | 0.57848127 |

## Paired uncertainty

Primary comparisons cluster both replicates by theorem. The alternative analysis uses broader proof-method families. The 90% intervals use a paired cluster bootstrap; two-sided p-values use sign flips of paired cost differences, with inclusive floating-point ties from statistical_review.json. These are different procedures rather than inversion of the same test, so a positive interval can coexist with p >= 0.10. Intervals alone do not override an inconclusive primary test. Neither procedure is the probability that a hypothesis is true. Lower-allowance replays add no independent samples; development selection and train reuse limit generalization.

| Comparison | Grouping | Control | Treatment | Saving (%) | 90% interval | p |
| --- | --- | --- | --- | --- | --- | --- |
| checker | theorem | validation/B0/0.10 | validation/A0/0.10 | 5.8222 | -19.2697 to 25.1732 | 0.690446 |
| checker | family | validation/B0/0.10 | validation/A0/0.10 | 5.8222 | -21.4092 to 28.0775 | 0.737865 |
| repairs | theorem | train/A2/0.10 | train/R1/0.10 | 7.4655 | -13.6605 to 23.1870 | 0.533569 |
| repairs | family | train/A2/0.10 | train/R1/0.10 | 7.4655 | -10.8547 to 21.2507 | 0.458091 |
| teacher | theorem | validation/B1/0.10 | validation/B2/0.10 | 24.8249 | 5.9843 to 39.8738 | 0.053299 |
| teacher | family | validation/B1/0.10 | validation/B2/0.10 | 24.8249 | 7.0912 to 40.2940 | 0.060619 |
| author | theorem | validation/A2/0.10 | validation/S1/0.10 | -2.1652 | -38.4734 to 26.8543 | 0.917322 |
| author | family | validation/A2/0.10 | validation/S1/0.10 | -2.1652 | -27.4173 to 15.4065 | 0.872463 |
| repairs_budget | theorem | train/A0/0.09 | train/R1/0.09 | 10.5963 | -9.2421 to 27.8173 | 0.419752 |
| repairs_budget | family | train/A0/0.09 | train/R1/0.09 | 10.5963 | -11.9775 to 26.9368 | 0.496350 |
| validation/A1 | theorem | validation/A0/0.10 | validation/A1/0.10 | -14.0334 | -41.2507 to 8.1722 | 0.410972 |
| validation/A1 | family | validation/A0/0.10 | validation/A1/0.10 | -14.0334 | -34.1875 to 10.0140 | 0.513470 |
| validation/A2 | theorem | validation/A0/0.10 | validation/A2/0.10 | -9.1305 | -42.0182 to 17.4427 | 0.621688 |
| validation/A2 | family | validation/A0/0.10 | validation/A2/0.10 | -9.1305 | -23.4004 to 5.7648 | 0.319134 |
| validation/P1 | theorem | validation/A0/0.10 | validation/P1/0.10 | 2.7893 | -18.7625 to 19.4535 | 0.821164 |
| validation/P1 | family | validation/A0/0.10 | validation/P1/0.10 | 2.7893 | -15.0209 to 15.8447 | 0.845623 |
| validation/S1 | theorem | validation/A0/0.10 | validation/S1/0.10 | -11.4934 | -32.3870 to 8.4426 | 0.397432 |
| validation/S1 | family | validation/A0/0.10 | validation/S1/0.10 | -11.4934 | -34.5134 to 7.7709 | 0.394972 |
| validation/B1 | theorem | validation/B0/0.10 | validation/B1/0.10 | -28.7016 | -58.2095 to -4.0825 | 0.069039 |
| validation/B1 | family | validation/B0/0.10 | validation/B1/0.10 | -28.7016 | -62.8424 to -0.5275 | 0.160437 |
| validation/B2 | theorem | validation/B0/0.10 | validation/B2/0.10 | 3.2484 | -23.9520 to 24.9368 | 0.838243 |
| validation/B2 | family | validation/B0/0.10 | validation/B2/0.10 | 3.2484 | -23.8403 to 26.6570 | 0.845883 |
| train/A1 | theorem | train/A0/0.10 | train/A1/0.10 | 4.5830 | -16.7471 to 22.2899 | 0.710406 |
| train/A1 | family | train/A0/0.10 | train/A1/0.10 | 4.5830 | -16.7370 to 19.1187 | 0.683326 |
| train/S1 | theorem | train/A0/0.10 | train/S1/0.10 | 0.6538 | -21.9967 to 20.9124 | 0.963021 |
| train/S1 | family | train/A0/0.10 | train/S1/0.10 | 0.6538 | -24.7760 to 19.1433 | 0.963921 |
| train/pipeline/0.05 | theorem | train/B0/0.10 | train/O1/0.05 | 27.3271 | 14.9993 to 38.1881 | 0.003340 |
| train/pipeline/0.05 | family | train/B0/0.10 | train/O1/0.05 | 27.3271 | 15.8790 to 38.8439 | 0.006840 |
| train/matched/0.10 | theorem | train/A0/0.10 | train/O1/0.10 | 12.9695 | -1.5263 to 26.1089 | 0.178436 |
| train/matched/0.10 | family | train/A0/0.10 | train/O1/0.10 | 12.9695 | -2.8755 to 24.4562 | 0.208416 |
| train/matched/0.075 | theorem | train/A0/0.075 | train/O1/0.075 | 9.9847 | -2.7068 to 21.5446 | 0.214256 |
| train/matched/0.075 | family | train/A0/0.075 | train/O1/0.075 | 9.9847 | -4.1996 to 20.5022 | 0.243255 |
| train/budget/0.075 | theorem | train/A0/0.10 | train/A0/0.075 | 4.4299 | 0.9441 to 8.2792 | 0.129357 |
| train/budget/0.075 | family | train/A0/0.10 | train/A0/0.075 | 4.4299 | 0.5536 to 7.2625 | 0.250795 |
| train/combined/0.075 | theorem | train/A0/0.10 | train/O1/0.075 | 13.9723 | -0.3093 to 26.6737 | 0.144297 |
| train/combined/0.075 | family | train/A0/0.10 | train/O1/0.075 | 13.9723 | -2.3167 to 25.3161 | 0.194756 |
| train/matched/0.05 | theorem | train/A0/0.05 | train/O1/0.05 | 7.9742 | -1.9546 to 16.8123 | 0.184636 |
| train/matched/0.05 | family | train/A0/0.05 | train/O1/0.05 | 7.9742 | -3.7128 to 17.5218 | 0.269355 |
| train/budget/0.05 | theorem | train/A0/0.10 | train/A0/0.05 | 16.5920 | 8.6749 to 23.0900 | 0.007820 |
| train/budget/0.05 | family | train/A0/0.10 | train/A0/0.05 | 16.5920 | 7.8511 to 22.2568 | 0.062579 |
| train/combined/0.05 | theorem | train/A0/0.10 | train/O1/0.05 | 23.2432 | 10.7837 to 33.4380 | 0.015320 |
| train/combined/0.05 | family | train/A0/0.10 | train/O1/0.05 | 23.2432 | 8.5832 to 32.3793 | 0.044799 |
| validation/pipeline/0.05 | theorem | validation/B0/0.10 | validation/O1/0.05 | 20.6021 | 1.4533 to 36.5583 | 0.123018 |
| validation/pipeline/0.05 | family | validation/B0/0.10 | validation/O1/0.05 | 20.6021 | 3.0724 to 35.1269 | 0.085198 |
| validation/matched/0.10 | theorem | validation/A0/0.10 | validation/O1/0.10 | 4.5431 | -10.0626 to 16.5917 | 0.590348 |
| validation/matched/0.10 | family | validation/A0/0.10 | validation/O1/0.10 | 4.5431 | -4.7216 to 14.0402 | 0.425231 |
| validation/matched/0.075 | theorem | validation/A0/0.075 | validation/O1/0.075 | 7.3735 | -6.1035 to 18.6502 | 0.360693 |
| validation/matched/0.075 | family | validation/A0/0.075 | validation/O1/0.075 | 7.3735 | -2.1424 to 17.0345 | 0.219056 |
| validation/budget/0.075 | theorem | validation/A0/0.10 | validation/A0/0.075 | 2.4142 | 0.0000 to 5.8264 | 1.000000 |
| validation/budget/0.075 | family | validation/A0/0.10 | validation/A0/0.075 | 2.4142 | 0.0000 to 5.1589 | 1.000000 |
| validation/combined/0.075 | theorem | validation/A0/0.10 | validation/O1/0.075 | 9.6097 | -5.1799 to 21.2750 | 0.295434 |
| validation/combined/0.075 | family | validation/A0/0.10 | validation/O1/0.075 | 9.6097 | -0.3068 to 17.9749 | 0.132317 |
| validation/matched/0.05 | theorem | validation/A0/0.05 | validation/O1/0.05 | 4.3500 | -7.1094 to 14.8630 | 0.539569 |
| validation/matched/0.05 | family | validation/A0/0.05 | validation/O1/0.05 | 4.3500 | -1.4456 to 11.4638 | 0.270815 |
| validation/budget/0.05 | theorem | validation/A0/0.10 | validation/A0/0.05 | 11.8595 | 3.2854 to 19.4417 | 0.030939 |
| validation/budget/0.05 | family | validation/A0/0.10 | validation/A0/0.05 | 11.8595 | 2.7935 to 18.3157 | 0.063179 |
| validation/combined/0.05 | theorem | validation/A0/0.10 | validation/O1/0.05 | 15.6936 | 0.6086 to 27.9745 | 0.129497 |
| validation/combined/0.05 | family | validation/A0/0.10 | validation/O1/0.05 | 15.6936 | 6.1964 to 22.5183 | 0.035539 |
| supplement/money/nonace | theorem | budget/nonace/0.10 | budget/nonace/0.20 | -117.9031 | -157.6740 to -77.0330 | 0.000240 |
| supplement/money/nonace | family | budget/nonace/0.10 | budget/nonace/0.20 | -117.9031 | -154.5529 to -85.1346 | 0.001660 |
| supplement/money/ace | theorem | budget/ace/0.10 | budget/ace/0.20 | -120.3737 | -152.0638 to -84.7077 | 0.000120 |
| supplement/money/ace | family | budget/ace/0.10 | budget/ace/0.20 | -120.3737 | -147.9695 to -87.4777 | 0.000800 |
| supplement/book/0.10 | theorem | budget/nonace/0.10 | budget/ace/0.10 | 2.3396 | -6.5623 to 10.6246 | 0.659567 |
| supplement/book/0.10 | family | budget/nonace/0.10 | budget/ace/0.10 | 2.3396 | -2.9542 to 6.8799 | 0.503050 |
| supplement/book/0.20 | theorem | budget/nonace/0.20 | budget/ace/0.20 | 1.2323 | -12.2536 to 14.0950 | 0.885342 |
| supplement/book/0.20 | family | budget/nonace/0.20 | budget/ace/0.20 | 1.2323 | -10.6322 to 15.1769 | 0.882182 |
| supplement/demos/train | theorem | demos/train/control | demos/train/package | 5.0439 | -8.7331 to 18.3247 | 0.561589 |
| supplement/demos/train | family | demos/train/control | demos/train/package | 5.0439 | -5.6433 to 18.2226 | 0.491150 |
| supplement/demos/validation | theorem | demos/validation/control | demos/validation/package | 6.8174 | -0.6285 to 13.9201 | 0.157177 |
| supplement/demos/validation | family | demos/validation/control | demos/validation/package | 6.8174 | -3.0788 to 14.2967 | 0.269435 |
| supplement/output/32768 | theorem | output/nonace/32768 | output/ace/32768 | 4.7765 | -5.3506 to 13.8108 | 0.436751 |
| supplement/output/32768 | family | output/nonace/32768 | output/ace/32768 | 4.7765 | -4.7748 to 13.4572 | 0.409352 |
| supplement/output/8192 | theorem | output/nonace/8192 | output/ace/8192 | -0.9353 | -8.1173 to 5.4086 | 0.813704 |
| supplement/output/8192 | family | output/nonace/8192 | output/ace/8192 | -0.9353 | -7.8344 to 5.9314 | 0.835343 |
| supplement/output/joint | theorem | output/nonace/8192 | output/ace/32768 | 32.5299 | 24.0620 to 39.4811 | 0.000300 |
| supplement/output/joint | family | output/nonace/8192 | output/ace/32768 | 32.5299 | 26.1355 to 38.0747 | 0.000840 |
| supplement/reset/matched | theorem | reset/control | reset/ace | 11.1921 | -0.3157 to 21.4406 | 0.116958 |
| supplement/reset/matched | family | reset/control | reset/ace | 11.1921 | 1.3309 to 22.3774 | 0.101218 |
| supplement/reset/ordinary | theorem | budget/nonace/0.10 | reset/ace | 1.0462 | -7.8603 to 9.3231 | 0.844163 |
| supplement/reset/ordinary | family | budget/nonace/0.10 | reset/ace | 1.0462 | -8.1392 to 10.2931 | 0.855163 |

## Implementation and demonstrations

The Generator, Reflector, Curator and optional local Auditor are Delphyne programs with typed queries. The audit loads only demos/agentic.demo.yaml. Its learning queries have no matching demonstrations. Earlier prove_ace_learning.py uses learning_examples() and the ace_roles, ace_role_revision and ace_learning demonstration files; source-family exclusion and role matching control selection. Reflection/curation entered the September 14 package; the changed review treatment did not pass its pilot gate. No demonstration-only effect or demonstration benefit for the audit Auditor is identified. Source hashes are pinned in supplement_manifest.json.

prove_agentic.py defines core = ReadSkill + SearchRocq; rich = ReadSkill + InspectAt + TryAutomation; probing additionally exposes TryTactics. Checker completion is a separate code path. The main audit uses core tools, regardless of plain/assisted checking. B0 and A0 are both non-ACE and agentic. No matched reproduced non-agentic main panel is available.

Automation attribution: Guille clarified on 2 October 2026 that the idea emerged from informal AutoResearch work before it was called Ladon. This is the author's account of development history. Repository commit 6fc2ceb69529f6dbdcf03fc1717ae4655df2abcb (11 June 2026) contains check_assisted; the named Ladon loop appears in 064e71b00 (3 September). The paragraph credits integration of automation into Omphalos verification. The [Rocq-MCP automation commit](https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f) and [compiler-guided repair workflow](https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md) establish related upstream mechanisms. runtime/pytanque_utils.py retains a valid prefix when available, probes remaining goals, replays assembled closers and checks Qed before accepting; transport failures need not leave a usable state.

The optional local Auditor was added after inspection found unsupported and contradictory accumulated advice. The full fixed-source A2/B1/B2/S1 recipes enable it; short-book P1 and adaptive O1 omit it. R1 inherits A2's reviewed book, then applies the joint manual edits without a new Auditor run. It reviews source-linked rules, but no isolated Auditor-benefit experiment exists. Structured incremental merging is inherited from ACE; local changes include typed entries, lexical duplicate matching and explicit storage/size checks. Reflector-inferred use preserves the baseline Generator interface and demonstrations. Attribution tags remain model judgments.

Role policies: solver.py uses depth-first search, one model response per decision, baseline demonstrations and the shared 32-request/$0.10 stopping limits. learning.py and workflow.py use depth-first search and up to two requests per structured learning task, stopping at the first parsed answer. campaign.py loads no matching learning-role demonstrations. The main learning author is Sol-medium; S1 substitutes Luna-medium. final_learning.py reviews the fixed-source book in five batches of eight source attempts. core.py and adaptive_frozen.py define the adaptive curriculum and freeze after forty updates without terminal review. These files are hashed in implementation_sources; no search-algorithm ablation is claimed.

## Model assignments and author selection

The evolving-book loop follows [ACE §3](https://arxiv.org/html/2510.04618v3#S3). [ACE §4.2](https://arxiv.org/html/2510.04618v3#S4.SS2) explicitly assigns the same non-thinking DeepSeek-V3.1 to Generator, Reflector and Curator in its main experiments to avoid knowledge transfer from a stronger learning model. Appendix A.1 switches all three roles together; Appendix A.4 separately declares an experiment varying the Reflector while retaining DeepSeek-V3.1 for Generator and Curator. The paper therefore documents these model choices. Our O1 instead uses a Luna Generator and Sol Reflector/Curator during preparation, followed by Luna-only frozen evaluation. Its measured effect combines the complete preparation recipe with any knowledge contributed by Sol; it does not isolate ACE from the learning-model choice.

author_selection.json records an exploratory full-conversation author pilot and selects Sol-medium by solver cost within its coverage tolerance. full_learning_protocol.json and final_learning.py retain that choice for the main fixed-source recipes, while registering S1 as a Luna-medium follow-up with identical A2 source attempts, order and learning/review procedure. adaptive_frozen_protocol.json records O1's Luna/Sol roles and selects the first curriculum order before completion. The larger fixed-source S1/A2 comparison supports a much cheaper preparation option with competitive observed coverage; it is not a matched adaptive comparison. No Luna-authored O1 measurement establishes whether Sol is necessary. The brief uses this pilot only to explain selection history and promotes none of its performance numbers. All three protocol hashes are checked against artifact_manifest.json and exported under preparation_protocol_hashes.

## Fixed-source diagnosis

Appendix G concerns the A2 fixed-source recipe, not every book frozen for serving. Both A2 and O1 freeze their books before evaluation. The exporter reconstructs all A0/A2 validation token fees, initial-input means, cache shares and paired theorem costs from fresh_cells.json, then reconciles them with [fresh_mechanisms.json](../fresh_mechanisms.json). Every original attempt remains in the comparison. These cost decompositions locate the recorded regression; they do not establish why the model took every action or which rule caused a lost proof.

| Quantity | A0 | A2 |
| --- | --- | --- |
| Input fees ($) | 0.94872761 | 1.12521449 |
| Output fees ($) | 0.80561340 | 0.78930720 |

The largest positive paired cost difference is mathd_numbertheory_37: A0 $0.09159039, A2 $0.30433091, extra $0.21274052. Both attempts fail in both arms. The A2 pair uses 56 requests versus A0's 64; its largest serialized feedback has 1,705,029 characters. This concentration remains in the reported panel and motivates caution about repeatability; no favorable exclusion replaces the result.

The [full report's rule diagnosis](../long_report.md#stronger-authors-help-with-some-errors-but-still-need-verification) traces A2 rocq-00058 to source step 39, mathd_algebra_224, and terminal audit 4. The Reflector suggests an unverified repair, the Curator describes it as established by verifier evidence, and the Auditor retains it. [rule_repair_certification.json](../rule_repair_certification.json) pins the source chain and compiler/source hashes: same_set_learned_imports fails; same_set_repaired_imports compiles. The Rabs_right and positive-multiplication probes establish separate incorrect/overbroad instructions. Missing-import drafts are explicitly excluded. This is local executable evidence, not causal attribution for all validation losses. Appendix C retains the exact joint manual intervention and its training-only outcome.

Fixed-source helpful/harmful tags describe retrospective compatibility with book-free trajectories; they are not observations of the Generator following the evolving advice. The absence of that training feedback is a hypothesis about underperformance, not an isolated treatment effect. O1 changes trajectories, order and terminal review as well as adaptation. All main preparations already use the repaired role parser; the historical serialization defect in Appendix F is not assigned as the cause of A2's current regression.

## Preparation and manual corrections

| Book | Learning model | Preparation ($) |
| --- | --- | --- |
| A2 | Sol-medium | 21.16027059 |
| P1 | Sol-medium | 2.09789942 |
| S1 | Luna-medium | 1.75535689 |
| B1 | Sol-medium | 27.57797978 |
| B2 | Sol-medium | 44.71989878 |
| O1 | Sol-medium | 23.46235247 |

R1 reuses A2 preparation and unpriced joint work by Guille and the audit coding assistant, as confirmed by the user. rule_repairs.py and rule_repair_certification.json identify rocq-00009, rocq-00024 and rocq-00058. Import-aware corrected probes are authoritative; initial drafts missing imports are excluded. The performance comparison bundles all three edits on familiar training problems. O1 instead freezes the first preselected online_A2 curriculum after 40 updates; its book never imports R1. adaptive_frozen_protocol.json and the final curriculum event record the dependency chain.

| Rule | Exact corrected instruction |
| --- | --- |
| rocq-00009 | WHEN an induction hypothesis `a < b` must be multiplied by a real factor with `0 < f`, DO first try `nra` on the required polynomial inequality. If it does not close, derive `a * f < b * f` explicitly with `Rmult_lt_compat_r`, then use `nra` for the remaining algebra. PROVIDED the factor is strictly positive; explicit monotonicity is a fallback, not a universal requirement. |
| rocq-00024 | WHEN `H : Rabs x = c` must yield a polynomial square fact, DO assert `Rabs x = Rabs c` using `rewrite (Rabs_right c) by lra; exact H`, apply `Rsqr_eq_asb_1`, then `unfold Rsqr` in the result before `nra`. PROVIDED `0 <= c`; target `c` explicitly so rewriting does not instead demand the unknown sign of `x`. |
| rocq-00058 | WHEN `apply Extensionality_Ensembles` leaves `Same_set U A B`, DO use `unfold Same_set; split; intros x Hx`, then prove membership in the other set separately in each direction. PROVIDED the current goal is the generated `Same_set`; its unfolded form is a conjunction of two inclusions, so split before introducing an element. |

## Supplemental evidence

Supplemental tables reconstruct 1040 full-panel attempts plus 96 cumulative continuation observations from 61 execution directories. Exact result/cache hashes are checked against the independent development census. All displayed successes must appear in historical_proof_certification.json. The earlier campaign replay records cover every displayed directory, including the exact rejected-dispatch prefix of one capacity failure. That failure remains in the denominator at levels 1 and 2. Cumulative levels are never summed as independent spending.

Budget appendix: ace_economy_20260916 and ace_economy_budget_20260916, validation only; 64 requests and 300 verifier seconds. The book/control and allowance comparisons use matched configurations, with controls separated in time. The earlier policy reserves a possible next response before admission; the main audit stops after a crossing request. The nominal dollar limits therefore have different operational meanings.

Continuation appendix: ace_capacity_20260912, eight selected trainX problems. C has no book; E uses one source-corrected Terra-authored book. Both use version-2 goal visibility. L0: 64 requests/300 verifier seconds, $0.10 Luna or $1 Terra. L1 doubles money; L2 retains L1 money and raises requests/verifier time to 128/600. The prompt preserves its original advertised turn allowance to replay the prefix. No paid prefix is counted twice within a cumulative result. This joint extension is not a request-only ablation.

Output/session appendix: ace_x3_reproduction_20260918 supplies all 320 factorial attempts, with output-token limits 32768/8192 crossed with the same old book/empty context. Separate replay certificates cover every cell. ace_economy_session_20260916 supplies the 80 matched non-ACE reset controls; ace_economy_20260916 supplies ACE reset and ordinary controls. The original admission controller and independent cache-write-aware cost reconstruction are different ledgers. The output-cap diagnosis is a saved-admission sensitivity analysis, not a fresh counterfactual run. Corresponding source data are in reproduction_output_cap_diagnosis.json.

## Learning economics and reliability

B1 already supplies original proposals and Rocq feedback from forty saved Luna attempts with plain checking. B2 uses these identical sources and appends successful automatically found completions in training_only_completion. teacher.py invokes bounded tactic probes without a model, rechecks successful scripts with plain Rocq checking and independently compiles them. Original source scores are unchanged. Both books use Sol learning/review and Luna evaluation with plain checking. The intervention is extra evidence during preparation; manual R1 edits are unrelated. Longer learning inputs increase preparation cost. The validation cost saving has p < 0.10 under both theorem/family analyses, while the coverage interval touches zero. fresh_mechanisms.json records fewer capped responses; this is an observed mechanism, not identification of a causal individual rule. A0 remains the stronger observed overall pipeline.

S1 versus A2 preserves fixed source attempts and authoring procedure, substituting Luna for Sol. Preparation totals include source generation. It does not test a Luna-authored O1. Online recipes use two orders of forty trainX problems and pay all forty updates per order, including the final one. Their 240 solver caches/results are independently hashed and reconciled to final_economics.json; learning receipts are covered by receipt_certification.json. All three tables retain the full operational learning bill. O1 preparation is one preselected online curriculum, frozen before evaluation.

| Cache diagnostic cost | Original ($) | Repeated ($) | Saving (%) |
| --- | --- | --- | --- |
| Six input fees | 2.46374700 | 1.97101200 | 19.999416 |
| Six total fees | 2.67410700 | 2.17173200 | 18.786645 |

The six cache-policy calls were already completed during the independent study. learning_cache_protocol.json preselects full_A2 reflection/curation at steps10/30 and reviews0/4. The exporter checks all twelve raw response hashes and requires exact payload equality except prompt_cache_options. Same input tokens and no reads/writes isolate the input tariff; output lengths/content vary. Six parseable outputs do not establish semantic equivalence or downstream proof performance. No full preparation bill is retrospectively reduced. Solver history can benefit from caching; this policy concerns one-shot learning requests.

Parser diagnostics are sealed in parser_diagnostic.json, monolithic_parser_certification.json and parser_replay_certification.json. Previously valid role values are preserved. The monolithic repair tests saved serialization only, not future adaptive prompts. The proof-extraction replay changes zero benchmark records and retains the entire capped-response charge. context_repair_certification.json separately checks a structural proof repair; it does not repair the original failed trajectory or isolate knowledge loss.

## Review coverage and disposition

The final pass reviewed the long/short independent reports, diagnosis, all 26 matched historical contrasts, all 17 original historical contrasts, budget frontiers, fresh frozen/online recipes, preparation diagnostics and certificates. The table below accounts for all 43 historical comparisons; the sealed original files contain the full panel definitions. Numerical entries are descriptive inventory, not additional promoted performance claims. Reviewed p-values used in the report come from statistical_review.json or the identical paired implementation, never superseded narrative estimates.

| Evidence family | Location | Decision |
| --- | --- | --- |
| Automation; fixed/adaptive books | Figures 1–2 | Matched fresh core panels retained. |
| B2 versus B1; S1 versus A2; six cache calls | Main learning page | Promoted with preparation costs and diagnostic scope. |
| O1 and A0 allowance replay | Figures 3–4 | Training and validation clearly separated. |
| Other frozen books and online bills | Appendix B | Serving and ongoing learning accounted separately. |
| Manual R1 edits and $0.09 replay | Appendix C | Training diagnostic with human input. |
| Larger money/request limits; output/reset | Appendix D | Reproduced earlier controllers kept separate. |
| Parsing and oversized feedback | Appendix F | Saved-output/compiled-proof diagnostics; no score replacement. |
| A2 cost regression and retained false advice | Appendix G | Matched cost decomposition and checked local defects; no individual-rule coverage attribution. |
| Paired cost uncertainty and transfer limits | Appendix H | Primary theorem analysis retained alongside family sensitivity, for both assisted and plain baselines. |
| Short-book pilot headline | Appendix B | Full repeat did not sustain the pilot advantage. |
| Older 55.5% bounded headline | Excluded | Its matching development baseline is absent from this independent census; no independently reconciled paired claim. |
| Training B1 exact cost | Excluded | Unresolved invoice interval; never rendered as an exact bill. |
| New Luna adaptive authorship; demo-only benefit | Appendix I, Q3/Q5 | No matched result available. |

| Historical contrast | Proofs control → arm | Saved (%) | Disposition | Reason |
| --- | --- | --- | --- | --- |
| attribution_terra/train | 33/40 → 32/40 | 8.24 | Evidence index | Different solver cost class; the separate capacity diagnostic appears in D.2. |
| attribution_terra/validation | 29/40 → 30/40 | 2.39 | Evidence index | Different solver cost class; the separate capacity diagnostic appears in D.2. |
| economy/ace_vs_ordinary | 47/80 → 46/80 | 2.34 | Appendix D.1 | Matched book and money controls retained. |
| economy/session_vs_ordinary | 47/80 → 50/80 | 1.05 | Appendix D.4 | Both ordinary and reset controls retained. |
| economy/views_vs_ordinary | 47/80 → 49/80 | 0.73 | Evidence index | Earlier recipe; fresh matched panels lead the main report. |
| economy/budget_matched | 53/80 → 53/80 | 1.23 | Appendix D.1 | Matched book and money controls retained. |
| economy/session_matched | 50/80 → 50/80 | 11.19 | Appendix D.4 | Both ordinary and reset controls retained. |
| refinement/matched | 48/80 → 45/80 | 4.42 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| refinement/matched_compact | 46/80 → 47/80 | 1.20 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| refinement/matched_reset | 52/80 → 52/80 | -3.15 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| refinement/matched_reset_compact | 46/80 → 46/80 | 8.07 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| refinement/ace_compact_vs_ordinary | 48/80 → 47/80 | 1.90 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| refinement/ace_reset_vs_ordinary | 48/80 → 52/80 | -6.57 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| refinement/ace_reset_compact_vs_ordinary | 48/80 → 46/80 | -4.58 | Evidence index | Control-dependent trade-offs; reset control lesson retained in D.4. |
| sanitized/ace_selected_vs_agentic | 51/80 → 46/80 | -4.83 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| sanitized/ace_coverage_vs_agentic_coverage | 54/80 → 55/80 | -3.77 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| sanitized/ace_coverage_vs_agentic | 51/80 → 55/80 | -33.13 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| thesis/ace_historical_vs_nonace_ordinary | 51/80 → 52/80 | -33.73 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| thesis/ace_selected_vs_nonace_ordinary | 51/80 → 51/80 | -31.50 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| thesis/ace_historical_vs_nonace_matched | 49/80 → 52/80 | 4.86 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| thesis/ace_selected_vs_nonace_matched | 49/80 → 51/80 | 6.44 | Evidence index | No cost advantage over the ordinary reference; matched-control gains remain in this index. |
| reproduction/32768 | 46/80 → 50/80 | 4.78 | Appendix D.3 | Complete output-limit factorial retained. |
| reproduction/8192 | 51/80 → 45/80 | -0.94 | Appendix D.3 | Complete output-limit factorial retained. |
| historical_online/x-online | 54/80 → 56/80 | -27.61 | Evidence index | The independent study's complete online recipes and learning bills are in B. |
| historical_online/x-online-warm | 54/80 → 50/80 | -30.29 | Evidence index | The independent study's complete online recipes and learning bills are in B. |
| historical_online/x3-online | 54/80 → 55/80 | 3.01 | Evidence index | The independent study's complete online recipes and learning bills are in B. |
| ace_x_validation_ace_digest_table_rv2_agentic/0901fa2399 | 54/80 → 51/80 | -13.67 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x3_mono_rv3_agentic/295d01d847 | 54/80 → 55/80 | -18.55 | Appendix F | Serialization diagnosis retained; original score cannot isolate context collapse. |
| ace_x_validation_ace_x3_noreflect_agentic/cdb974bf15 | Incomplete | — | Evidence index | Incomplete paired panel; excluded from outcome claims. |
| ace_x_validation_ace_x3_noreflect_rv3_agentic/06f0e59c83 | 54/80 → 57/80 | 4.43 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x3_offline_agentic/cdb974bf15 | Incomplete | — | Evidence index | Incomplete paired panel; excluded from outcome claims. |
| ace_x_validation_ace_x3_offline_agentic/2eec2a7972 | Incomplete | — | Evidence index | Incomplete paired panel; excluded from outcome claims. |
| ace_x_validation_ace_x3_offline_e3_rv3_agentic/87aec20baa | 54/80 → 53/80 | 4.41 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x3_offline_rv2_agentic/2eec2a7972 | 54/80 → 56/80 | -30.81 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x3_offline_rv3_agentic/673dfedeb5 | 54/80 → 57/80 | -2.34 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x3_strong_rv3_agentic/5292b1c046 | 54/80 → 55/80 | -3.02 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x4_offline_rv3_agentic/a76d170a47 | 54/80 → 55/80 | -9.00 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x5_offline_rv2_agentic/59501c17e3 | 54/80 → 53/80 | 5.77 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_ace_x5_offline_rv3_agentic/7089591d9b | 54/80 → 53/80 | -25.97 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_agentic/cdb974bf15 | 54/80 → 54/80 | -14.51 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_agentic/04c28bbac7 | Incomplete | — | Evidence index | Incomplete paired panel; excluded from outcome claims. |
| ace_x_validation_agentic/f4db233fbc | 54/80 → 50/80 | -27.55 | Evidence index | Earlier overlapping recipe; no fresh main-study ablation of this change. |
| ace_x_validation_agentic/f50d1572de | Incomplete | — | Evidence index | Incomplete paired panel; excluded from outcome claims. |

## Paper mechanisms and figure definitions

[ACE §2.2–3](https://arxiv.org/html/2510.04618v3#S2.SS2) and the [pinned repository](https://github.com/ace-agent/ace/tree/82709de050e1db6e6ef2f07bcb0393560b94992a) define the reference mechanisms. A2 growth added 59 rules without duplicate merges or size rejections; later review could edit selected entries. The audit has no matched whole-memory rewriting treatment or length-only treatment. context_repair_certification.json concerns oversized verifier feedback on the original P1 failure, not context collapse through rewriting. A separately compiled repair never replaces that failed benchmark outcome.

Figure 3 shows all sixteen recorded A0/O1 settings at $0.05, $0.075, $0.09 and $0.10 across training/validation. Lines connect measured settings without extrapolation. Figure 4 shows eight configurations previously introduced in the main story. Filled markers are original samples; open markers are controller replays. The successful-cost staircase and duplicate nominal-allowance figure remain in V1; they are not figures in V2.

Three workflow diagrams explain rule additions, fixed-source learning and adaptive learning. The first concerns growth updates, not later Auditor edits. Fixed-source learning reads forty attempts recorded without a book; adaptive learning lets each updated book guide the next source attempt. Both freeze the book for evaluation. The diagrams introduce no new measurements.

## Integrity and reproduction

Run python -m experiments.ace_independent_audit.writing_brief_v2 --check from examples/omphalos. It validates source seals, the three author/preparation protocols, raw hashes, complete panels, paired identities, the A0/A2 diagnosis, whole-pipeline proof/replay certificates, supplemental replay/proof coverage, six cache-diagnostic payload pairs, the exact open-question quotations, the 37-file V1 checkpoint and all five earlier dated V2 PDF checkpoints. Rebuild without --check; no API or prover launch occurs. Both Codex and Claude Code use the same commands.

The user explicitly authorized reading benchmarks/testX.txt for category counts. The standalone writing_brief_v2_evidence.py --test-composition check command verifies only this list; the exporter reads its pinned aggregate record and retains the experiment package's closed-data guard. No listed statements, test results, protected challenge data, mixed seals or eager benchmark loaders are accessed. No test theorem identities are exported or joined to results. All experimental evidence remains scoped to trainX/validationX. The list hash and counts are in test_partition_composition.json and category_analysis.partitions.test; detailed source hashes and coordinates are in figure_data.json. checkpoint.json preserves the original exporter and report hashes.

## Unresolved claim inventory

Appendix I groups repeated limitations into fifteen proposed studies. This inventory retains the exact report wording, with Markdown emphasis removed. These are proposed comparisons, not completed results. Each quote is checked against report.md on every build. Scope definitions and missing historical records are listed separately below.

| Section | Exact statement | Proposed study |
| --- | --- | --- |
| Opening summary | “preparation cost and uncertain transfer remain limits.” | [Q1](report.md#q1), [Q14](report.md#q14) |
| Decision 2 | “its independent benefit remains unmeasured.” | [Q4](report.md#q4) |
| Decision 4 | “we have not measured how accurately the Reflector assigns helpful or harmful labels.” | [Q8](report.md#q8) |
| Experiment setup | “We kept these limits fixed for comparison; they were not optimized.” | [Q11](report.md#q11) |
| Experiment setup | “A comparable reproduced non-agentic panel is unavailable here.” | [Q15](report.md#q15) |
| Partition composition | “Category counts do not imply equal difficulty” | [Q2](report.md#q2) |
| Figure 1 | “Spending varies widely across problems, so the cost saving is still uncertain.” | [Q1](report.md#q1) |
| Learning workflows | “O1 measures the whole preparation recipe, including any knowledge Sol contributes, so it does not isolate ACE's effect from that model choice.” | [Q3](report.md#q3) |
| Figure 2 | “A consistent benefit has not been established.” | [Q1](report.md#q1) |
| Figure 2 | “A2 and O1 change whole preparation recipes, including training attempts, order and review; this does not isolate the benefit of one learning step.” | [Q4](report.md#q4) |
| Figure 2 | “The figures show reuse costs, not an overall saving after preparation.” | [Q14](report.md#q14) |
| B1/B2 comparison | “the proof-count gain remains uncertain.” | [Q6](report.md#q6) |
| B1/B2 comparison | “individual rules' effects remain unknown.” | [Q7](report.md#q7), [Q8](report.md#q8) |
| Why Sol was used for learning | “this does not test Luna in the adaptive recipe.” | [Q3](report.md#q3) |
| Why Sol was used for learning | “Sol is part of the measured adaptive recipe; its necessity has not been established.” | [Q3](report.md#q3) |
| Learning cache costs | “This diagnostic establishes no proof-success effect” | [Q13](report.md#q13) |
| Figure 3 | “do not predict unmeasured budgets” | [Q11](report.md#q11) |
| Combined contribution | “The primary validation tests remain inconclusive.” | [Q1](report.md#q1) |
| Combined contribution | “their repeatability on new problems is uncertain.” | [Q1](report.md#q1) |
| Insights: mathematical groups | “The induction/algebra group contains too few problems for a broad conclusion.” | [Q2](report.md#q2) |
| Insights: control | “Neither pattern establishes that one component will dominate on new problems.” | [Q1](report.md#q1), [Q12](report.md#q12) |
| Insights: preparation | “a cheaper learning call alone does not establish a better playbook.” | [Q3](report.md#q3), [Q13](report.md#q13) |
| Insights: manual corrections | “Its improvement on training problems cannot identify which edit helped, and does not measure automatic learning.” | [Q7](report.md#q7) |
| Context collapse | “We cannot isolate the paper's context-collapse mechanism: there is no valid matched comparison with whole-book rewriting.” | [Q9](report.md#q9) |
| Context collapse | “it does not establish that useful learned knowledge disappeared during rewriting.” | [Q9](report.md#q9) |
| Context collapse | “Whether it prevented knowledge loss during rewriting remains unmeasured.” | [Q9](report.md#q9) |
| Brevity bias | “The short book's losses cannot be attributed to brevity alone.” | [Q10](report.md#q10) |
| Brevity bias | “length alone is not the tested cause.” | [Q10](report.md#q10) |
| Brevity bias | “The diagnostic implicates advice quality, without identifying individual coverage effects.” | [Q7](report.md#q7), [Q8](report.md#q8) |
| Brevity bias | “Its correctness and applicability still need checking.” | [Q7](report.md#q7), [Q8](report.md#q8) |
| Overall conclusion | “transfer is uncertain and learning costs are additional.” | [Q1](report.md#q1), [Q14](report.md#q14) |
| Overall conclusion | “whether it is needed to prepare the adaptive book remains untested.” | [Q3](report.md#q3) |
| Appendix A | “the independent benefit of demonstrations remains unproven.” | [Q5](report.md#q5) |
| Appendix A | “The lower validation bill remains exploratory; these variants do not establish a benefit for the Auditor used in the main experiments.” | [Q4](report.md#q4), [Q5](report.md#q5) |
| Appendix B | “These findings do not establish an overall improvement over the assisted non-ACE baseline.” | [Q1](report.md#q1), [Q6](report.md#q6), [Q14](report.md#q14) |
| Appendix B | “this does not test Luna authorship of adaptive O1.” | [Q3](report.md#q3) |
| Appendix B | “Recovering that expense needs substantial reuse and persistent savings; it has not been demonstrated by these small panels.” | [Q14](report.md#q14) |
| Appendix C | “Generalization and the effect of each edit remain untested” | [Q1](report.md#q1), [Q7](report.md#q7) |
| Appendix C | “A valid instruction does not necessarily improve future proof search.” | [Q7](report.md#q7) |
| Appendix C | “This remains a useful diagnostic of advice quality, with manual input and uncertain transfer.” | [Q1](report.md#q1), [Q7](report.md#q7) |
| Appendix D | “the studies do not isolate the effect of increasing requests alone.” | [Q11](report.md#q11) |
| Appendix D | “Replaying recorded responses does not measure how a new model sample would behave today.” | [Q1](report.md#q1) |
| Appendix D | “not held-out confirmation or evidence that higher allowances are always better.” | [Q1](report.md#q1), [Q11](report.md#q11) |
| Appendix D | “not isolate the request limit or establish a limit to either model's capability.” | [Q11](report.md#q11) |
| Appendix D | “they do not predict what new responses would be under another policy.” | [Q12](report.md#q12) |
| Appendix D | “Neither matched ACE comparison establishes a consistent cost saving.” | [Q1](report.md#q1), [Q12](report.md#q12) |
| Appendix D | “The cost tests remain inconclusive.” | [Q1](report.md#q1), [Q12](report.md#q12) |
| Appendix E | “these experiments do not compare alternative search algorithms.” | [Q15](report.md#q15) |
| Appendix F | “Saved replies repaired; future learning untested.” | [Q9](report.md#q9), [Q13](report.md#q13) |
| Appendix F | “This does not reconstruct the future prompts or books that a repaired adaptive run would produce.” | [Q9](report.md#q9), [Q13](report.md#q13) |
| Appendix F | “limiting the whole feedback payload remains a useful follow-up.” | [Q13](report.md#q13) |
| Appendix G | “cannot attribute every lost proof to a rule.” | [Q7](report.md#q7), [Q8](report.md#q8) |
| Appendix G | “helpful/harmful labels are retrospective model judgments.” | [Q8](report.md#q8) |
| Appendix G | “Missing feedback from trying the new advice is a plausible limitation, but its effect was not isolated.” | [Q4](report.md#q4) |
| Appendix G | “does not prove that adaptation alone fixes these failures.” | [Q4](report.md#q4) |
| Appendix H | “The observed proofs and bills are verified; repeatability remains uncertain.” | [Q1](report.md#q1) |
| Appendix H | “transfer to new problems is not established.” | [Q1](report.md#q1) |
| Appendix H | “A saving on these problems need not recur on another set or with new model responses.” | [Q1](report.md#q1) |
| Appendix H | “primary validation test remains inconclusive (p = 0.123)” | [Q1](report.md#q1) |
| Appendix H | “A claim about reliable transfer needs a new, separately planned evaluation.” | [Q1](report.md#q1) |

### Evidence boundaries and archival gaps

| Section | Exact statement | Treatment |
| --- | --- | --- |
| Appendix B | “its preparation cost is unknown” | Recover original A1 receipts; retain unknown if unavailable. A new run cannot establish its historical expense. |
| Larger-limits note | “Their implementations differ, so they cannot extend the main curves directly.” | Keep old controllers separate; Q11/Q12 propose direct comparisons under controlled settings. |
| Tools and checking | “No; richer toolset only” | TryAutomation is not used by the reported core-tool agent. Tool availability is a scope fact, not evidence about its usefulness. |
| Whole-package comparison | “These gains combine all three changes; preparation is additional.” | Do not attribute the whole gain to ACE or include it as an overall saving after learning. Q1/Q14 test repeatability and full economics. |
| Appendix F | “These are engineering diagnostics; their recovered outputs do not replace any benchmark outcome in this report.” | Original outcomes stay immutable; Q13 proposes new controlled evaluations. |
| Experiment setup | “No testX performance is reported here.” | Evidence scope; neither this revision nor the roadmap accesses closed test or protected challenge data. |
| Appendix H | “eighty attempts are not eighty independent problems.” | Statistical design condition: keep repeated attempts clustered. It is not an unresolved hypothesis. |
| Appendix H | “These are different procedures” | Bootstrap intervals and sign-flip tests answer differently constructed statistical questions; this is a methodological explanation, not a missing experiment. |
