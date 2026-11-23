# Origin of the names Rocq did not find

A *report* is one "not found" answer from Rocq: in a *proof* check, or in a *lookup* (`Check`, `Print`) through the search tool. A check stops at its first error, so proofs undercount. B0: baseline agent. A0: agent with automatic completion. B1: baseline with an ACE book. B2: baseline with an ACE book learned from completions. O1: completion agent with the adaptive ACE book. Attempts read (two draws on trainX and on validationX): B0 160, A0 160, B1 160, B2 160, O1 160.

Lean side: leanprover/lean4:v4.7.0, Mathlib `9125a0936f 2024-04-15`, 309980 declarations. Rocq side: The Rocq Prover, version 9.0.1, 588 files of Stdlib and Coquelicot loaded and asked with `Locate`. The Mathlib copy is older than the solver, so Lean names introduced later count as "in neither". `omega` is a Lean tactic and also a tactic that Rocq removed.

## The 930 distinct names

| Origin | Names | Meaning | Most widespread |
|---|---|---|---|
| Lean tactic | 14 | a keyword that starts a tactic in Lean or Mathlib, and nothing in Rocq's libraries | `norm_num`, `omega`, `by_contra` |
| Lean lemma, not in Rocq | 142 | a declaration of Lean, Std or Mathlib under exactly this name, and nothing in Rocq's libraries | `Nat.pow_succ`, `Nat.mod_eq_of_lt`, `mul_eq_zero` |
| in Lean and in Rocq | 17 | a Lean declaration, and also an object of Rocq's libraries that the problem file cannot reach under this name | `le_trans`, `pow_add`, `Nat.mod_eq` |
| in Rocq only, out of reach | 102 | an object of Rocq's libraries that needs an import or a module qualifier, and no Lean declaration | `le_gt_dec`, `sqrt_nonneg`, `Rmult_pos` |
| in neither; Lean name in Rocq dress | 48 | in neither library, but a Lean declaration after one fixed rewrite (`Real.` in front, leading `R` dropped, `Z.` read as `Int.`) | `Rdiv_eq_iff`, `sqrt_sq`, `sqrt_sq_eq_abs` |
| in neither | 587 | in neither library, also after the rewrites | `Rmult_eq_zero`, `INR_S`, `sqrt_squared` |
| local name | 20 | one letter, or `H…`/`IH…`: a variable or hypothesis that is not in scope, not a library name | `x`, `n`, `k'` |

Of the names in neither library, 4 contain a non-ASCII character (a subscript, for example), which Rocq's libraries do not use.

## Reports by configuration and source

| Origin | B0 proof | B0 lookup | A0 proof | A0 lookup | B1 proof | B1 lookup | B2 proof | B2 lookup | O1 proof | O1 lookup |
|---|---|---|---|---|---|---|---|---|---|---|
| Lean tactic | 72 | 1 | 64 | 3 | 49 | 4 | 38 | 1 | 39 | 2 |
| Lean lemma, not in Rocq | 22 | 97 | 17 | 115 | 13 | 110 | 17 | 76 | 16 | 57 |
| in Lean and in Rocq | 2 | 5 | 2 | 6 | 2 | 8 | 3 | 11 | 2 | 5 |
| in Rocq only, out of reach | 11 | 41 | 11 | 57 | 16 | 34 | 21 | 42 | 14 | 38 |
| in neither; Lean name in Rocq dress | 5 | 63 | 4 | 67 | 3 | 51 | 4 | 54 | 3 | 41 |
| in neither | 21 | 243 | 16 | 254 | 12 | 227 | 20 | 200 | 4 | 199 |
| local name | 9 | 0 | 2 | 0 | 12 | 0 | 9 | 0 | 12 | 1 |
| all | 142 | 450 | 116 | 502 | 107 | 434 | 112 | 384 | 90 | 343 |

## Reports per 100 requests, by outcome

Failed attempts are several times longer than solved ones, so the rate is per billed request, not per attempt.

|  | B0 failed | B0 solved | A0 failed | A0 solved | B1 failed | B1 solved | B2 failed | B2 solved | O1 failed | O1 solved |
|---|---|---|---|---|---|---|---|---|---|---|
| Lean tactic | 2.6 | 3.4 | 2.1 | 4.2 | 2.3 | 2.4 | 1.6 | 2.0 | 1.4 | 2.8 |
| Lean lemma, not in Rocq | 3.9 | 6.0 | 4.9 | 7.3 | 5.1 | 5.9 | 4.2 | 4.3 | 3.2 | 4.1 |
| in Lean and in Rocq | 0.3 | 0.3 | 0.3 | 0.4 | 0.1 | 1.0 | 0.2 | 1.2 | 0.2 | 0.5 |
| in Rocq only, out of reach | 1.7 | 2.6 | 2.6 | 3.6 | 2.0 | 2.6 | 3.0 | 2.8 | 1.8 | 3.7 |
| in neither; Lean name in Rocq dress | 1.8 | 4.1 | 2.8 | 3.7 | 1.6 | 3.6 | 1.9 | 3.8 | 1.4 | 3.3 |
| in neither | 11.1 | 9.5 | 12.5 | 11.7 | 11.2 | 9.4 | 8.8 | 11.9 | 9.7 | 10.1 |
| local name | 0.4 | 0.3 | 0.0 | 0.2 | 0.8 | 0.1 | 0.5 | 0.2 | 0.8 | 0.4 |
| all | 21.8 | 26.3 | 25.1 | 31.2 | 22.9 | 25.0 | 20.3 | 26.3 | 18.6 | 24.9 |
| attempts | 50 | 110 | 41 | 119 | 46 | 114 | 42 | 118 | 40 | 120 |
| requests | 1572 | 948 | 1257 | 969 | 1377 | 901 | 1280 | 897 | 1244 | 812 |

## Spread between the two draws

Reports that point at Lean (Lean tactic, Lean lemma, Lean name in Rocq dress), per draw (half of the attempts listed above). The gap between two draws of one configuration is what chance alone produces.

| Configuration | Draw | Pointing at Lean | All reports |
|---|---|---|---|
| B0 | 0 | 123 | 290 |
| B0 | 1 | 137 | 302 |
| A0 | 0 | 136 | 322 |
| A0 | 1 | 134 | 296 |
| B1 | 0 | 116 | 282 |
| B1 | 1 | 114 | 259 |
| B2 | 0 | 95 | 235 |
| B2 | 1 | 95 | 261 |
| O1 | 0 | 70 | 214 |
| O1 | 1 | 88 | 219 |

## Each configuration against the one it modifies (exploratory)

Reports per problem, both draws summed, on the stages both configurations ran. The p-value is the exact sign-flip test over problems; no contrast was registered in advance.

| Configuration | Compared with | Stages | Reports | Count | Count of the parent | Problems with fewer | Problems with more | p |
|---|---|---|---|---|---|---|---|---|
| A0 | B0 | trainX and validationX | pointing at Lean | 270 | 260 | 29 | 27 | 0.7460 |
| A0 | B0 | trainX and validationX | all reports | 618 | 592 | 31 | 33 | 0.5855 |
| B1 | B0 | trainX and validationX | pointing at Lean | 230 | 260 | 30 | 23 | 0.2224 |
| B1 | B0 | trainX and validationX | all reports | 541 | 592 | 33 | 29 | 0.3247 |
| B2 | B0 | trainX and validationX | pointing at Lean | 190 | 260 | 38 | 16 | 0.0033 |
| B2 | B0 | trainX and validationX | all reports | 496 | 592 | 43 | 19 | 0.0678 |
| O1 | A0 | trainX and validationX | pointing at Lean | 158 | 270 | 44 | 8 | < 0.0001 |
| O1 | A0 | trainX and validationX | all reports | 433 | 618 | 49 | 12 | 0.0002 |

## Lean-only lemma names by namespace

Rocq also names lemmas `Nat.…`, so a `Nat.` name may be a guess by analogy. Unprefixed names (`mul_eq_zero`) follow Mathlib's convention only: Rocq prefixes them by type.

| Namespace | Names |
|---|---|
| Nat. | 117 |
| (none) | 25 |

## Most widespread names per origin (top 12)

### Lean tactic

| Name | Problems | Reports |
|---|---|---|
| `norm_num` | 28 | 95 |
| `omega` | 25 | 65 |
| `by_contra` | 12 | 26 |
| `positivity` | 11 | 22 |
| `interval_cases` | 8 | 28 |
| `native_decide` | 4 | 10 |
| `exact_mod_cast` | 4 | 7 |
| `ring_nf` | 3 | 11 |
| `field` | 2 | 2 |
| `nlinarith` | 2 | 2 |
| `ring` | 2 | 2 |
| `classical` | 1 | 1 |

### Lean lemma, not in Rocq

| Name | Problems | Reports |
|---|---|---|
| `Nat.pow_succ` | 8 | 23 |
| `Nat.mod_eq_of_lt` | 7 | 22 |
| `mul_eq_zero` | 7 | 21 |
| `Nat.le_of_not_gt` | 7 | 10 |
| `Nat.pow_add` | 6 | 14 |
| `Nat.mul_add` | 6 | 10 |
| `div_eq_iff` | 6 | 10 |
| `sq_nonneg` | 6 | 10 |
| `Nat.mod_add_div` | 5 | 24 |
| `Nat.mod_eq_sub_mod` | 5 | 19 |
| `Nat.le_of_dvd` | 5 | 13 |
| `Nat.mul_sub_left_distrib` | 5 | 8 |

### in Lean and in Rocq

| Name | Problems | Reports |
|---|---|---|
| `le_trans` | 5 | 9 |
| `pow_add` | 3 | 4 |
| `Nat.mod_eq` | 2 | 10 |
| `Nat.add_mod` | 2 | 5 |
| `Nat.lt_irrefl` | 2 | 2 |
| `Nat.mod_le` | 2 | 2 |
| `Nat.mul_mod` | 1 | 3 |
| `Nat.add_comm` | 1 | 2 |
| `Nat.le` | 1 | 1 |
| `Nat.le_antisymm` | 1 | 1 |
| `Nat.le_trans` | 1 | 1 |
| `Nat.lt_trichotomy` | 1 | 1 |

### in Rocq only, out of reach

| Name | Problems | Reports |
|---|---|---|
| `le_gt_dec` | 5 | 15 |
| `sqrt_nonneg` | 4 | 12 |
| `Rmult_pos` | 4 | 4 |
| `le_dec` | 3 | 5 |
| `Rdiv_1` | 3 | 4 |
| `Nat.mod_add` | 2 | 19 |
| `Nat.mod_divides` | 2 | 17 |
| `Nat.mod_small` | 2 | 12 |
| `functional_extensionality` | 2 | 7 |
| `sqrt_2` | 2 | 6 |
| `Empty_set` | 2 | 5 |
| `Ensembles.Empty_set` | 2 | 5 |

### in neither; Lean name in Rocq dress

| Name | Lean name | Problems | Reports |
|---|---|---|---|
| `Rdiv_eq_iff` | `div_eq_iff` | 11 | 41 |
| `sqrt_sq` | `Real.sqrt_sq` | 8 | 41 |
| `sqrt_sq_eq_abs` | `Real.sqrt_sq_eq_abs` | 8 | 20 |
| `sq_sqrt` | `Real.sq_sqrt` | 7 | 15 |
| `Rdiv_lt_iff` | `div_lt_iff` | 3 | 16 |
| `Rdiv_pos` | `div_pos` | 3 | 11 |
| `Z.even_iff` | `Int.even_iff` | 3 | 5 |
| `Rdiv_eq_mul_inv` | `div_eq_mul_inv` | 3 | 3 |
| `Rlt_div_iff` | `lt_div_iff` | 2 | 19 |
| `cos_add` | `Real.cos_add` | 2 | 8 |
| `sqrt_lt` | `Real.sqrt_lt` | 2 | 8 |
| `Rdiv_le_iff` | `div_le_iff` | 2 | 7 |

### in neither

| Name | Problems | Reports |
|---|---|---|
| `Rmult_eq_zero` | 10 | 38 |
| `INR_S` | 8 | 16 |
| `sqrt_squared` | 6 | 13 |
| `Nat.mod_div` | 5 | 7 |
| `Nat.lcm_div_gcd` | 4 | 15 |
| `Nat.lcm_mul_gcd` | 4 | 15 |
| `Rdiv_mult_cancel` | 4 | 6 |
| `total_order` | 4 | 6 |
| `INR_2` | 4 | 5 |
| `INR_nat` | 4 | 5 |
| `ln_pos` | 3 | 19 |
| `Rpower_pos` | 3 | 13 |

### local name

| Name | Problems | Reports |
|---|---|---|
| `x` | 4 | 9 |
| `n` | 3 | 4 |
| `k'` | 2 | 2 |
| `Ha` | 1 | 7 |
| `m` | 1 | 5 |
| `Hbounds` | 1 | 2 |
| `Hp` | 1 | 2 |
| `p` | 1 | 2 |
| `Hbase` | 1 | 1 |
| `Hg` | 1 | 1 |
| `Hhigh` | 1 | 1 |
| `Hln` | 1 | 1 |
