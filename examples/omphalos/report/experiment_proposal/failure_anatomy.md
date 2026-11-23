# Why attempts fail, problem by problem

**Status.** This is the coding assistant's reading of the recorded
conversations (17 and 18 November 2026), not a measurement. Sections 1 to 6
cover every failed attempt of the **agent with automatic completion** (A0:
no playbook, 32 requests, \$0.10): 24 on validationX and 17 on trainX. It
is the agent that playbooks, resets and stop rules are added to. Section 7
covers the **baseline** (B0, the same agent without automatic completion)
on the ten problems where the two differ, and section 8 re-reads, on the
baseline, the eleven validation problems neither agent ever solves.
Section 9 reads the recorded ACE book on the baseline (B2). Each row should
be spot-checked
by Guille before it is cited; the conversation of an attempt is the
`cache.yaml` in the `raw_directory` that
`report/ace_independent_audit/writing_brief_v2/cells.csv` lists for it.
Counts that can be rebuilt are in `trace_facts.md`; the counts quoted here
come from this one reading.

Every attempt is given an informal proof sketch in its prompt, and the system
prompt already lists six pitfalls. The model often ignores both.

## 1 Blockers at a glance

23 problems have at least one failed attempt of the completion agent (13
validationX, 10 trainX).

| Primary blocker | Problems | Which |
|---|---|---|
| Library knowledge of one family is missing; the idea is known | 9 | `aime_1991_p6`, `amc12a_2019_p21`, `mathd_numbertheory_303`, `mathd_numbertheory_530`, `amc12a_2020_p13`, `mathd_algebra_185`, `mathd_algebra_224`, `amc12b_2002_p11`, `aime_1984_p1` |
| Computation blows up on large numbers | 6 | `amc12a_2020_p21`, `mathd_numbertheory_37`, `mathd_numbertheory_43`, `amc12_2001_p21`, `mathd_numbertheory_629`, `amc12_2000_p6` |
| The mathematical idea is never found | 5 | `imo_1969_p2`, `imo_1984_p6`, `algebra_amgm_sum1toneqn_prod1tonleq1`, `imo_1967_p3`, `imo_1977_p6` |
| Numerals read as `nat` (no real scope opened) | 1 | `algebra_others_exirrpowirrrat` |
| The agent corrupts its own goal (`vm_compute` on reals) | 1 | `aime_1991_p9` |
| Not provable as formalized | 1 | `mathd_algebra_282` |

| Would advice help, and is it reusable? | Problems |
|---|---|
| A generic Rocq technique | 4 |
| Knowledge of one library family | 9 |
| Specific to that one problem | 2 |
| No: beyond the model, or unprovable | 8 |

## 2 validationX: the 13 problems the completion agent does not solve twice

| Problem | What blocks it | What it would need to be told | Reusable? |
|---|---|---|---|
| `aime_1991_p6` | Floor reasoning without the library: `Int_part` lemmas guessed; one draw resubmits the same partial script 18 times | `Int_part r` is `up r - 1`; `base_Int_part` gives both bounds; bound `r`, then evaluate the sum | Floor family |
| `algebra_others_exirrpowirrrat` | No real scope is open, so `sqrt (2 : R)` is "expected to have type nat"; 18 tool-only requests before a first proof | Numerals are `nat` here: write `(...)%R` | Generic |
| `amc12a_2019_p21` | Arithmetic in Coquelicot's complex numbers: `ring` and `field` fail on pairs; a 71,450-character goal | How to compute in `C`; reduce powers with z^8 = 1 before unfolding the sum | Complex family |
| `amc12a_2020_p21` | A 48-element list of large naturals: "Stack overflow", goals of 530,818 characters; stops at the dollar allowance | Naturals above about 5,000 cannot be computed; the membership argument is still hard | Warning only |
| `imo_1969_p2` | Never formalizes the key idea; the informal sketch in the prompt is wrong | A sizeable development on sums of cosines | No |
| `imo_1984_p6` | `nia` times out 23 times; identical scripts resubmitted | The olympiad argument itself | No |
| `mathd_algebra_282` | Needs the irrationality of pi, which no available library has; the model says so | Nothing would help | No |
| `mathd_numbertheory_303` | "l is already used"; Lean projections; missing lemma names | Equal remainders mean n divides the difference; `NoDup_Permutation` for the list | Mod and list family |
| `mathd_numbertheory_37` | Large literals print as digit trees; `lia` fails on a plain product; 11 prover crashes | Large-literal behaviour; a route through `Z` is plausible but unverified | Warning only |
| `mathd_numbertheory_43` | Tries to compute 942!; 26 prover crashes, the same command repeated | A counting argument for the exponent; computation can never work | No |
| `aime_1991_p9` (1 of 2) | `all: try vm_compute.` turns the real goal into an unreadable term | Never compute on goals over the reals | Generic |
| `amc12_2001_p21` (1 of 2) | `simpl` unfolds `fact 8` into a huge literal; "Stack overflow" at `Qed` 11 times | Use `cbn [fact]`; an overflow at `Qed` means a large natural | Generic |
| `mathd_numbertheory_530` | Moving between reals and naturals: wrong direction of `lt_INR`, missing lemma names | Multiply out, then `INR_lt` and `mult_INR` | Cast family |

## 3 trainX: the 10 problems with a failed attempt of the completion agent

| Problem | What blocks it | Who solved it, and how |
|---|---|---|
| `algebra_amgm_sum1toneqn_prod1tonleq1` | Induction plus `nra` fails; a `}` error repeated 12 times | Nobody |
| `imo_1967_p3` | `nia` finds no witness; Lean syntax | Nobody |
| `mathd_algebra_185` | Cannot build or take apart a finite set; `Add_inv` not found | The ACE book: `eexists` and `instantiate`, `Constructive_sets.Add_inv` |
| `amc12a_2020_p13` | Real powers and logarithms; Lean tactics | The hand-corrected book: through `ln` and `exp` |
| `mathd_algebra_224` | Finite sets plus square-root bounds | An earlier book: `card_add`, `sqrt_def` |
| `amc12b_2002_p11` | Arithmetic modulo 3 with division; `lia` fails 10 times | An earlier book: primes in `Z` |
| `imo_1977_p6` | Gives up at request 16, then 15 identical submissions | A Luna-authored book: strong induction |
| `mathd_numbertheory_629` (1 of 2) | `vm_compute` overflows 10 times | The other draw: rewrite into small powers first |
| `amc12_2000_p6` (1 of 2) | Enumerates cases: goals of 246,136 characters; stops at the dollar allowance | The other draw: a parity argument |
| `aime_1984_p1` (1 of 2) | Induction on a sum with index mismatches | The other draw: closed form first |

## 4 Mistakes that recur across problems

Counts are over all 41 failed attempts, from this reading.

| Mistake | Problems | Covered by a skill guide? |
|---|---|---|
| Unknown or invented lemma names | 20 | Partly |
| `change` or `set` with an argument that needs parentheses | 16 | No |
| Lean or retired tactics (`norm_num`, `omega`, `by_contra`, ...) | 14 | No; two guides recommend `omega` |
| `}` closes a block while goals remain | 11 | No |
| `by tac1; tac2` (the second tactic runs outside the `by`) | 10 | No |
| Lean projections `.1`, `.2`, `.mp` | 6 | No |
| Computing on large naturals or on reals | 5 | No; one guide calls `vm_compute` fast |
| `field_simplify [H] in H'` | 4 | No |
| Rebinding a name bound before the colon | 3 | It is the first pitfall of the system prompt, and still happens |

## 5 How failed attempts spend their budget (validationX)

- 21 of 24 failed attempts use all 32 requests; only 3 stop at the dollar
  allowance. The request limit binds, not the money.
- Roughly 30% of proposals in failed attempts repeat the previous one
  (`trace_facts.md`).
- Give-up loops: `imo_1969_p2` (17 and 16 identical submissions),
  `aime_1991_p6` (18), `imo_1984_p6` (10 and 17), `mathd_algebra_282`
  (about 20).
- Nine attempts send nine or more requests before their first proof.
- A proof sent in the same reply as a tool call is never checked
  (`trace_facts.md`).
- A check that crashes the prover still costs a request
  (`mathd_numbertheory_43`: 10 and 16 crashes).

## 6 What to spot-check first

1. `mathd_algebra_282`: is the statement really out of reach? If so it
   should be reported as such, not counted as a model failure.
2. `aime_1991_p6`, `amc12a_2019_p21`, `mathd_numbertheory_530`: are these
   truly "idea known, library missing"? They carry the argument for the
   ceiling experiment (D1).
3. `mathd_numbertheory_37`: does a route through `Z` exist?
4. One give-up loop, to see what the model says before it starts repeating.

## 7 What automatic completion rescues: the baseline on the ten problems where the two agents differ

Ten problems are solved more often by the completion agent than by the
baseline (six on validationX, four on trainX); two trainX problems go the
other way (`aime_1984_p1`, `amc12_2000_p6`). For each of the ten, the
failed baseline attempts (13 in all) were read beside one solved attempt of
the completion agent on the same problem.

Caveat: when a script fails inside a `{ }` block, the checker reports only
the goals in focus. "The baseline's open goals were routine" therefore says
nothing about the unchecked rest of its script.

| Problem | What blocked the baseline | How the completion agent succeeded | What made the difference |
|---|---|---|---|
| `aime_1988_p3` (trainX) | A cube route; `nra` cannot close its last goal; requests lost to `norm_num`, `positivity`, `Rdiv_pos` | Another route; its final `field_simplify. nra.` failed and the checker closed two goals (`assumption`, `field_simplify_eq; nra`) at request 26, after the dollar allowance was spent | Checker (on the completion agent's side only) |
| `imo_1968_p5_1` (trainX) | Stalls on `0 <= 1 / 2` and `1 / 2 <= 1 / 2`; about 15 requests of lookups; never tries `lra` | Final `exact H1.` failed; the checker replaced it with `lra` at request 20 | Checker (a clean rescue: both stall on goals `lra` closes) |
| `aime_1984_p7` (validationX) | Induction over `Nat.iter`; bookkeeping errors to the end | Direct rewriting; a failing Ltac loop replaced by `congruence` at request 12 | Checker (different routes) |
| `aime_1991_p9` (validationX) | Both draws stall on clearing `/ cos x` (`cos x * (1 / cos x) = 1`) | Feedback at request 19 names `field_simplify_eq; nra` for that step; the model uses it verbatim and writes the proof at request 31 | Hint |
| `imo_1960_p2` (validationX) | 23 requests on `0 < (1 - s)^2` with `by_contra`, `classic`, `nra [H]` | Feedback marks that goal as closed by `nra`, and names `field_simplify_eq; nra` and `lra` for two later steps; proof written at request 18 | Hint |
| `amc12a_2002_p13` (trainX) | Squares the absolute values and gets lost in `Rsqr` lemmas and selector syntax | A sign case split; proof written by the model at request 11 | Different route |
| `induction_pord1p1on2powklt5on2` (trainX) | Its induction invariant is false | A correct invariant; every probe of the checker was empty | Different route |
| `amc12_2001_p21` (validationX) | `simpl` on the hypothesis with 8!; "Stack overflow" at `Qed`; the same script resubmitted 7 to 9 times | `cbn [fact]` instead of `simpl`; proof at request 4 | Different route |
| `induction_prod1p1onk3le3m1onn` (validationX) | `nra` fails on the key inequality in both draws; one gives up with `admit` | The model adds three cancellation facts first; the checker only replaces a final `le_trans` by `lra` | Different route (better decomposition) |
| `mathd_numbertheory_405` (validationX) | Rewrites in the wrong order at request 11, then the same script from request 18 to 28 and `admit` to the end | Same route, the rewrite order fixed; the checker's one hint was ignored | Different route (the baseline attempt collapsed) |

Tally: the checker closed the last goal in 3, the model reused a tactic the
feedback named in 2, and in 5 nothing shows that the checker mattered.

Patterns:

- The checker only ever replaced the *last* tactic of a script: a wrong
  `exact`, a failing `nra`, an Ltac loop.
- `field_simplify_eq; nra` is the hint that mattered: the model's own
  `field_simplify` and `nra` fail repeatedly on goals that cancel a
  division, with and without completion.
- What the model leaves open: trivial facts over the reals (`0 <= 1 / 2`,
  `0 < (1 - s)^2`, `ln 2 <> 0`) and `997 = 997`. It searches for a lemma
  instead of trying `lra` or `nra`.
- Baseline attempts end at the request limit, often after resubmitting the
  same script or sending `admit`, as the completion agent's failures do.

## 8 A second reading, on the baseline: the eleven validation problems neither agent solves

The baseline's 22 attempts on these problems were read against the
diagnosis of section 2. The diagnosis holds for 6, partly for 4, and is
contradicted for 1. For the five problems called knowledge-limited, the
last column says whether the advice of section 2 would have met what the
baseline was actually stuck on.

| Problem | Same blocker on the baseline? | What the baseline shows | Would the advice of section 2 have helped? |
|---|---|---|---|
| `aime_1991_p6` | No | Finds `base_Int_part` within three requests. One draw completes a 189-line script and gets `Timeout!` at `Qed` four times; the other fails on `Z` against `R` type errors and a 13,600-character goal for `lia` | No: it already had the lemmas |
| `algebra_others_exirrpowirrrat` | Yes | The same scope errors; 18 and 10 tool-only requests before a first proof | Partly: `%R` removes the scope errors; both draws are then stuck proving that the square root of 2 is irrational |
| `amc12a_2019_p21` | Yes | `ring` and `field` fail on complex numbers; a 71,323-character goal; guessed names `Cpow_add`, `Cmult_eq_reg_l` | Partly: one draw already reduced with z^8 = 1 and `field` still failed; computing in `C` is the gap |
| `mathd_numbertheory_303` | Partly | The same errors, plus one of the environment: the file loads `Nat` but not `Arith`, so `Nat.mod_small` and `Nat.mod_upper_bound` are "not found" | Partly: "n divides the difference" is where one draw is stuck; `NoDup_Permutation` is not available in this file |
| `mathd_numbertheory_530` | Partly | The statement uses `IZR (Z.of_nat _)`, not `INR`; stuck clearing denominators (`nra` fails) | Partly: "multiply out" fits; `INR_lt` and `mult_INR` do not apply to this statement |
| `amc12a_2020_p21` | Partly | "Stack overflow" and prover crashes in one draw; the other gives up at request 15 (`admit` 5 times, an empty script 13 times) | |
| `imo_1969_p2` | Yes | Says the needed result on zeros of cosine sums is not available; `admit` resubmitted | |
| `imo_1984_p6` | Partly | `nia` fails at once ("Cannot find witness"), no timeouts; one script sent 21 times | |
| `mathd_algebra_282` | Yes | Says the irrationality of pi is not available; `intros. admit.` 18 times | |
| `mathd_numbertheory_37` | Yes | Digit trees in goals; `lia` fails on `9999 * 9091 = 90900909`; prover crashes | |
| `mathd_numbertheory_43` | Yes | Tries to compute `fact 942`: out of memory, stack overflow, ten crashes | |

Consequences:

- "Knowledge-limited" was too generous. Of the five problems checked, one
  is not limited by library knowledge, and in the other four the advice
  removes a first blocker with a second one behind it. D1's notes must be
  rewritten from both readings and compiled in each problem's own file.
- 20 of the 22 attempts end at the 32-request limit, many after giving up
  openly (`admit`, empty or comment-only scripts). A stop rule acts there.
- One blocker belongs to the environment: names that exist in Rocq but are
  out of reach in the problem's file (`name_origin.md` counts 68 such
  reports for the completion agent).

## 9 The recorded ACE book on the baseline (B2 against B0, validationX)

52 proofs of 80 with the book against 49 without. The replies never name a
rule, so "a rule was used" means that the proof text matches the rule.

| Statement from the first reading | On the baseline | Example |
|---|---|---|
| Rules are applied, sometimes word for word | Holds; several of the same moves also appear without the book | `imo_1960_p2`, draw 1, request 7: `pose proof (Rsqr_sqrt ...) as Hsq. unfold Rsqr in Hsq.` is rule 57. `Rmult_lt_0_compat` (rule 44) is in 25 proposals with the book and none without |
| Rules rarely fit | Holds: about 20 of 61 rules leave any trace | The rules on finite sets, logarithms, sums, primes and strengthened induction never appear |
| Where a rule fits, the problem fails for another reason | Holds | `mathd_numbertheory_530`: `mult_INR` and `S_INR` (rules 46, 43) are applied; the gcd and lcm step still fails |
| Fewer Lean-style tactics | Holds strongly | Proposals containing one: 246 of 895 without the book, 54 of 795 with it; only rule 20 mentions Lean |

The five problems where the outcome differs:

| Problem | Solved of 2, with / without the book | What made the difference |
|---|---|---|
| `aime_1991_p9` | 1 / 0 | A cleaner start (the baseline draw has 89 Lean-tactic occurrences); the deciding step is not in the book |
| `imo_1960_p2` | 2 / 1 | A cleaner start; the failing baseline draw is lost to syntax errors and missing names |
| `induction_prod1p1onk3le3m1onn` | 1 / 0 | Rule 44 helps a side step; the deciding step is not in the book, and the other draw uses rule 44 and fails |
| `mathd_numbertheory_405` | 2 / 1 | No link to the book: the baseline draw collapses into `admit` |
| `amc12a_2008_p4` | 1 / 2 | The book probably hurt: `specialize (H (501%nat)). cbn in H.` (rules 13, 27) unrolls `INR 501` into a 3.4 MB message and the run aborts |

Further observations:

- Thirteen of the 61 rules say, at least in part, "finish with an
  automatic tactic" (rules 12, 15, 18, 19, 21, 23, 27, 29, 34, 38, 45, 50,
  53). None
  of the four extra proofs was won that way; the baseline uses `nra` and
  `lia` at least as often.
- Rules are also applied outside their stated conditions (`pow2_ge_0` on a
  goal written with `²`, `imo_1964_p2`), and a rule's prescribed repair is
  not followed when its trigger occurs (rule 61, `amc12b_2002_p3`).
- On problems both solve in every attempt, the book's shorter runs come
  mostly from fewer syntax and Lean errors (`imo_1964_p2`: 12 against 27
  requests; `mathd_algebra_393`: 15 against 30).

