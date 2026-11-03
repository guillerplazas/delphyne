# ACE in Omphalos

We adapted Agentic Context Engineering (ACE) to Rocq theorem proving in
Delphyne. **Automatic proof completion and spending control** provide clear
practical improvements in the observed runs. Adaptive ACE (the solver uses
a playbook updated after each training attempt) adds **smaller inference
savings**. The learned book is then frozen for evaluation; preparation cost
and uncertain transfer remain limits.

## Four implementation decisions

### 1 Express each role as a Delphyne program

We implemented the `Generator`, `Reflector`, `Curator` and our optional
`Auditor` as Delphyne oracular programs: **code defines the workflow** and models answer
explicit typed queries.
**Separate policies choose models, search and budgets**, so these choices can
change without rewriting each role's task.
The `Generator` **reuses baseline demonstrations**; Appendices A and E explain
the examples and policies used by the learning roles.

### 2 Add an optional final review

Earlier inspection found **unsupported and contradictory advice**, so we
implemented an optional `Auditor` that checks the accumulated book against
its source attempts.
The full fixed-source recipes enable this review to propose **keeping,
dropping or rewriting rules**.
The short-book recipe and our strongest adaptive recipe **omit this review**,
and its independent benefit remains unmeasured.

### 3 Make small advice updates predictable

We represent each proposed rule as a **structured entry (1)**, so code can
check it before changing the playbook.
Code **checks repeated wording and available space (2)**, then keeps an
existing rule, skips an oversized addition, or appends the new rule **(3)**.
These reproducible checks preserve other rule text and implement ACE's
incremental approach **without an embedding model**.

![](figures/implementation_flow.png){width=100%}

### 4 Reuse the existing solver and demonstrations

Our existing `Generator` returns **proof proposals or tool requests**, and
its demonstrations teach that response format.
We **kept this format unchanged** instead of requiring it to also list the
advice it followed; the `Reflector` estimates this afterward from the recorded
attempt.
This let ACE **reuse the existing solver and demonstrations**, although we
have not measured how accurately the `Reflector` assigns helpful or harmful
labels.

\newpage

# How to read the experiments

- **Panel:** forty problems, attempted twice. Coverage is the share with a
  checked proof; cost includes failed attempts.
- **Solver:** Luna-medium, with fixed demonstrations and core tools.
  A request is one model call choosing a tool or proposing a proof.
- **Limits:** original runs allow **32 requests and $0.10 per attempt** to
  bound search while leaving room for harder problems. We kept these limits
  fixed for comparison; they were not optimized.
- **Money rule:** a call's cost is known after its response arrives. The last
  call can take spending **above the allowance**, at which point work stops.
- **Lower allowances:** we rerun the stopping rule on **saved conversations**
  to see where each attempt would stop, without asking the model for new answers.
- **Data:** trainX supports learning; validationX measures transfer but has
  been reused during development. No testX performance is reported here.

::: infobox
**Larger limits:** Appendix D covers earlier reproduced
studies with larger monetary allowances and **64/128-request settings**.
Their implementations differ, so they cannot extend the main curves directly.
:::

## Four components describe each configuration

| Component | What can change? | Main report |
|:---|:---|:---|
| **Playbook** | No advice, fixed-source learning or adaptive learning. | None / fixed-source / adaptive |
| **Tools** | Actions the agent can request while searching. | Core tools, fixed |
| **Completion** | Whether the checker tries tactics on unfinished goals. | Plain / automatic |
| **Limits** | Request limit and dollar allowance. | 32 requests; labeled dollars |

A configuration line repeats these components; bold text marks the treatment. Names
describe the method; IDs link it to the records. All main configurations
are agentic: they can choose tools and revise proofs from feedback.
A comparable reproduced non-agentic panel is unavailable here.

## Partition composition

<!-- report-table: partitions -->

| Category | TrainX | ValidationX | TestX |
| --- | --- | --- | --- |
| IMO | 5 | 5 | 5 |
| AIME | 4 | 4 | 4 |
| AMC | 11 | 11 | 11 |
| Mathd algebra | 9 | 9 | 10 |
| Mathd number theory | 9 | 9 | 9 |
| Induction | 1 | 1 | 1 |
| Other algebra | 1 | 1 | 0 |
| Total | 40 | 40 | 40 |

<!-- /report-table -->

IMO, AIME and AMC form the competition group. Mathd contains algebra and
number-theory exercises. **TestX has one more Mathd algebra problem and
one fewer Other algebra problem** than the development sets. Category counts
do not imply equal difficulty; the test column describes composition only.

**Result tables:** “Coverage Δ” is relative change from the named control,
not percentage points. “Saved” is the percentage reduction in total inference
cost; negative values mean extra spending. Preparation is reported separately.

\newpage

# Establishing the agentic baseline

The agent chooses an exploration tool or submits a proof. Code executes the
choice and returns feedback; the agent can then revise its approach until a
proof succeeds or a limit stops the search.

## Tools and checking

| Facility | What it does | Used in main experiments? |
|:---|:---|:---|
| `ReadSkill` | Loads a guide for Rocq syntax, tactics, proof structure or repair. | Yes |
| `SearchRocq` | Searches lemmas and inspects types or definitions. | Yes |
| `TryAutomation` | Tries closing tactics after a model-selected proof prefix. | No; richer toolset only |
| **Checker completion** | Automatically tries closing tactics after a submitted proof leaves goals unfinished. | Assisted agent and its ACE variants |

`ReadSkill` offers seven guides: phrasing Rocq statements, proof templates,
tactic syntax, tactic patterns, compiler errors, compiler-guided repair and
the standard library.

An idea from the **early informal AutoResearch work, before it was named
Ladon**, was to make tactic automation an automatic part of proof verification.
After a failed or incomplete proposal, when a usable proof state remains,
the verifier retains the valid prefix, probes the remaining goals with a
bounded tactic battery, and accepts the assembled proof only after Rocq
verifies it. The underlying approach already appears in
[Rocq-MCP's automation tools](https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f)
and the [Rocq skill's compiler-guided repair workflow](https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md).
Our contribution is its **integration into the verification loop**: routine
remaining goals can close without an explicit `TryAutomation` call or another
model turn.

Both baselines are **agentic and non-ACE**. **B0** reports proof errors or
remaining goals; **A0** also tries closing tactics. Both accept only
Rocq-checked proofs.

## Figure 1 Automatic completion strengthens the baseline

::: config
Playbook: none · Tools: core · **Completion: plain → automatic** · Limits: 32 / $0.10
:::

![](figures/baselines.png){width=100%}

**Validation; control B0.** Checker assistance and its matching instructions
change together. Tool access and the model stay fixed.

<!-- report-table: baseline -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| B0 | 49/80 (61.2%) | 1.863 | 0.0380 | +0.0 | +0.0 |
| A0 | 56/80 (70.0%) | 1.754 | 0.0313 | +14.3 | +5.8 |

<!-- /report-table -->

::: infobox
Automatic completion **raises observed coverage while reducing the bill**.
Later assisted ACE recipes compare with A0; plain-checking recipes compare
with B0. Spending varies widely across problems, so **the cost saving is
still uncertain**.
:::

\newpage

# Learning advice and testing its reuse

## Fixed-source book (A2)

The Luna `Generator` first attempts forty training problems **without a
playbook**. The Sol `Reflector` and `Curator` then learn from these saved
attempts; code updates the book after each one. This recipe enables a final
Sol `Auditor` review before freezing the book for evaluation.

![](figures/fixed_training_flow.png){width=100%}

## Adaptive book (O1)

The Luna `Generator` attempts each training problem **using the current
playbook**. After each checked attempt, the Sol `Reflector` and `Curator`
propose an update that code applies before the next problem. After forty
updates, the book is frozen without final review or manual rule corrections.

![](figures/adaptive_training_flow.png){width=100%}

::: infobox
**The key difference is when advice can affect solving.** Fixed-source
learning reads attempts that are already recorded; adaptive learning lets
each update guide the next training problem. Both resulting books stay
fixed during evaluation, when **Luna alone solves the problems**.
:::

**Relation to the paper.** The evolving-book loop follows ACE. Its main
experiments explicitly use **the same model for all three roles**:
DeepSeek-V3.1 in non-thinking mode ([§4.2](https://arxiv.org/html/2510.04618v3#S4.SS2)).
Its Appendix A.4 separately declares experiments that vary the `Reflector`
model. Our Luna/Sol split differs: O1 measures the **whole preparation recipe**,
including any knowledge Sol contributes, so it does not isolate ACE's effect
from that model choice.

These are complete preparation recipes: their proof histories and final
review also differ. The next page compares their results with the same
assisted non-ACE baseline.

\newpage

# Comparing the learned books

Both books use the same solver, tools and automatic completion at evaluation.
We compare each with the **assisted agent without advice (A0)** on the same
problems and limits.

## Figure 2 Adaptive preparation gives a better observed trade-off

::: config
**Playbook: none / fixed / adaptive** · Tools: core · Completion: automatic · Limits: 32 / $0.10
:::

![](figures/learned_advice.png){width=100%}

Each point includes eighty attempts. Training measures reuse on familiar
problems; validation measures transfer within reused development data.
Assisted checking is held fixed: the question is what the book adds to A0.

**Training; control A0 on training.**

<!-- report-table: learning_train -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 | 63/80 (78.8%) | 1.715 | 0.0272 | +0.0 | +0.0 |
| A2 | 61/80 (76.2%) | 1.709 | 0.0280 | -3.2 | +0.3 |
| O1 | 64/80 (80.0%) | 1.492 | 0.0233 | +1.6 | +13.0 |

<!-- /report-table -->

**Validation; control A0 on validation.**

<!-- report-table: learning_validation -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 | 56/80 (70.0%) | 1.754 | 0.0313 | +0.0 | +0.0 |
| A2 | 52/80 (65.0%) | 1.915 | 0.0368 | -7.1 | -9.1 |
| O1 | 56/80 (70.0%) | 1.675 | 0.0299 | +0.0 | +4.5 |

<!-- /report-table -->

::: infobox
The fixed book **loses proofs**. Adaptive ACE **retains validation
coverage with a smaller bill**, but the saving is small and varies across
problems. A consistent benefit has not been established.
:::

A2 and O1 change **whole preparation recipes**, including training attempts,
order and review; this does not isolate the benefit of one learning step.
Preparation costs are **$21.16 for A2** and **$23.46 for O1**, before inference.
The figures show reuse costs, not an overall saving after preparation.
Appendix B reports the other evaluated books and authoring choices.
[Appendix G](#fixed-book-diagnosis) explains the fixed book's observed failures
and the limits of that diagnosis.

\newpage

# Better evidence and cheaper preparation

## B2 adds completed proofs to B1's training evidence

Both books learn from the same forty saved Luna attempts. **B1 already includes
Rocq feedback**; B2 adds successful completions found by bounded tactic probes
and checked by Rocq. This extra pass uses **no model and runs only during
preparation**.

| Component | B1 | B2 |
|:---|:---|:---|
| Source attempts | Luna, plain checking | Identical attempts |
| Evidence for learning | Original proposals and Rocq feedback | Same evidence plus checked completions |
| Learning and final review | Sol | Sol |
| Frozen-book evaluation | Luna, plain checking | Luna, plain checking |

::: config
**Playbook: B1 → B2, added training completions** · Tools: core · Completion: plain · Limits: 32 / $0.10
:::

**Validation; control B1.** Forty problems, two attempts each; all spending
and failures are included.

<!-- report-table: teacher_validation -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| B1 | 49/80 (61.2%) | 2.397 | 0.0489 | +0.0 | +0.0 |
| B2 | 52/80 (65.0%) | 1.802 | 0.0347 | +6.1 | +24.8 |

<!-- /report-table -->

::: infobox
Adding checked completions gives **24.82% lower inference spending and three
more proofs** in this comparison. The cost saving has support under both
problem groupings; the proof-count gain remains uncertain. Preparation rises
from **$27.58 to $44.72**, and assisted non-ACE A0 still achieves more proofs
at lower inference cost.
:::

Longer evidence raises the learning bill. At evaluation, fewer replies hit
the output limit, explaining much of the observed saving; individual rules'
effects remain unknown. B2 uses no manual rule corrections.

## Why Sol was used for learning

An **initial author pilot selected Sol-medium**, which was retained for the
main recipes. The later fixed-source comparison replaced Sol with Luna (S1),
keeping A2's sources and learning procedure. Luna preparation was much cheaper
and its observed coverage was competitive (Appendix B); this does not test
Luna in the adaptive recipe.

<!-- report-table: author_preparation -->

| Change and cost measured | Before ($) | After ($) | Saved (%) |
| --- | --- | --- | --- |
| Sol → Luna: full preparation | 21.160 | 1.755 | 91.7 |

<!-- /report-table -->

::: infobox
**Sol is part of the measured adaptive recipe; its necessity has not been
established.** A matched adaptive run with Luna learning roles remains future work.
:::

## Reducing learning cache costs

Six repeated learning requests keep their original inputs but avoid writing
a cache that is never reused. All outputs parse, although their content can differ.

<!-- report-table: learning_cache_costs -->

| Change and cost measured | Before ($) | After ($) | Saved (%) |
| --- | --- | --- | --- |
| Cache policy: six-call input fees | 2.464 | 1.971 | 20.0 |
| Cache policy: six-call total fees | 2.674 | 2.172 | 18.8 |

<!-- /report-table -->

This diagnostic establishes no proof-success effect and does not reduce
**existing preparation bills**. Solver conversations can reuse their cache;
this change concerns one-shot learning calls.

\newpage

# Spending control and proof success

We next keep each book fixed and lower the monetary allowance. We **rerun
the stopping rule on saved conversations**, retaining their recorded replies
and costs until the new limit stops the attempt. No new model answers are
generated.

## Figure 3 Similar coverage can require different spending

::: config
Playbook: none / O1 · Tools: core · Completion: automatic · **Limits: 32 / varied dollars**
:::

![](figures/success_by_cost.png){width=100%}

The horizontal axis is the **total bill for all eighty attempts**, including
failures. Point labels are the **allowance per attempt**. Filled markers are
original runs; open markers use the saved conversations at a lower allowance. Lines join recorded settings and
do not predict unmeasured budgets; the success axes are zoomed.

**Training reuse; control A0/$0.10.** This combines advice and a lower allowance.

<!-- report-table: training_joint -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 / $0.10 | 63/80 (78.8%) | 1.715 | 0.0272 | +0.0 | +0.0 |
| O1 / $0.05 | 63/80 (78.8%) | 1.316 | 0.0209 | +0.0 | +23.2 |

<!-- /report-table -->

**Validation; each O1 row compares with A0 at the same allowance.**

<!-- report-table: budgets -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 / $0.10 | 56/80 (70.0%) | 1.754 | 0.0313 | +0.0 | +0.0 |
| O1 / $0.10 | 56/80 (70.0%) | 1.675 | 0.0299 | +0.0 | +4.5 |
| A0 / $0.075 | 56/80 (70.0%) | 1.712 | 0.0306 | +0.0 | +0.0 |
| O1 / $0.075 | 56/80 (70.0%) | 1.586 | 0.0283 | +0.0 | +7.4 |
| A0 / $0.05 | 55/80 (68.8%) | 1.546 | 0.0281 | +0.0 | +0.0 |
| O1 / $0.05 | 55/80 (68.8%) | 1.479 | 0.0269 | +0.0 | +4.3 |

<!-- /report-table -->

::: infobox
On familiar training problems, O1/$0.05 saves **23.24% at equal coverage**
relative to A0/$0.10. On validation, lower allowances save money for both
methods; at each matched allowance, O1 retains A0's observed coverage with a
smaller bill.
:::

The request limit remains fixed here. Appendix D examines reproduced earlier
experiments with larger monetary and request limits; those use a different
controller and cannot extend these curves directly.

\newpage

# The combined contribution

Arrows connect automatic completion, learned advice and spending control.

## Figure 4 Choose between retained coverage and greater savings

::: config
Playbook: none / A2 / O1 · Tools: core · Completion: B0 plain; others automatic · Limits: 32 / labeled dollars
:::

![](figures/contribution_map.png){width=100%}

**Validation; control assisted A0/$0.10.** Both agents use automatic completion.

<!-- report-table: joint -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 / $0.10 | 56/80 (70.0%) | 1.754 | 0.0313 | +0.0 | +0.0 |
| O1 / $0.075 | 56/80 (70.0%) | 1.586 | 0.0283 | +0.0 | +9.6 |
| O1 / $0.05 | 55/80 (68.8%) | 1.479 | 0.0269 | -1.8 | +15.7 |

<!-- /report-table -->

::: infobox
Against A0, O1/$0.075 preserves observed coverage with **9.61% less spending**;
O1/$0.05 saves **15.69%**, with one fewer successful attempt.
:::

**Budget alone:** lower A0's allowance. **ACE:** compare O1/A0 at that allowance.
**Combined:** compare with A0/$0.10. Different denominators prevent adding the percentages.

<!-- report-table: decomposition -->

| Validation allowance | Budget alone | ACE at same allowance | Combined vs A0/$0.10 |
| --- | --- | --- | --- |
| $0.075 | 2.41% | 7.37% | 9.61% |
| $0.05 | 11.86% | 4.35% | 15.69% |

<!-- /report-table -->

**Whole package; control plain B0 at $0.10 on each set.** O1 adds automatic
completion and learned advice, then lowers the allowance to $0.05.

<!-- report-table: whole_pipeline -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| Training B0/$0.10 | 61/80 (76.2%) | 1.811 | 0.0297 | +0.0 | +0.0 |
| Training O1/$0.05 | 63/80 (78.8%) | 1.316 | 0.0209 | +3.3 | +27.3 |
| Validation B0/$0.10 | 49/80 (61.2%) | 1.863 | 0.0380 | +0.0 | +0.0 |
| Validation O1/$0.05 | 55/80 (68.8%) | 1.479 | 0.0269 | +12.2 | +20.6 |

<!-- /report-table -->

::: infobox
Against the original plain agent, the package saves **27.33% with two more
successful attempts on training**, and **20.60% with six more on validation**.
These gains combine all three changes; preparation is additional.
:::

**The primary validation tests remain inconclusive.** The observed savings
are promising, but their repeatability on new problems is uncertain.
[Appendix H](#uncertainty) explains the analysis. Preparation costs remain
additional.

\newpage

# Insights

## Cheaper successful attempts can hide expensive failures

The fixed book A2 is cheaper on attempts that both it and the assisted
baseline A0 solve. **Extra spending on failures and lost proofs** erases that
advantage. Reporting only successful examples would misstate the economics.
[Appendix G](#fixed-book-diagnosis) examines the input bills and retained
advice behind this result.

**Validation, original $0.10 allowance; fixed book A2 versus assisted A0.**

<!-- report-table: outcomes -->

| Fixed A2 vs assisted A0 | Attempts | A0 cost ($) | A2 cost ($) |
| --- | --- | --- | --- |
| Both solve | 52 | 0.489 | 0.365 |
| Only A0 solves | 4 | 0.104 | 0.224 |
| Only A2 solves | 0 | 0.000 | 0.000 |
| Both fail | 24 | 1.162 | 1.325 |

<!-- /report-table -->

## Effects vary across problem groups and recipes

Both development partitions have the same category counts. Adaptive ACE O1
improves competition coverage at lower cost on validation; Mathd coverage
stays unchanged and costs more. The fixed-source book and its shorter variant lose coverage in both
groups, so the effect **depends on the recipe** rather than a simple division
between competition and routine mathematics.

**Validation, original $0.10 allowance; assisted A0 versus adaptive O1.**

<!-- report-table: categories -->

| Validation group | Attempts | Proofs A0 → O1 | Cost A0 → O1 ($) |
| --- | --- | --- | --- |
| Competition | 40 | 28 → 29 | 1.078 → 0.950 |
| Mathd | 36 | 26 → 26 | 0.519 → 0.575 |
| Induction / algebra | 4 | 2 → 1 | 0.157 → 0.150 |

<!-- /report-table -->

The induction/algebra group contains **too few problems** for a broad conclusion.
Category labels describe origin and topic, not matched difficulty.

## Better control gives useful gains alongside learning

Automatic completion **improves the baseline before ACE is added**. At the
$0.05 setting, **budgeting supplies most of the combined saving**; at $0.075,
the observed playbook contribution is larger. Neither pattern establishes
that one component will dominate on new problems.

**Training evidence and preparation policy also matter.** Checked completions
improve B2 over B1, and fewer replies reach the output limit. Luna authorship
and avoiding unused cache writes lower learning costs. These are separate
findings: a cheaper learning call alone does not establish a better playbook.
Larger budgets can also recover proofs, but the reproduced earlier study
pays substantially more for them (Appendix D).

Continual learning pays for updates after each served problem. **Freezing
the book removes those authoring calls from evaluation**, although its initial
preparation still has to be paid (Appendix B).

## Manual corrections test advice quality

The **manually corrected book (R1)** changes three rules from the fixed-source
book (A2), following joint human and assistant inspection (Appendix C).
Its improvement on training problems cannot identify which edit helped, and
does not measure automatic learning. O1 and the budget results use their
own autonomous book; **no R1 correction enters those results**.

\newpage

# Context collapse and brevity bias

## Context collapse

The ACE paper describes useful knowledge disappearing when a model
repeatedly rewrites its entire memory. Incremental updates aim to preserve
that knowledge. Our experiments check preservation and proof outcomes.

::: infobox
**We cannot isolate the paper's context-collapse mechanism:** there is no
valid matched comparison with whole-book rewriting.
:::

| Observed behavior | Interpretation |
|:---|:---|
| A2 added 59 rules; no merges or size rejections. | Earlier text survived growth. Later `Auditor` edits remain possible. |
| Short-book P1 produced oversized arithmetic feedback; a structural repair compiled. | Preserving advice did not bound verifier output. The original result remains a failure. |
| Incorrect advice survived terminal review. | Preserving information does not ensure its correctness. |
| Whole-book replies needed serialization repair (Appendix F). | Unreadable output confounds the comparison with memory rewriting. |

The diagnosed overflow came from expanding a proof expression into very large
verifier feedback. This concerns how proof states are represented; it does
not establish that useful learned knowledge disappeared during rewriting.

::: infobox
**ACE did not prevent oversized verifier feedback.** Whether it prevented
knowledge loss during rewriting remains unmeasured.
:::

## Brevity bias

The paper describes short, generic advice losing useful detail. Our short
and full books differ in their training sources, order and review as well
as length.

::: infobox
**The short book's losses cannot be attributed to brevity alone.** Several
parts of its preparation changed together.
:::

| Observed behavior | Interpretation |
|:---|:---|
| Both the short P1 book and full A2 book trail A0 on validation. | More advice did not guarantee better results; length alone is not the tested cause. |
| Detailed set-equality and absolute-value instructions failed targeted probes. | Specific advice can still prescribe the wrong operation. |
| A rule discouraged `nra`, although a direct counterexample succeeded. | A preserved rule can generalize too broadly from a failure. |
| R1 corrected these defects together. | The diagnostic implicates advice quality, without identifying individual coverage effects. |

The compiled probes expose incorrect or overbroad advice. Testing brevity
itself requires the same evidence expressed at different levels of compression.

::: infobox
**Preserving detailed advice did not guarantee useful guidance.** Its
correctness and applicability still need checking.
:::

## Overall conclusion

Delphyne makes roles, tools and spending policies explicit and controllable.
**Automatic completion and budgeting improve the observed cost–success
trade-off.** Adaptive ACE with a lower allowance saves **23.24% at equal
training coverage**; validation offers equal coverage at **9.61% less cost**
or one fewer proof at **15.69% less cost**.

Checked training evidence improves a separate learning comparison, while
cheaper authorship and cache policy reduce preparation expense. These remain
**development findings**: transfer is uncertain and learning costs are
additional. A stronger learning model is not needed during frozen evaluation;
whether it is needed to prepare the adaptive book remains untested.

*Paper reference: [ACE, Sections 2.2–3](https://arxiv.org/html/2510.04618v3#S2.SS2).
Exact calculations and certificates: [evidence index](sources.md).*

\newpage

# Appendix A Demonstrations beyond the solver

::: infobox
The combined package **improved training results and reduced validation
spending**, with slightly lower validation coverage. Because demonstrations
and instructions changed together, the **independent benefit of
demonstrations remains unproven**.
:::

The September 14 study tried **reflection, curation and edit-review examples**. The selected
package combined reflection/curation guidance with demonstrations; the
changed review treatment did not pass its pilot gate. These variants differ
from the learning queries used in the main experiments.

**Setup:** Luna learning roles and solver; the same forty frozen training
histories; matched `Generator`/controller; 64 requests/$0.10. Each book has
forty training attempts and eighty validation attempts. Earlier controls
were reused; all attempts were replayed and all successful proofs compiled.

**Control: the earlier learning recipe on the same partition.**

<!-- report-table: demonstrations -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| Train control | 28/40 (70.0%) | 0.766 | 0.0274 | +0.0 | +0.0 |
| Train package | 30/40 (75.0%) | 0.727 | 0.0242 | +7.1 | +5.0 |
| Validation control | 48/80 (60.0%) | 1.706 | 0.0355 | +0.0 | +0.0 |
| Validation package | 47/80 (58.8%) | 1.590 | 0.0338 | -2.1 | +6.8 |

<!-- /report-table -->

The lower validation bill remains exploratory; these variants do not establish
a benefit for the `Auditor` used in the main experiments.

# Appendix B Other learning recipes

::: infobox
**Cheaper authorship reduced preparation cost**, and **checked training
evidence improved the plain-checking comparison**. These findings do not
establish an overall improvement over the assisted non-ACE baseline.
:::

These results are new evaluations: forty
validation problems, two attempts each, core tools and 32 requests/$0.10.
The table identifies the book added to its matched agent. A1 evaluates an
earlier book afresh; its old performance is not used.

<!-- report-table: book_recipes -->

| Book | Preparation recipe | Author | Prep ($) |
| --- | --- | --- | --- |
| A1 | Previously selected book. | — | Unknown |
| A2 | Forty fixed sources; terminal review. | Sol | 21.16 |
| P1 | Eight sources; no terminal review. | Sol | 2.10 |
| S1 | A2 sources and procedure. | Luna | 1.76 |
| B1 | Forty plain sources; terminal review. | Sol | 27.58 |
| B2 | B1 sources plus checked completions. | Sol | 44.72 |

<!-- /report-table -->

Luna generates all these new source attempts. Human and local prover work
are unpriced. Preparation is separate from the inference tables below.

::: config
**Playbook: varied** · Tools: core · Completion: automatic · Limits: 32 / $0.10
:::

**Control: assisted non-ACE agent A0.**

<!-- report-table: books_assisted -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 | 56/80 (70.0%) | 1.754 | 0.0313 | +0.0 | +0.0 |
| A1 | 57/80 (71.2%) | 2.001 | 0.0351 | +1.8 | -14.0 |
| A2 | 52/80 (65.0%) | 1.915 | 0.0368 | -7.1 | -9.1 |
| P1 | 50/80 (62.5%) | 1.705 | 0.0341 | -10.7 | +2.8 |
| S1 | 55/80 (68.8%) | 1.956 | 0.0356 | -1.8 | -11.5 |

<!-- /report-table -->

P1's promising early pilot justified a full evaluation, where its advantage
**did not persist**. P1 versus A2 compares complete recipes, including source
count, order and review. S1 makes **preparation much cheaper than A2**, without
lower observed validation coverage; a stronger author is not automatically better.

\newpage

## Other learning recipes with plain checking

::: config
**Playbook: varied** · Tools: core · Completion: plain · Limits: 32 / $0.10
:::

**Control: plain non-ACE agent B0.**

<!-- report-table: books_plain -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| B0 | 49/80 (61.2%) | 1.863 | 0.0380 | +0.0 | +0.0 |
| B1 | 49/80 (61.2%) | 2.397 | 0.0489 | +0.0 | -28.7 |
| B2 | 52/80 (65.0%) | 1.802 | 0.0347 | +6.1 | +3.2 |

<!-- /report-table -->

B2 improves on B1 when learning receives **verified completions**; serving still
uses plain checking. This suggests value in checked training evidence, but
preparation is expensive and the assisted non-ACE baseline remains stronger
in observed coverage. The main learning section gives the direct B1→B2 contrast.

## Familiar training problems

**Training; control assisted non-ACE A0.** These are fresh evaluations of frozen
books, with the same core tools, automatic completion and 32 requests/$0.10.

<!-- report-table: training_books -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 | 63/80 (78.8%) | 1.715 | 0.0272 | +0.0 | +0.0 |
| A1 | 67/80 (83.8%) | 1.636 | 0.0244 | +6.3 | +4.6 |
| A2 | 61/80 (76.2%) | 1.709 | 0.0280 | -3.2 | +0.3 |
| S1 | 63/80 (78.8%) | 1.704 | 0.0270 | +0.0 | +0.7 |

<!-- /report-table -->

The earlier book A1 achieves the **highest observed training coverage** among
these books, but its preparation cost is unknown and its validation cost is
higher. Luna-authored S1 is competitive with Sol-authored A2 on these panels;
this does not test Luna authorship of adaptive O1.

## Continual learning has an operational cost

The online studies start empty and update after each training problem,
using **Luna to solve and Sol to learn**. Each recipe covers forty problems
in two orders, with core tools and **32 requests/$0.10 per solver attempt**.
Learning is additional. The assisted recipe matches A0's checking; the two plain
recipes vary whether learning also receives checked completions.

<!-- report-table: online_costs -->

| Recipe | Proofs | Solver ($) | Learning ($) | Total ($) |
| --- | --- | --- | --- | --- |
| A0 without learning | 63/80 | 1.715 | 0.000 | 1.715 |
| Online assisted | 64/80 | 1.622 | 40.846 | 42.468 |
| Online plain | 64/80 | 1.733 | 53.888 | 55.621 |
| Online checked evidence | 64/80 | 1.792 | 56.467 | 58.258 |

<!-- /report-table -->

Learning dominates these operational bills. **O1 pays for one curriculum
once, freezes its book, and uses Luna alone afterward.** Its $23.46 preparation
cost exceeds the measured inference savings on eighty evaluation attempts.
Recovering that expense needs substantial reuse and persistent savings; it
has not been demonstrated by these small panels.

\newpage

# Appendix C Manual rule corrections

::: infobox
The joint corrections **improved the training aggregate**, with substantial
uncertainty. Generalization and the effect of each edit remain untested;
**O1 and its budget results use none of these corrections**.
:::

Guille and the coding assistant jointly corrected three A2 rules.
Small Rocq tests, with the required imports, checked each instruction.
A valid instruction does not necessarily improve future proof search.

| Rule | Problem with the advice | Correction and check |
|:-----|:-------------|:-------------------|
| `rocq-00058` | Introduce an element immediately after unfolding `Same_set`. | Split the conjunction first: `unfold Same_set; split; intros x Hx`. Original order fails; corrected order compiles. |
| `rocq-00024` | Untargeted `Rabs_right` can rewrite the wrong absolute value. | Use `rewrite (Rabs_right c) by lra` when `0 <= c`, then derive the square identity. Targeted probe compiles. |
| `rocq-00009` | A broad warning rules out `nra` for multiplication by a positive real factor. | Try `nra` first; use explicit monotonicity as a fallback. A quantified counterexample compiles with `nra`. |

**Training only; control A2.** R1 applies all three edits together. Both use
core tools, automatic completion and 32 requests/$0.10.

<!-- report-table: repairs -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A2 | 61/80 (76.2%) | 1.709 | 0.0280 | +0.0 | +0.0 |
| R1 | 66/80 (82.5%) | 1.582 | 0.0240 | +8.2 | +7.5 |

<!-- /report-table -->

The source index records the **exact replacement text** and excludes initial
probe drafts that lacked required imports.

## Combining the corrected book with a lower allowance

**Training; control A0 at the same $0.09 allowance.** These are recorded
controller replays, with the same tools and automatic completion.

<!-- report-table: repair_budget -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| A0 / $0.09 | 62/80 (77.5%) | 1.703 | 0.0275 | +0.0 | +0.0 |
| R1 / $0.09 | 66/80 (82.5%) | 1.523 | 0.0231 | +6.5 | +10.6 |

<!-- /report-table -->

The corrected book saves **10.60% with four more proofs** in this comparison.
The cost interval includes an increase, and the edits were selected using
training evidence. This remains a useful diagnostic of advice quality,
with **manual input and uncertain transfer**.

\newpage

# Appendix D Resource limits

::: infobox
Larger monetary allowances **recovered some proofs at greater cost**. The
later request/time extension **added no proofs** in the selected diagnostic
cases; the studies do not isolate the effect of increasing requests alone.
:::

## D.1 Larger monetary allowances

An earlier reproduced study compares a frozen ACE book with its matched
non-ACE agent at two allowances. All four panels use the same forty validation
problems twice, Luna-medium, core tools, automatic completion, **64 requests**
and 300 verifier seconds. The book and monetary allowance are the changing
components; some controls were collected hours later.

### Figure D1 More money buys coverage at a higher total cost

::: config
Playbook: none / earlier ACE · Tools: core · Completion: automatic · **Limits: 64 / $0.10 or $0.20**
:::

![](figures/larger_budgets.png){width=100%}

**Control for each method: its own $0.10 panel.** All costs use the same
price schedule and include charges for writing the prompt cache.

<!-- report-table: larger_budgets -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| Non-ACE / $0.10 | 47/80 (58.8%) | 1.673 | 0.0356 | +0.0 | +0.0 |
| Non-ACE / $0.20 | 53/80 (66.2%) | 3.646 | 0.0688 | +12.8 | -117.9 |
| ACE / $0.10 | 46/80 (57.5%) | 1.634 | 0.0355 | +0.0 | +0.0 |
| ACE / $0.20 | 53/80 (66.2%) | 3.601 | 0.0679 | +15.2 | -120.4 |

<!-- /report-table -->

At $0.20 both agents reach **the same coverage**; the result does not show a
large extra advantage from ACE.

This controller **reserves the estimated cost of a possible next response**
before admitting it. A larger allowance can therefore permit a useful request
even when actual spending is still below the smaller limit. The main
experiments use a different stopping rule, so these points cannot extend
their curves.

The saved records reproduce the earlier behavior, and all successful
proofs were checked independently with Rocq. Replaying recorded responses does not measure
how a new model sample would behave today. These are development results,
not held-out confirmation or evidence that higher allowances are always better.

\newpage

## D.2 More requests and verifier time

A separate study continued saved attempts on **eight selected training
problems**, with one attempt per problem. C uses no book; E uses a
source-corrected Terra-authored book. Both use the same version of goal
feedback; E's correction is unrelated to R1. Results are cumulative, counting
each saved prefix once, and successful attempts are carried forward.

| Level | Requests / verifier seconds | Luna allowance | Terra allowance |
|:---|:---|---:|---:|
| L0 | 64 / 300 | $0.10 | $1.00 |
| L1 | 64 / 300 | $0.20 | $2.00 |
| L2 | 128 / 600 | $0.20 | $2.00 |

**Luna; each row compares with the same profile at L0.**

<!-- report-table: continuation_luna -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| C / L0 | 4/8 (50.0%) | 0.246 | 0.0615 | +0.0 | +0.0 |
| C / L1 | 4/8 (50.0%) | 0.532 | 0.1329 | +0.0 | -116.0 |
| C / L2 | 4/8 (50.0%) | 0.578 | 0.1446 | +0.0 | -135.0 |
| E / L0 | 3/8 (37.5%) | 0.235 | 0.0785 | +0.0 | +0.0 |
| E / L1 | 3/8 (37.5%) | 0.614 | 0.2047 | +0.0 | -160.9 |
| E / L2 | 3/8 (37.5%) | 0.636 | 0.2120 | +0.0 | -170.1 |

<!-- /report-table -->

**Terra; each row compares with the same profile at L0.**

<!-- report-table: continuation_terra -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| C / L0 | 4/8 (50.0%) | 1.933 | 0.4833 | +0.0 | +0.0 |
| C / L1 | 6/8 (75.0%) | 4.380 | 0.7300 | +50.0 | -126.6 |
| C / L2 | 6/8 (75.0%) | 4.748 | 0.7913 | +50.0 | -145.6 |
| E / L0 | 3/8 (37.5%) | 2.135 | 0.7117 | +0.0 | +0.0 |
| E / L1 | 7/8 (87.5%) | 4.383 | 0.6261 | +133.3 | -105.3 |
| E / L2 | 7/8 (87.5%) | 4.383 | 0.6261 | +133.3 | -105.3 |

<!-- /report-table -->

More money recovered proofs for Terra on these selected cases. Extending
requests and verifier time **added no proofs** for either model. The remaining
ordinary failures still hit the monetary limit; one Luna API rejection remains
a failed attempt at L1 and L2. The prompt kept its original turn allowance so
the saved part of the attempt could be reused exactly. This comparison does
not isolate the request limit or establish a limit to either model's capability.

\newpage

## D.3 Output limits also affect request admission

This reproduced study uses forty validation problems, two attempts each,
Luna, the same tools and automatic completion, with **64 requests and a
$0.10 allowance**. It crosses an earlier ACE book with two output-token
limits. Its controller reserves money for a possible response before
admitting the request; it differs from the main report's stopping rule.

**Control for all rows: non-ACE with 32,768 output tokens.**

<!-- report-table: output_limits -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| Non-ACE / 32,768 | 46/80 (57.5%) | 1.672 | 0.0363 | +0.0 | +0.0 |
| ACE / 32,768 | 50/80 (62.5%) | 1.592 | 0.0318 | +8.7 | +4.8 |
| Non-ACE / 8,192 | 51/80 (63.8%) | 2.359 | 0.0463 | +10.9 | -41.1 |
| ACE / 8,192 | 45/80 (56.2%) | 2.381 | 0.0529 | -2.2 | -42.5 |

<!-- /report-table -->

::: infobox
At the same 32,768-token limit, ACE saves **4.78% with four more proofs**.
Comparing ACE/32,768 with non-ACE/8,192 gives **32.53% less cost and one fewer
proof**, but this joint comparison changes both the book and the output limit.
:::

A smaller possible response reserves less money, so the controller can admit
more calls. **Lower output limits can therefore increase total spending.** The
recorded admission checks support this mechanism; they do not predict what
new responses would be under another policy. Neither matched ACE comparison
establishes a consistent cost saving.

## D.4 A matched control and an ordinary reference answer different questions

A second reproduced comparison uses the same validation panel and
64-request/$0.10 settings. A **session reset** drops earlier conversation
history. The reset control and ACE variant share this behavior; the ordinary
reference keeps its history.

**Control for the table: ordinary non-ACE.**

<!-- report-table: session_reset -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| Ordinary non-ACE | 47/80 (58.8%) | 1.673 | 0.0356 | +0.0 | +0.0 |
| Reset non-ACE | 50/80 (62.5%) | 1.864 | 0.0373 | +6.4 | -11.4 |
| Reset ACE | 50/80 (62.5%) | 1.656 | 0.0331 | +6.4 | +1.0 |

<!-- /report-table -->

ACE saves **11.19% at equal coverage against the reset control**, but **1.05%
against the ordinary reference**, with three more proofs. The matched control
isolates the added book within a reset pipeline; the ordinary reference
measures the complete method's practical advantage. The cost tests remain
inconclusive. These results are separate from O1.

\newpage

# Appendix E Policies used by the ACE roles

::: infobox
The roles share **depth-first search**, which follows one answer path at a
time. Their practical differences are the workflow, model, demonstrations
and limits; these experiments do not compare alternative search algorithms.
:::

A **policy** decides how a role obtains model answers and spends its resources.
The table describes the main fixed-source and adaptive recipes.

| Role | How it obtains an answer | Main model and limits |
|:----------|:-------------------|:-------------------|
| `Generator` | Repeatedly chooses a tool or submits a proof, using baseline demonstrations and the feedback so far. One model response per decision. | Luna-medium; up to 32 requests and a $0.10 allowance per proof attempt. |
| `Reflector` | Returns a structured diagnosis of the recorded attempt. No matching demonstrations are loaded. | Sol-medium; up to 2 requests per diagnosis task. |
| `Curator` | Returns structured rule additions using the diagnosis and current book. Code applies the update. | Sol-medium; up to 2 requests per curation task. |
| Optional `Auditor` | Returns keep, drop or rewrite decisions for a finished book, checking batches of source attempts. | Sol-medium; up to 2 requests per review batch. |

Each learning task stops at its **first successfully parsed answer**. If the
first response cannot be parsed, the policy can request another; it does
not run an additional proof-search loop. Only the `Generator` has matching
demonstrations in these recipes; Appendix A covers earlier learning-role examples.

**Final review is enabled in the full fixed-source recipes** A2, B1, B2 and
S1. The short book P1 and adaptive book O1 omit it. R1 reuses A2's reviewed
book before the joint manual corrections; it adds no new `Auditor` run.

The **Luna author variant (S1)** uses the same learning policies with a cheaper
model for all learning roles, including the `Auditor`, as described in
Appendix B. The solver's $0.10 allowance does not cap
learning: **preparation costs are reported separately**. Request limits apply
to each task or review batch, rather than to an entire training curriculum.

\newpage

# Appendix F Reliability checks

::: infobox
**Parsing repairs recover usable saved outputs**, and one proof-extraction
repair avoids another model turn. These are engineering diagnostics; their
recovered outputs do not replace any benchmark outcome in this report.
:::

A model can produce useful content that its surrounding program fails to
read. We checked saved learning replies and a proof-search trajectory to
separate this failure from poor advice or mathematical reasoning.

<!-- report-table: parser_checks -->

| Diagnostic | Before | After | Meaning |
| --- | --- | --- | --- |
| Structured role replies | 254/266 parse | 266/266 parse | Valid existing values preserved. |
| Whole-book serialization | 35/196 parse | 196/196 parse | Saved replies repaired; future learning untested. |
| Proof extraction, one A0 attempt | 16 calls; $0.07685 | 15 calls; $0.06716 | Controller replay accepts an existing checked proof earlier. |

<!-- /report-table -->

**Role replies:** repairing extraction of the outer YAML object recovers
structured answers while preserving previously valid values. The completed
main preparation recipes already use this repaired parser.

**Whole-book replies:** repairing YAML quoting makes all saved replies
readable. This does not reconstruct the future prompts or books that a
repaired adaptive run would produce. It prevents us from interpreting the
original failures as clean evidence for the paper's context-collapse claim.

**Proof extraction:** the controller accepts an unedited, checked proof one
request earlier on a recorded non-ACE attempt. The original long response
is still charged in full. At the $0.05 setting, extraction also recovers a
proof from the already-paid response where the original attempt failed.
This is a shared solver improvement, with no ACE attribution.

**Feedback size:** a separately compiled structural repair avoids the
oversized arithmetic feedback observed with the short book. Preserving
advice does not bound the size of verifier messages; limiting the whole
feedback payload remains a useful follow-up.

\newpage

# Appendix G Why the fixed-source book underperformed {#fixed-book-diagnosis}

::: infobox
**Costly failures erased the savings on successful attempts.** Separate
Rocq checks found defective advice that survived review. We can explain the
recorded cost regression, but cannot attribute every lost proof to a rule.
:::

Sol writes **A2** from Luna attempts recorded without advice; **A0** uses no book.
At evaluation, both use Luna, core tools, automatic completion and 32 requests/$0.10.
These are validation results. Both A2 and adaptive O1 freeze their books for
evaluation; the difference is **how they learn**.

## Where the extra spending went

<!-- report-table: fixed_diagnosis -->

| Validation outcome | Attempts | A0 ($) | A2 ($) | Extra ($) |
| --- | --- | --- | --- | --- |
| Both solve | 52 | 0.489 | 0.365 | -0.123 |
| Only A0 solves | 4 | 0.104 | 0.224 | +0.120 |
| Only A2 solves | 0 | 0.000 | 0.000 | +0.000 |
| Both fail | 24 | 1.162 | 1.325 | +0.163 |
| All attempts | 80 | 1.754 | 1.915 | +0.160 |

<!-- /report-table -->

Negative extra cost means a saving. **Shared successes became cheaper**,
but shared failures and lost proofs outweighed that benefit. No attempt is
removed from the comparison.

<!-- report-table: fixed_input_costs -->

| Measured quantity | A0 | A2 |
| --- | --- | --- |
| Mean first-request input (tokens) | 3,810 | 8,907 |
| Cached share of all input | 90.3% | 92.9% |
| Input fees ($) | 0.949 | 1.125 |
| Output fees ($) | 0.806 | 0.789 |
| Largest cost regression: one problem, two attempts ($) | 0.092 | 0.304 |

<!-- /report-table -->

The larger starting prompt and subsequent conversation **raised input fees
more than output fees fell**, despite a higher cached share. The last row
is `mathd_numbertheory_37`, where a failed arithmetic expansion produced
very large feedback. Its extra bill exceeds the whole panel's net increase:
**a few difficult searches can dominate the result**.

## How incorrect advice survived

For one set-equality lesson, the recorded chain was:

**Failed source attempt** → `Reflector` suggests an untested repair →
`Curator` calls it supported by verifier evidence → `Auditor` retains it.

The resulting rule introduces an element before splitting a conjunction.
That order fails a Rocq probe; splitting first compiles. Other probes found
an absolute-value rewrite aimed at the wrong expression and an overly broad
warning against `nra`. **Checking returned proofs did not validate extracted
advice.** Appendix C gives the exact corrections and their joint training result;
neither establishes which edit caused a particular benchmark gain.

## What the comparison cannot establish

In fixed-source preparation, the solver never uses the evolving book, so
helpful/harmful labels are **retrospective model judgments**. Missing feedback
from trying the new advice is a plausible limitation, but its effect was not
isolated. O1 also changes source attempts, order and terminal review; its better
result does not prove that adaptation alone fixes these failures. These findings
concern **this recipe**, rather than every fixed or long playbook.
[Evidence and rule certificates](sources.md#fixed-source-diagnosis).

\newpage

# Appendix H How to interpret uncertainty {#uncertainty}

::: infobox
**The observed proofs and bills are verified; repeatability remains uncertain.**
The combined training savings have statistical support. O1's primary validation
cost tests remain inconclusive, so transfer to new problems is not established.
:::

## What is uncertain

A saving on these problems need not recur on another set or with new model
responses. Some difficult attempts account for much of the bill. We therefore
compare the same problems and keep **both attempts per problem together**;
eighty attempts are not eighty independent problems.

## How to read the numbers

- **90% interval:** resample whole problems, retaining their paired attempts,
  to estimate the range of savings compatible with variation across problems.
  A negative saving means higher cost.
- **Two-sided p-value:** ask how unusual the paired cost difference would be
  under a no-effect comparison. The registered support threshold is **p < 0.10**;
  p is not the probability that a claim is false.

**Control: assisted agent A0 at $0.10; treatment: adaptive book O1 at the
listed allowance.** Both use core tools, automatic completion and 32 requests.
These tests concern inference cost; the preceding figures retain coverage
and preparation costs separately.

<!-- report-table: joint_uncertainty -->

| O1 vs A0/$0.10 | Saving, 90% interval | Two-sided p |
| --- | --- | --- |
| Training / $0.05 | 10.8% to 33.4% | 0.015 |
| Validation / $0.075 | -5.2% to 21.3% | 0.295 |
| Validation / $0.05 | 0.6% to 28.0% | 0.129 |

<!-- /report-table -->

The interval resamples problems; the test reverses the signs of paired cost
differences. **These are different procedures**, so the positive validation
$0.05 interval can coexist with an inconclusive p-value. Neither result is
discarded to obtain a stronger claim.

## Whole package against the original plain agent

**Control B0/$0.10; treatment O1/$0.05.** This comparison also adds automatic
completion. Its savings include all inference spending and exclude preparation.

<!-- report-table: pipeline_uncertainty -->

| O1/$0.05 vs B0/$0.10 | Saving, 90% interval | Two-sided p |
| --- | --- | --- |
| Training | 15.0% to 38.2% | 0.003 |
| Validation | 1.5% to 36.6% | 0.123 |

<!-- /report-table -->

The training cost saving has support; the **primary validation test remains
inconclusive (p = 0.123)**. The extra two and six successful attempts are
observed gains, not conclusions of these cost tests.

## What this means for the findings

A second analysis groups problems by proof method. It supports the training
saving and the validation $0.05 saving, but remains a **sensitivity check**;
it does not replace the inconclusive primary validation test. Training reuses
familiar problems, validation has supported repeated development choices,
and budget replays add no new model samples. A claim about reliable transfer
needs a new, separately planned evaluation. [Appendix I](#open-questions)
sets out the comparisons needed to address these and the other open questions.

\newpage

# Appendix I Open questions and proposed experiments {#open-questions}

::: infobox
**Start with repeatability, cheaper adaptive learning, and the separate effects
of adaptation and review.** These studies would most directly test the value
and cost of the reported method. All experiments below are proposals.
:::

Repeated caveats are grouped into questions. The
[evidence index](sources.md#unresolved-claim-inventory) collects their exact
wording and source sections. Each study must specify its sample size, useful
effect and spending ceiling before execution; **none was run for this revision**.

## I.1 Test the main claims

| Open question and source | Controlled comparison | Evidence needed |
|:---|:---|:---|
| [**Q1 Repeatability and transfer**]{#q1}. Figures 1–4; Appendix H. | Fresh, interleaved runs: B0/$0.10 and A0/O1 at $0.10, $0.075 and $0.05. Repeat independent book preparation. Confirm frozen choices on a new, unexposed panel. | Stable coverage and cost differences across model samples, books and problems. Reused validation alone cannot establish transfer. |
| [**Q2 Mathematical categories**]{#q2}. Insights. | In the new panel, include enough independent competition, Mathd, induction and other algebra problems. Compare A0/O1 within each group, matching problem difficulty where possible. | Estimate differences between category effects with intervals; avoid inferring a category difference because only one subgroup is significant. |
| [**Q3 Is Sol needed?**]{#q3} Learning workflows and preparation; Appendix E. | Cross Luna/Sol for the `Reflector` and `Curator` in four adaptive recipes. Keep the Luna `Generator`, curriculum and policies fixed; omit final review as in O1. | Compare preparation cost, rule quality and frozen-book outcomes. Use a prespecified acceptable performance loss to assess whether Luna is a practical substitute. |
| [**Q4 Adaptive feedback and final review**]{#q4}. Decision 2; Figure 2; Appendix G. | Train with or without feeding updated advice into the next attempt, using the same problems, order and models. Split each completed book into versions with and without `Auditor` review. | Separate the effects of feedback, review and their interaction. Training histories may change because feedback is the treatment. |
| [**Q5 Learning-role demonstrations**]{#q5}. Appendices A/E. | Toggle matched demonstrations for one learning role at a time, with all other instructions fixed. Use the same fixed source attempts; enable review for the `Auditor` comparison. | Attribute changes in advice and proof outcomes to demonstrations. Keep evaluation problems and related theorem families out of the examples. |

**Shared measurement:** retain failed attempts and all charges; report coverage,
inference cost and preparation separately. Account for repeated books and
cluster repeated attempts by problem, with proof-family sensitivity checks. Retain
90% intervals and the two-sided p < 0.10 threshold. An inconclusive result
does not establish equivalence; useful benefits or acceptable losses must be
defined before testing.

\newpage

## I.2 Identify what makes advice useful

| Open question and source | Controlled comparison | Evidence needed |
|:---|:---|:---|
| [**Q6 Checked training completions**]{#q6}. B1/B2 comparison; Appendix B. | Repeat B1/B2 preparation from identical sources, then cross each frozen book with plain and automatic evaluation checking. Include the corresponding agents without a book. | Establish whether added evidence reliably improves coverage or cost, whether assistance absorbs the gain, and whether the benefit pays for preparation. |
| [**Q7 Rule corrections and automatic validation**]{#q7}. Insights; Appendices C/G. | Compare A2 unchanged, each R1 correction separately, and all three together. In a separate study, toggle automatic Rocq-based rule checks during learning. Freeze books before evaluation. | Identify which edits help on new problems and whether automatic checks improve rule quality and proof outcomes without manual intervention. Count rejected useful rules as well as caught errors. |
| [**Q8 Helpful/harmful labels**]{#q8}. Decision 4; B1/B2 discussion; Appendix G. | Have blinded reviewers assess tagged advice against traces and Rocq probes. Then compare fresh attempts with and without selected rules, retaining their original predicted labels. | Measure agreement with checked evidence and whether labels predict a rule's actual effect on success or cost. Agreement alone does not prove causal usefulness. |
| [**Q9 Context collapse**]{#q9}. Context collapse; Appendix F. | Run incremental updates and whole-book rewriting on the same evidence, models and resource limits, using working parsers. Rebuild the complete learning sequence in both treatments. | Track retention of verified facts and conditions, parse failures and later proof outcomes. Separate lost knowledge from unreadable output and large verifier messages. |
| [**Q10 Brevity bias**]{#q10}. Brevity bias; Appendix B. | From one checked evidence set, create detailed advice, concise advice retaining its conditions, and similarly short generic advice omitting those details. Keep solver and limits fixed. | Compare retained information, applicability and proof outcomes. Detailed versus concise-complete tests length; the two short variants test loss of useful detail. |

**Common discipline:** use training evidence to construct and inspect advice,
then freeze the intervention before evaluation. Repeat learning where model
responses can change the book. A rule that compiles locally may still be
irrelevant or harmful during search; record both rule checks and downstream
outcomes.

These studies address different causes of the fixed book's regression. **No
single successful repair would explain every lost proof.** Report interactions
and remaining failures rather than assigning the whole difference to one rule.

\newpage

## I.3 Test resource choices and total cost

| Open question and source | Controlled comparison | Evidence needed |
|:---|:---|:---|
| [**Q11 Resource limits**]{#q11}. Experiment setup; Figure 3; Appendix D. | Under the current controller, cross 32/64 requests with $0.10/$0.20 for A0/O1, holding verifier time fixed. Test verifier time separately. | Record which limit stops each attempt and the cost of recovered proofs. Fresh runs test budgets beyond the saved curves; no finite failure panel establishes a model's intrinsic ceiling. |
| [**Q12 Admission and session resets**]{#q12}. Appendix D. | Cross output limits of 8,192/32,768 with the two admission policies, keeping the book/control comparison matched. Separately test reset/no reset with and without the same book. | Establish cost and coverage effects, including interactions. Distinguish savings from the book, controller and dropped history; log rejected calls and actual charges. |
| [**Q13 Complete engineering effects**]{#q13}. Cache discussion; Appendix F. | Test cache policy, proof extraction and bounded verifier feedback in separate on/off comparisons. For cache policy, build and evaluate complete books. For parser changes, replay valid prefixes and sample fresh continuations when prompts diverge. | Measure full bills, parse rates, lost diagnostic information and checked proofs. Six readable outputs or one recovered proof do not establish the complete pipeline's benefit. |
| [**Q14 Does preparation pay back?**]{#q14} Learning comparisons; Appendix B. | Compare freezing a prepared book with continuing to learn from the same starting book over a longer problem stream; retain a matched agent without a book. Score each problem before learning from it. | Include initial preparation, every later update and inference charges. Establish a reuse horizon with acceptable coverage where total savings cover preparation, with uncertainty. |
| [**Q15 Missing baseline and policy comparisons**]{#q15}. Experiment setup; Appendix E. | Compare non-agentic and agentic proving at matched budgets and checking. In a separate study, compare depth-first and breadth-first search with identical candidate branching limits and charged model calls. | Measure the added value of interaction or search policy separately from tools, automation and extra spending. These extend the evidence beyond the current comparisons. |

**What counts as an answer?** Evidence may support a useful improvement,
rule out an effect large enough to matter, or remain inconclusive. Predefine
those criteria and prioritize primary comparisons; do not keep adding runs
until a preferred result appears. Generalization requires a new unexposed
panel; the closed test and protected challenge are not inputs to this roadmap.

**Archival gaps need records.** A1's missing preparation bill requires its
original receipts. If they cannot be recovered, keep that cost unknown.
Retraining a similar book would measure a new preparation, not reconstruct
the historical expense.
