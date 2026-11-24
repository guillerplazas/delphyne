# Evidence index for the ACE writing brief

The [brief](report.md) uses certified independent-audit model attempts and labelled controller replays. A1 is a fresh evaluation of a previously developed book; no historical performance totals are imported. Full precision is retained below and in figure_data.json.

## E1 Experiment totals

All panels contain forty problems and both repetitions. Failed attempts remain in coverage denominators and cost totals. Preparation is excluded from inference cost.

| Panel | Evidence | Proofs / 80 | Cost ($) | Cost / proof ($) |
|---|---|---:|---:|---:|
| train/A0/0.10 | paid model runs | 63 | 1.71479723 | 0.02721900 |
| train/A2/0.10 | paid model runs | 61 | 1.70933846 | 0.02802194 |
| train/R1/0.10 | paid model runs | 66 | 1.58172861 | 0.02396559 |
| train/O1/0.10 | paid model runs | 64 | 1.49239593 | 0.02331869 |
| train/A0/0.05 | controller replay | 61 | 1.43027771 | 0.02344718 |
| train/A0/0.075 | controller replay | 62 | 1.63883409 | 0.02643281 |
| train/A0/0.09 | controller replay | 62 | 1.70339228 | 0.02747407 |
| train/O1/0.05 | controller replay | 63 | 1.31622431 | 0.02089245 |
| train/O1/0.075 | controller replay | 64 | 1.47520136 | 0.02305002 |
| train/O1/0.09 | controller replay | 64 | 1.48851472 | 0.02325804 |
| validation/B0/0.10 | paid model runs | 49 | 1.86279672 | 0.03801626 |
| validation/A0/0.10 | paid model runs | 56 | 1.75434101 | 0.03132752 |
| validation/A1/0.10 | paid model runs | 57 | 2.00053497 | 0.03509710 |
| validation/A2/0.10 | paid model runs | 52 | 1.91452169 | 0.03681772 |
| validation/P1/0.10 | paid model runs | 50 | 1.70540656 | 0.03410813 |
| validation/S1/0.10 | paid model runs | 55 | 1.95597527 | 0.03556319 |
| validation/B1/0.10 | paid model runs | 49 | 2.39744954 | 0.04892754 |
| validation/B2/0.10 | paid model runs | 52 | 1.80228558 | 0.03465934 |
| validation/O1/0.10 | paid model runs | 56 | 1.67463898 | 0.02990427 |
| validation/A0/0.05 | controller replay | 55 | 1.54628491 | 0.02811427 |
| validation/A0/0.075 | controller replay | 56 | 1.71198751 | 0.03057121 |
| validation/A0/0.09 | controller replay | 56 | 1.75434101 | 0.03132752 |
| validation/O1/0.05 | controller replay | 55 | 1.47902182 | 0.02689131 |
| validation/O1/0.075 | controller replay | 56 | 1.58575407 | 0.02831704 |
| validation/O1/0.09 | controller replay | 56 | 1.63852108 | 0.02925931 |

## E2 Comparisons and uncertainty

The main report uses theorem-clustered 90% intervals. The table also retains the more conservative grouping by proof-method family; these families are broader than literal duplicates. Repetitions are never treated as independent problems. Statistical support requires two-sided p < 0.10; intervals alone are not a verdict. New checker-direction and $0.075 joint comparisons use the same paired bootstrap and inclusive sign-flip procedure as analysis.paired (10,000 bootstrap samples, 50,000 flips, seed 20260919). Both cluster levels reproduce the sealed B2-vs-B1 statistics exactly.

| Comparison | Clusters | Control → treatment | Saving (%) | 90% interval (%) | Two-sided p |
|---|---|---|---:|---|---:|
| checker | theorem | validation/B0/0.10 → validation/A0/0.10 | 5.822198 | -19.269709 to 25.173152 | 0.690446 |
| checker | family | validation/B0/0.10 → validation/A0/0.10 | 5.822198 | -21.409228 to 28.077523 | 0.737865 |
| repairs | theorem | train/A2/0.10 → train/R1/0.10 | 7.465452 | -13.660508 to 23.186965 | 0.533569 |
| repairs | family | train/A2/0.10 → train/R1/0.10 | 7.465452 | -10.854728 to 21.250697 | 0.458091 |
| teacher | theorem | validation/B1/0.10 → validation/B2/0.10 | 24.824880 | 5.984328 to 39.873771 | 0.053299 |
| teacher | family | validation/B1/0.10 → validation/B2/0.10 | 24.824880 | 7.091173 to 40.294018 | 0.060619 |
| author | theorem | validation/A2/0.10 → validation/S1/0.10 | -2.165219 | -38.473388 to 26.854287 | 0.917322 |
| author | family | validation/A2/0.10 → validation/S1/0.10 | -2.165219 | -27.417334 to 15.406454 | 0.872463 |
| validation/A1 | theorem | validation/A0/0.10 → validation/A1/0.10 | -14.033415 | -41.250740 to 8.172206 | 0.410972 |
| validation/A1 | family | validation/A0/0.10 → validation/A1/0.10 | -14.033415 | -34.187527 to 10.013988 | 0.513470 |
| validation/A2 | theorem | validation/A0/0.10 → validation/A2/0.10 | -9.130533 | -42.018244 to 17.442742 | 0.621688 |
| validation/A2 | family | validation/A0/0.10 → validation/A2/0.10 | -9.130533 | -23.400388 to 5.764823 | 0.319134 |
| validation/P1 | theorem | validation/A0/0.10 → validation/P1/0.10 | 2.789335 | -18.762508 to 19.453493 | 0.821164 |
| validation/P1 | family | validation/A0/0.10 → validation/P1/0.10 | 2.789335 | -15.020906 to 15.844725 | 0.845623 |
| validation/S1 | theorem | validation/A0/0.10 → validation/S1/0.10 | -11.493447 | -32.387020 to 8.442557 | 0.397432 |
| validation/S1 | family | validation/A0/0.10 → validation/S1/0.10 | -11.493447 | -34.513437 to 7.770929 | 0.394972 |
| validation/B1 | theorem | validation/B0/0.10 → validation/B1/0.10 | -28.701619 | -58.209523 to -4.082527 | 0.069039 |
| validation/B1 | family | validation/B0/0.10 → validation/B1/0.10 | -28.701619 | -62.842357 to -0.527467 | 0.160437 |
| validation/B2 | theorem | validation/B0/0.10 → validation/B2/0.10 | 3.248403 | -23.951961 to 24.936845 | 0.838243 |
| validation/B2 | family | validation/B0/0.10 → validation/B2/0.10 | 3.248403 | -23.840320 to 26.657017 | 0.845883 |
| train/matched/0.10 | theorem | train/A0/0.10 → train/O1/0.10 | 12.969539 | -1.526284 to 26.108917 | 0.178436 |
| train/matched/0.10 | family | train/A0/0.10 → train/O1/0.10 | 12.969539 | -2.875500 to 24.456196 | 0.208416 |
| train/matched/0.075 | theorem | train/A0/0.075 → train/O1/0.075 | 9.984704 | -2.706763 to 21.544611 | 0.214256 |
| train/matched/0.075 | family | train/A0/0.075 → train/O1/0.075 | 9.984704 | -4.199555 to 20.502154 | 0.243255 |
| train/budget/0.075 | theorem | train/A0/0.10 → train/A0/0.075 | 4.429861 | 0.944113 to 8.279161 | 0.129357 |
| train/budget/0.075 | family | train/A0/0.10 → train/A0/0.075 | 4.429861 | 0.553551 to 7.262464 | 0.250795 |
| train/combined/0.075 | theorem | train/A0/0.10 → train/O1/0.075 | 13.972257 | -0.309322 to 26.673672 | 0.144297 |
| train/combined/0.075 | family | train/A0/0.10 → train/O1/0.075 | 13.972257 | -2.316673 to 25.316132 | 0.194756 |
| train/matched/0.05 | theorem | train/A0/0.05 → train/O1/0.05 | 7.974214 | -1.954577 to 16.812256 | 0.184636 |
| train/matched/0.05 | family | train/A0/0.05 → train/O1/0.05 | 7.974214 | -3.712848 to 17.521785 | 0.269355 |
| train/budget/0.05 | theorem | train/A0/0.10 → train/A0/0.05 | 16.592021 | 8.674930 to 23.090029 | 0.007820 |
| train/budget/0.05 | family | train/A0/0.10 → train/A0/0.05 | 16.592021 | 7.851078 to 22.256795 | 0.062579 |
| train/combined/0.05 | theorem | train/A0/0.10 → train/O1/0.05 | 23.243152 | 10.783721 to 33.437966 | 0.015320 |
| train/combined/0.05 | family | train/A0/0.10 → train/O1/0.05 | 23.243152 | 8.583159 to 32.379297 | 0.044799 |
| validation/matched/0.10 | theorem | validation/A0/0.10 → validation/O1/0.10 | 4.543132 | -10.062564 to 16.591679 | 0.590348 |
| validation/matched/0.10 | family | validation/A0/0.10 → validation/O1/0.10 | 4.543132 | -4.721576 to 14.040154 | 0.425231 |
| validation/matched/0.075 | theorem | validation/A0/0.075 → validation/O1/0.075 | 7.373502 | -6.103458 to 18.650234 | 0.360693 |
| validation/matched/0.075 | family | validation/A0/0.075 → validation/O1/0.075 | 7.373502 | -2.142446 to 17.034485 | 0.219056 |
| validation/budget/0.075 | theorem | validation/A0/0.10 → validation/A0/0.075 | 2.414211 | 0.000000 to 5.826435 | 1.000000 |
| validation/budget/0.075 | family | validation/A0/0.10 → validation/A0/0.075 | 2.414211 | 0.000000 to 5.158896 | 1.000000 |
| validation/combined/0.075 | theorem | validation/A0/0.10 → validation/O1/0.075 | 9.609702 | -5.179877 to 21.274950 | 0.295434 |
| validation/combined/0.075 | family | validation/A0/0.10 → validation/O1/0.075 | 9.609702 | -0.306759 to 17.974904 | 0.132317 |
| validation/matched/0.05 | theorem | validation/A0/0.05 → validation/O1/0.05 | 4.349980 | -7.109354 to 14.863025 | 0.539569 |
| validation/matched/0.05 | family | validation/A0/0.05 → validation/O1/0.05 | 4.349980 | -1.445561 to 11.463808 | 0.270815 |
| validation/budget/0.05 | theorem | validation/A0/0.10 → validation/A0/0.05 | 11.859502 | 3.285416 to 19.441683 | 0.030939 |
| validation/budget/0.05 | family | validation/A0/0.10 → validation/A0/0.05 | 11.859502 | 2.793525 to 18.315692 | 0.063179 |
| validation/combined/0.05 | theorem | validation/A0/0.10 → validation/O1/0.05 | 15.693596 | 0.608649 to 27.974481 | 0.129497 |
| validation/combined/0.05 | family | validation/A0/0.10 → validation/O1/0.05 | 15.693596 | 6.196391 to 22.518258 | 0.035539 |

Budget settings were selected after examining the registered grid. Comparisons at different allowances combine policy and context changes. Matching allowances isolates the serving-time playbook change. They reuse recorded responses and cache charges, not fresh model draws. Controls reused by later R1/P1/O1/S1 blocks leave timing and caching as limitations. Validation was repeatedly used for development.

## E3 Preparation and arm selection

| Book | Learning model | Preparation ($) |
| --- | --- | --- |
| A2 · Full Sol book | Sol-medium | 21.16 |
| P1 · Short Sol book | Sol-medium | 2.10 |
| S1 · Full Luna book | Luna-medium | 1.76 |
| B1 · Plain-source book | Sol-medium | 27.58 |
| B2 · Verified training completions | Sol-medium | 44.72 |
| O1 · Adaptive book | Sol-medium | 23.46 |

Source Generator calls use Luna-medium. Sol-medium supplies the selected learning roles for A2/B1/B2/P1/O1; S1 repeats A2 preparation with Luna-medium. R1 shares A2 paid preparation, plus joint edits by Guille and the coding assistant (confirmed by Guille on 1 October 2026). Human review and local Rocq work have no assigned dollar tariff. A1 preparation cost was not reconstructed; it is not zero. A0/B0 have no learned-book preparation.

| Included arm | Question answered |
|---|---|
| B0 / A0 | Plain versus assisted checker, with identical agentic tools. |
| A1 | Fresh re-evaluation of the earlier selected book; reused validation, no held-out claim. |
| A2 / P1 | Full versus early short preparation recipes; source count, order and terminal review all differ. |
| S1 / A2 | Same sources and preparation procedure, changing Luna/Sol learning models. |
| B1 / B2 | Same plain source attempts; B2 learning additionally receives independently verified automatic completions. |
| R1 / A2 | Three explicit rule corrections on familiar training problems. |
| O1 / A0 | Adaptive training followed by frozen serving. |

The full arm census is fresh_cells.json plus the R1/O1 supplements. Online A2/B1/B2 are pre-update training scores, not frozen deployment results; they supply preparation evidence rather than another headline. Small author pilots selected learning recipes and do not supply headline results. Source attempts supply learning rather than independent validation. Training B1 contains an unknown timeout charge and is excluded from exact-cost figures. Other training panels add no distinct transfer comparison. Historical alternate solver contracts are outside the matched fresh audit. No matched non-agentic solver panel exists here.

## E4 Implementation and historical reasons

Upstream reference: [ACE paper](https://arxiv.org/html/2510.04618v3) and [pinned official repository](https://github.com/ace-agent/ace/tree/82709de050e1db6e6ef2f07bcb0393560b94992a). The paper defines Generator, Reflector and Curator; deterministic incremental merging is inherited. The extra local Auditor is distinct from the reference repository batch reducer.

| Claim | Local evidence |
|---|---|
| Role programs and demonstrations | prove_ace.py, learning.py and learning_v3.py define typed strategies/queries. campaign.context loads only demos/agentic.demo.yaml; _ace_examples redirects Generator examples. Other ACE role demo files target different queries and are not loaded by this audit. |
| Auditor motivation | AuditPlaybook docstring dates the addition to 2 September: earlier books contained unassessed and contradictory advice, without whole-book review. The brief quotes no unreproduced historical performance counts. final_learning.py supplies five batches of source-linked review. |
| Structured merging | ace/ace_playbook.py normalizes sections, matches lexical similarity at 0.90 within a section, allocates stable IDs, and skips additions beyond a character-estimated token allowance. Duplicate matches preserve the existing rule rather than synthesizing a rewrite. These choices differ from formatted text parsing and embedding comparison. |
| Reflector attribution | prove_ace.py preserves the existing proof/tool output contract and identical Generator examples. The Reflector infers rule use; no causal attribution or performance ablation establishes its superiority. |
| Request and dollar allowances | solver.py fixes 32 requests and $0.10. prove_agentic.py explains the shared request pool. minif2f_x.py documents the train-calibrated allowance for harder X problems and retaining a loose cap for later replay. That module is read as source only, never imported. |
| Plain / assisted checking | solver.py and prove_agentic.check_proof_assisted. Assisted checking tries closing tactics and returns a complete script only after goals close; every reported success is independently compiled in study_certification.json. Both variants expose only ReadSkill and SearchRocq. |
| P1 versus A2 | pilot_book_followup.py and full_learning_protocol.json. P1 retains the early eight-source selected recipe; A2 uses forty sources and terminal review. |
| R1 authorship | User confirmation in this conversation: both Guille and the coding assistant. rule_repairs.py and rule_repair_certification.json establish the three edits and compiled probes. They are external to the learned Auditor. |
| O1 preparation | adaptive_frozen_protocol.json freezes the first predefined forty-problem curriculum after scoring and learning each step. No terminal Auditor; training reuse remains familiar. |

Every local path above is relative to examples/omphalos unless it names an audit artifact. Code hashes are in figure_data.json:implementation_sources. Sealed full_learning_protocol.json and author_selection.json establish role models; upstream source URLs and citations are retained in upstream_reference.

## E5 Paper mechanisms and diagnostic evidence

[ACE §2.2–3](https://arxiv.org/html/2510.04618v3#S2.SS2) defines context collapse through repeated rewriting and brevity bias toward generic short advice. The audit has no isolated rewriting or length treatment. Longer and shorter book recipes also change training evidence/order/review.

A2 growth operations: {'added': 59, 'deduped': 0, 'dropped': 0}. These totals describe growth; later Auditor decisions can edit or delete individual rules. No observed deduplication benefit follows from zero duplicate proposals.

context_repair_certification.json preserves validation__P1__amc12a_2008_p4__seed1 and a separately compiled arithmetic repair; the original benchmark failure remains a failure. This concerns context overflow from verifier output, not loss through rewriting. rule_repair_certification.json preserves the Same_set wrong-order failure and corrected success, targeted Rabs repair, and successful nra counterexample. book_signal.json links retained advice to source checks and terminal decisions. The compound R1 experiment cannot identify individual rule effects.

## E6 Curve definitions and category data

Figures 5 and 6 contain all sixteen original/replayed A0/O1 points at $0.05, $0.075, $0.09 and $0.10 across training/validation. Lines join observed settings; no intermediate measurement or smooth response model is inferred. The successful-bill staircase contains one step per successful attempt and divides by all eighty attempts; it does not include failed bills in its x coordinate or simulate a new stopping policy. Costs of failures are printed alongside. The final map uses thirteen validation configurations already introduced; arrows identify comparisons, not chronological stages or causal decompositions of whole recipes.

| Panel | Common successes | A0 bill threshold ($) | O1 bill threshold ($) |
| --- | --- | --- | --- |
| Training | 63/80 | 0.103 | 0.050 |
| Validation | 56/80 | 0.077 | 0.063 |

| Panel | Method | Total cost ($) | Failed-attempt cost ($) |
| --- | --- | --- | --- |
| Training | A0 | 1.715 | 0.999 |
| Training | O1 | 1.492 | 0.859 |
| Validation | A0 | 1.754 | 1.162 |
| Validation | O1 | 1.675 | 1.188 |

Only benchmarks/trainX.txt and benchmarks/validationX.txt are read for category labels. No theorem statements or eager partition loader are needed. The partition generator is cited as source for intended balance, without inspecting testX. Unused testX refers to this audit, not the whole project history.

| Category | TrainX | ValidationX |
| --- | --- | --- |
| IMO | 5 | 5 |
| AIME | 4 | 4 |
| AMC | 11 | 11 |
| Mathd algebra | 9 | 9 |
| Mathd number theory | 9 | 9 |
| Induction | 1 | 1 |
| Stand-alone algebra | 1 | 1 |
| **Total problems** | **40** | **40** |

| Panel | Group | Attempts | Proofs A0 → O1 | Cost A0 → O1 ($) |
| --- | --- | --- | --- | --- |
| Train | Competition | 40 | 30 → 30 | 1.145 → 1.009 |
| Train | Mathd | 36 | 31 → 32 | 0.461 → 0.378 |
| Train | Induction / algebra | 4 | 2 → 2 | 0.109 → 0.105 |
| Validation | Competition | 40 | 28 → 29 | 1.078 → 0.950 |
| Validation | Mathd | 36 | 26 → 26 | 0.519 → 0.575 |
| Validation | Induction / algebra | 4 | 2 → 1 | 0.157 → 0.150 |

## Source integrity

1040 original attempts and 960 replay scenarios reconcile to their full panels and raw hashes. Certified terminal failures stay in the denominators. Lower allowances add no independent attempts. Study seals remain unchanged and rebuilding makes no model calls.

The 80-problem family mapping is sealed by artifact_manifest.json. Raw hashes, exact coordinates, categories, table values and both uncertainty analyses are exported with the report. Earlier audit reports remain untouched.
