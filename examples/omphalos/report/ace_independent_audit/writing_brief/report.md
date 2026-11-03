# ACE in Omphalos

*Writing brief · independent audit completed 21 September 2026*

We adapted Agentic Context Engineering (ACE) to Rocq theorem proving in
Delphyne. The clearest practical gains come from proof automation and
spending control; adaptive learning adds a smaller inference saving.
This report explains our implementation and the reproducible evidence.

## Four implementation decisions

### 1 Express each role as a Delphyne program

We implemented the Generator, Reflector, Curator and added Auditor as
Delphyne oracular programs: code defines the workflow and models answer
explicit typed queries.
Separate policies choose models, search and budgets, so these choices can
change without rewriting each role's task.
The audited Generator reuses the baseline's demonstrations; the audited
learning roles use instructions and typed outputs without matching demonstrations.

### 2 Add a review of the accumulated book

Earlier inspection found unsupported and contradictory advice accumulating,
so we added an Auditor to read the book against its source attempts.
It proposes specific keep, drop or rewrite decisions, preserving unrelated
rules when the supplied evidence is insufficient.
This addressed a gap in the learning process, but incorrect rules survived
review and the audit does not isolate a benefit from adding this role.

### 3 Make small advice updates predictable

ACE already merges small additions; we represented advice as structured
entries so code could check and store each update consistently.
Code detects repeated wording, checks available space and adds accepted
rules while preserving the rest of the book.
We used lexical matching instead of embedding comparisons to avoid another
model dependency and make updates reproducible.

![](figures/implementation_flow.png){width=100%}

### 4 Preserve the existing proof interface

The reference Generator reports which rules it used; our Reflector instead
infers their use from the recorded proof attempt.
We made this choice to preserve the existing Generator's proof and tool
responses, demonstrations and reproducible baseline behavior.
The resulting helpful or harmful tags remain model judgments, and their
accuracy or performance benefit was not isolated experimentally.

::: infobox
**Review differs by recipe.** The full book A2 receives terminal Auditor
review; the adaptive book O1 freezes without it. Demonstrations exist for
other experimental learning roles, but those variants were not used here.
:::

*References: [ACE paper](https://arxiv.org/html/2510.04618v3),
[pinned repository](https://github.com/ace-agent/ace/tree/82709de050e1db6e6ef2f07bcb0393560b94992a),
[implementation evidence](sources.md#e4-implementation-and-historical-reasons).*

\newpage

# Experimental setup

- **Panel:** forty problems, each attempted twice. A success is an attempt
  returning a checked proof. Spending includes successful and failed attempts.
- **Solver:** Luna-medium with the same tool access and demonstrations.
  A request is one model call, choosing either a tool or a proof proposal.
  The inherited **32-request ceiling** bounds repeated searches and repairs;
  keeping it fixed makes methods comparable. This audit did not tune it.
- **Stopping allowance:** every original panel shown uses **$0.10 per attempt**.
  We retained the existing allowance for the harder X problems to accommodate
  successful attempts needing more than the usual $0.05. A crossing request
  is fully charged; further requests stop. Lower allowances replay the
  recorded controller, responses and charges, with no new model attempts.
- **Partitions:** trainX supplies learning and tuning; validationX measures
  transfer but has been reused for development. TestX was unused in this
  independent audit and remains closed. Its contents were not inspected.

## Problems in each development partition

<!-- report-table: partitions -->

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

<!-- /report-table -->

Competition problems comprise IMO, AIME and AMC. Mathd contributes algebra
and number theory exercises; the remaining problems cover induction and
algebra. These labels describe origin and topic, not matched difficulty.

## Who prepares the books

Luna generates source proof attempts. The table identifies the model used
for reflection, curation and terminal review where present; preparation
includes the source attempts and the selected recipe's learning calls.

<!-- report-table: preparation -->

| Book | Learning model | Preparation ($) |
| --- | --- | --- |
| A2 · Full Sol book | Sol-medium | 21.16 |
| P1 · Short Sol book | Sol-medium | 2.10 |
| S1 · Full Luna book | Luna-medium | 1.76 |
| B1 · Plain-source book | Sol-medium | 27.58 |
| B2 · Verified training completions | Sol-medium | 44.72 |
| O1 · Adaptive book | Sol-medium | 23.46 |

<!-- /report-table -->

R1 reuses A2's paid preparation plus joint edits by Guille and the audit
coding assistant. A1 is an earlier book evaluated afresh; its preparation
cost was not reconstructed. Human review and local prover work are unpriced.
**All experiment figures below show inference spending only.**

\newpage

# Establishing the agentic baselines

The agent chooses a library search, a reference guide or a proof proposal.
Code executes that choice and returns feedback for the next decision, until
a proof succeeds or the budget ends. Both baselines are agentic because
the model chooses actions and revises its approach from their results.

| ID | Checker and purpose |
|:------|:------------------------------------------------------------|
| **B0** | Executes the submitted script and reports errors or remaining goals. Control for checker assistance. |
| **A0** | Also tries standard tactics on unfinished goals, returning the completed script or feedback. Main non-ACE baseline. |

Both require valid Rocq proofs; assistance changes how a proof is found.
The audit independently compiled returned proofs as an additional check.

## Figure 1 Automatic completion improves the baseline

![](figures/baselines.png){width=100%}

**Validation · original $0.10 runs · control B0.** The arrow changes checker
assistance and its matching instructions. Tool access and the model stay fixed.

<!-- report-table: baseline -->

| Setting | Proofs (%) | Cost ($) | $ / proof |
| --- | --- | --- | --- |
| B0 / $0.10 | 49/80 (61.2%) | 1.863 | 0.0380 |
| A0 / $0.10 | 56/80 (70.0%) | 1.754 | 0.0313 |

<!-- /report-table -->

The assisted baseline finds more proofs while spending less. Later assisted
recipes use A0 as their control; plain-checking recipes use B0. These two
controls separate learned advice from automation that can already finish goals.

## Tools and reference guides

- **SearchRocq:** find library lemmas and inspect types or definitions.
- **ReadSkill:** load a reference guide into the conversation.

| Guide available through ReadSkill | Purpose |
|:--------------------------|:-----------------------------------------|
| Rocq phrasebook | Translate common mathematical statements into Rocq. |
| Proof templates | Start from a proof skeleton for a common pattern. |
| Tactics reference | Look up tactic syntax and behavior. |
| Tactic patterns | Choose tactics suited to the current goal. |
| Compilation errors | Interpret an error message. |
| Compiler-guided repair | Plan a repair from compiler feedback. |
| Standard library guide | Find useful modules and lemmas. |

\newpage

# Comparing learned books

## Figure 2 Preparation quality changes the result

![](figures/fixed_books.png){width=100%}

**Validation · original $0.10 runs.** Dotted lines locate each subplot's
control. The arrow B1 → B2 adds verified training completions to the learning
evidence; the deployed solver still uses plain checking.

| ID | Book added to the baseline |
|:------|:------------------------------------------------------------|
| **A1** | Earlier selected book, evaluated afresh with A0 in this audit. |
| **A2** | Sol learns from forty fixed assisted source attempts, then reviews the book. |
| **P1** | Early Sol book from eight source attempts, without A2's terminal review. |
| **S1** | A2's source evidence and procedure, with Luna doing the learning. |
| **B1** | Sol learns from forty plain-checking source attempts; deployed with B0. |
| **B2** | B1's source attempts plus independently verified completions for learning. |

<!-- report-table: books -->

| Setting | Proofs (%) | Cost ($) | $ / proof |
| --- | --- | --- | --- |
| A0 / $0.10 | 56/80 (70.0%) | 1.754 | 0.0313 |
| A1 / $0.10 | 57/80 (71.2%) | 2.001 | 0.0351 |
| A2 / $0.10 | 52/80 (65.0%) | 1.915 | 0.0368 |
| P1 / $0.10 | 50/80 (62.5%) | 1.705 | 0.0341 |
| S1 / $0.10 | 55/80 (68.8%) | 1.956 | 0.0356 |
| B0 / $0.10 | 49/80 (61.2%) | 1.863 | 0.0380 |
| B1 / $0.10 | 49/80 (61.2%) | 2.397 | 0.0489 |
| B2 / $0.10 | 52/80 (65.0%) | 1.802 | 0.0347 |

<!-- /report-table -->

P1 was retained because its early pilot was promising, then checked on the
full development panels. Comparing it with A2 tests whole recipes: source
count, order and terminal review differ. A1's extra proof comes with a larger
bill; fresh books do not consistently improve on A0.

S1 greatly reduces preparation cost relative to A2, without lower observed
validation coverage. B2 improves on B1 when learning receives verified
completions, though its preparation is expensive and A0 remains stronger
in inference. These findings favor better evidence and economical authoring
over simply using a larger author model.

\newpage

# Improving advice and reusing it

## Figure 3 Joint corrections test rule quality

![](figures/rule_repairs.png){width=100%}

**Training reuse · original $0.10 runs · control A2.** R1 changes three
A2 rules, jointly corrected by Guille and the audit coding assistant and
checked with Rocq. A0 remains the ordinary reference.

<!-- report-table: repairs -->

| Setting | Proofs (%) | Cost ($) | $ / proof |
| --- | --- | --- | --- |
| A0 / $0.10 | 63/80 (78.8%) | 1.715 | 0.0272 |
| A2 / $0.10 | 61/80 (76.2%) | 1.709 | 0.0280 |
| R1 / $0.10 | 66/80 (82.5%) | 1.582 | 0.0240 |

<!-- /report-table -->

Correcting advice improves this familiar panel, with substantial uncertainty.
The edits are external to the learned Auditor; the comparison does not
identify which individual correction caused the gain.

## Figure 4 Adaptive learning followed by a frozen book

![](figures/adaptive_frozen.png){width=100%}

**Original $0.10 runs · control A0 in each panel.** During O1 preparation,
Luna solves with the current book; Sol reflects and curates after each score.
The book freezes after the predefined training pass, without terminal review.

<!-- report-table: adaptive -->

| Setting | Proofs (%) | Cost ($) | $ / proof |
| --- | --- | --- | --- |
| Train A0 / $0.10 | 63/80 (78.8%) | 1.715 | 0.0272 |
| Train O1 / $0.10 | 64/80 (80.0%) | 1.492 | 0.0233 |
| Validation A0 / $0.10 | 56/80 (70.0%) | 1.754 | 0.0313 |
| Validation O1 / $0.10 | 56/80 (70.0%) | 1.675 | 0.0299 |

<!-- /report-table -->

O1 lowers inference spending on both panels while retaining coverage.
Training measures familiar reuse; validation measures transfer within
reused development data. A2 and O1 use different preparation recipes,
so their difference cannot be attributed to one learning step.

\newpage

# Spending control and proof success

## Figure 5 Success retained at each stopping allowance

![](figures/success_by_allowance.png){width=100%}

**A0 versus O1 · eighty attempts per panel.** Filled markers are original
runs; open markers are controller replays. Lines join recorded settings.
Both validation curves overlap: the same allowances retain the same coverage.

## Figure 6 Actual spending distinguishes those settings

![](figures/success_by_cost.png){width=100%}

**Same attempts and settings as Figure 5.** This horizontal axis includes
all successful and failed bills. Labels identify the stopping allowance,
which differs from the actual total charge. Success axes are zoomed.

**Validation totals for the highlighted settings:**

<!-- report-table: budgets -->

| Setting | Proofs (%) | Cost ($) | $ / proof |
| --- | --- | --- | --- |
| A0 / $0.10 | 56/80 (70.0%) | 1.754 | 0.0313 |
| O1 / $0.10 | 56/80 (70.0%) | 1.675 | 0.0299 |
| A0 / $0.075 | 56/80 (70.0%) | 1.712 | 0.0306 |
| O1 / $0.075 | 56/80 (70.0%) | 1.586 | 0.0283 |
| A0 / $0.05 | 55/80 (68.8%) | 1.546 | 0.0281 |
| O1 / $0.05 | 55/80 (68.8%) | 1.479 | 0.0269 |

<!-- /report-table -->

The ordinary agent A0 also benefits from a smaller allowance. Compare A0
and O1 at the same allowance to measure the playbook contribution; compare
allowances within A0 to measure budgeting alone. These savings have different
denominators and cannot be added as percentages.

The intermediate setting preserves validation coverage at lower cost.
The lowest trades some coverage for more saving. Both are exploratory
choices from the recorded grid.

\newpage

# The distribution of proof costs

## Figure 7 Lower bill thresholds at common coverage

![](figures/cost_to_proof.png){width=100%}

**A0 versus O1 · original $0.10 runs.** Each step is one successful attempt;
its horizontal position is that attempt's final bill. The vertical axis
divides accumulated successes by all attempts, including failures.

<!-- report-table: stairs -->

| Panel | Common successes | A0 bill threshold ($) | O1 bill threshold ($) |
| --- | --- | --- | --- |
| Training | 63/80 | 0.103 | 0.050 |
| Validation | 56/80 | 0.077 | 0.063 |

<!-- /report-table -->

O1 reaches the highest coverage shared by both methods at a lower successful
bill threshold on each panel. The full curves show where the advantage does
not hold; the training curves cross. This view describes the distribution
of proof costs and does not simulate a new stopping policy.

## Include unsuccessful spending in the economic comparison

<!-- report-table: failure_spend -->

| Panel | Method | Total cost ($) | Failed-attempt cost ($) |
| --- | --- | --- | --- |
| Training | A0 | 1.715 | 0.999 |
| Training | O1 | 1.492 | 0.859 |
| Validation | A0 | 1.754 | 1.162 |
| Validation | O1 | 1.675 | 1.188 |

<!-- /report-table -->

Failed attempts do not create staircase steps, but their cost remains part
of the total bill. The curves therefore complement the total-cost plots;
a method must be assessed on all attempted problems.

## Uncertainty in the main comparisons

<!-- report-table: effects -->

| Comparison at $0.10 | Cost saving | 90% interval |
| --- | --- | --- |
| Checker B0 → A0 | 5.8% | -19.3% to 25.2% |
| Verified evidence B1 → B2 | 24.8% | 6.0% to 39.9% |
| R1 vs A2 · training | 7.5% | -13.7% to 23.2% |
| O1 vs A0 · training | 13.0% | -1.5% to 26.1% |
| O1 vs A0 · validation | 4.5% | -10.1% to 16.6% |

<!-- /report-table -->

Intervals resample whole problems, keeping both repetitions together.
The evidence index also reports grouping by proof-method family.
Verified training evidence improves B2 over B1 with statistical support for
cost under both groupings; the isolated O1 savings remain inconclusive.

\newpage

# Overall contribution

## Figure 8 From tool assistance to budgeted adaptive ACE

![](figures/contribution_map.png){width=100%}

**Validation summary · only settings introduced earlier.** Higher and
further left means more proof success for less inference spending.
Grey arrows identify checker assistance and the ordinary agent's budget
change; teal arrows compare O1 with A0 at matched allowances. A0/$0.10,
A0/$0.075 and A0/$0.05 are the same program with different stopping allowances.

<!-- report-table: budget_effects -->

| Validation comparison | Proofs / 80 | Saving | 90% interval |
| --- | --- | --- | --- |
| $0.075 · Budget alone | 56 → 56 | 2.4% | 0.0% to 5.8% |
| $0.075 · ACE at same allowance | 56 → 56 | 7.4% | -6.1% to 18.7% |
| $0.075 · Combined vs A0/$0.10 | 56 → 56 | 9.6% | -5.2% to 21.3% |
| $0.05 · Budget alone | 56 → 55 | 11.9% | 3.3% to 19.4% |
| $0.05 · ACE at same allowance | 55 → 55 | 4.3% | -7.1% to 14.9% |
| $0.05 · Combined vs A0/$0.10 | 56 → 55 | 15.7% | 0.6% to 28.0% |

<!-- /report-table -->

The contribution has three parts: automatic completion strengthens the
baseline, budget control removes expensive continuations, and adaptive
advice adds further observed savings. The intermediate O1 setting retains
the ordinary baseline's coverage; the lowest setting exchanges a small
coverage loss for more saving. A1 offers the highest observed coverage
at a higher bill, so the choice depends on the cost–success objective.

::: infobox
**Interpretation.** These are development results with separate preparation
costs. Primary problem-level tests of the combined savings remain
inconclusive; family grouping supports the lowest-allowance cost comparison.
Controller replays reproduce recorded trajectories and cache charges,
rather than new model draws.
:::

\newpage

# Insights

## Expensive failures can erase cheaper successes

A2 is cheaper on attempts both methods solve. Spending on failures and
lost proofs erases that benefit, so successful examples alone give an
incomplete account of the economics.

<!-- report-table: outcomes -->

| A0 vs A2 · validation | Attempts | A0 cost ($) | A2 cost ($) |
| --- | --- | --- | --- |
| Both solve | 52 | 0.489 | 0.365 |
| A0 alone solves | 4 | 0.104 | 0.224 |
| A2 alone solves | 0 | 0.000 | 0.000 |
| Both fail | 24 | 1.162 | 1.325 |

<!-- /report-table -->

## Effects vary by recipe and problem family

<!-- report-table: categories -->

| Panel | Group | Attempts | Proofs A0 → O1 | Cost A0 → O1 ($) |
| --- | --- | --- | --- | --- |
| Train | Competition | 40 | 30 → 30 | 1.145 → 1.009 |
| Train | Mathd | 36 | 31 → 32 | 0.461 → 0.378 |
| Train | Induction / algebra | 4 | 2 → 2 | 0.109 → 0.105 |
| Validation | Competition | 40 | 28 → 29 | 1.078 → 0.950 |
| Validation | Mathd | 36 | 26 → 26 | 0.519 → 0.575 |
| Validation | Induction / algebra | 4 | 2 → 1 | 0.157 → 0.150 |

<!-- /report-table -->

O1 improves validation competition coverage at lower cost, while Mathd
coverage stays unchanged and costs more. A2 and P1 lose coverage in both
families. The evidence does not establish a general competition-mathematics
disadvantage for ACE; the smallest group is too small for a broad conclusion.

## Tools and budgets give the clearest practical gains

Automatic completion improves the observed cost–success trade-off.
At $0.05, budgeting contributes most of the combined saving; at $0.075,
the observed ACE contribution is larger.
Learning quality still matters: verified training evidence helps B2,
and Luna makes S1 much cheaper to prepare than the Sol-authored A2.

### Configuration reminder and separate rankings

<!-- report-table: rankings -->

| ID and reminder | $0.10 proofs / 80 | Success rank | Cost rank |
| --- | --- | --- | --- |
| O1 · Adaptive book | 56 | 2 | 1 |
| P1 · Short Sol book | 50 | 7 | 2 |
| A0 · Assisted agent | 56 | 2 | 3 |
| B2 · Verified training completions | 52 | 5 | 4 |
| B0 · Plain agent | 49 | 8 | 5 |
| A2 · Full Sol book | 52 | 5 | 6 |
| S1 · Full Luna book | 55 | 4 | 7 |
| A1 · Earlier book | 57 | 1 | 8 |
| B1 · Plain-source book | 49 | 8 | 9 |

<!-- /report-table -->

Ranks use the original validation allowance, with 1 best; success ties share
a rank. Cost ranks include every attempt and exclude preparation.
R1 is absent because its diagnostic evaluation used training problems only.

\newpage

# Context collapse and brevity bias

## Context collapse

The paper describes useful knowledge disappearing when a model repeatedly
rewrites an entire memory. ACE aims to preserve that knowledge through
incremental updates. [ACE, Sections 2.2–3](https://arxiv.org/html/2510.04618v3#S2.SS2).

| Audit evidence | What it establishes |
|:--------------------------------|:-----------------------------------|
| A2 growth added 59 rules; no duplicate merges or size rejections. | Earlier entries survived growth. Later Auditor decisions could still edit selected rules. |
| No matched whole-memory rewriting treatment. | This audit does not measure a benefit against the paper's context-collapse mechanism. |
| P1 still produced oversized arithmetic feedback; a separate repair preserved structure and compiled. | A book alone did not prevent context overflow. This is a different failure mechanism. |

The inspected failure arose from the proof representation and resulting
verifier output. Preserving memory cannot by itself control that growth.
The separately checked repair diagnoses the problem; the original benchmark
attempt remains a failure.

## Brevity bias

The paper also describes a preference for short, generic advice that loses
useful details. Our short and full books differ in their training sources,
order and review, so their outcomes do not isolate the effect of length.

| Audit evidence | What it establishes |
|:--------------------------------|:-----------------------------------|
| P1 and A2 both trail A0 on validation (Figure 2). | Greater book length did not guarantee better performance; this is a comparison of whole recipes. |
| A2's set-equality rule introduced a variable before splitting a conjunction; that order failed a Rocq probe, while reversing it compiled. | Detailed advice can be incorrect and survive terminal review. |
| A retained rule discouraged `nra`; a direct Rocq counterexample succeeded. | Preserved advice can overgeneralize from a failure. |
| R1 corrected several rules together (Figure 3). | Rule quality is a useful diagnostic target, but individual effects remain unidentified. |

The audit does not establish either paper mechanism as the cause of our
losses. It does establish that incremental preservation and longer advice
are insufficient to ensure correct guidance or manageable feedback.

## Overall conclusion

Our implementation makes ACE roles, proof tools and spending policies
explicit and controllable through Delphyne. Automatic completion and
budgeting provide the clearest practical improvements; adaptive ACE adds
smaller observed inference savings, while economical authors and verified
training evidence improve other parts of the workflow.

The strongest combinations offer a choice between retained coverage and
larger savings with a small coverage loss. These remain development findings:
preparation must be recovered through reuse, uncertainty remains substantial,
and recorded charges include provider cache effects.

*Exact calculations, code references and evidence:
[sources.md](sources.md).*
