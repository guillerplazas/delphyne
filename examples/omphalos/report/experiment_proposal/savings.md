# Savings: every recorded configuration against the baseline

80 attempts per configuration and partition. The band is what two identical runs differ by in 90% of cases: ±4.17 proofs and ±23% of cost. A change marked "outside" exceeds it. Costs include failed attempts and exclude the cost of writing a playbook, which a later table gives. The p-values are the project's paired test: exact sign-flip over theorems, two-sided; below 0.10 counts as support.

Evidence: every row is a panel of paid runs of the independent audit at the \$0.10 allowance (19 panels, 1,520 attempts). Lower allowances and stop rules are exact replays of those runs.

B0: baseline agent. A0: agent with automatic completion. B1: baseline with an ACE book. B2: baseline with an ACE book learned from completions. A1: completion agent with an earlier book. A2: completion agent with the fixed-source book. O1: completion agent with the adaptive ACE book. P1: completion agent with the short book. S1: completion agent with the Luna-authored book. R1: completion agent with the hand-corrected book.

## validationX

| Configuration | Cost ($) | Against the baseline | p | Proofs | Against the baseline | p | Spent on failed attempts | Cost per proof ($) |
|---|---|---|---|---|---|---|---|---|
| B0 | 1.86 |  |  | 49 |  |  | 78% | 0.0380 |
| A0 | 1.75 | -5.8% | 0.695 | 56 | +7 (outside) | 0.031 | 66% | 0.0313 |
| B1 | 2.40 | +28.7% (outside) | 0.069 | 49 | +0 | 1.000 | 83% | 0.0489 |
| B2 | 1.80 | -3.2% | 0.840 | 52 | +3 | 0.375 | 73% | 0.0347 |
| A1 | 2.00 | +7.4% | 0.758 | 57 | +8 (outside) | 0.031 | 73% | 0.0351 |
| A2 | 1.91 | +2.8% | 0.900 | 52 | +3 | 0.500 | 81% | 0.0368 |
| O1 | 1.67 | -10.1% | 0.514 | 56 | +7 (outside) | 0.031 | 71% | 0.0299 |
| P1 | 1.71 | -8.5% | 0.488 | 50 | +1 | 1.000 | 78% | 0.0341 |
| S1 | 1.96 | +5.0% | 0.818 | 55 | +6 (outside) | 0.125 | 76% | 0.0356 |

## trainX

| Configuration | Cost ($) | Against the baseline | p | Proofs | Against the baseline | p | Spent on failed attempts | Cost per proof ($) |
|---|---|---|---|---|---|---|---|---|
| B0 | 1.81 |  |  | 61 |  |  | 60% | 0.0297 |
| A0 | 1.71 | -5.3% | 0.702 | 63 | +2 | 0.688 | 58% | 0.0272 |
| B1 | 1.87 (upper bound) | +3.4% | 0.852 | 65 | +4 | 0.289 | 64% | 0.0288 |
| B2 | 1.81 | +0.1% | 0.996 | 66 | +5 (outside) | 0.062 | 56% | 0.0275 |
| A1 | 1.64 | -9.7% | 0.423 | 67 | +6 (outside) | 0.148 | 46% | 0.0244 |
| A2 | 1.71 | -5.6% | 0.565 | 61 | +0 | 1.000 | 62% | 0.0280 |
| O1 | 1.49 | -17.6% | 0.105 | 64 | +3 | 0.562 | 57% | 0.0233 |
| P1 | 1.75 | -3.6% | 0.701 | 59 | -2 | 0.754 | 68% | 0.0296 |
| R1 | 1.58 | -12.7% | 0.299 | 66 | +5 (outside) | 0.273 | 47% | 0.0240 |
| S1 | 1.70 | -5.9% | 0.557 | 63 | +2 | 0.766 | 58% | 0.0270 |

## The same configurations at equal dollar allowances

By exact replay of the recorded attempts. B0: baseline agent. A0: agent with automatic completion. B2: baseline with an ACE book learned from completions. O1: completion agent with the adaptive ACE book. The October brief's headline (20.6% cheaper on validationX, 27.3% on trainX) is O1 at \$0.05 against B0 at \$0.10: the first column of changes. The second column holds the allowance equal on both sides.

| Partition | Allowance ($) | Configuration | Cost ($) | Proofs | Against B0 at $0.10 | Against B0 at the same allowance |
|---|---|---|---|---|---|---|
| validationX | 0.05 | B0 | 1.571 | 48 | -15.7%, -1 | +0.0%, +0 |
| validationX | 0.05 | A0 | 1.546 | 55 | -17.0%, +6 | -1.6%, +7 |
| validationX | 0.05 | B2 | 1.569 | 50 | -15.8%, +1 | -0.1%, +2 |
| validationX | 0.05 | O1 | 1.479 | 55 | -20.6%, +6 | -5.8%, +7 |
| validationX | 0.075 | B0 | 1.746 | 49 | -6.3%, +0 | +0.0%, +0 |
| validationX | 0.075 | A0 | 1.712 | 56 | -8.1%, +7 | -2.0%, +7 |
| validationX | 0.075 | B2 | 1.697 | 51 | -8.9%, +2 | -2.8%, +2 |
| validationX | 0.075 | O1 | 1.586 | 56 | -14.9%, +7 | -9.2%, +7 |
| validationX | 0.1 | B0 | 1.863 | 49 | +0.0%, +0 | +0.0%, +0 |
| validationX | 0.1 | A0 | 1.754 | 56 | -5.8%, +7 | -5.8%, +7 |
| validationX | 0.1 | B2 | 1.802 | 52 | -3.2%, +3 | -3.2%, +3 |
| validationX | 0.1 | O1 | 1.675 | 56 | -10.1%, +7 | -10.1%, +7 |
| trainX | 0.05 | B0 | 1.538 | 59 | -15.1%, -2 | +0.0%, +0 |
| trainX | 0.05 | A0 | 1.430 | 61 | -21.0%, +0 | -7.0%, +2 |
| trainX | 0.05 | B2 | 1.419 | 64 | -21.7%, +3 | -7.7%, +5 |
| trainX | 0.05 | O1 | 1.316 | 63 | -27.3%, +2 | -14.4%, +4 |
| trainX | 0.075 | B0 | 1.740 | 61 | -4.0%, +0 | +0.0%, +0 |
| trainX | 0.075 | A0 | 1.639 | 62 | -9.5%, +1 | -5.8%, +1 |
| trainX | 0.075 | B2 | 1.618 | 66 | -10.7%, +5 | -7.0%, +5 |
| trainX | 0.075 | O1 | 1.475 | 64 | -18.6%, +3 | -15.2%, +3 |
| trainX | 0.1 | B0 | 1.811 | 61 | +0.0%, +0 | +0.0%, +0 |
| trainX | 0.1 | A0 | 1.715 | 63 | -5.3%, +2 | -5.3%, +2 |
| trainX | 0.1 | B2 | 1.812 | 66 | +0.1%, +5 | +0.1%, +5 |
| trainX | 0.1 | O1 | 1.492 | 64 | -17.6%, +3 | -17.6%, +3 |

## What a playbook costs to write, and when it pays back

From the audit's amortization. The saving is per problem attempted, against the same agent without the book; a negative saving never pays back.

| Partition | Configuration | Compared with | Preparation ($) | Saving per problem ($) | Pays back after (problems) |
|---|---|---|---|---|---|
| validationX | A2 | A0 | 21.16 | -0.00200 | never |
| validationX | B1 | B0 | 27.58 | -0.00668 | never |
| validationX | B2 | B0 | 44.72 | +0.00076 | 59123 |
| validationX | O1 | A0 | 23.46 | +0.00100 | 23551 |
| validationX | P1 | A0 | 2.10 | +0.00061 | 3430 |
| validationX | S1 | A0 | 1.76 | -0.00252 | never |
| trainX | A2 | A0 | 21.16 | +0.00007 | 310111 |
| trainX | B1 | B0 | 27.58 | -0.00078 | never |
| trainX | B2 | B0 | 44.72 | -0.00002 | never |
| trainX | O1 | A0 | 23.46 | +0.00278 | 8440 |
| trainX | P1 | A0 | 2.10 | -0.00038 | never |
| trainX | R1 | A0 | 21.16 | +0.00166 | 12722 |
| trainX | S1 | A0 | 1.76 | +0.00014 | 12526 |

## Stop rules, by exact replay

Selected on trainX attempts, then read on validationX attempts. Replay has no sampling noise: the stopped attempt is a prefix of the recorded one.

| Agent | Rule | Saved on trainX | Saved on validationX | validationX proofs kept |
|---|---|---|---|---|
| B0 | input > 100k tokens or same proof 3 times or admit 1 times | 6.2% | 9.6% | 49 of 49 |
| A0 | input > 50k tokens or same proof 3 times or admit 1 times | 19.5% | 25.5% | 56 of 56 |
