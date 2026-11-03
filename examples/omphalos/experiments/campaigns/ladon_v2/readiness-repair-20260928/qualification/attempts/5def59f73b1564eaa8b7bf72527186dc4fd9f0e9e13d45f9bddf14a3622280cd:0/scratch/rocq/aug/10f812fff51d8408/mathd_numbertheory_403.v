Require Import Lia.
Require Import Lra.
Require Import Psatz.
Require Import Field.
(* miniF2F problem: mathd_numbertheory_403
   Split: valid
   Source: https://github.com/LLM4Rocq/miniF2F-rocq

   Informal statement:
   The sum of the proper divisors of 18 is 21. What is the sum of the proper divisors of
   198? Show that it is 270.

   Informal proof:
   There are many ways to solve this problem, the most obvious being to list all of the
   proper divisors and add them up. There is, however, a creative solution that uses the
   fact that the sum of the proper divisors of 18 is 21. Note that we can factor 198
   into $11\cdot 18=11\cdot 2\cdot 3\cdot 3$. Each proper divisor will be composed of
   three or fewer of these factors. Those divisors that do not contain the factor 11
   will be either the proper divisors of 18 or 18 itself, contributing 21 and 18,
   respectively, to the sum. Those divisors that do contain the factor 11 will again by
   the proper divisors of 18, only multiplied by 11. The sum of these divisors,
   therefore, is $11\cdot 21=231$. Since these are all possible divisors, the sum of the
   proper divisors of 198 is $21+18+231=270$.
*)

Require Import Coq.Arith.Arith.
Require Import Coq.Lists.List.
Import ListNotations.

Open Scope nat_scope.


Definition dividesb (d n : nat) : bool :=
  (n mod d) =? 0.



Theorem mathd_numbertheory_403 :
  fold_right plus 0
    (filter (fun x => andb (dividesb x 198) (negb (x =? 198))) (seq 1 198))
  = 270.

Proof.
Admitted.
