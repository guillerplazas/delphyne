# Noise floor from recorded two-draw panels

Source: `report/ace_independent_audit/writing_brief_v2/cells.csv`; 19 panels of 40 problems, 760 pairs of draws. Paid runs at the original allowance only.

Configurations: B0: baseline agent. A0: agent with automatic completion. B1: baseline with an ACE book. B2: baseline with an ACE book learned from completions. A1: completion agent with an earlier book. A2: completion agent with the fixed-source book. O1: completion agent with the adaptive ACE book. P1: completion agent with the short book. R1: completion agent with the hand-corrected book. S1: completion agent with the Luna-authored book.

## Pooled noise of an unchanged configuration

| Quantity | Value | 90% interval |
|---|---|---|
| Solved variance per problem-draw | 0.04013 | [0.02814, 0.0529] |
| Same, from panel totals | 0.04145 |  |
| SD of proofs in one 40-problem draw | 1.267 |  |
| SD of cost per attempt ($) | 0.02002 | [0.01615, 0.02383] |
| Mean cost per attempt ($) | 0.02247 |  |
| 90% band, proofs of 80 (two arms) | ±4.17 | [3.49, 4.79] |
| 90% band, relative cost (two arms) | ±23.2% |  |

## The two draws of each recorded panel

| Stage | Arm | Proofs by draw | Cost by draw ($) | Problems that disagree | Cost gap |
|---|---|---|---|---|---|
| train | A0 | 31 / 32 | 0.979 / 0.736 | 3 | 28.3% |
| train | A1 | 33 / 34 | 0.821 / 0.815 | 3 | 0.7% |
| train | A2 | 32 / 29 | 0.720 / 0.989 | 5 | 31.5% |
| train | B0 | 31 / 30 | 0.904 / 0.907 | 5 | 0.3% |
| train | B1 | 34 / 31 | 1.012 / 0.862 | 3 | 16.0% |
| train | B2 | 33 / 33 | 0.946 / 0.866 | 2 | 8.8% |
| train | O1 | 32 / 32 | 0.779 / 0.713 | 2 | 8.9% |
| train | P1 | 29 / 30 | 0.983 / 0.762 | 7 | 25.3% |
| train | R1 | 32 / 34 | 0.706 / 0.875 | 4 | 21.4% |
| train | S1 | 32 / 31 | 0.824 / 0.879 | 3 | 6.5% |
| validation | A0 | 28 / 28 | 0.851 / 0.903 | 2 | 5.9% |
| validation | A1 | 29 / 28 | 1.122 / 0.878 | 1 | 24.4% |
| validation | A2 | 25 / 27 | 1.095 / 0.820 | 2 | 28.7% |
| validation | B0 | 25 / 24 | 0.908 / 0.955 | 3 | 5.1% |
| validation | B1 | 26 / 23 | 1.156 / 1.242 | 3 | 7.2% |
| validation | B2 | 25 / 27 | 1.012 / 0.790 | 4 | 24.7% |
| validation | O1 | 28 / 28 | 0.915 / 0.760 | 4 | 18.6% |
| validation | P1 | 27 / 23 | 0.811 / 0.894 | 4 | 9.7% |
| validation | S1 | 28 / 27 | 0.996 / 0.960 | 1 | 3.6% |

## Each configuration against the one it modifies

With 19 comparisons, about 1.9 are expected outside a 90% band by chance alone.

| Stage | Configuration | Compared with | Proofs | z | Outside | Cost change | z | Outside |
|---|---|---|---|---|---|---|---|---|
| validation | A0 | B0 | 56 vs 49 | 2.76 | yes | -5.8% | -0.41 | no |
| validation | O1 | A0 | 56 vs 56 | 0.0 | no | -4.5% | -0.32 | no |
| validation | A2 | A0 | 52 vs 56 | -1.58 | no | +9.1% | 0.65 | no |
| validation | A1 | A0 | 57 vs 56 | 0.39 | no | +14.0% | 1.0 | no |
| validation | P1 | A0 | 50 vs 56 | -2.37 | yes | -2.8% | -0.2 | no |
| validation | S1 | A0 | 55 vs 56 | -0.39 | no | +11.5% | 0.82 | no |
| validation | B1 | B0 | 49 vs 49 | 0.0 | no | +28.7% | 2.04 | yes |
| validation | B2 | B0 | 52 vs 49 | 1.18 | no | -3.2% | -0.23 | no |
| validation | B2 | B1 | 52 vs 49 | 1.18 | no | -24.8% | -1.76 | yes |
| train | A0 | B0 | 63 vs 61 | 0.79 | no | -5.3% | -0.38 | no |
| train | O1 | A0 | 64 vs 63 | 0.39 | no | -13.0% | -0.92 | no |
| train | A2 | A0 | 61 vs 63 | -0.79 | no | -0.3% | -0.02 | no |
| train | A1 | A0 | 67 vs 63 | 1.58 | no | -4.6% | -0.33 | no |
| train | S1 | A0 | 63 vs 63 | 0.0 | no | -0.7% | -0.05 | no |
| train | R1 | A0 | 66 vs 63 | 1.18 | no | -7.8% | -0.55 | no |
| train | P1 | A0 | 59 vs 63 | -1.58 | no | +1.8% | 0.13 | no |
| train | B1 | B0 | 65 vs 61 | 1.58 | no | +3.4% | 0.24 | no |
| train | B2 | B0 | 66 vs 61 | 1.97 | yes | +0.1% | 0.0 | no |
| train | B2 | B1 | 66 vs 65 | 0.39 | no | -3.2% | -0.23 | no |

## Two modifications at once, against the baseline

Automatic completion and the adaptive ACE book together. To be read beside the two single steps above, not credited to either.

| Stage | Configuration | Compared with | Proofs | z | Outside | Cost change | z | Outside |
|---|---|---|---|---|---|---|---|---|
| validation | O1 | B0 | 56 vs 49 | 2.76 | yes | -10.1% | -0.72 | no |
| train | O1 | B0 | 64 vs 61 | 1.18 | no | -17.6% | -1.25 | no |

## Minimum detectable difference between two arms

Two-sided alpha 0.1, power 0.8, sampling noise only.

| Problems | Draws | Attempts per arm | Coverage SD (points) | Coverage MDE (points) | Cost SD (%) | Cost MDE (%) |
|---|---|---|---|---|---|---|
| 40 | 2 | 80 | 3.17 | 7.9 | 14.1 | 35.0 |
| 40 | 4 | 160 | 2.24 | 5.6 | 10.0 | 24.8 |
| 40 | 8 | 320 | 1.58 | 3.9 | 7.0 | 17.5 |
| 80 | 2 | 160 | 2.24 | 5.6 | 10.0 | 24.8 |
| 80 | 4 | 320 | 1.58 | 3.9 | 7.0 | 17.5 |
| 80 | 8 | 640 | 1.12 | 2.8 | 5.0 | 12.4 |
| 128 | 2 | 256 | 1.77 | 4.4 | 7.9 | 19.6 |
| 128 | 4 | 512 | 1.25 | 3.1 | 5.6 | 13.8 |
| 128 | 8 | 1024 | 0.89 | 2.2 | 3.9 | 9.8 |
| 294 | 2 | 588 | 1.17 | 2.9 | 5.2 | 12.9 |
| 294 | 4 | 1176 | 0.83 | 2.1 | 3.7 | 9.1 |
| 294 | 8 | 2352 | 0.58 | 1.5 | 2.6 | 6.5 |
