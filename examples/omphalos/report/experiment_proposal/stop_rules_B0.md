# Stop rules replayed on recorded attempts of the baseline agent (B0)

Attempts: 80 trainX, 80 validationX. Recorded: 61/80 at $1.811 on trainX, 49/80 at $1.863 on validationX.

Check against the audit's controller replays: 480 of 480 identical.

## Proofs against budget

| Rule | trainX | validationX |
|---|---|---|
| $0.01 | 38/80 at $0.562 | 37/80 at $0.592 |
| $0.015 | 44/80 at $0.764 | 40/80 at $0.791 |
| $0.02 | 50/80 at $0.934 | 45/80 at $0.988 |
| $0.03 | 57/80 at $1.228 | 48/80 at $1.285 |
| $0.04 | 58/80 at $1.408 | 48/80 at $1.449 |
| $0.05 | 59/80 at $1.538 | 48/80 at $1.571 |
| $0.075 | 61/80 at $1.740 | 49/80 at $1.746 |
| 4 requests | 24/80 at $0.212 | 25/80 at $0.210 |
| 6 requests | 29/80 at $0.327 | 28/80 at $0.337 |
| 8 requests | 32/80 at $0.447 | 33/80 at $0.456 |
| 12 requests | 43/80 at $0.688 | 34/80 at $0.682 |
| 16 requests | 49/80 at $0.915 | 45/80 at $0.912 |
| 24 requests | 57/80 at $1.419 | 49/80 at $1.396 |

## Rule selected on trainX, then read on validationX

Selection: cheapest rule of the family keeping at least 98% of the recorded trainX proofs.

| Family | Selected rule | trainX | Saved | validationX | Saved |
|---|---|---|---|---|---|
| allowance | $0.075 | 61/80 at $1.740 | 4.0% | 49/80 at $1.746 | 6.3% |
| requests | none qualifies |  |  |  |  |
| stall | samegoal k=5 | 61/80 at $1.585 | 12.5% | 49/80 at $1.678 | 9.9% |
| input | input > 100k tokens | 60/80 at $1.774 | 2.1% | 49/80 at $1.846 | 0.9% |
| repeat | same proof 3 times | 61/80 at $1.762 | 2.7% | 49/80 at $1.714 | 8.0% |
| give-up | admit 1 times | 61/80 at $1.754 | 3.1% | 49/80 at $1.794 | 3.7% |
| crash | prover crash 1 times | 60/80 at $1.789 | 1.2% | 49/80 at $1.626 | 12.7% |
| combined | input > 100k tokens or same proof 3 times or admit 1 times | 60/80 at $1.698 | 6.2% | 49/80 at $1.683 | 9.6% |
