# Use of playbook rules with and without the playbook

A book is compared with the same agent without it. A count shows use, not benefit.

## Use of playbook rules: completion agent with the adaptive ACE book

Book: `experiments/campaigns/ace_independent_audit/books/O1_adaptive_frozen.json`. Each cell is the number of attempts (of 80) whose submitted proofs contain the rule's signature, with the book (O1) and without it (A0: agent with automatic completion). Signatures chosen by hand.

| Reading on validationX | Rules |
|---|---|
| no distinctive signature | 33 |
| about as often without the book | 14 |
| never on validationX | 9 |
| less with the book | 1 |
| more with the book | 1 |

| Rule | Signature | validationX O1 | validationX A0 | trainX O1 | trainX A0 | Reading |
|---|---|---|---|---|---|---|
| rocq-00001 | `Rpower_mult` | 2 | 4 | 2 | 1 | about as often without the book |
| rocq-00002 | `Nat.mod_mul_r` | 0 | 0 | 1 | 0 | never on validationX |
| rocq-00003 | `Nat.mod_upper_bound` | 1 | 1 | 1 | 0 | about as often without the book |
| rocq-00004 | `Rle_0_sqr` | 1 | 4 | 4 | 6 | less with the book |
| rocq-00010 | `sqrt_def` | 7 | 2 | 6 | 1 | more with the book |
| rocq-00014 | `Zplus_mod` | 0 | 0 | 0 | 0 | never on validationX |
| rocq-00015 | `instantiate (1 :=` | 0 | 0 | 2 | 0 | never on validationX |
| rocq-00016 | `Add_inv` | 0 | 0 | 2 | 1 | never on validationX |
| rocq-00017 | `Nat.add_mod` | 2 | 2 | 3 | 3 | about as often without the book |
| rocq-00018 | `nra` | 34 | 36 | 35 | 38 | about as often without the book |
| rocq-00019 | `pow_mul_r / pow_add_r` | 2 | 2 | 2 | 2 | about as often without the book |
| rocq-00020 | `Nat.pow_inj_r` | 0 | 0 | 2 | 2 | never on validationX |
| rocq-00026 | `Zeven_ex / prime_divisors` | 1 | 1 | 4 | 2 | about as often without the book |
| rocq-00027 | `Zodd_mult_Zodd / Zodd_plus_Zodd` | 0 | 0 | 4 | 1 | never on validationX |
| rocq-00028 | `ln_mult / ln_pow` | 1 | 0 | 4 | 5 | about as often without the book |
| rocq-00029 | `sin_plus / sin_minus` | 2 | 0 | 2 | 2 | about as often without the book |
| rocq-00030 | `sin_gt_0` | 0 | 0 | 2 | 2 | never on validationX |
| rocq-00033 | `Extensionality_Ensembles` | 0 | 0 | 2 | 2 | never on validationX |
| rocq-00035 | `pow2_ge_0` | 2 | 0 | 7 | 4 | about as often without the book |
| rocq-00037 | `Nat.Div0.mod_eq` | 1 | 1 | 1 | 0 | about as often without the book |
| rocq-00041 | `Rmult_integral` | 7 | 5 | 9 | 5 | about as often without the book |
| rocq-00044 | `Nat.pow_2_r` | 0 | 0 | 2 | 2 | never on validationX |
| rocq-00049 | `Rinv_pos / Rmult_lt_0_compat` | 2 | 2 | 4 | 3 | about as often without the book |
| rocq-00051 | `lt_wf_ind` | 1 | 1 | 3 | 2 | about as often without the book |
| rocq-00053 | `vm_compute` | 9 | 8 | 10 | 7 | about as often without the book |

## Use of playbook rules: baseline with an ACE book learned from completions

Book: `experiments/campaigns/ace_independent_audit/books/B2_frozen.json`. Each cell is the number of attempts (of 80) whose submitted proofs contain the rule's signature, with the book (B2) and without it (B0: baseline agent). Signatures extracted automatically.

| Reading on validationX | Rules |
|---|---|
| no distinctive signature | 27 |
| about as often without the book | 15 |
| never on validationX | 12 |
| less with the book | 4 |
| more with the book | 3 |

| Rule | Signature | validationX B2 | validationX B0 | trainX B2 | trainX B0 | Reading |
|---|---|---|---|---|---|---|
| rocq-00001 | `Nat.mod_same / Nat.mod_small` | 3 | 4 | 0 | 0 | about as often without the book |
| rocq-00002 | `Nat.divmod / Nat.mul_1_l / Nat.mod_mod` | 1 | 1 | 0 | 1 | about as often without the book |
| rocq-00003 | `Empty_set` | 0 | 0 | 4 | 4 | never on validationX |
| rocq-00005 | `Rdiv_def / Rlt_mult_inv_pos` | 5 | 4 | 2 | 1 | about as often without the book |
| rocq-00006 | `Rdiv_def / ln_mult / ln_Rinv / Rinv_pos` | 6 | 6 | 8 | 7 | about as often without the book |
| rocq-00007 | `Rle_0_sqr` | 4 | 4 | 7 | 11 | about as often without the book |
| rocq-00008 | `Rmult_lt_compat_r` | 1 | 4 | 1 | 0 | less with the book |
| rocq-00009 | `Rinv_mult` | 1 | 1 | 1 | 0 | about as often without the book |
| rocq-00011 | `Nat.pow_inj_r` | 0 | 0 | 2 | 2 | never on validationX |
| rocq-00014 | `Nat.odd_odd` | 0 | 0 | 2 | 1 | never on validationX |
| rocq-00016 | `prime_div_prime` | 0 | 0 | 1 | 2 | never on validationX |
| rocq-00017 | `Zmod_divide` | 0 | 0 | 1 | 0 | never on validationX |
| rocq-00018 | `vm_compute` | 19 | 11 | 16 | 11 | more with the book |
| rocq-00019 | `sum_f_R0` | 1 | 0 | 2 | 2 | about as often without the book |
| rocq-00020 | `norm_num` | 9 | 23 | 6 | 23 | less with the book |
| rocq-00024 | `Rsqr_eq_asb_1` | 0 | 0 | 1 | 1 | never on validationX |
| rocq-00025 | `Rsqr_sqrt / sqrt_pos` | 6 | 6 | 6 | 6 | about as often without the book |
| rocq-00028 | `tactic_name` | 0 | 0 | 0 | 0 | never on validationX |
| rocq-00035 | `field_simplify / f_equal` | 14 | 20 | 11 | 12 | less with the book |
| rocq-00036 | `Nat.div_mod_eq / Nat.Div0.add_mod / Nat.Div0.mul_mod` | 6 | 5 | 3 | 0 | about as often without the book |
| rocq-00038 | `closed_nat_expression / closed_numeral` | 0 | 0 | 0 | 0 | never on validationX |
| rocq-00040 | `Nat.mul_add_distr_l / Nat.add_mod / Nat.mod_mul` | 3 | 6 | 4 | 1 | less with the book |
| rocq-00041 | `le_0_n` | 0 | 0 | 2 | 0 | never on validationX |
| rocq-00044 | `Rmult_lt_0_compat` | 3 | 0 | 2 | 2 | more with the book |
| rocq-00046 | `mult_INR / plus_INR` | 2 | 0 | 1 | 3 | about as often without the book |
| rocq-00047 | `Nat.lcm / Nat.gcd / Nat.divmod` | 4 | 5 | 1 | 1 | about as often without the book |
| rocq-00049 | `pow2_ge_0 / Rle_0_sqr` | 4 | 4 | 8 | 11 | about as often without the book |
| rocq-00051 | `Rle_0_sqr` | 4 | 4 | 7 | 11 | about as often without the book |
| rocq-00053 | `Z.eq_dec` | 0 | 1 | 3 | 2 | never on validationX |
| rocq-00054 | `rel_prime / Zis_gcd_gcd / vm_compute` | 19 | 11 | 17 | 12 | more with the book |
| rocq-00056 | `Rnot_lt_le` | 1 | 0 | 1 | 0 | about as often without the book |
| rocq-00057 | `Rsqr_sqrt` | 4 | 2 | 3 | 0 | about as often without the book |
| rocq-00060 | `Extensionality_Ensembles / Same_set / Ensembles.Same_set` | 0 | 0 | 2 | 1 | never on validationX |
| rocq-00061 | `ltac_use_default` | 0 | 0 | 0 | 0 | never on validationX |

## Check of the automatic signatures

The automatic extraction applied to the first book, to compare with the hand-chosen signatures above:

| Reading on validationX | Rules |
|---|---|
| no distinctive signature | 22 |
| about as often without the book | 21 |
| never on validationX | 9 |
| less with the book | 3 |
| more with the book | 3 |
