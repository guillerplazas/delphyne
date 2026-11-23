# Library families in training and validation problems

Problems: 40 trainX, 40 validationX, 100 in the adaptation pool. A family is assigned when the formal statement names its library; a problem can have several. Solved means proved in at least one of two draws. B0: baseline agent. A0: agent with automatic completion.

| Family | trainX problems | solved by B0 / A0 | validationX problems | solved by B0 / A0 | Adaptation pool |
|---|---|---|---|---|---|
| finite sets | 2 | 0 / 0 | 0 | 0 / 0 | 0 |
| floor | 0 | 0 / 0 | 2 | 0 / 0 | 2 |
| complex numbers | 0 | 0 / 0 | 2 | 1 / 1 | 2 |
| lists | 2 | 1 / 1 | 4 | 0 / 0 | 8 |
| primes | 2 | 1 / 1 | 1 | 1 / 1 | 3 |
| divisibility and mod | 6 | 6 / 6 | 9 | 4 / 5 | 24 |
| real powers and logs | 3 | 2 / 2 | 2 | 0 / 0 | 10 |
| square roots | 3 | 2 / 2 | 5 | 3 / 3 | 12 |
| trigonometry | 1 | 1 / 1 | 3 | 0 / 1 | 0 |
| finite sums | 3 | 2 / 2 | 1 | 0 / 0 | 6 |
| factorial | 0 | 0 / 0 | 3 | 0 / 1 | 3 |
| real-integer casts | 6 | 2 / 2 | 10 | 2 / 5 | 17 |

## validationX problems the agent with automatic completion does not solve twice

Siblings are trainX problems of the same family that the agent with automatic completion (A0) solves.

| Problem | Solved of 2 by B0 / A0 | Families (solved trainX siblings; pool siblings) |
|---|---|---|
| `aime_1991_p6` | 0 / 0 | floor (0; 2); lists (1; 8); real-integer casts (2; 17) |
| `aime_1991_p9` | 0 / 1 | divisibility and mod (6; 24); trigonometry (1; 0); real-integer casts (2; 17) |
| `algebra_others_exirrpowirrrat` | 0 / 0 | real powers and logs (2; 10); real-integer casts (2; 17) |
| `amc12_2001_p21` | 0 / 1 | factorial (0; 3); real-integer casts (2; 17) |
| `amc12a_2019_p21` | 0 / 0 | complex numbers (0; 2); lists (1; 8); square roots (2; 12) |
| `amc12a_2020_p21` | 0 / 0 | lists (1; 8); divisibility and mod (6; 24); factorial (0; 3) |
| `imo_1969_p2` | 0 / 0 | trigonometry (1; 0); finite sums (2; 6); real-integer casts (2; 17) |
| `imo_1984_p6` | 0 / 0 | none of the listed families |
| `mathd_algebra_282` | 0 / 0 | floor (0; 2); real powers and logs (2; 10); square roots (2; 12); trigonometry (1; 0); real-integer casts (2; 17) |
| `mathd_numbertheory_303` | 0 / 0 | lists (1; 8); divisibility and mod (6; 24) |
| `mathd_numbertheory_37` | 0 / 0 | divisibility and mod (6; 24) |
| `mathd_numbertheory_43` | 0 / 0 | factorial (0; 3) |
| `mathd_numbertheory_530` | 0 / 0 | divisibility and mod (6; 24); real-integer casts (2; 17) |
