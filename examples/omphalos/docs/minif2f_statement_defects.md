# Three defective statements in miniF2F-rocq (found 2026-12-07)

Found while building the store of reference proofs
(`reference_proofs/README.md`). Upstream
(<https://github.com/LLM4Rocq/miniF2F-rocq>) had the same three files
when read on 2026-12-08.

**What this project does.** The local statement files stay as they are
(`miniF2F/` is never modified, and the panels, the old runs and the
store's hashes all refer to these texts). The two false statements stay
in Fit and count as unsolved for every configuration; a learner skips
them. The third is handled by the re-check since 2026-12-09.

**Not sent.** The text below is a draft of an issue for the upstream
repository. Nobody has filed it; Guille decides whether and under which
account.

---

## Draft issue: two false statements and one file with two theorems (valid split)

Checked with Rocq 9.0.1. For the two false statements we have a
machine-checked refutation: with the statement file compiled unchanged
(its admitted theorem as the only extra assumption), `False` is proved,
and `Print Assumptions` shows the theorem itself and otherwise only
axioms of the standard library.

### 1. `valid/imo/imo_1987_p6.v` is false as stated

```coq
Theorem imo_1987_p6 :
  forall (n : nat), 2 <= n ->
  (forall k, (2 <= INR k <= sqrt (INR n / 3))%R ->
    prime (Z.of_nat (k ^ 2 + k + n))) ->
  forall k, k <= n - 2 -> prime (Z.of_nat (k ^ 2 + k + n)).
```

- The hypothesis ranges over `2 <= k`; the informal statement, and the
  original problem, range over `0 <= k`.
- Counterexample: `n = 4`. `sqrt (4/3) < 2`, so the hypothesis holds of
  no `k` and is true. The conclusion at `k = 0` says that 4 is prime.
- Suggested correction: `(0 <= INR k <= sqrt (INR n / 3))%R`. Not
  machine-checked by us.

### 2. `valid/mathd/numbertheory/mathd_numbertheory_126.v` is false as stated

```coq
Theorem mathd_numbertheory_126:
  forall (x a : nat),
  (0 < x) -> (0 < a) ->
  (Nat.gcd a 40 = x + 3) ->
  (Nat.lcm a 40 = x * (x + 3)) ->
  (forall b : nat, (0 < b) ->
     (Nat.gcd b 40 = x + 3 /\ Nat.lcm b 40 = x * (x + 3) -> a <= b)) ->
  a = 8.
```

- Minimality is stated among the numbers that fit the same `x`. The
  problem asks for the smallest value over all `x`.
- Counterexample: `x = 37`, `a = 1480`. `gcd 1480 40 = 40 = 37 + 3` and
  `lcm 1480 40 = 1480 = 37 * 40`; 1480 is the only `b` with these two
  values, so it is minimal for `x = 37`, and it is not 8.
- Suggested correction: quantify the minimality over the other `x` too,
  `forall b y, 0 < y -> 0 < b -> Nat.gcd b 40 = y + 3 /\ Nat.lcm b 40 =
  y * (y + 3) -> a <= b`. By hand, the pairs that satisfy the first four
  hypotheses are `(x, a) = (5, 8)` and `(37, 1480)`, so this version
  holds. Not machine-checked by us.

### 3. `valid/imo/imo_1966_p5.v` holds two theorems

- The file states `imo_1966_p5` (the ordered case) and then
  `imo_1966_p5'` (the general case), each ending in `Proof. Admitted.`
  The other 279 files we use (valid and test splits) hold one theorem
  each.
- Neither statement is known to us to be wrong. A checker that expects
  one admitted theorem per file refuses the file, whatever the proof.
- Suggested correction: move `imo_1966_p5'` to a file of its own, or
  drop it.
