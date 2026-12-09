---
title: "Details behind the discussion document"
subtitle: "Parameters, decision lists, earlier runs, limits"
date: "18 November 2026"
---

Reference material for `report.md`; not meant to be read through. Generated
tables are in the files listed in section 7.

# 1 Experiments: parameters and what each outcome means

Shared: Luna at medium reasoning, skill guides and library search, 32
requests, \$0.10 allowance, 32,768 output tokens. Every modification is run
alone on the baseline. Controls run in the same session as their
treatment. Every proof is re-checked by Rocq. A result is read as cost
(with the cost of writing a book), then proofs, each against the M1 band.
The costs of F1, D2, V1, H1 and X1 are estimates: no run of those
configurations exists (`budget.md`).

## M1 Noise floor of the baseline (\$11.07)

- **Design.** The baseline unchanged: eight new validationX draws, four
  new trainX draws.
- **Readout.** SD of cost and of proofs per draw; the band for two, four
  and eight draws; solve rate per problem over ten draws.
- **Then:**
  - Band close to the pooled estimate: keep the draws planned below.
  - Band clearly wider: raise the draws of the later experiments first.
  - The two old draws fall outside the new eight: the provider drifted; no
    old control may be reused.
  - Problems solved 0 of 10: fix them as the "out of reach" list and check
    each against `failure_anatomy.md`.

## C1 Automatic completion alone (\$5.22)

- **Design.** The agent with automatic completion, four validationX and
  two trainX draws, in M1's session.
- **Readout.** Cost and proofs against the band; solve rate per problem
  for both agents; the share of its proofs that the checker finished or
  that followed a hint.
- **Then:**
  - Cheaper or more proofs outside the band on both partitions: kept;
    report the size with an interval.
  - Outside on validationX only, as recorded: report it on the problems
    where the checker or its hints act.
  - Inside the band: the recorded seven proofs were partly chance, as the
    reading suggests for half of them. Completion is then kept for speed
    (fewer requests), not for proofs.
- **Not separated.** The checker and its prompt change together. A
  configuration with hints but without finishing would separate them; it
  is not planned.

## F1 ACE and automatic completion, 2×2 (\$15.10)

- **Design.** One recipe, run twice: the adaptive ACE loop over the 40
  trainX problems in a fixed order, one pass, Luna as solver, Reflector
  and Curator, no Auditor, book limit 6,000 tokens. Once with the baseline
  as solver, once with the completion agent. Each book is frozen and
  evaluated on its own agent, four validationX and two trainX draws.
- **Readout.** The four cells, cost and proofs. The effect of the book
  alone, of completion alone, and their interaction. Writing cost and
  pay-back for each book.
- **Then:**
  - The book saves alone but not with completion: the two overlap; the
    book re-teaches what the checker supplies. Read its rules for routine
    closers.
  - The book saves in neither cell: the recorded null holds for a clean
    recipe with one model in all roles. V1 is the remaining test.
  - The book saves in both: a Luna-written book is enough; the stronger
    learner was the problem. It goes to X1.
  - The book costs more: report which requests grew (the first recorded
    book on the baseline cost 29% more through long conversations and
    prover crashes).

## D3 Does the training set contain what validation needs? (\$0, done)

Each statement is assigned the library families it names. trainX has no
floor, complex-number or factorial problem and one solved list problem. Six of the 13 validation problems the completion agent does
not solve twice touch a family with no solved training problem; the
baseline fails the same 13 (`family_coverage.md`). The adaptation pool
adds 2 floor, 2 complex, 3 factorial and 8 list problems. Still to do:
Guille checks the family of the 13 failures by hand. Coverage is thin even
with the pool, so V1 must report, per family, whether a solved example
existed at all.

## D1 Ceiling: would correct knowledge change the failures? (\$3.19)

- **Link tested.** 1.
- **Design.** One note of at most 120 words for each of the seven
  validation failures read as knowledge-limited (`aime_1991_p6`,
  `algebra_others_exirrpowirrrat`, `amc12a_2019_p21`,
  `mathd_numbertheory_303`, `mathd_numbertheory_530`, `aime_1991_p9`,
  `amc12_2001_p21`). Each note is written from both readings of
  `failure_anatomy.md`, and every lemma name and snippet is compiled in
  that problem's file first. No note contains a proof.
- **Parameters.** The seven notes together in the playbook position. The
  18 validationX problems not solved in every recorded attempt. Four
  draws. Control: four of M1's draws.
- **Readout.** Per problem, proofs of four with and without; whether the
  proof uses the note's lemma; requests to proof; cost.
- **Then:**
  - At least 4 of 7 go from at most 1 of 4 to at least 2 of 4: the
    failures are knowledge-limited; a perfect book is worth about 4
    problems of 40. Run V1 in full, aimed at these families.
  - 1 to 3 flip: partial headroom. For each that did not, read whether
    the note was used and name the next blocker. Run V1 and state the ceiling.
  - None flips, notes used: correct knowledge does not change the outcome
    at this budget. V1 is not run.
  - None flips, notes ignored: a presentation fault; move the notes
    before the output format and rerun once.
  - Another problem gets worse: irrelevant advice has a cost.
- **Caveat.** The notes know the validation problems: a ceiling, never a
  method. The second reading already lowers the expectation (section 8 of
  `failure_anatomy.md`).

## D2 Is the book's effect priming? (\$5.51)

- **Link tested.** 5.
- **Design.** Six lines added to the baseline's pitfalls: tactics that do
  not exist here and what to use; parenthesize the argument of `change`
  and `set`; close every goal before `}`; `by (tac1; tac2)`; no
  computation on naturals above 1,000 or on reals; `proj1`, not `.1`.
  About 120 tokens against a book's 4,800.
- **Parameters.** Baseline (M1), baseline with the note, baseline with
  F1's book. Readout fixed in advance: cost; requests on problems all
  three solve in every draw; first proposals accepted; first proposals
  with a missing tactic; "not found" reports
  that point at Lean.
- **Then:**
  - Note equals book: the learned rules add nothing beyond priming. The
    note joins the baseline's prompt (Guille's decision), and every later
    book must beat it.
  - Book better than note, outside the band: learned content has value;
    find the rules through `rule_use.md`.
  - Note saves or adds proofs outside the band: the cheapest improvement
    found, a change to the context that works; it goes to X1.
  - Note changes nothing, not even the missing-tactic rate: the model
    ignores prompt pitfalls; try it as first feedback after an error.

## V1 ACE rebuilt against the traced faults (\$36.28; \$67.07 with ablations)

> **Note of 2026-12-07.** Change (b) no longer needs a paid teacher:
> checked reference proofs of the training problems exist, sealed, in
> `reference_proofs/`. The teacher parameters below and the \$23.10
> teacher line of `budget.md` are superseded. Change (b) is also planned
> alone, as G1. Current plan: `docs/experiment_plan.md` (sections 4 and
> 6, G1 and V1).

| Change | Fault it answers |
|---|---|
| a. Luna in every role | The paper's protocol; a Luna-authored book did no worse; already in F1 |
| b. A checked proof from a stronger model for every training problem Luna fails | 12 rules come from failed attempts; 4 call themselves unverified |
| c. A rule must quote a snippet that compiled in its source proof | Rule 26 lost its decisive step; rule 16 is contradicted |
| d. Training set of 140: trainX plus the adaptation pool | D3: families without a solved example |
| e. Rules filed by library family; the statement's family first, at most 15 shown | 9 of 25 rules never fire; all 58 are always shown |

- **Links tested.** 2, 3 and 5.
- **Parameters.** One pass, online order as in the adaptive book. Families
  from the D3 classifier. Rules of at most 80 words plus a snippet. Book
  limit 6,000 tokens. Teacher: Terra, 64 requests, \$2 allowance, one
  attempt per failed problem. No Auditor: change (c) checks by program
  what the Auditor judged. Evaluated on the baseline, four validationX and
  two trainX draws, against the baseline and against F1's book.
- **Checks before any outcome is read.** Every snippet compiles. Each D1
  family has a rule. On validation those rules appear in proofs of sibling
  problems.
- **Readout.** Cost; proofs on the 18 hard validation problems; requests
  to proof on the others.
- **Then:**
  - Saves outside the band, writing cost included at a stated number of
    problems, on family problems where its rules fired: ACE works once it
    has ground truth and coverage. Run the
    ablations (without b, d, e). To X1.
  - Equals F1's book and the baseline, D1 showed headroom: per D1 family,
    is the needed rule absent (coverage is the limit even with a teacher),
    present and unused (presentation), or used and insufficient (compare
    the rule with the D1 note)?
  - Equals the baseline, D1 showed no headroom: a consistent null.
  - Costs more or loses proofs: list the lost problems and the rules used
    there.
  - Gain on trainX only: memorization; report the gap.

## H1 History resets (\$11.02)

- **Question.** Does an agent that restarts from a fresh context do better
  than one that re-reads its whole conversation, and does it matter
  whether it carries notes across the restart?
- **Why (from the traces and from September).** Failed attempts repeat
  30% of their proposals and loop on `admit`. The baseline's conversation
  grows to about 17,000 input tokens by request 16 and 31,000 by request
  32. Dropping history gained 3 to 7 proofs of 80 in four September
  comparisons on another agent, which had automatic completion (section
  4). H1 is therefore the first test of a reset on the plain baseline.
- **Design.** Baseline (M1), plain drop, drop with notes.
  - *Reset.* From request 8, when a request would exceed 15,000 input
    tokens; at most two per attempt. On the baseline's recorded validation
    attempts this fires in all 31 failed ones and in 11 of the 49 solved
    ones, at request 13 in the median, with 63% of the spend still ahead.
  - *Kept.* System prompt, problem, the last checked proposal with its
    feedback (verified part and open goals), the last two exchanges.
    *Dropped.* Everything older, and the model's carried reasoning state.
  - *Notes.* Before the reset, one billed request asks for at most 150
    words: names confirmed to exist, names confirmed not to exist,
    approaches that failed and why, the plan. They replace the dropped
    messages. The request counts towards the 32.
- **Parameters.** Four validationX and two trainX draws for each new
  configuration. The trigger and the note prompt are fixed on recorded
  trainX attempts before any run. A wrapper around the agent's query does
  the dropping, as in September (`prove_economy.py`).
- **Checks first.** How often it fired; no tool call separated from its
  result; in 20 notes read by hand, the share of wrong claims.
- **Readout.** Cost, split into fresh input, cached input and output (a
  reset discards cached input); proofs. After a reset: repeated proposals,
  lookups of names already looked up, requests to proof.
- **Then:**
  - Cheaper outside the band, proofs kept: a saving; to X1. More proofs
    with plain drop alone would mean that forgetting itself helps.
  - More proofs for more cost, as in September: report cost per proof; it
    is a coverage tool, not a saving.
  - Notes beat plain drop: curated memory matters; X1 tries the ACE book
    as that memory across problems.
  - Notes equal plain drop: what is carried adds nothing at this length.
    Keep plain drop, which is cheaper.
  - No difference from the baseline: at 32 requests the conversation is
    too short for resets to matter. Report with the firing counts; the
    September gain then belongs to the longer 64-request controller.
  - Worse: read where the proof state was lost. In September a window
    that trimmed at every step fell into tool-only loops.

## L1 Ladon over stop rules, by replay (\$12.40)

- **Question.** Does the propose, measure, keep loop climb when its metric
  has no noise?
- **Design.** The Researcher edits one function, `stop(steps) -> bool`.
  Each step carries price, tokens, verdict, proof text and a crash flag.
  An accepted rule becomes the next reference. Candidates are scored by
  replay on the baseline's trainX attempts (240
  after M1). Metric: total cost. Constraint: keep 98% of proofs. Accept at
  1% less cost. At most 20 proposals. The Researcher sees
  trainX summaries, never validation.
- **Reference line.** Reading the traces already gave a rule: stop when
  the same proof is sent three times, or `admit` is sent, or a request
  exceeds 100,000 input tokens (50,000 with completion; thresholds chosen
  on trainX). It saves 6.2% on
  trainX and 9.6% on validationX on the baseline, and 19.5% and 25.5% with
  completion (`savings.md`).
- **Then:**
  - Held-out saving within 5 points of the trainX saving, at most 2% of
    proofs lost: Ladon's kept rules, with a step curve.
  - Held-out saving much lower: the rules fit the recorded attempts.
    Report the gap and keep the simplest rule.
  - Nothing beats the reference: reading traces beat the loop. The loop's
    value is then checking ideas, not finding them.

## L2 Harness fixes from the traces (optional, \$22.04)

Check a proof even when the reply also calls a tool. Answer an identical
resubmission with one line. Warn on naturals above 5,000. Do not charge a
request for a prover crash. Answer a failed lookup with the nearest names
that exist. The D2 note as first feedback. The Researcher's best idea.
Each: two draws on both partitions; first check that it triggered and how
often. Triggered often and saving outside the band: keep, to X1.
Triggered rarely: drop without an outcome claim. Inside the band: list
under "ideas that did not help".

## X1 Merge of what saved (\$3.51)

Every modification kept by C1, F1, D2, V1, H1, L1. Four validationX draws,
against the baseline and against each of its parts. About the sum of its parts: frozen for T1. Less than
its best part: two modifications interfere (a reset may drop what a note
or a book relies on); freeze the best single one and say so.
Nothing kept: not run.

## T1 testX (\$28.94; \$101.62 with all optional parts)

Reserved for this from the start; last, once. 40 problems, eight draws:
baseline, completion alone, book alone, the merge. Everything frozen and
hashed first. Margins fixed in advance: 10% of cost, 5 points of coverage.
The analysis is `tools/analysis/paired_evaluation.py`. Guille opens and
launches; agents never read it. Detects 17.5% of cost and
3.9 points; with the 254 never-exposed problems (four draws) about 10% and
2 points. Outcomes: completion against the baseline is reported either way; a book
inside the margins means "ACE as adapted has no practically relevant
effect", with the reasons from D1 to D3; a modification or the merge
outside the margin is a positive result on untouched data; testX
disagreeing with validation is reported as such, with no further tuning.

# 2 Evidence behind the main text

Moved from the 13-page version of 18 November, unchanged except where the
design has changed since (one control, the baseline). The full earlier
version is `previous/report_round3_13pages.pdf`.

## 2.1 Configurations in full

"Completion agent" is short for "agent with automatic completion".

| Code | Plain name | Checker | Playbook | Compared with |
|---|---|---|---|---|
| B0 | Baseline agent | Checks the script exactly as written | None | none |
| A0 | Agent with automatic completion | Also closes leftover routine goals | None | Baseline |
| B1 | Baseline with an ACE book | As the baseline | Learned from 40 recorded baseline attempts by a stronger model (Sol); final review by an Auditor | Baseline |
| B2 | Baseline with an ACE book learned from completions | As the baseline | As B1; the learner also saw checked completions | Baseline |
| O1 | Completion agent with the ACE book | As A0 | Learned online over the 40 training problems by Sol, then frozen; no Auditor | Completion agent |

Shared by all five: Luna at medium reasoning, skill guides and library
search as tools, the same six pitfalls in the system prompt, an informal
proof sketch with each problem, 32 requests and \$0.10 per attempt. None
resets its history. No simpler agent (no tools, or one shot) was ever run
on these partitions.

Five more books exist on top of completion, all compared with the
completion agent: a fixed-source book with Auditor (A2), the same recipe
with Luna as learner (S1), a short book of eleven rules (P1), an earlier
book (A1) and a hand-corrected one (R1).

Automatic completion changes two things at once. When a script fails or
stops short, the checker keeps the verified part and tries 17 routine
tactics (`lia`, `nra`, `reflexivity`, ...) on each open goal; if all close,
the proof is accepted, and otherwise the feedback names the tactic that
would close each goal. The system prompt also tells the model to leave
routine goals to the checker. The two were never separated.

A panel is 40 problems attempted twice: 80 attempts. A *draw* is one pass
over the 40 problems.

## 2.2 Run-to-run noise and the band

The model samples afresh on every attempt. Two draws of the *same*
configuration therefore differ, and each recorded panel contains exactly
such a pair. Pooling the 19 recorded pairs shows how much results move when
nothing changed.

The **band** is the range that covers 90% of those chance differences. For
two configurations of 80 attempts each it is about ±4 proofs and ±23% of
cost.

- A difference **inside** the band is no larger than what two identical runs
  show. It tells us nothing.
- A difference **outside** the band is unlikely to be chance. With 19
  comparisons, about two still land outside by luck.

The band treats the two sides as unpaired and is a planning figure. The
project's rule is the paired test over problems; `savings.md` gives its
p-value for cost and for proofs beside every comparison.

| Comparison (validationX) | Proofs of 80 | Cost change | Reading |
|---|---|---|---|
| Automatic completion against the baseline | 56 vs 49 | −5.8% | Proofs outside the band |
| ACE book against the baseline (B1) | 49 vs 49 | +28.7% | Cost outside the band, worse |
| ACE book from completions against the baseline (B2) | 52 vs 49 | −3.2% | Inside |
| ACE book against the completion agent (O1) | 56 vs 56 | −4.5% | Inside |
| Fixed-source book against the completion agent | 52 vs 56 | +9.1% | Inside |
| Short book against the completion agent | 50 vs 56 | −2.8% | Proofs outside the band, worse |

On trainX automatic completion gives 63 against 61: inside. All comparisons
and the method are in `noise_floor.md`. The band pools all configurations,
so it is a planning figure until M1 measures the baseline directly.

## 2.3 Automatic completion

On validationX the completion agent proves 56 of 80 against the baseline's
49, outside the band; on trainX 63 against 61, inside. Cost is about 5%
lower on both, inside the band.

**What the counts say** (`trace_facts.md`).

| Proofs of the completion agent | validationX (56) | trainX (63) |
|---|---|---|
| Finished by the checker | 12 | 20 |
| Written by the model after feedback named a closing tactic | 19 | 14 |
| Neither | 25 | 29 |

The checker closes mostly with `reflexivity`, `lia`, `lra` and `nra`. On
the problems both agents solve in every draw, completion needs fewer
requests on 10 and more on 5 (validationX), and on 15 against 7 (trainX).

**What the reading says.** Ten problems are solved more often with
completion and two less often. The 13 failed baseline attempts on those ten
were read beside a solved attempt of the completion agent
(`failure_anatomy.md`, section 7).

| What made the difference | Problems | Example |
|---|---|---|
| The checker closed the last goal | 3 | `imo_1968_p5_1`: both agents stall on goals like `0 <= 1 / 2`; the baseline spends 15 requests looking for a lemma, the checker closes with `lra` |
| The model reused a tactic the feedback named | 2 | `aime_1991_p9`: `field_simplify_eq; nra` is taken word for word from the feedback, for the step both baseline draws stalled on |
| A different route; nothing shows the checker mattered | 5 | `induction_pord1p1on2powklt5on2`: the baseline chose an induction invariant that is false |

So the mechanism is visible, but only half of the recorded gain can be
traced to it; the other half looks like run-to-run difference. C1 measures it again.

What the model leaves open is telling: trivial facts over the reals
(`0 < (1 - s)^2`, `ln 2 <> 0`) and equalities that cancel a division. It
searches for a lemma instead of trying `lra` or `nra`. A program supplies
this more reliably than advice does.

## 2.4 Why attempts fail

The first reading was made on the agent with automatic completion: all 41
of its failed attempts were read; `failure_anatomy.md` has one row per problem.
This is a reading, to be spot-checked; section 8 of that file re-reads
the baseline on the eleven validation problems neither agent solves.

| Blocker | Problems (of 23) | Example |
|---|---|---|
| Library of one family is unknown; the idea is known | 9 | `aime_1991_p6`: guesses floor lemmas, then submits the same script 18 times |
| Computation blows up on large numbers | 6 | `mathd_numbertheory_43`: tries to compute 942!, 26 prover crashes |
| The idea is never found | 5 | `imo_1984_p6`: `nia` times out 23 times |
| Other (number scope, self-corrupted goal) | 2 | `aime_1991_p9`: `vm_compute` on a goal over the reals |
| Not provable as formalized | 1 | `mathd_algebra_282`: needs the irrationality of pi |

Two consequences. First, reusable advice could matter for at most 13 of the
23 failing problems, and for 9 of them it must be about one library family.
Second, failed attempts waste their budget in ways no playbook addresses.
The waste is the same with and without completion (`trace_facts.md`,
validationX, baseline / completion agent):

- 30% / 30% of proposals in failed attempts repeat the previous proposal;
- 79 / 55 proofs were sent together with a tool call and never checked;
- 39 / 43 checks crashed the prover and still cost a request;
- failed attempts use 31 / 30 of their 32 requests: the request limit ends
  them, not the dollar limit;
- the 16th request of an attempt carries about 17,000 / 18,000 input
  tokens, the 32nd about 31,000 / 38,000: the conversation is re-read at
  every step.

## 2.5 What an ACE book does

**On top of completion** (the adaptive book, read in the conversations):

- **It is applied.** On `mathd_algebra_185` the first proposal with the book
  is rule 15 almost verbatim. That is the book's only training gain, on the
  problem the rule came from.
- **It rarely fits.** Of the 25 rules that name a distinctive lemma, 9 never
  appear in a validation proof, 14 appear about as often without the book,
  one more often, one less often (`rule_use.md`).
- **Where it fits, the problem fails for another reason.** `sqrt_def` is
  used more with the book, on two problems that fail on complex arithmetic
  and on number scopes.
- **Details get lost.** Rule 26 kept the lemma names and dropped the step
  `rewrite Hk. exists k. ring.`; one draw then spent 28 requests on a false
  goal. Rule 16 advises against a pattern the winning proof uses. Four
  rules call themselves "an unverified suggestion".
- **Nothing is revised.** This book had no review step; no rule was edited
  after it was written, and three pairs of rules contradict each other.

**On the baseline** (the two recorded books; counts here, the reading is
section 9 of `failure_anatomy.md`):

- The first book adds no proof and costs 28.7% more: twice as many attempts
  with a request above 50,000 input tokens (18 against 9) and more prover
  crashes (66 against 39).
- The book learned from completions gives 52 against 49, inside the band.
  Of its 34 rules that name a lemma, 12 never appear in a validation proof
  and 15 appear about as often without the book (`rule_use.md`, signatures
  extracted automatically).
- This book can pass on what completion gives for free: its learner saw the
  routine tactics that closed the goals. F1 measures this
  overlap: one recipe, with and without completion.

## 2.6 Found proofs arrive sooner; priming; Lean habits

| validationX, per draw of 40 | Within 2 requests | Within 8 | Within 32 |
|---|---|---|---|
| Baseline | 7, 6 | 17, 16 | 25, 24 |
| Baseline with the book from completions | 8, 7 | 19, 19 | 25, 27 |
| Completion agent | 7, 7 | 18, 19 | 28, 28 |
| Completion agent with the ACE book | 11, 10 | 19, 20 | 28, 28 |

On trainX the pattern is the same (8, 8 against 13, 11 within two requests
on top of completion). With the book, solved attempts need 6.7 requests
against 8.1; failed attempts need about 31 and 30. On the 25 validation
problems the completion agent solves in every draw with and without the
book, the book uses fewer requests on 12 and more on 8. On the baseline the
book from completions shows the same shift: fewer requests on 11 of 22
shared problems, more on 3.

The likely cause is priming. First proposals that use a tactic which does
not exist in this Rocq (`norm_num`, `omega`, ...), of 80:

| Baseline | With book (B1) | With book from completions (B2) | Completion agent | With the ACE book (O1) |
|---|---|---|---|---|
| 27 | 13 | 10 | 30 | 5 |

No rule says this; a page of Rocq text seems to be enough. D2 tests this
directly.

**Is the solver writing Lean?** Partly (`name_origin.md`). Every name that
Rocq reported as "not found" was looked up in Mathlib and in Rocq's own
libraries. In the completion agent's 160 attempts there are 618 such
reports (592 for the baseline; automatic completion does not change them):

- 270 point at Lean: a Lean tactic (`norm_num`), an exact Lean or Mathlib
  lemma name (`mul_eq_zero`, `sq_nonneg`), or a Lean name in Rocq dress
  (`Rdiv_eq_iff` for `div_eq_iff`).
- 270 are in neither library but written in Rocq's style (`Rmult_eq_zero`,
  `INR_S`): the solver knows how Rocq names things and not what exists.
- 68 exist in Rocq and only lack an import or a module qualifier.

With the ACE book the Lean-pointing reports fall from 270 to 158 (fewer on
44 problems, more on 8; exact test over problems, p < 0.0001, exploratory),
while solved attempts stay at 119 and 120 of 160. The book from completions
does the same on the baseline (110 against 153 on validationX, p = 0.03).
Per request, failed attempts carry no more of these reports than solved
ones. So the Lean habit is real and a book removes much of it, but removing
it adds no proof: it is not what blocks the failures.

## 2.7 Fixed limits or curves?

Curves, from one run at a fixed limit.

- Run every attempt at 32 requests and \$0.10. Report proofs against spend
  over the whole range. For the dollar allowance this replay is exact: the
  prompt never mentions dollars, and all 480 recorded replays are
  reproduced.
- The request limit must stay fixed. The prompt tells the model how many
  turns it has, so a shorter limit cannot be simulated; "proofs within n
  requests" is a description of when proofs arrive, not of a run with a
  lower limit.
- A single limit hides the effect of section 2.6: with and without the book
  the agent ends at the same number of proofs and differs before.
- If one operating point is wanted, choose it on trainX and confirm it on
  testX. Never choose it on the data it is reported on.

# 3 Our ACE against the paper

The table (paper, ours, why it may matter) is in section 3.3 of
`report.md`.

**The Auditor.** It reviews a finished book in five batches and may keep,
drop or rewrite a rule; it cannot add one and does not run Rocq. The
fixed-source books had it (A2, S1, B1, B2): it dropped 0 to 3 rules of
about 60 and rewrote 2 to 9. The adaptive ACE book and the short book did
not. Its benefit was never measured in isolation; an 8-problem screen in
September kept it off; and it retained a wrong rule in A2 with an incorrect
justification. The rule-level reading of `report.md` is therefore about a
book *without* Auditor, and F1 and V1 do not use one.

The paper also states its own limit: ACE needs a reliable feedback signal
and helps most where knowledge goes "beyond what is already embedded in
model weights or simple system instructions".

# 4 Earlier runs behind the story

The audit re-examined 43 earlier comparisons and ran eight books afresh;
no book shows a supported saving against the same agent without it. Seven
earlier results help the argument. "Audit" in the last column means paid
runs of the audit; "earlier" means a campaign before it, which the audit
at most replayed and re-priced.

| Earlier run | What it showed | Used for | Status |
|---|---|---|---|
| Automatic completion (11 June; measured against the baseline in September) | 49 to 56 proofs of 80 on validationX | A change to the program, not to the context; tested alone in C1 | Audit; proofs supported on validationX (p = 0.03). First committed on 11 June |
| History resets (16 and 17 September) | More proofs in all four matched comparisons, at more cost; see below | A change to the control of the conversation: motivates H1 | Earlier; replayed and re-priced by the audit, which lists the effect of resets as untested |
| First diagnosis of a playbook (5 September) | Fewer requests on problems solved anyway; the failures, which carry the cost, were not reached | Link 5; reproduced in `trace_facts.md` | Earlier analysis; the audit says the same of its own runs: successful ACE trajectories often use fewer requests, but costly failures erase those gains |
| Repair rules for syntax errors (5 September) | Repeated syntax errors fell from 51% to 26%; 56 against 54 proofs at about 13% more cost | The errors a book can describe are the ones the solver recovers from | Earlier; the proof and cost figures are in the audit's census, the 51% to 26% rate is not audited |
| Checked completions shown to the learner (B1 to B2) | 49 to 52 proofs, 24.8% cheaper | Verified evidence helps the learner: motivates V1 | Audit; the saving against the first book is supported (p = 0.05); against the baseline it is 3% (p = 0.84) |
| Luna-authored book | 55 against 52 proofs at 92% lower preparation cost | A cheaper learner may do; whether it does for the adaptive recipe is untested: motivates F1 | Audit |
| Stall rules by replay (6 September) | A stopped attempt is a prefix of the recorded one, so stop rules can be scored exactly | Basis of L1 | Principle; the same method as the audit's own replays, which the pack reproduces (480 of 480) |

**History resets in detail.** A reset drops the older messages once the
conversation is long and keeps the problem, the checked part of the proof
and the last two exchanges. Nothing is summarized. validationX, 80 attempts
per cell, proofs without and with resets:

| Campaign | Agent without a book | Agent with a book |
|---|---|---|
| 16 September, one reset | 47 → 50, cost +11% | 46 → 50, cost +1% |
| 17 September, up to two resets | 48 → 52, cost +3% | 45 → 52, cost +12% |

Costs are at the audit's prices. Four comparisons, four gains of 3 to 7
proofs; only the last is outside the band on its own. It is the most
consistent positive signal in the project after automatic completion. Its
limits:

- The audit replayed and re-priced these runs; it did not run them again,
  and it lists the effect of resets as an open question.
- All four ran with automatic completion. A reset on the plain baseline
  was never run.

- It was run on an earlier controller with 64 requests, not on the agent
  of this document (32 requests). The current agent has no reset option.
- It was only ever plain dropping. On 17 September notes or summaries
  carried across a reset were ruled out, so "a fresh context plus curated
  notes" has never been run.
- A sliding window that trims at every step did not help: 25 against 27
  and 27 against 28 proofs of 40, within noise, one draw, against a reused
  control, at old prices and not re-audited.
- An eight-problem pilot of one reset (`docs/ace_sanitized_report.md`) is
  no longer cited: eight attempts, and each drop also reset the model's
  reasoning allowance.
- Resets did not make the book pay: with resets, book and no book both
  reach 50, then 52.

Left out of the story: prompt renderings, output limits, demonstrations,
the author ladder and the snippet tool. They stay in the archive. The
"\$0.05 whole package" headline of October is no longer left out: section
3.4 of `report.md` splits it into its three parts.

# 5 What each claim of the main text rests on

| Claim | Rests on |
|---|---|
| Cost and proofs of every configuration; where the money goes; pay-back of a book | Paid runs of the audit: 19 panels of 80 attempts (`savings.md`), with the audit's amortization |
| p-values | The project's paired test on those runs; reproduces the audit's published values |
| Stop rules; the dollar allowance; October's figure split in three | Exact replay of those runs; the \$0.05 cells equal the audit's to the cent |
| Proofs finished by the checker; repeated proposals; priming; Lean names; rule use | Counts over the recorded conversations of those runs (generated files) |
| Why attempts fail; what completion rescues; how a book is used | Readings of conversations by the coding assistant (`failure_anatomy.md`); two readings agree for 6 of 11 problems |
| "About 85% of rules rest on a compiled step"; "three pairs of rules contradict each other" | One reading, not audited and not recorded per rule; to be replaced by Guille's classification in `rule_audit.csv` |
| "No rule was edited"; "four rules call themselves unverified" | The audit's rule provenance |
| History resets | Earlier campaigns, replayed and re-priced by the audit, on another agent |
| The paper's protocol | The paper's text, not its repository |

# 6 Limits

- The per-problem diagnoses rest on readings of the traces, not on
  measurements. Two readings of the same problems agree for 6 of 11 and
  partly for 4. The counts in the generated files can be rebuilt.
- The first reading was made on the agent with automatic completion; the
  baseline was read on the problems where the two differ and on the 11
  validation problems neither ever solves.
- The rule use of the book on the baseline is counted with automatically
  extracted signatures, which are coarser than the hand-chosen ones.
- Earlier versions of this document said the books on the baseline were
  run on validationX only. That was wrong: the audit also ran them on
  trainX; the October brief's export omitted those panels.
- The reset results come from another agent. The audit replayed and
  re-priced them; it did not run them again. Costs here are at the
  audit's prices.
- Families are assigned from library names in the statement: a proxy.
- `name_origin.md` uses a Mathlib copy of April 2024; an exact name match
  can be a coincidence. Its contrasts were not registered in advance.
- The noise band pools configurations until M1 measures the baseline.
- The comparison with the paper was read from the paper's text and our
  code; the paper's repository was not re-read.
- The claims are about this prover, this benchmark and this budget, on
  40-problem panels, with testX as the only untouched check.

# 7 Files

| File | Content |
|---|---|
| `savings.md` | Every configuration against the baseline, cost first; pay-back of books; stop rules |
| `failure_anatomy.md` | Per-problem readings (by hand) |
| `trace_facts.md` | Behaviour counted in the conversations |
| `rule_use.md` | Each rule's use with and without its book |
| `family_coverage.md` | Library families in training, validation and the pool |
| `name_origin.md` | Whether the names Rocq did not find are Lean names |
| `noise_floor.md` | Noise and what a design can detect |
| `stop_rules_B0.md`, `stop_rules_A0.md` | Stop rules by replay |
| `rule_audit.csv` | The 58 rules of the adaptive book, for classification by hand |
| `budget.md` | Cost of each experiment |

Rebuild with `python -m tools.reports.experiment_proposal` (`--check`
verifies). `report.md`, this file and `failure_anatomy.md` are written by
hand. Names of configurations: `tools/analysis/arm_names.py`.
`name_reference.json` holds the recorded library lookups behind
`name_origin.md`; it is rebuilt only with
`python -m tools.analysis.name_origin --build-reference --lean-project DIR`,
which needs Lean with a compiled Mathlib. The 13-page version of this
document is kept in `previous/`.
