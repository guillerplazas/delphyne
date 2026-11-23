---
title: "Experiment Proposal"
---

# For context: Old Report Polished

## ACE

### Implementation details:

- All roles as Delphyne oracles
- [Luna solves; a stronger model writes the book.]{.fill}

### Experiment details

- 3 similar partitions of MiniF2F -> train, validation and text. Test
  never accessed by agent! 40 problems each with 2 seeds.
- [Cost: every attempt runs at one fixed limit (32 requests, \$0.10). We
  read the curve of proofs against money spent, failed attempts included.
  Comparing at different dollar limits, as in October, is
  obsolete.]{.fill}
- 2 scopes of improvements:
    - ACE direct method: wins by the playbook implementation
    - Agent optimizations: tricks such as dropping context entirely,
      adjusting budget limits smartly, and so on. Also: Checker completion
      (see Ladon)
    - [The paper covers the playbook only: the agent optimizations are
      ours. A merged result is labelled as merged.]{.fill}

### ACE Experiments

::: fill
Validation, 80 attempts. Baseline: \$1.86 for 49 proofs. Two identical
runs differ by up to 23% of cost and 4 proofs.

**ACE direct:** a book against the same agent without it.

| Book                                               | Cost          | Proofs of 80       |
|:---------------------------------------------------|:--------------|:-------------------|
| First book, on the baseline                        | +29%          | 49 to 49           |
| Second book, on the baseline                       | −3%           | 49 to 52           |
| Third book, on checker completion                  | −4.5%         | 56 to 56           |

- No book saves. Each cost \$23 to \$45 to write.

**Agent optimizations:** against the baseline.

| Change                                             | Cost          | Proofs of 80       |
|:---------------------------------------------------|:--------------|:-------------------|
| Checker completion                                 | −6%           | 49 to 56           |
| Merged: checker completion and ACE book            | −10%          | 49 to 56           |

- The 7 proofs are the only supported gain (p = 0.03). No saving is
  supported.
:::

### Current list of Contributions

::: fill
| Claimed in October                              | What it is                                             |
|:------------------------------------------------|:-------------------------------------------------------|
| Whole package: 21% cheaper, 6 more proofs       | Withdrawn: three changes at once, unequal dollar limits |
| ACE book: 4.5% cheaper at equal proofs          | Inside noise                                           |
| Checked completions: book 25% cheaper           | Cheaper than a worse book, not than no book            |
| A Luna-written book is 92% cheaper to write     | It saved nothing                                       |
| Checker completion: 7 more proofs               | Holds. Not ACE                                         |
:::

### Missing pieces/Critique of our methodology

- Most results within noise
    - [Two identical runs differ by up to 4 proofs and 23% of cost. 2
      seeds are not enough: 8 seeds detect 18%.]{.fill}

::: fill
- Changes were merged before each was tested alone.
- Validation was reused for every choice: the method is fitted to it.
- ACE overfits: a rule helps on the training problem it came from and
  rarely fits another.
- A stronger model wrote the book, unlike in the paper: a gain could be
  its knowledge.
:::

## AutoResearch or Ladon

### Ladon’s great contribution – “Checker Completion”

- [Built in an early informal iteration of Ladon.]{.fill}
- Ladon developed a very powerful step on the oracular programs pipeline.
  [Numbers: second table above.]{.fill}
- It is an adaptation of a tool that applies a set of predefined tactics
  and proof closers to the submitted answer
    - [Adapted from the tactic list of the Rocq skill guide. When a proof
      stops short, the checker keeps the verified part, tries 17 routine
      tactics on each open goal, and Rocq checks the result.]{.fill}

### Current list of contributions

::: fill
- 7 more proofs of 80 for the same bill: 18% less per proof. The only
  supported gain of the project.
:::

### Missing pieces

::: fill
- Statistical rigour: supported on validation only, with 2 seeds. Ladon's
  own candidates were screened on 8 to 16 attempts; none is supported.
- No step curve yet.
- Two more ideas needed. Leads so far, both unsupported: reserved
  submission (near the end, remove the tools and ask for a proof) and
  history removal.
:::

# Findings and new proposal

## Revisiting the narrative and experiments

::: fill
- Question: which changes make the prover cheaper, and at what price in
  proofs?
- 78% of the bill goes to attempts that fail. A change saves only if it
  shortens failures or turns them into proofs.
- Program (checker completion): turns failures into proofs.
- Context (ACE book): does neither. Its rules are applied but rarely fit
  a new problem.
- Control (stop rules, history resets): acts on failures directly. Not
  yet tested on the baseline.
:::

## Experiment proposal

::: fill
- One baseline: the simplest agent (Luna, 32 requests and \$0.10 per
  attempt, no playbook, proofs checked as written).
- Each change is run alone on it, with 4 validation and 2 train seeds.
  What saves is merged afterwards. Test is opened once, at the end.
- Reading: cost first, proofs beside it. A change is kept if it saves
  outside the measured noise without losing proofs.
- Nothing has been run yet.

**M1. Noise floor (\$11).** How much do two identical runs differ?

- Run: the baseline, unchanged, 8 validation and 4 train seeds.
- Read: SD of cost and of proofs per run; the noise band for 2, 4 and 8
  seeds.
- Then: band as expected (±4 proofs, ±23% of cost): the planned seeds
  stand. Wider: more seeds for everything below.

**C1. Checker completion alone (\$5).** Does it save, or only add proofs?

- Run: the baseline with checker completion, in the same session as M1.
- Read: cost and proofs against the band; share of proofs the checker
  finished.
- Then: outside the band on both partitions: kept. Inside: the 7 proofs
  were partly chance.

**F1. ACE and completion, 2×2 (\$15).** What does ACE do alone, and with
completion?

- Run: one recipe, Luna in every role, one pass over the 40 train
  problems. One book learned on the baseline, one on the completion
  agent; each evaluated on its own agent.
- Read: the effect of the book alone, of completion alone, and of both;
  the cost of writing each book.
- Then: saves in neither cell: the null holds for a clean recipe. Saves
  only without completion: the book re-teaches what the checker gives.

**D1. Ceiling (\$3).** Would correct knowledge change the failures at
all?

- Run: a hand-written, compiled note for each of the 7 failures read as
  "missing knowledge"; the 18 hard validation problems, 4 seeds. A
  ceiling, not a method: the notes know the problems.
- Read: per problem, solved or not, with and without its note.
- Then: at least 4 of 7 flip: knowledge is the limit, V1 runs in full.
  None flips: V1 is not run.

**D2. Priming (\$6).** Is the book's effect only priming?

- Run: six lines on tactics and syntax added to the prompt, against F1's
  book, which is 40 times longer.
- Read: cost; requests to proof; first proposals accepted.
- Then: six lines equal the book: the learned rules add nothing.

**H1. History resets (\$11).** Do resets save, or only buy proofs?

- Run: when the conversation gets long, restart from the problem, the
  checked part of the proof and the last two exchanges. Two variants:
  plain, and with notes written by the agent.
- Read: cost and proofs; repeated proposals after a reset.
- Then: cheaper with proofs kept: a saving. More proofs for more cost: a
  coverage tool.

**L1. Ladon on stop rules (\$12).** Does the loop climb when its metric
has no noise?

- Run: Ladon edits one stop function. Each candidate is scored by
  replaying recorded train attempts, which is exact. At most 20
  proposals.
- Read: the saving on held-out validation attempts; the step curve.
- Then: the saving holds on validation: Ladon's rule is kept. Nothing
  beats the rule found by hand (−10% by replay, no proof lost): the loop
  checks ideas, it does not find them.

**V1. ACE rebuilt (\$36).** Does ACE save once its traced faults are
fixed? Only if D1 shows headroom.

- Run: checked proofs from a stronger model for the train problems Luna
  fails; every rule quotes a compiled snippet; 140 training problems instead of 40.
- Read: cost; proofs on the 18 hard problems.
- Then: saves outside the band, writing cost included: ACE works once it
  has checked proofs and coverage. Gain on train only: memorization.

**X1. Merge (\$4).** Do the savings add up?

- Run: everything kept so far, together, against the baseline and
  against each of its parts.
- Then: about the sum of its parts: frozen for the test. Less than its
  best part: the changes interfere.

**T1. Test (\$29).** Does it hold on untouched data?

- Run: once, 8 seeds, everything frozen. Margins fixed in advance: 10%
  of cost, 5 points of proofs.
- Then: reported either way. No tuning afterwards.
:::

::: fill
## Budget options

- Base, \$132: the ten experiments above.
- Expanded, \$258: the base and four additions.
    - **254 more unseen problems on test (\$58).** Detects a saving of
      10%; the 40 test problems alone detect 18%.
    - **Ablations of the rebuilt ACE (\$31).** Which fix of V1 made the
      difference. Only if V1 saves.
    - **Six harness fixes from the traces (\$22).** More candidates for
      a saving on failed attempts, each run alone.
    - **Two more changes on test (\$15).** Every kept change reaches
      test, not only completion, book and merge.
:::

## Possible findings

::: fill
- **A. ACE does not help this prover.**
    - If: F1 and V1 stay inside the noise; D1's notes flip nothing; D2's
      six lines equal the book.
    - Then: a negative result with its causes.
- **B. ACE helps once it has checked proofs.**
    - If: D1 flips at least 4 of 7; V1 saves outside the noise.
    - Then: ACE needs ground truth and coverage, not more rules.
- **C. Savings come from control, not from context.**
    - If: H1 or L1 save with proofs kept; X1 adds up; T1 confirms.
    - Then: budgeting and control become the main line of the thesis.
- **D. Nothing leaves the noise.**
    - If: M1's band is wider than planned, or no change clears it.
    - Then: we report the band and what it takes to detect 10%.
:::

# Third idea to explore

::: fill
1. **Decision gate** (*Think Before You Act*). A cheap check before each
   action. Fit: failed attempts resend the same proof or use tactics Rocq
   does not have; a program catches both. Effort: small.
2. **Evidence-linked memory** (*Don't Just Trust Your Memory*). Each
   lesson stays linked to the run it came from, and the agent can open
   it. Fit: our rules lose their decisive step. Effort: small, one
   read-only tool.
3. **TreeFlex**. The agent saves its states as nodes of a tree and
   chooses where to resume. Fit: the closest to Delphyne's search trees;
   a history reset with a choice. Effort: medium, and it may cost more
   tokens.
4. **SIFT** (*Self Improvement via Fast Tree-search*). A model ranks
   candidate patches in pairs before any paid benchmark. Fit: Ladon,
   where every candidate costs a panel. Effort: medium.
:::
