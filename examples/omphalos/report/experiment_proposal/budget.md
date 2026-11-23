# Budget of the proposed experiments

Inference dollars at the audit tariff. A measured line is attempts times the recorded mean cost per attempt of that configuration (`writing_brief_v2/cells.csv`, original allowance). An estimate has no recorded run of that configuration yet. Every modification is run alone on the baseline (B0), with the same draws; F1 and X1 are the merges.

| Experiment | Item | Arithmetic | $ | Basis |
|---|---|---|---|---|
| M1 | Baseline, 8 more validationX and 4 more trainX draws | 320 x $0.0233 + 160 x $0.0226 | 11.07 | measured |
| C1 | Automatic completion alone, 4 validationX and 2 trainX draws | 160 x $0.0219 + 80 x $0.0214 | 5.22 | measured |
| F1 | Two Luna-written books, one learned on each agent | 2 x 40 x ($0.0209 solving + $0.0339 learning) | 4.38 | estimate |
| F1 | Book on the baseline and book with completion, 4 validationX and 2 trainX draws each | 240 x $0.0230 + 240 x $0.0217 | 10.71 | estimate |
| D1 | Ceiling notes on the 18 hard validationX problems, 4 draws | 72 attempts x $0.0443 | 3.19 | measured |
| D2 | Baseline with the short note, 4 validationX and 2 trainX draws | 240 attempts x $0.0230 | 5.51 | estimate |
| V1 | Rebuilt book: trainX plus adaptation pool (140 problems) | 140 x ($0.0209 + $0.0339) | 7.67 | estimate |
| V1 | Teacher proofs for about 42 failed training problems | 42 x $0.55 | 23.10 | estimate |
| V1 | Rebuilt book on the baseline, 4 validationX and 2 trainX draws | 240 attempts x $0.0230 | 5.51 | estimate |
| V1 | Three ablation books, learning and the same draws (optional) | 3 x (140 x $0.0339 + 240 x $0.0230) | 30.79 | estimate |
| H1 | History resets, plain drop and drop with notes, 4 validationX and 2 trainX draws each | 2 x 240 attempts x $0.0230 | 11.02 | estimate |
| L1 | 20 Researcher proposals, replay scoring | 20 x $0.62 | 12.40 | measured |
| L2 | Six harness fixes, 2 draws on trainX and validationX (optional) | 6 x 160 x $0.0230 | 22.04 | estimate |
| X1 | Merge of what saved money, 4 validationX draws | 160 attempts x $0.0219 | 3.51 | estimate |
| T1 | testX, 8 draws: baseline, completion alone, book alone, merge | 320 x 2 x ($0.0233 + $0.0219) | 28.94 | estimate |
| T1 | testX, 8 draws: two further kept modifications (optional) | 2 x 320 x $0.0233 | 14.90 | estimate |
| T1 | Extension: 254 never-exposed problems, 4 draws, baseline and two modifications (optional) | 4 x ($4.95 + 2 x $4.75) | 57.78 | estimate |

## Totals

| Experiment | Without optional ($) | With optional ($) |
|---|---|---|
| M1 | 11.07 | 11.07 |
| C1 | 5.22 | 5.22 |
| F1 | 15.10 | 15.10 |
| D1 | 3.19 | 3.19 |
| D2 | 5.51 | 5.51 |
| V1 | 36.28 | 67.07 |
| H1 | 11.02 | 11.02 |
| L1 | 12.40 | 12.40 |
| L2 | 0.00 | 22.04 |
| X1 | 3.51 | 3.51 |
| T1 | 28.94 | 101.62 |
| All | 132.25 | 257.76 |

D3 (family coverage) and the rule audit by hand cost nothing.
