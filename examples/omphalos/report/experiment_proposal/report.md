---
title: "Which changes make our Rocq prover cheaper?"
subtitle: "Working discussion document, round 4"
date: "18 November 2026"
---

**Status.** Nothing has been run: the API has no funds. All numbers come
from recorded trainX and validationX runs. This is a working document by
the coding assistant for discussion with Guille, not text for the proposal
or the hand-out. Parameters, "if … then …" lists, earlier runs and limits
are in `details.md`.

# 1 Question and answer so far

**Question.** Starting from a simple proving agent, which changes lower the
cost of proving, and what do they do to the number of proofs? Four
candidates: a checker that finishes routine goals (a change to the
*program*), a learned playbook, ACE (a change to the *context*), and
stopping hopeless attempts or resetting long ones (changes to the
*control*).

**Answer so far.** Most of the money is spent on attempts that fail. A
change saves money only if it shortens failures or turns them into proofs.
Stop rules and a tighter dollar allowance do the first; automatic
completion does the second. The ACE book does neither: it shortens proofs
that would succeed anyway.

**Numbers to know** (validationX, 80 attempts; p is the paired test of
section 2.2).

| | |
|---|---|
| Baseline | \$1.86 for 49 proofs; 78% of it goes to failed attempts |
| Noise | Two identical runs differ by up to 4 proofs and 23% of cost |
| Automatic completion | \$1.75 (−6%, p = 0.70) for 56 proofs (+7, p = 0.03) |
| ACE book, two recorded books | +29% (p = 0.07) and −3% (p = 0.84) of cost for 49 and 52 proofs; \$28 and \$45 to write |
| Dollar allowance halved, by exact replay | −16% on the baseline; one proof lost |
| Stop rule, by exact replay | −10% on the baseline, −26% with completion; no proof lost |
| October's headline, a bundle | −21% and 6 more proofs for completion, book and a halved allowance together; −6% at an equal allowance |
| History resets (September, another agent) | 3 to 7 more proofs for 1% to 12% more cost |

**What is not known.** Only automatic completion and the two ACE books
were ever run alone on the baseline, and only twice. Against the baseline,
no recorded saving is supported by the paired test; the one supported
cost difference is an increase. The experiments
of section 4 test each change alone, on one control, before anything is
merged.

# 2 Setup

## 2.1 Configurations

| Plain name | Code | What it adds to the baseline |
|---|---|---|
| Baseline agent | B0 | Nothing. A proof is checked exactly as written; no learned playbook |
| Automatic completion | A0 | The checker closes leftover routine goals with 17 fixed tactics and names them in its feedback; the prompt says so |
| ACE book | B1, B2 | A playbook learned from 40 recorded baseline attempts by a stronger model (Sol), reviewed at the end by an Auditor (B2: the learner also saw checked completions) |
| Completion and ACE book | O1 | Both; the book was learned online by Sol on top of completion, without Auditor |

All share Luna at medium reasoning, skill guides and library search as
tools, an informal proof sketch with each problem, 32 requests and \$0.10
per attempt. A *draw* is one pass over the 40 problems of a partition; a
recorded panel is two draws, 80 attempts. The baseline is the simplest
agent ever run on these partitions.

"No learned playbook" is meant literally. The baseline's prompt already
ends with six hand-written pitfalls, about 400 words: name what you
introduce, `S n` against `n + 1`, which automation fits which goal,
subtraction on naturals, how `assert` orders a script, and goal selectors.

## 2.2 What is compared, and how

- **One control.** Each modification is run alone on the baseline, then
  the ones that save are merged. ACE and automatic completion form a 2×2.
- **Cost first, proofs beside it.** Cost is the bill for the whole panel,
  failed attempts included. For a learned book the cost of writing it is
  reported next to it, with the number of problems after which it pays
  back.
- **Noise.** The model samples afresh on every attempt, so two draws of
  one configuration differ, and every recorded panel is such a pair.
  Pooling the 19 recorded pairs gives the *band*, which covers 90% of
  those chance differences: ±4 proofs and ±23% of cost for 80 attempts
  per side. A difference inside it says nothing. One outside it is
  unlikely to be chance, though among 19 comparisons about two land
  outside by luck. The band is a planning figure.
- **The test.** The project's rule is the paired test: both
  configurations on the same problems, an exact sign-flip test over
  problems, two-sided, support below 0.10. `savings.md` gives it for cost
  and for proofs beside every comparison; it reproduces the audit's
  published values.
- **What this benchmark can detect.** With 40 problems and eight draws:
  about 18% of cost or 4 points of coverage. A saving of 10% needs the 254
  never-exposed problems.
- **Fixed limits, read as curves.** Every attempt runs at 32 requests and
  \$0.10; cost against proofs at lower dollar limits follows by exact
  replay.
- **What the numbers rest on.** (a) The paid runs of the independent
  audit: 19 panels of 80 attempts, every proof re-checked. All tables use
  these and nothing else. (b) Exact replays of those runs at a lower
  allowance or under a stop rule. (c) Earlier campaigns, used only for
  history resets: the audit replayed and re-priced them but did not run
  them again, and they used another agent. (d) Readings of conversations
  by the coding assistant, marked as readings.

# 3 What the records show

## 3.1 Where the money goes

| validationX | Cost | Against the baseline | Proofs | Spent on failed attempts |
|---|---|---|---|---|
| Baseline | \$1.86 | | 49 | 78% |
| Automatic completion | \$1.75 | −6% | 56 | 66% |
| ACE book (B1) | \$2.40 | +29% | 49 | 83% |
| ACE book from completions (B2) | \$1.80 | −3% | 52 | 73% |
| Completion and ACE book | \$1.67 | −10% | 56 | 71% |

The +29% is the only cost difference with support (p = 0.07), and it is
an increase. Completion's seven proofs are supported (p = 0.03). On trainX
no cost difference has support: \$1.81 for 61 proofs for the baseline,
\$1.71 for 63 with completion, \$1.87 and \$1.81 for 65 and 66 with the
two books on the baseline (their own training problems), \$1.49 for 64
with completion and the book. A failed attempt uses 31 of its 32
requests and costs about five times a solved one (`savings.md`,
`trace_facts.md`). Inside a failed attempt the baseline repeats 30% of its
proposals, re-reads a conversation that grows from 4,000 to 31,000 input
tokens, and sends proofs that are never checked because the same reply
calls a tool (79 times in 80 attempts).

Why attempts fail at all was read problem by problem
(`failure_anatomy.md`). Of the 23 problems the completion agent fails: in 9
the idea is known but the library of one family is not (complex numbers in
`amc12a_2019_p21`); in 6 a computation blows up (`mathd_numbertheory_43`
tries to compute 942!); in 5 the idea is never found; 2 fail on number
scopes or a goal the agent corrupts itself; 1 is not provable as stated. A
second reading, on the baseline, agrees for 6 of 11 problems, partly for
4, and contradicts one.

## 3.2 Automatic completion: a change to the program

It turns failures into proofs: seven more on validationX (outside the
band), two more on trainX (inside), for about 5% less cost. The mechanism
is visible. Of its 56 validation proofs the checker finished 12, and 19
followed feedback that named the closing tactic.

Its size is uncertain. The paired test supports the gain on validationX
(p = 0.03) and not on trainX (p = 0.69). Ten problems are solved more
often with completion;
reading them traces three to the checker, two to its hints, and five to a
different route that chance could explain (`failure_anatomy.md`, section
7). C1 measures it again.

## 3.3 The ACE book: a change to the context

The audit re-examined 43 earlier comparisons and ran eight books afresh.
No book shows a supported saving against the same agent without it. Alone
on the baseline the two books cost 29% more and 3% less; on top of
completion the book costs 4.5% less than completion alone (p = 0.59), with
the same 56 proofs. Reading
the conversations says why.

- **The rules are applied but rarely fit.** Each is one step from one
  training problem. On `mathd_algebra_185` the first proposal with the
  book is rule 15 almost word for word: the book's only training gain, on
  the problem the rule came from. Of the 25 rules that name a distinctive lemma, 9 never
  appear in a validation proof and 14 appear as often without the book.
- **Rules lose detail and are never revised.** Rule 26 kept its lemma
  names and dropped the decisive step; one draw then spent 28 requests on
  a false goal. No rule was edited after it was written (audit); three
  pairs contradict each other (one reading).
- **Its one effect is on the cheap part of the bill.** Proofs that are
  found anyway arrive sooner (6.7 requests against 8.1 on top of
  completion). That lowers the
  cost of solved attempts by 18% and the total by 4.5%.
- **The effect looks like priming.** First proposals that use a tactic
  this Rocq does not have fall from 27 of 80 to 10 on the baseline, and
  from 30 to 5 on top of completion. No rule says so, and removing the
  habit adds no proof (`name_origin.md`).
- **Writing it costs more than it returns.** \$23 to \$45 with a stronger
  model as learner; at the best recorded saving that pays back after 8,000
  problems. A Luna-written book costs \$1.76 and saved nothing on
  validation.

The rule-level reading was made on the book on top of completion. A
reading of the book on the baseline agrees with it (`failure_anatomy.md`,
section 9). Rules are followed word for word, about 20 of its 61 leave any
trace, and none of its four extra proofs was won by a rule: two came from
fewer syntax and Lean errors at the start, one from a rule that helped a
side step, one from the baseline attempt collapsing. One proof was lost to
a rule-shaped move that blew the conversation up. About a dozen of the 61
rules only say "finish with `nra` or `lia`", which automatic completion
does by program.

Our adaptation also departs from the ACE paper (arXiv 2510.04618) in ways
that bear on the result:

| Paper | Ours | Why it may matter |
|---|---|---|
| One model in all roles | A stronger model writes the book | Any gain could be the stronger model's knowledge |
| Best results when the learner sees the correct answer | The learner never sees a proof of a problem the solver failed | Lessons from failures are guesses |
| 90 to 1,000 training tasks | 40 training problems | Families go uncovered |
| Up to 5 passes, several reflection rounds | One pass, one reflection | Rules are never revised |
| Counters mark helpful and harmful rules and prune them | Counters are recorded and never used | Wrong or dead rules stay |
| Three roles: Generator, Reflector, Curator | Some of our books add a fourth, the Auditor, whose benefit was never measured | A review step that does not run Rocq kept a wrong rule |

ACE can help only if five links hold; the experiments test the weak ones.

| Link | Holds? | Tested by |
|---|---|---|
| 1. Failures are caused by missing knowledge | Partly, and less than first read: 9 of 23 failing problems were put down to one library family and 8 are beyond advice; a second reading of five of the nine finds a further blocker in four | D1 |
| 2. The learner extracts correct lessons | Mostly: about 85% of rules rest on a compiled step (one reading, not audited) | V1 |
| 3. The training set contains the needed knowledge | No: 6 of 13 validation failures touch a family with no solved training problem | V1 |
| 4. The solver applies a rule when it fits | Yes | |
| 5. Applying it changes the outcome | Only on the rule's own training problem | D2 |

## 3.4 Stop rules and the dollar allowance: changes to the control

A stop rule acts on failures directly, and it can be scored exactly: a
stopped attempt is a prefix of the recorded one. Reading the traces gave
one rule: stop when the same proof is sent three times, when `admit` is
sent, or when a request exceeds 100,000 input tokens (50,000 with
completion). Chosen on trainX, it saves 10% on
the baseline's validation attempts and 26% with completion, and keeps
every proof (`savings.md`). L1 lets Ladon search for a better one.

The dollar allowance is the simplest stop rule, and it explains the best
figure of the October report. That figure compared completion with the ACE
book at \$0.05 against the baseline at \$0.10: three changes at once.
Split by exact replay (validationX):

| Step | Cost | Proofs |
|---|---|---|
| Baseline at \$0.10 | \$1.86 | 49 |
| Baseline at \$0.05: the allowance halved, nothing else | −15.7% | 48 |
| With automatic completion, at \$0.05 | −17.0% | 55 |
| With the ACE book as well, at \$0.05: October's figure | −20.6% | 55 |

Most of the saving is the allowance, which any configuration can have. At
an equal \$0.05 the whole package saves 5.8% against the baseline. The
audit's own test of the bundle is inconclusive on validationX (p = 0.12),
and the figure leaves out the \$23 the book cost to write. What does have
support is the allowance itself: halving it for the completion agent
saves 12% for one proof lost (p = 0.03 in the audit).

## 3.5 History resets: a change to the control

A reset drops old messages and keeps the problem, the checked part of the
proof and the last two exchanges. In four matched comparisons of September
it gained 3 to 7 proofs of 80 and cost 1% to 12% more at the audit's
prices: it bought proofs, not savings. The audit replayed these runs but
did not run them again, and lists the effect of resets as untested. They
used another agent, with 64 requests and automatic completion, and only
plain dropping; a fresh context that carries curated notes was never run. H1
tests both forms on the baseline.

# 4 Experiments

| | No book | ACE book, one recipe |
|---|---|---|
| Plain checker | Baseline (M1) | ACE alone (F1) |
| Automatic completion | Completion alone (C1) | Both (F1) |

Every other modification is also run alone on the baseline, with four
validationX and two trainX draws unless stated.

| ID | Question | Design | Cost |
|---|---|---|---|
| M1 | How much do cost and proofs vary between identical runs? | The baseline, eight validationX and four trainX draws | \$11.07 |
| C1 | Does automatic completion save, alone? | Completion on the baseline | \$5.22 |
| F1 | What does ACE do alone, and with completion? | A Luna-written book learned separately on each agent; the 2×2 above | \$15.10 |
| D1 | Would correct knowledge change the failures at all? | Hand-written, compiled notes for the seven knowledge-limited failures; 18 hard problems, four draws | \$3.19 |
| D2 | Is the book's effect priming? | Six lines on tactics and syntax against F1's book | \$5.51 |
| V1 | Does ACE save once its traced faults are fixed? | Book rebuilt with teacher proofs, compiled snippets, 140 training problems, rules shown by library family | \$36.28 |
| H1 | Do resets save, or only buy proofs? | Plain drop; drop with notes written by the agent | \$11.02 |
| L1 | Does Ladon find a better stop rule than reading did? | The Researcher edits one stop function, scored by replay | \$12.40 |
| X1 | Do the savings add up? | Everything that saved, merged; four validationX draws | \$3.51 |
| T1 | Does it hold on untouched data? | testX, once, eight draws: baseline, completion, book, merge | \$28.94 |

Total \$132.25. Optional parts bring it to \$257.76: ablations of V1,
harness fixes from the traces (L2), and T1 on the 254 never-exposed
problems. The costs of F1, D2, V1, H1 and X1 are estimates: no run of
those configurations exists.

**Reading every result.** Cost with the cost of writing a book, then
proofs, each against the M1 band. A modification is kept when it saves
outside the band without losing proofs outside it.

**Order.** M1 and C1 together. Then F1, D1, D2, H1, with L1 in parallel.
Then V1, sized by D1. Then X1. T1 last, once.

**Can this say why ACE fails?** Yes, by intervention on its weak links:
D1 supplies the knowledge by hand, V1 fixes coverage and extraction, D2
replaces the book by six lines. The claim is about this prover and this
benchmark, not about ACE in general.

# 5 Open decisions

- **The 254 never-exposed problems in T1.** With savings as the main line
  they are what makes a 10% saving detectable. This needs your advisors'
  agreement.
- **Teacher for V1.** A stronger model (recommended; it is the paper's
  setting, and it is distillation) or Luna with more budget.
- **D1's notes** are written knowing validation problems: a ceiling, never
  a method. Acceptable?
- **H1's notes.** Written by the agent (one billed request) or compiled by
  the program from its lookups.
- **The D2 note.** If six lines match the book, they join the baseline's
  prompt and change the control of every later run.
- **A step below the baseline.** An agent without tools was never run on
  these partitions. Not planned.
- **The Researcher's provider** for L1.
