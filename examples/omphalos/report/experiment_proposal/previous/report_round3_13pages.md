---
title: "What improves our Rocq prover, and why ACE does not"
subtitle: "Working discussion document, round 3"
date: "18 November 2026"
---

**Status.** Nothing has been run: the API has no funds. Everything below
comes from recorded trainX and validationX data. This is a working document
written by the coding assistant for discussion with Guille. It is not text
for the proposal or the advisor hand-out, which will be far shorter.

**Changed in round 3.** "Baseline" now means the simplest agent. Automatic
completion is the first modification, not part of the starting point.
History resets are back in the story, and the Auditor role is described.

# 1 The argument in one page

**Question.** Starting from a simple proving agent, which kinds of change
make it better, and why does a learned playbook (ACE) not?

**The ladder.** Every configuration is the baseline plus named
modifications. A modification is compared with its *parent*, the
configuration it was added to.

| Step | Kind of change | Compared with | Proofs of 80, validationX / trainX |
|---|---|---|---|
| Baseline agent | none | none | 49 / 61 |
| + automatic completion | program | baseline | 56 / 63 |
|   + ACE book | context | agent with completion | 56 / 64 |
|   + history resets | control | agent with completion | not yet run on this agent |
|   + stop rules | control | agent with completion | by replay: same proofs, 25.5% cheaper |
| ACE book directly on the baseline | context | baseline | 49 and 52 / not run |

**In one sentence.** A change to the *program* helps (the checker finishes
routine goals); a change to the *context* does not (ACE); changes to the
*control* of the conversation are the open part (resets, stop rules).

**Where we stand on ACE.** The book adds no proofs, on the baseline or on
top of completion. Reading the recorded conversations, instead of the
totals, shows three things:

1. The solver *does* apply the book's rules, sometimes word for word.
2. The rules are mostly correct, but each is one step from one training
   problem. Most validation problems never call for them.
3. The book's one measurable effect is that proofs the agent finds anyway
   arrive sooner. That looks like priming (fewer Lean habits), not learned
   knowledge.

**The claim to test.** ACE helps only if five links hold. The traces say
which ones break.

| Link | Holds? | Evidence so far |
|---|---|---|
| 1. Failures are caused by missing knowledge | Partly | 9 of 23 failing problems stall on the library of one family; 8 are beyond advice |
| 2. The learner extracts correct lessons | Mostly | About 85% of rules rest on a step that compiled; details get lost |
| 3. The training set contains the needed knowledge | No | 6 of 13 validation failures touch a family with no solved training problem |
| 4. The solver applies a rule when it fits | Yes | Rules are followed, sometimes verbatim |
| 5. Applying it changes the outcome | Only on the rule's own training problem | Elsewhere it shortens proofs that succeed anyway |

**Plan.** Measure the two lower steps properly (M1, C1). Test ACE's weak
links by intervention (D1 to D3) and rebuild it against them (V1). Test
history resets on the current agent (H1). Let Ladon search where the traces
show waste (L1, L2). Put the kept modifications together (X1) and judge
everything once on testX (T1).

# 2 How to read this document

## 2.1 Configurations

The text uses the plain names. Codes appear only in file names and tables.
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
such a pair. Pooling the 16 recorded pairs shows how much results move when
nothing changed.

The **band** is the range that covers 90% of those chance differences. For
two configurations of 80 attempts each it is about ±4 proofs and ±23% of
cost.

- A difference **inside** the band is no larger than what two identical runs
  show. It tells us nothing.
- A difference **outside** the band is unlikely to be chance. With 15
  comparisons, one or two still land outside by luck.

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
so it is a planning figure until M1 and C1 measure the two lower steps
directly.

# 3 What the recorded runs show

## 3.1 The first step: automatic completion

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
traced to it; the other half looks like the run-to-run difference of
section 2.2. C1 measures the step again.

What the model leaves open is telling: trivial facts over the reals
(`0 < (1 - s)^2`, `ln 2 <> 0`) and equalities that cancel a division. It
searches for a lemma instead of trying `lra` or `nra`. A program supplies
this more reliably than advice does.

## 3.2 Why the agent with completion still fails

This is the agent every later modification is added to, so its failures are
the ones a playbook, a reset or a stop rule has to address. All 41 of its
failed attempts were read; `failure_anatomy.md` has one row per problem.
This is a reading, to be spot-checked.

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

## 3.3 What an ACE book does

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

**On the baseline** (the two recorded books, counted, not yet read):

- The first book adds no proof and costs 28.7% more: twice as many attempts
  with a request above 50,000 input tokens (18 against 9) and more prover
  crashes (66 against 39).
- The book learned from completions gives 52 against 49, inside the band.
  Of its 34 rules that name a lemma, 12 never appear in a validation proof
  and 15 appear about as often without the book (`rule_use.md`, signatures
  extracted automatically).
- This book can pass on what completion gives for free: its learner saw the
  routine tactics that closed the goals. That is the reason ACE is studied
  on top of completion: there a book has to add knowledge the checker does
  not already supply.

## 3.4 The one real effect: found proofs arrive sooner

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

## 3.5 Where our ACE differs from the paper

| Paper | Ours | Why it may matter |
|---|---|---|
| One model in all roles | A stronger model writes the book | Any gain could be the stronger model's knowledge |
| Best results when the learner sees the correct answer | The learner never sees a proof of a problem the solver failed | Lessons from failures are guesses |
| 90 to 1,000 training tasks | 40 training problems | Families go uncovered |
| Up to 5 passes, several reflection rounds | One pass, one reflection | Rules are never revised |
| Counters mark helpful and harmful rules and prune them | Counters are recorded and never used | Wrong or dead rules stay |
| Three roles: Generator, Reflector, Curator | Some of our books add a fourth, the Auditor | See below |

**The Auditor.** It reviews a finished book in five batches and may keep,
drop or rewrite a rule; it cannot add one and does not run Rocq. The
fixed-source books had it (A2, S1, B1, B2): it dropped 0 to 3 rules of
about 60 and rewrote 2 to 9. The adaptive ACE book and the short book did
not. Its benefit was never measured in isolation; an 8-problem screen in
September kept it off; and it retained a wrong rule in A2 with an incorrect
justification. The analyses of section 3.3 on top of completion are
therefore about a book *without* Auditor. V1 does not use one either: its
rule "a rule must quote a snippet that compiled" does by program what the
Auditor was meant to do by judgement.

The paper also states its own limit: ACE needs a reliable feedback signal
and helps most where knowledge goes "beyond what is already embedded in
model weights or simple system instructions".

# 4 Earlier runs that carry the story

About thirty ACE variants were run since August; none left the noise band.
Seven earlier results help the argument.

| Earlier run | What it showed | Used for |
|---|---|---|
| Automatic completion (11 June; measured against the baseline in September) | 49 to 56 proofs of 80 on validationX | The first step of the ladder; a change to the program, not to the context |
| History resets (16 and 17 September) | More proofs in all four matched comparisons, at more cost; see below | A change to the control of the conversation: motivates H1 |
| First diagnosis of a playbook (5 September) | Fewer requests on problems solved anyway; unsolved problems unchanged | Link 5; reproduced in section 3.4 |
| Repair rules for syntax errors (5 September) | Repeated syntax errors fell from 51% to 26%; no extra proofs | The errors a book can describe are the ones the solver recovers from |
| Checked completions shown to the learner (B1 to B2) | 49 to 52 proofs, 24.8% cheaper | Verified evidence helps the learner: motivates V1 |
| Luna-authored book | 55 against 52 proofs at 92% lower preparation cost | A stronger learner is not needed: motivates one model in all roles |
| Stall rules by replay (6 September) | A stopped attempt is a prefix of the recorded one, so stop rules can be scored exactly | Basis of L1 |

**History resets in detail.** A reset drops the older messages once the
conversation is long and keeps the problem, the checked part of the proof
and the last two exchanges. Nothing is summarized. validationX, 80 attempts
per cell, proofs without and with resets:

| Campaign | Agent without a book | Agent with a book |
|---|---|---|
| 16 September, one reset | 47 → 50, cost +12% | 46 → 50, cost +2% |
| 17 September, up to two resets | 48 → 52, cost +4% | 45 → 52, cost +13% |

Four comparisons, four gains of 3 to 7 proofs; only the last is outside the
band on its own. It is the most consistent positive signal in the project
after automatic completion. Its limits:

- It was run on an earlier controller with 64 requests, not on the agent
  of this document (32 requests). The current agent has no reset option.
- It was only ever plain dropping. On 17 September notes or summaries
  carried across a reset were ruled out, so "a fresh context plus curated
  notes" has never been run.
- Two other forms did worse: a sliding window that trims at every step
  (25 against 27 and 27 against 28 proofs of 40) and a one-reset pilot on
  8 problems (2 against 4).
- Resets did not make the book pay: with resets, book and no book both
  reach 50, then 52.

Left out of the story: prompt renderings, output limits, demonstrations,
the author ladder, the snippet tool, and the "\$0.05 whole package"
headline. They stay in the archive.

# 5 Experiments

Unless stated, an experiment modifies the **agent with automatic
completion** (its parent): Luna at medium reasoning, skill guides and
library search, 32 requests, \$0.10 allowance, 32,768 output tokens.
Controls run in the same session as their treatment. Every proof is
re-checked by Rocq.

## M1 Noise floor of the agent with automatic completion (\$10.45)

- **Question.** How much do proofs and cost vary between identical runs?
- **Design.** The agent unchanged. Eight new draws on validationX (320
  attempts), four on trainX (160).
- **Readout.** SD of proofs and of cost per draw; the band for panels of
  two, four and eight draws; solve rate per problem over ten draws.
- **Then:**
  - Band close to the pooled estimate: keep the draws planned below.
  - Band clearly wider: raise the draws of V1, H1 and T1 before running
    them.
  - The two old draws fall outside the new eight: the provider has drifted;
    no old control may be reused anywhere.
  - Problems solved 0 of 10: fix them as the "out of reach" list and check
    each against `failure_anatomy.md`.

## C1 The first step, measured again (\$5.54)

- **Question.** Is the gain from automatic completion real, and how large?
- **Parent.** The baseline.
- **Design.** The baseline unchanged: four new draws on validationX, two on
  trainX, in the same session as M1's draws of the completion agent.
- **Readout.** Proofs and cost against the M1 band; solve rate per problem
  for both agents; the share of the completion agent's proofs that the
  checker finished or that followed a hint.
- **Then:**
  - Outside the band on both partitions: the first step stands. Report its
    size with an interval.
  - Outside on validationX only, as recorded: the gain depends on the
    problems. Report it on the problems where the checker or its hints act.
  - Inside the band: the recorded seven proofs were partly chance, as the
    reading of section 3.1 suggests for half of them. Completion is then
    kept for speed (fewer requests), not for proofs.
- **Not separated.** The checker and its prompt change together. A
  configuration with hints but without finishing would separate them; it
  is not planned.

## D3 Does the training set contain what validation needs? (\$0, done)

- **Design.** Each statement is assigned the library families it names
  (`family_coverage.md`).
- **Finding.** trainX has no floor, complex-number or factorial problem and
  one solved list problem, for the baseline and for the completion agent
  alike. Six of the 13 validation failures of the completion agent touch a
  family with no solved training problem. The adaptation pool adds 2 floor,
  2 complex, 3 factorial and 8 list problems.
- **Then:**
  - Guille checks the family of the 13 failures by hand.
  - Coverage is thin even with the pool: V1 must report, per family,
    whether a solved example existed at all.

## D1 Ceiling: would correct knowledge fix the failures? (\$3.01)

- **Link tested.** 1.
- **Design.** For the seven validation failures read as knowledge-limited
  (`aime_1991_p6`, `algebra_others_exirrpowirrrat`, `amc12a_2019_p21`,
  `mathd_numbertheory_303`, `mathd_numbertheory_530`, `aime_1991_p9`,
  `amc12_2001_p21`), write one note of at most 120 words each from the
  "what it would need to be told" column. Every lemma name and snippet is
  compiled locally first. No note contains a proof of its problem.
- **Parameters.** All seven notes are shown together in the playbook
  position, as a real book would be. Problems: the 18 validationX problems
  not solved in every recorded attempt. Four draws: 72 attempts. Control:
  four of M1's draws.
- **Readout.** Per problem, proofs of four with and without; whether the
  proof uses the note's lemma; requests to proof.
- **Then:**
  - At least 4 of the 7 go from at most 1 of 4 to at least 2 of 4: the
    failures are knowledge-limited. A perfect book is worth about 4
    problems of 40. Run V1 in full, aimed at these families.
  - 1 to 3 flip: partial headroom. For each that did not flip, read whether
    the note was used and name the next blocker. Run V1, state the ceiling.
  - None flips, notes used: correct, specific knowledge does not change the
    outcome. The null is intrinsic at this budget. V1 shrinks to its
    control book.
  - None flips, notes ignored: a presentation fault. Move the notes before
    the output format, rerun once.
  - Any of the other 11 problems gets worse: irrelevant advice has a cost;
    report it.
- **Caveat.** The notes are written knowing the validation problems. This
  is a ceiling, never a method.

## D2 Is the book's speed-up just priming? (\$10.11)

- **Link tested.** 5.
- **Design.** Add six lines to the agent's list of pitfalls: these tactics
  do not exist here, use these instead; parenthesize the argument of
  `change` and `set`; close every goal before `}`; write `by (tac1; tac2)`;
  never compute on naturals above 1,000 or on reals; use `proj1`, not `.1`.
  About 120 tokens against the book's 4,800.
- **Parameters.** Three configurations: the completion agent (from M1), the
  same with the note, the same with the ACE book. trainX and validationX,
  four draws each.
- **Readout, fixed in advance.** Requests on problems all three solve in
  every draw; first proposals accepted; first proposals with a missing
  tactic; "not found" reports that point at Lean (`name_origin.md`). Then
  proofs and cost.
- **Then:**
  - Note equals book: the 58 learned rules add nothing beyond priming. The
    note joins the agent (Guille's decision), and every later book must
    beat that.
  - Book faster than note, outside the M1 band: learned content has value
    on solved problems. Find which rules through `rule_use.md` on the
    faster problems.
  - Note adds proofs outside the band: the cheapest improvement found. It
    is a change to the context that works, and goes to X1.
  - Note changes nothing, not even the missing-tactic rate: the model
    ignores system-prompt pitfalls. Try the same text as first feedback
    after an error (L2).

## V1 ACE rebuilt against the traced faults (\$39.52; \$69.39 with ablations)

- **Links tested.** 2, 3 and 5.
- **Changes, each tied to a traced fault:**

| Change | Fault it answers |
|---|---|
| a. Luna in every role | The paper's protocol; a Luna-authored book did no worse |
| b. A checked proof for every training problem Luna fails, from a stronger model (teacher) | 12 rules come from failed attempts; 4 call themselves unverified |
| c. A rule must quote a snippet that compiled in its source proof | Rule 26 lost its decisive step; rule 16 is contradicted |
| d. Training set of 140: trainX plus the adaptation pool | D3: families without a solved example |
| e. Rules filed by library family; rules of the statement's family shown first, at most 15 in all | 9 of 25 rules never fire; all 58 are always shown |

- **Parameters.** One pass, online order as in the current book. Rules of
  at most 80 words plus a snippet. Book limit 6,000 tokens. Teacher: Terra,
  64 requests, \$2 allowance, one attempt per failed problem. Families from
  the D3 classifier. Three roles, no Auditor: change (c) checks by program
  what the Auditor judged.
- **Books.** Control: change (a) only, on trainX. Rebuild: (a) to (e).
  Each is evaluated on validationX (four draws) and trainX (two draws).
- **Checks before any outcome is read.** Every snippet in the rebuild
  compiles. For each family of D1, the book holds at least one rule. On
  validation, those rules appear in proofs of sibling problems.
- **Readout.** Proofs on the 18 hard validation problems; requests to proof
  on the others; cost. All against the completion agent (M1).
- **Then:**
  - Rebuild beats the completion agent outside the band, on family problems
    where its rules fired: ACE works once it has ground truth and coverage.
    Run the three ablations (without b, d, e) to attribute the gain. Take
    the rebuild to X1.
  - Rebuild equals control equals the agent, and D1 showed headroom: for
    each D1 family, read whether the needed rule is in the book. Absent:
    coverage is the limit even with a teacher. Present and unused:
    presentation. Used and insufficient: compare the rule with the D1 note.
  - Rebuild equals the agent, and D1 showed no headroom: a consistent null.
  - Rebuild below the agent: list the lost problems and the rules used
    there.
  - Gain on trainX only: memorization; report the gap.

## H1 History resets on the current agent (\$10.41)

- **Question.** Does an agent that restarts from a fresh context do better
  than one that re-reads its whole conversation, and does it matter whether
  it carries notes across the restart?
- **Why (from the traces and from September).** Failed attempts repeat 30%
  of their proposals and loop on `admit`. The conversation grows to about
  18,000 input tokens by request 16 and 38,000 by request 32. Dropping
  history gained 3 to 7 proofs of 80 in four September comparisons on
  another controller (section 4).
- **Design.** Three configurations: no reset (M1's draws), plain drop, drop
  with notes.
  - *Reset.* From request 8 on, when a request would exceed 15,000 input
    tokens; at most two per attempt. On the recorded validation attempts
    this fires in all 24 failed ones and in 15 of the 56 solved ones, at
    request 13 in the median, with 65% of the spend still ahead
    (`trace_facts.md`).
  - *Kept in both.* System prompt, problem, the last checked proposal with
    its feedback (verified part and open goals), the last two exchanges.
  - *Dropped.* Everything older, and the model's carried reasoning state.
  - *Notes, third configuration only.* Just before the reset, one request
    asks the agent for at most 150 words: lemma names it confirmed to
    exist, names it confirmed not to exist, approaches that failed and why,
    the current plan. The notes take the place of the dropped messages. The
    request is billed and counts towards the 32.
- **Parameters.** validationX four draws and trainX two, for each new
  configuration. The trigger and the note prompt are fixed on recorded
  trainX attempts before any run. A wrapper around the agent's query does
  the dropping, as in September (`prove_economy.py`).
- **Checks before any outcome is read.** How often the reset fired; that no
  tool call is separated from its result; in 20 notes read by hand, the
  share of wrong claims.
- **Readout.** Proofs and cost against the M1 band. After a reset: repeated
  proposals, lookups of names already looked up, requests to proof. The
  bill split into fresh input, cached input and output, since a reset
  discards cached input.
- **Then:**
  - Plain drop gains proofs outside the band: the September result
    transfers, and forgetting itself helps. It goes to X1.
  - Notes beat plain drop: curated memory matters. The next question is
    whether the ACE book can be that memory across problems; X1 puts them
    together.
  - Notes equal plain drop: what is carried adds nothing at this length.
    Keep plain drop, which is cheaper.
  - Neither differs from no reset: at 32 requests the conversation is too
    short for resets to matter. Report with the firing counts; the gain
    then belongs to the longer 64-request controller.
  - Worse than no reset: read where the proof state was lost. In September
    a window that trimmed at every step fell into tool-only loops.

## L1 Ladon over stop rules, scored by replay (\$12.40)

- **Question.** Does the propose, measure, keep loop climb when its metric
  has no noise?
- **Design.** The Researcher edits one function, `stop(steps) -> bool`. Each
  step carries price, tokens, verdict, proof text and a crash flag.
  Candidates are scored by replay on the completion agent's trainX attempts
  (240 after M1). An accepted rule becomes the next reference.
- **Parameters.** Metric: total cost. Constraint: keep 98% of proofs. Accept
  when cost falls by at least 1% on trainX. At most 20 proposals. The
  Researcher sees trainX summaries, never validation.
- **Reference line.** Reading the traces already gave a rule: stop when a
  request exceeds 50,000 input tokens, or the same proof is sent three
  times, or `admit` is sent. Chosen on trainX, it saves 19.5% there and
  25.5% on validationX with no validation proof lost
  (`stop_rules_A0.md`). The loop has to beat it. The same selection on the
  baseline's attempts saves 6.2% and 9.6% (`stop_rules_B0.md`).
- **Then:**
  - Held-out saving within 5 points of the trainX saving, at most 2% of
    proofs lost: the kept rules are Ladon's good ideas, with a step curve.
  - Held-out saving much lower: the rules fit the recorded attempts. Report
    the gap and keep the simplest rule.
  - Nothing beats the reference line: reading traces beat the loop. The
    loop's value is checking ideas, not finding them.

## L2 Fixes that change what the model sees (optional, \$20.81)

- **Candidates, from the traces.** Check a proof even when the reply also
  calls a tool. Answer an identical resubmission with one line instead of
  re-running it. Warn when a goal holds naturals above 5,000. Do not charge
  a request for a prover crash. Answer a failed lookup with the nearest
  names that exist. The D2 note as first feedback. The Researcher's best
  idea.
- **Parameters.** Each on trainX and validationX, two draws. First check
  that the fix triggered and how often; then proofs and cost against the M1
  band.
- **Then:**
  - Triggered often and outside the band: keep; it goes to X1.
  - Triggered rarely: drop without an outcome claim.
  - Inside the band: list under "ideas that did not help".

## X1 The kept modifications together (\$3.51)

- **Question.** Do the modifications that worked alone still work together?
- **Design.** The completion agent plus every modification that left the
  band in D2, V1, H1, L1 or L2. Four draws on validationX. Compared with
  the completion agent (M1) and with the baseline (C1).
- **Then:**
  - About the sum of its parts: freeze it for T1.
  - Less than its best part: two modifications interfere (a reset may drop
    what a note or a book relies on). Freeze the best single modification
    instead and say so.
  - Nothing was kept: X1 is not run; T1 reports the ladder as it stands.

## T1 Final evaluation on testX (\$35.20; \$103.52 with all optional parts)

testX was reserved for this from the start. It runs last, once.

- **Design.** 40 problems, eight draws per configuration: the baseline, the
  completion agent, the current ACE book as it is, the combination from X1,
  and each kept single modification.
- **Parameters.** Every configuration frozen and hashed before testX is
  opened. Margins fixed in advance: 5 points of coverage, 10% of cost. The
  analysis is `tools/analysis/paired_evaluation.py`. Guille opens the data
  and launches; agents never read it.
- **What it can detect.** 40 problems and eight draws: 3.8 points, 17.7%
  of cost. Optional extension with the 254 never-exposed problems (four
  draws, completion agent and two books): about 2 points and 10%.
- **Then:**
  - Completion against the baseline: the first step confirmed or not;
    reported either way.
  - Current book inside the margins: "ACE as adapted has no practically
    relevant effect", with the reasons from D1 to D3.
  - A modification or the combination outside the margin: a positive result
    on untouched data.
  - testX disagrees with validation: report both. No further tuning.

# 6 Budget and order

| Experiment | Without optional (\$) | With optional (\$) |
|---|---|---|
| M1 | 10.45 | 10.45 |
| C1 | 5.54 | 5.54 |
| D1 | 3.01 | 3.01 |
| D2 | 10.11 | 10.11 |
| V1 | 39.52 | 69.39 |
| H1 | 10.41 | 10.41 |
| L1 | 12.40 | 12.40 |
| L2 | 0.00 | 20.81 |
| X1 | 3.51 | 3.51 |
| T1 | 35.20 | 103.52 |
| All | 130.14 | 249.14 |

Arithmetic per line: `budget.md`. The costs of V1, H1 and X1 are estimates;
no run of those configurations exists.

1. M1 and C1 in one session, with D3 and the rule audit by hand.
2. D1, D2 and H1. L1 in parallel.
3. V1, sized by what D1 found.
4. X1.
5. T1, once.

# 7 The two questions

## 7.1 Can this establish why ACE fails?

Yes, in a defined sense: it locates the broken link by intervention.

| Link | Observation we have | Intervention that tests it |
|---|---|---|
| 1 | Reading of 41 failed attempts | D1: give the correct knowledge and see whether the outcome changes |
| 3 | Family counts | V1: enlarge the training set and add teacher proofs |
| 5 | Time-to-proof, rule use | D2: replace the book by six lines |

The ladder adds a second kind of evidence: on the same agent, a program
change (completion) and possibly a control change (resets) move the
outcome, while the context change does not. That is a comparison of kinds
of change, not only a null for one of them.

What it cannot do: say anything about ACE in general. The claim is about
this prover, this benchmark and this budget, on 40-problem panels, with
testX as the only untouched check.

## 7.2 Strict limits or curves?

Curves, from one run at a fixed limit.

- Run every attempt at 32 requests and \$0.10. Report proofs against spend
  over the whole range. For the dollar allowance this replay is exact: the
  prompt never mentions dollars, and all 480 recorded replays are
  reproduced.
- The request limit must stay fixed. The prompt tells the model how many
  turns it has, so a shorter limit cannot be simulated; "proofs within n
  requests" is a description of when proofs arrive, not of a run with a
  lower limit.
- A single limit hides the effect of section 3.4: with and without the book
  the agent ends at the same number of proofs and differs before.
- If one operating point is wanted, choose it on trainX and confirm it on
  testX. Never choose it on the data it is reported on.

# 8 Open decisions

- **Teacher for V1.** A stronger model (recommended; it is the paper's
  ground-truth setting, and it is distillation) or Luna with more budget.
- **D1's notes** are written knowing validation problems. Acceptable as a
  ceiling?
- **The D2 note**, if it works, changes the agent every later experiment
  starts from.
- **H1's notes.** Written by the agent (one billed request, as designed),
  or compiled by the program from the lookups, with no model call?
- **C1.** About \$5 to measure the first step again. Skip it and rely on
  T1?
- **A step below the baseline.** A pipeline without tools was never run on
  these partitions. It would anchor the ladder one step lower; not planned.
- **The extension of T1** with the 254 never-exposed problems.
- **The Researcher's provider** for L1.

# 9 Limits of this document

- Sections 3.1 to 3.3 rest on one reading of the traces. The counts in
  `trace_facts.md`, `rule_use.md` and `family_coverage.md` can be rebuilt;
  the per-problem diagnoses cannot, and need Guille's spot-check.
- The failures were read on the agent with automatic completion. The
  baseline's own failures were read only where the two agents differ.
- The books on the baseline were run on validationX only, and their rule
  use is counted with automatically extracted signatures, which are
  coarser than the hand-chosen ones.
- The reset results come from another controller and from the campaigns'
  own price table; the audit's corrected tariff shifts their cost figures
  slightly.
- Families are assigned from library names in the statement: a proxy.
- `name_origin.md` uses a Mathlib copy of April 2024, so newer Lean names
  count as "in neither"; an exact match can also be a coincidence, since
  both libraries name lemmas systematically. Its contrasts were not
  registered in advance.
- The noise band pools configurations.
- The comparison with the paper was read from the paper's text and our
  code; the paper's repository was not re-read.

# 10 Files

| File | Content |
|---|---|
| `failure_anatomy.md` | Each failing problem: blocker and what it would need; what completion rescues (by hand) |
| `trace_facts.md` | Behaviour counted in the conversations, for the five configurations of the ladder |
| `rule_use.md` | Each rule's use with and without its book |
| `family_coverage.md` | Library families in training, validation and the pool |
| `name_origin.md` | Whether the names Rocq did not find are Lean names |
| `noise_floor.md` | Noise, all comparisons, what a design can detect |
| `stop_rules_A0.md`, `stop_rules_B0.md` | Stop rules by replay, on the completion agent and on the baseline |
| `rule_audit.csv` | The 58 rules of the ACE book, for classification by hand |
| `budget.md` | Cost of each experiment |

Rebuild the generated files with
`python -m tools.reports.experiment_proposal` (`--check` verifies them).
This document and `failure_anatomy.md` are written by hand. The plain names
of the configurations are defined once, in `tools/analysis/arm_names.py`.
`name_reference.json` holds the recorded library lookups behind
`name_origin.md`; it is rebuilt only with
`python -m tools.analysis.name_origin --build-reference --lean-project DIR`,
which needs Lean with a compiled Mathlib.
