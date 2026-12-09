# Defective statements in miniF2F-rocq: findings and a pipeline to report them

Found on 2026-12-07 while building the store of reference proofs
(`reference_proofs/README.md`); upstream re-read on 2026-12-09.
**Nothing below has been sent.** Guille decides whether, and sends it:
it goes out under his GitHub account, and `gh` is not installed on
i34-gpu01 (the web interface is enough).

**Decision of 2026-12-09 (Guille): things stay as they are for now.**
Nothing is sent and nothing changes locally. An upgrade of the
dependencies, Rocq included, is planned in another session and may
change things. After it:

- run `reference_proofs` `audit`: the 278 proofs and the two
  refutations were checked with Rocq 9.0.1 and may need repair under
  another version;
- compile the scripts of section 3 again before any message is sent,
  and state the new version in them;
- compare `miniF2F/` with upstream again if the upgrade re-pins it.

Upstream: <https://github.com/LLM4Rocq/miniF2F-rocq>, branch `main` at
`d9480b5` (2026-04-08). Sources read on 2026-12-09: a clone of that
repository with its history, its issues and pull requests through the
GitHub API, and `lean/src/valid.lean` of
<https://github.com/openai/miniF2F>.

## 1. What was found

Our copy in `miniF2F/` equals upstream `d9480b5` on all 280 open
problems (statement text compared without comments and proof stub).

| File (`valid/`) | Defect | Evidence | Upstream state |
|---|---|---|---|
| `imo_1987_p6.v` | False as stated. The hypothesis ranges over `2 <= k`; the Lean source and the problem have no lower bound. A translation error. | `n = 4`: the hypothesis is vacuous, the conclusion at `k = 0` says 4 is prime. Refutation checked by Rocq. | Pull request #6 (open since 2026-03-25, no comment) removes the bound. `audit.json` lists the problem as audited, "no changes". |
| `mathd_numbertheory_126.v` | False as stated. Minimality is stated for one `x` only. **The Lean source has the same shape**, so the defect is inherited, not a translation error. | `x = 37`, `a = 1480`. Refutation checked by Rocq. | Pull request #4 (merged 2026-03-10) replaced `x` by 5; commit `beaa304` of the same day restored `x`. So the maintainers want `x` to stay, and the restored statement is the false one. |
| `imo_1966_p5.v` | Two theorems in one file since `dc0bb9b` (2025-07-24). The second, `imo_1966_p5'`, is false as stated: its conclusion ranges over `i <= 4`, which includes `i = 0`, and `x 0` occurs in no hypothesis. | A model with `x 0 = 1`. Refutation checked by Rocq; it uses `imo_1966_p5'` only. | Not reported. The first theorem (the ordered case, our problem) is true: the store holds a checked proof. |

The third row is new on 2026-12-09: until then only the two theorems
in one file were noted.

Also seen: pull request #6 changes nine further statements of our open
panels (`algebra_ineq_nto1onlt2m1on`, `amc12a_2002_p21`,
`amc12a_2003_p25`, `amc12a_2016_p3`, `amc12a_2021_p12`, `imo_1962_p4`,
`imo_2001_p6`, `mathd_numbertheory_22`,
`numbertheory_2pownm1prime_nprime`). All nine are provable as pinned
(the store holds a checked proof of each), so they are not false;
whether each says what the original problem says was not checked here.

## 2. What this project does

- `miniF2F/` stays as it is, pinned at `d9480b5`, until the thesis
  experiments are finished. The panels, the old runs and the store's
  statement hashes refer to these texts; a re-pin is a new benchmark
  version, for all configurations at once.
- The two false statements stay in Fit and count as unsolved for every
  configuration (ceiling 198 of 200). A learner skips them.
- `imo_1966_p5`: the re-check cuts the file after the first theorem
  (`experiments/fresh/recheck.py`, since 2026-12-09).
- testX, the ACE challenge and the reserve were not examined: they are
  closed. False statements there, if any, lower every configuration's
  ceiling equally.

## 3. Pipeline

One step per message, cheapest first. Steps 1 to 3 need no fork and
about ten minutes together. Steps 4 and 5 are optional follow-ups.

| Step | Where | What | Depends on |
|---|---|---|---|
| 1 | Comment on pull request #6 | Message A: `imo_1987_p6` is false, not only unfaithful; supports the fix already proposed | nothing |
| 2 | New issue | Message B: `mathd_numbertheory_126`, with a corrected statement that keeps `x` | nothing |
| 3 | New issue | Message C: `imo_1966_p5'` is false; two theorems in one file | nothing |
| 4 | Pull request from a fork | Message D: the corrected `mathd_numbertheory_126` | the maintainers' answer to step 2, or sent at once |
| 5 | Issue at the Lean source | Message E: the same counterexample for the Lean statement | optional |
| 6 | This file, and the thesis | Add the issue numbers and dates here; the thesis note is `latex-thesis/review/benchmark-validity-note.patch` | after sending |

Rules for every message:

- **No proof of a benchmark problem is published.** A refutation of a
  false statement solves nothing and is included in full. The proof of
  the corrected `mathd_numbertheory_126` is *not* included: if the
  correction is merged, that proof would be a public solution of a
  benchmark problem (issue #3 upstream shows the same concern). The
  message says it exists.
- The scripts were compiled with Rocq 9.0.1 on 2026-12-09: each is
  appended to the unchanged statement file and ends with `Print
  Assumptions`, which shows the admitted theorem and otherwise only
  axioms of the standard library.
- The messages name no project and no person. Add a line about the
  thesis if you want the credit to be traceable.

### Message A — comment on pull request #6

> **`valid/imo_1987_p6.v` on `main` is false as stated, which supports
> this change.**
>
> With `n = 4` the hypothesis holds of no `k` (`sqrt (4/3) < 2 <= INR
> k` is impossible), and the conclusion at `k = 0` says that 4 is
> prime. The Lean source has no lower bound (`k ≤ nat.floor (real.sqrt
> (p / 3))`), so removing `2 <= INR k`, as this pull request does,
> restores the original statement. `audit.json` currently lists the
> problem as audited with "no changes".
>
> Checked with Rocq 9.0.1: appended to the file on `main` (with `Require
> Import Lra.` added), the script below proves `False`, and `Print
> Assumptions` shows `imo_1987_p6` and standard axioms of the reals
> only.
>
> ```coq
> Theorem imo_1987_p6_refuted : False.
> Proof.
>   assert (P : prime (Z.of_nat (0 ^ 2 + 0 + 4))).
>   { apply (imo_1987_p6 4); [lia | | lia].
>     intros k [Hk1 Hk2]. exfalso.
>     assert (Hs : (sqrt (INR 4 / 3) < 2)%R).
>     { assert (E : sqrt (2 * 2) = 2%R) by (apply sqrt_square; lra).
>       rewrite <- E. apply sqrt_lt_1_alt. simpl. lra. }
>     lra. }
>   simpl in P. destruct P as [_ P].
>   assert (Q : rel_prime 2 4) by (apply P; lia).
>   apply Zgcd_1_rel_prime in Q. compute in Q. discriminate.
> Qed.
> Print Assumptions imo_1987_p6_refuted.
> ```
>
> We have not proved the corrected statement.

### Message B — new issue

Title: `valid/mathd_numbertheory_126.v is false as stated (x = 37, a = 1480)`

> The statement on `main` (`d9480b5`):
>
> ```coq
> Theorem mathd_numbertheory_126:
>   forall (x a : nat),
>   (0 < x) -> (0 < a) ->
>   (Nat.gcd a 40 = x + 3) ->
>   (Nat.lcm a 40 = x * (x + 3)) ->
>   (forall b : nat, (0 < b) ->
>      (Nat.gcd b 40 = x + 3 /\ Nat.lcm b 40 = x * (x + 3) -> a <= b)) ->
>   a = 8.
> ```
>
> **Counterexample.** `x = 37`, `a = 1480`: `gcd 1480 40 = 40 = 37 + 3`
> and `lcm 1480 40 = 1480 = 37 * 40`. 1480 is the only `b` with these
> two values, so it is minimal for `x = 37`, and it is not 8. The last
> hypothesis states minimality among the numbers that fit the *same*
> `x`; the problem asks for the smallest value over all `x`.
>
> Checked with Rocq 9.0.1: appended to the file (with `Require Import
> Lia.`), this proves `False` from the theorem alone.
>
> ```coq
> Theorem mathd_numbertheory_126_refuted : False.
> Proof.
>   assert (H : 1480 = 8).
>   { apply (mathd_numbertheory_126 37 1480).
>     - lia.
>     - lia.
>     - vm_compute; reflexivity.
>     - vm_compute; reflexivity.
>     - intros b Hb [Hg Hl]. unfold Nat.lcm in Hl. rewrite Hg in Hl.
>       change (37 + 3) with 40 in Hl. change (37 * 40) with 1480 in Hl.
>       rewrite Nat.div_same in Hl by lia. lia. }
>   discriminate H.
> Qed.
> Print Assumptions mathd_numbertheory_126_refuted.
> ```
>
> **History.** #4 replaced `x` by 5, which is true but leaves nothing to
> find; `beaa304` restored `x`. The Lean statement
> (`lean/src/valid.lean` of openai/miniF2F) has the same shape as the
> restored one, so the same values should refute it there; we did not
> check that in Lean.
>
> **Suggested statement.** Keep `x`, and state minimality over every
> admissible `x`:
>
> ```coq
> Theorem mathd_numbertheory_126:
>   forall (x a : nat),
>   (0 < x) -> (0 < a) ->
>   (Nat.gcd a 40 = x + 3) ->
>   (Nat.lcm a 40 = x * (x + 3)) ->
>   (forall b y : nat, (0 < y) -> (0 < b) ->
>      (Nat.gcd b 40 = y + 3 /\ Nat.lcm b 40 = y * (y + 3) -> a <= b)) ->
>   a = 8.
> ```
>
> The pairs that satisfy the first four hypotheses are `(x, a) = (5,
> 8)` and `(37, 1480)`, and the last hypothesis now excludes the second.
> We proved this version in Rocq 9.0.1 (closed under the global
> context). We do not post the proof, so that the benchmark stays free
> of public solutions; it is available to the maintainers on request.
> A pull request can follow if you agree with the statement.

### Message C — new issue

Title: `valid/imo_1966_p5.v: imo_1966_p5' is false as stated (i = 0), and the file holds two theorems`

> Since `dc0bb9b` the file states `imo_1966_p5` (the ordered case) and
> then `imo_1966_p5'` (the general case).
>
> **1. `imo_1966_p5'` is false as stated.** Its conclusion ends with
>
> ```coq
> (forall i : nat, (i <= 4)%nat -> i <> m -> i <> n -> x i = R0)
> ```
>
> `i <= 4` includes `i = 0`, and `x 0` occurs in no hypothesis.
> Counterexample: `a 1 = 10`, `a 2 = 7`, `a 3 = 3`, `a 4 = 0`, and `a i
> = 5 + 1 / (i + 1)` elsewhere (injective, between the extremes); `x 1
> = x 4 = 1/10`, `x 2 = x 3 = 0`, `x 0 = 1`; `m = 1`, `n = 4`. All
> hypotheses hold and `x 0 = 0` does not.
>
> Checked with Rocq 9.0.1: appended to the file, the script below proves
> `False`; `Print Assumptions` shows `imo_1966_p5'` (not `imo_1966_p5`)
> and standard axioms of the reals.
>
> ```coq
> Require Import Lra Lia.
>
> Definition ca (i : nat) : R :=
>   match i with
>   | 1%nat => 10 | 2%nat => 7 | 3%nat => 3 | 4%nat => 0
>   | _ => 5 + / (INR i + 1)
>   end.
>
> Definition cx (i : nat) : R :=
>   match i with
>   | 0%nat => 1 | 1%nat => / 10 | 4%nat => / 10 | _ => 0
>   end.
>
> Lemma tail_bounds : forall k : nat, 5 < 5 + / (INR k + 1) <= 6.
> Proof.
>   intro k. pose proof (pos_INR k) as Hk.
>   assert (H1 : 0 < / (INR k + 1)) by (apply Rinv_0_lt_compat; lra).
>   assert (H2 : / (INR k + 1) <= / 1).
>   { apply Rinv_le_contravar; lra. }
>   rewrite Rinv_1 in H2. lra.
> Qed.
>
> Lemma tail_inj : forall i j : nat,
>   5 + / (INR i + 1) = 5 + / (INR j + 1) -> i = j.
> Proof.
>   intros i j H.
>   assert (E : / (INR i + 1) = / (INR j + 1)) by lra.
>   apply (f_equal Rinv) in E. rewrite !Rinv_inv in E.
>   apply INR_eq. lra.
> Qed.
>
> Lemma ca_inj : forall i j, ca i = ca j -> i = j.
> Proof.
>   intros i j H.
>   destruct i as [|[|[|[|[|i]]]]]; destruct j as [|[|[|[|[|j]]]]];
>     unfold ca in H; try reflexivity; try (exfalso; lra);
>     try (exfalso;
>          match type of H with
>          | context [/ (INR ?k + 1)] => pose proof (tail_bounds k); lra
>          end);
>     apply tail_inj in H; (reflexivity || discriminate || exact H).
> Qed.
>
> Lemma ca_max : forall i, ca 1 >= ca i.
> Proof.
>   intro i. destruct i as [|[|[|[|[|i]]]]]; unfold ca; try lra;
>     match goal with
>     | |- context [/ (INR ?k + 1)] => pose proof (tail_bounds k); lra
>     end.
> Qed.
>
> Lemma ca_min : forall i, ca 4 <= ca i.
> Proof.
>   intro i. destruct i as [|[|[|[|[|i]]]]]; unfold ca; try lra;
>     match goal with
>     | |- context [/ (INR ?k + 1)] => pose proof (tail_bounds k); lra
>     end.
> Qed.
>
> Theorem imo_1966_p5'_refuted : False.
> Proof.
>   assert (H := imo_1966_p5' 1%nat 4%nat cx ca ca_inj).
>   assert (C : (cx 1 = 1 / (ca 1 - ca 4)) /\ (cx 4 = cx 1) /\
>               (forall i : nat, (i <= 4)%nat -> i <> 1%nat -> i <> 4%nat ->
>                  cx i = R0)).
>   { apply H; try lia; try exact ca_max; try exact ca_min;
>       unfold ca, cx, Rabs; simpl;
>       repeat match goal with
>              | |- context [Rcase_abs ?r] => destruct (Rcase_abs r)
>              end; lra. }
>   destruct C as [_ [_ C]].
>   specialize (C 0%nat). unfold cx in C.
>   assert (1 = R0) by (apply C; lia). lra.
> Qed.
> Print Assumptions imo_1966_p5'_refuted.
> ```
>
> Suggested correction: `(1 <= i <= 4)%nat` in the last conjunct. We
> have not proved the corrected statement.
>
> **2. Two theorems in one file.** Every other file we use holds one
> admitted theorem, and a checker that replaces "the" `Proof.
> Admitted.` of a file has to special-case this one. Could
> `imo_1966_p5'` move to a file of its own, or could the README say
> which of the two is the benchmark problem? The first theorem is
> provable as stated.

### Message D — pull request (after step 2)

- Fork `LLM4Rocq/miniF2F-rocq`; branch
  `fix/mathd_numbertheory_126-minimality` from `main`.
- One file changes, `valid/mathd_numbertheory_126.v`: the last
  hypothesis becomes the one of Message B. Check `rocq compile` on it.
- Commit message:

  ```
  mathd_numbertheory_126: state minimality over every admissible x

  The statement was false: x = 37, a = 1480 satisfies every hypothesis.
  Minimality was stated among the numbers with the same x only.
  Keeps x (see beaa304) instead of instantiating it.
  ```

- Title: `Fix mathd_numbertheory_126: minimality over every admissible x`
- Body:

  > Fixes #<number of the issue of Message B>.
  >
  > The statement on `main` is false (`x = 37`, `a = 1480`; refutation
  > script in the issue). This change quantifies the minimality
  > hypothesis over `y` as well, so that `x` stays a variable, as
  > `beaa304` intended, and the smallest value over all `x` is asked
  > for. The corrected statement compiles and is provable (proved
  > locally, Rocq 9.0.1; proof not included, to keep the benchmark free
  > of public solutions).

### Message E — issue at the Lean source (optional)

Repository of the Lean statements (`openai/miniF2F` or
`facebookresearch/miniF2F`; check which one takes issues). Title:
`mathd_numbertheory_126 (valid) looks false: x = 37, a = 1480`

> `h₃` states minimality of `a` among the `b` with the same `x`. With
> `x = 37` and `a = 1480` we get `gcd 1480 40 = 40 = x + 3` and `lcm
> 1480 40 = 1480 = x * (x + 3)`, and 1480 is the only such `b`, so all
> hypotheses hold and `a = 8` fails. We checked this for the Rocq
> translation of the statement (LLM4Rocq/miniF2F-rocq, issue #<number>),
> not in Lean. Quantifying `h₃` over the other `x` as well repairs it.

## 4. After sending

- Write the issue numbers and dates into the table of section 1.
- Do not change `miniF2F/` when upstream merges: see section 2.
- If the maintainers ask for the proof of the corrected
  `mathd_numbertheory_126`, send it privately. It was compiled on
  2026-12-09 and is not kept in this tree: instantiate the minimality
  hypothesis at `b = 8`, `y = 5` to get `a <= 8`, then decide the eight
  cases by computing `gcd` and `lcm`.
