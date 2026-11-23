# Stop rules replayed on recorded attempts of the agent with automatic completion (A0)

Attempts: 80 trainX, 80 validationX. Recorded: 63/80 at $1.715 on trainX, 56/80 at $1.754 on validationX.

Check against the audit's controller replays: 480 of 480 identical.

## Proofs against budget

| Rule | trainX | validationX |
|---|---|---|
| $0.01 | 44/80 at $0.535 | 40/80 at $0.547 |
| $0.015 | 51/80 at $0.723 | 45/80 at $0.752 |
| $0.02 | 53/80 at $0.866 | 47/80 at $0.922 |
| $0.03 | 57/80 at $1.102 | 50/80 at $1.248 |
| $0.04 | 61/80 at $1.284 | 52/80 at $1.429 |
| $0.05 | 61/80 at $1.430 | 55/80 at $1.546 |
| $0.075 | 62/80 at $1.639 | 56/80 at $1.712 |
| 4 requests | 23/80 at $0.217 | 23/80 at $0.222 |
| 6 requests | 33/80 at $0.330 | 30/80 at $0.334 |
| 8 requests | 40/80 at $0.436 | 37/80 at $0.455 |
| 12 requests | 44/80 at $0.632 | 44/80 at $0.747 |
| 16 requests | 54/80 at $0.874 | 49/80 at $1.055 |
| 24 requests | 62/80 at $1.338 | 53/80 at $1.439 |

## Rule selected on trainX, then read on validationX

Selection: cheapest rule of the family keeping at least 98% of the recorded trainX proofs.

| Family | Selected rule | trainX | Saved | validationX | Saved |
|---|---|---|---|---|---|
| allowance | $0.075 | 62/80 at $1.639 | 4.4% | 56/80 at $1.712 | 2.4% |
| requests | 24 requests | 62/80 at $1.338 | 22.0% | 53/80 at $1.439 | 18.0% |
| stall | noadvance k=5 | 62/80 at $1.440 | 16.0% | 52/80 at $1.432 | 18.4% |
| input | input > 50k tokens | 62/80 at $1.445 | 15.7% | 56/80 at $1.433 | 18.3% |
| repeat | same proof 3 times | 63/80 at $1.662 | 3.1% | 56/80 at $1.596 | 9.0% |
| give-up | admit 1 times | 63/80 at $1.672 | 2.5% | 56/80 at $1.606 | 8.5% |
| crash | prover crash 1 times | 63/80 at $1.670 | 2.6% | 54/80 at $1.411 | 19.6% |
| combined | input > 50k tokens or same proof 3 times or admit 1 times | 62/80 at $1.380 | 19.5% | 56/80 at $1.306 | 25.5% |
