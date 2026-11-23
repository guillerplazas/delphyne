# Facts read from the recorded conversations

Source: `report/ace_independent_audit/writing_brief_v2/cells.csv`, paid runs at the original allowance; 80 attempts per configuration and stage (40 problems, two draws). B0: baseline agent. A0: agent with automatic completion. B1: baseline with an ACE book. B2: baseline with an ACE book learned from completions. O1: completion agent with the adaptive ACE book.

Missing tactics counted: `norm_num`, `omega`, `linarith`, `nlinarith`, `positivity`, `interval_cases`, `native_decide`, `by_contra`, `ring_nf`, `norm_cast`, `field_simp`, `simp`, `aesop`.

## validationX

| Quantity | B0 | A0 | B1 | B2 | O1 |
|---|---|---|---|---|---|
| Proofs | 49 | 56 | 49 | 52 | 56 |
| Proofs finished by the checker | 0 | 12 | 0 | 0 | 12 |
| Proofs the model wrote after a hint | 0 | 19 | 0 | 0 | 9 |
| Requests per solved attempt | 7.59 | 8.05 | 7.8 | 6.69 | 6.73 |
| Requests per failed attempt | 31.45 | 30.08 | 29.9 | 30.5 | 31.17 |
| Cost per solved attempt (thousandths of $) | 8.33 | 10.58 | 8.35 | 9.25 | 8.7 |
| Cost per failed attempt (thousandths of $) | 46.92 | 48.41 | 64.14 | 47.18 | 49.49 |
| Share of requests that are tool rounds | 0.331 | 0.351 | 0.324 | 0.323 | 0.34 |
| Share of proposals repeating the previous one | 0.233 | 0.204 | 0.253 | 0.304 | 0.241 |
| Same share, failed attempts only | 0.3 | 0.301 | 0.32 | 0.394 | 0.336 |
| Proofs sent with a tool call, never checked | 79 | 55 | 39 | 41 | 49 |
| Checks that crashed the prover | 39 | 43 | 66 | 59 | 47 |
| Attempts that submit `admit` | 9 | 6 | 14 | 10 | 8 |
| Attempts using a missing tactic | 37 | 40 | 22 | 17 | 14 |
| First proposals using a missing tactic | 27 | 30 | 13 | 10 | 5 |
| First proposals accepted | 15 | 20 | 16 | 16 | 24 |
| Attempts with a request above 50k input tokens | 9 | 9 | 18 | 11 | 9 |

Proofs found within a number of requests, per draw of 40:

| Configuration | Draw | 2 | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|---|
| B0 | 0 | 7 | 12 | 17 | 22 | 25 |
| B0 | 1 | 6 | 13 | 16 | 23 | 24 |
| A0 | 0 | 7 | 13 | 18 | 26 | 28 |
| A0 | 1 | 7 | 10 | 19 | 23 | 28 |
| B1 | 0 | 8 | 10 | 18 | 20 | 26 |
| B1 | 1 | 6 | 10 | 17 | 21 | 23 |
| B2 | 0 | 8 | 11 | 19 | 24 | 25 |
| B2 | 1 | 7 | 13 | 19 | 24 | 27 |
| O1 | 0 | 11 | 13 | 19 | 26 | 28 |
| O1 | 1 | 10 | 13 | 20 | 26 | 28 |

Tactics with which the checker finished proofs (proofs in which it used the tactic on at least one goal):

| Tactic | B0 | A0 | B1 | B2 | O1 |
|---|---|---|---|---|---|
| `lra.` | 0 | 3 | 0 | 0 | 3 |
| `nra.` | 0 | 3 | 0 | 0 | 3 |
| `reflexivity.` | 0 | 3 | 0 | 0 | 3 |
| `congruence.` | 0 | 1 | 0 | 0 | 2 |
| `lia.` | 0 | 1 | 0 | 0 | 1 |
| `field_simplify_eq; nra.` | 0 | 1 | 0 | 0 | 0 |
| `nia.` | 0 | 1 | 0 | 0 | 0 |

Median input tokens of the n-th request (attempts that reach it in parentheses):

| Configuration | 1 | 2 | 4 | 8 | 16 | 24 | 32 |
|---|---|---|---|---|---|---|---|
| B0 | 3640 (80) | 4140 (71) | 5930 (62) | 9564 (50) | 17159 (37) | 23579 (31) | 30529 (27) |
| A0 | 3778 (80) | 4756 (67) | 6246 (61) | 10024 (47) | 18044 (31) | 25363 (25) | 37959 (21) |
| B1 | 8140 (80) | 8595 (70) | 10275 (62) | 14037 (45) | 22237 (39) | 33000 (32) | 35442 (25) |
| B2 | 8900 (80) | 9434 (69) | 11134 (59) | 14723 (45) | 20722 (32) | 27699 (26) | 37064 (26) |
| O1 | 8584 (80) | 9221 (63) | 11175 (54) | 14576 (47) | 20782 (28) | 31408 (26) | 40149 (22) |

Where a reset would fire (from request 8, at a given size of the request):

| Configuration | Input tokens | Failed attempts | Solved attempts | Median request | Share of spend after it |
|---|---|---|---|---|---|
| B0 | 10000 | 31 | 16 | 9 | 0.748 |
| B0 | 15000 | 31 | 11 | 13 | 0.634 |
| B0 | 20000 | 29 | 9 | 19 | 0.51 |
| B0 | 30000 | 19 | 2 | 22 | 0.322 |
| A0 | 10000 | 24 | 19 | 8 | 0.749 |
| A0 | 15000 | 24 | 15 | 13 | 0.649 |
| A0 | 20000 | 23 | 10 | 17 | 0.546 |
| A0 | 30000 | 16 | 6 | 22 | 0.376 |
| B1 | 10000 | 31 | 14 | 8 | 0.829 |
| B1 | 15000 | 31 | 12 | 10 | 0.79 |
| B1 | 20000 | 31 | 10 | 14 | 0.697 |
| B1 | 30000 | 23 | 4 | 19 | 0.497 |
| B2 | 10000 | 28 | 17 | 8 | 0.766 |
| B2 | 15000 | 28 | 12 | 8 | 0.726 |
| B2 | 20000 | 27 | 10 | 14 | 0.626 |
| B2 | 30000 | 21 | 3 | 22 | 0.416 |
| O1 | 10000 | 24 | 23 | 8 | 0.759 |
| O1 | 15000 | 24 | 16 | 8 | 0.719 |
| O1 | 20000 | 24 | 9 | 15 | 0.615 |
| O1 | 30000 | 19 | 6 | 22 | 0.42 |

## trainX

| Quantity | B0 | A0 | B1 | B2 | O1 |
|---|---|---|---|---|---|
| Proofs | 61 | 63 | 65 | 66 | 64 |
| Proofs finished by the checker | 0 | 20 | 0 | 0 | 14 |
| Proofs the model wrote after a hint | 0 | 14 | 0 | 0 | 16 |
| Requests per solved attempt | 9.44 | 8.22 | 7.98 | 8.32 | 6.8 |
| Requests per failed attempt | 31.42 | 31.47 | 30.0 | 30.43 | 31.0 |
| Cost per solved attempt (thousandths of $) | 11.8 | 11.36 | 10.52 | 12.05 | 9.9 |
| Cost per failed attempt (thousandths of $) | 57.43 | 58.79 | 64.49 | 72.64 | 53.66 |
| Share of requests that are tool rounds | 0.329 | 0.326 | 0.353 | 0.309 | 0.304 |
| Share of proposals repeating the previous one | 0.134 | 0.151 | 0.166 | 0.178 | 0.163 |
| Same share, failed attempts only | 0.211 | 0.235 | 0.288 | 0.327 | 0.262 |
| Proofs sent with a tool call, never checked | 58 | 47 | 22 | 34 | 31 |
| Checks that crashed the prover | 1 | 1 | 1 | 1 | 2 |
| Attempts that submit `admit` | 5 | 4 | 8 | 6 | 6 |
| Attempts using a missing tactic | 36 | 31 | 22 | 23 | 21 |
| First proposals using a missing tactic | 23 | 27 | 15 | 18 | 14 |
| First proposals accepted | 13 | 18 | 16 | 15 | 24 |
| Attempts with a request above 50k input tokens | 10 | 9 | 10 | 11 | 9 |

Proofs found within a number of requests, per draw of 40:

| Configuration | Draw | 2 | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|---|
| B0 | 0 | 8 | 11 | 15 | 24 | 31 |
| B0 | 1 | 7 | 13 | 17 | 25 | 30 |
| A0 | 0 | 8 | 11 | 21 | 26 | 31 |
| A0 | 1 | 8 | 12 | 19 | 28 | 32 |
| B1 | 0 | 8 | 13 | 22 | 29 | 34 |
| B1 | 1 | 8 | 14 | 22 | 27 | 31 |
| B2 | 0 | 11 | 16 | 21 | 29 | 33 |
| B2 | 1 | 9 | 14 | 19 | 27 | 33 |
| O1 | 0 | 13 | 18 | 23 | 28 | 32 |
| O1 | 1 | 11 | 17 | 21 | 29 | 32 |

Tactics with which the checker finished proofs (proofs in which it used the tactic on at least one goal):

| Tactic | B0 | A0 | B1 | B2 | O1 |
|---|---|---|---|---|---|
| `reflexivity.` | 0 | 9 | 0 | 0 | 9 |
| `easy.` | 0 | 3 | 0 | 0 | 4 |
| `lra.` | 0 | 3 | 0 | 0 | 4 |
| `lia.` | 0 | 6 | 0 | 0 | 0 |
| `nra.` | 0 | 2 | 0 | 0 | 2 |
| `field_simplify_eq; nra.` | 0 | 1 | 0 | 0 | 1 |
| `nia.` | 0 | 2 | 0 | 0 | 0 |
| `assumption.` | 0 | 1 | 0 | 0 | 0 |

Median input tokens of the n-th request (attempts that reach it in parentheses):

| Configuration | 1 | 2 | 4 | 8 | 16 | 24 | 32 |
|---|---|---|---|---|---|---|---|
| B0 | 3572 (80) | 4030 (73) | 5762 (60) | 9682 (49) | 19888 (33) | 30360 (24) | 46582 (16) |
| A0 | 3710 (80) | 4500 (69) | 6156 (60) | 10267 (43) | 20550 (28) | 32068 (18) | 47646 (16) |
| B1 | 8072 (80) | 8659 (68) | 9687 (57) | 13544 (38) | 22416 (26) | 33985 (15) | 41805 (11) |
| B2 | 8832 (80) | 9216 (68) | 11114 (55) | 15332 (41) | 25524 (25) | 42778 (17) | 33916 (11) |
| O1 | 8516 (80) | 8908 (61) | 10431 (49) | 14336 (39) | 24604 (26) | 33676 (16) | 45266 (15) |

Where a reset would fire (from request 8, at a given size of the request):

| Configuration | Input tokens | Failed attempts | Solved attempts | Median request | Share of spend after it |
|---|---|---|---|---|---|
| B0 | 10000 | 19 | 29 | 9 | 0.754 |
| B0 | 15000 | 19 | 23 | 12 | 0.639 |
| B0 | 20000 | 17 | 17 | 16 | 0.531 |
| B0 | 30000 | 16 | 4 | 23 | 0.342 |
| A0 | 10000 | 17 | 23 | 8 | 0.752 |
| A0 | 15000 | 17 | 18 | 12 | 0.662 |
| A0 | 20000 | 17 | 13 | 15 | 0.566 |
| A0 | 30000 | 14 | 8 | 18 | 0.412 |
| B1 | 10000 | 15 | 23 | 8 | 0.765 |
| B1 | 15000 | 15 | 22 | 10 | 0.71 |
| B1 | 20000 | 15 | 15 | 14 | 0.611 |
| B1 | 30000 | 12 | 8 | 18 | 0.434 |
| B2 | 10000 | 14 | 27 | 8 | 0.773 |
| B2 | 15000 | 14 | 24 | 8 | 0.74 |
| B2 | 20000 | 14 | 19 | 12 | 0.649 |
| B2 | 30000 | 13 | 10 | 17 | 0.485 |
| O1 | 10000 | 16 | 23 | 8 | 0.757 |
| O1 | 15000 | 16 | 20 | 9 | 0.708 |
| O1 | 20000 | 16 | 18 | 12 | 0.602 |
| O1 | 30000 | 13 | 10 | 17 | 0.36 |

## Requests on problems that a configuration and its parent both solve in every draw

| Configuration | Parent | Stage | Problems | Fewer requests | More | Equal | Requests | Requests of the parent |
|---|---|---|---|---|---|---|---|---|
| A0 | B0 | validationX | 23 | 10 | 5 | 8 | 270 | 319 |
| A0 | B0 | trainX | 26 | 15 | 7 | 4 | 326 | 431 |
| B1 | B0 | validationX | 22 | 9 | 9 | 4 | 278 | 291 |
| B1 | B0 | trainX | 27 | 16 | 6 | 5 | 315 | 457 |
| B2 | B0 | validationX | 22 | 11 | 3 | 8 | 239 | 291 |
| B2 | B0 | trainX | 28 | 14 | 10 | 4 | 379 | 490 |
| O1 | A0 | validationX | 25 | 12 | 8 | 5 | 289 | 326 |
| O1 | A0 | trainX | 30 | 19 | 5 | 6 | 372 | 460 |
