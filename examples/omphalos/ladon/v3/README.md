# Ladon v3

Ladon searches for **changes to the solver's program** that make it
cheaper without losing proofs. A planner, an agent session, reads
recorded attempts, writes one change and hands it to code it cannot
edit. This is the third build (2026-11-25). Four probe batches have
run (`PROGRESS.md`, 2026-11-25 to 2026-12-01); no calibration, no
candidate.

- Rules that bind: [`../AGENTS.md`](../AGENTS.md).
- The planner's instructions: [`PROGRAM.md`](PROGRAM.md).
- What left Ladon so far: [`../KEPT.md`](../KEPT.md).
- The plan it serves: `docs/experiment_plan.md`, section 6, *L1*.

## What it changes, and what it does not

Ladon changes the **program**: when an attempt stops, what history is
sent, how a rejection is answered, which search runs. It never edits a
prompt template or a playbook; that is ACE's line. A text that a rule in
the program sends to the model belongs to the program.

## The path of one idea

| Step | What happens | Data | Cost |
|---|---|---|---|
| G0 | Guard, twin run, firing count; for a change that only cuts attempts, the exact replay | the baseline's records, fit_design | none |
| G1 | The screen: a live comparison with the baseline, or the exact replay for a cut | fit_screen | request quota |
| I1 | The idea **alone** against the baseline, by a script outside the search | check | request quota |
| I2 | The same on the two other free models (replication) and on the paid reference model (transfer) | check | quota; dollars for the transfer |
| I3 | A merge of Ladon's ideas, against the baseline and each part | check | quota |
| X1, T1 | The plan's merge with ACE, then the confirmation | plan | plan |

Every live comparison is read the same way (`verdict.py`): cost first,
at the reference tariff, with its interval; proofs beside it. The
outcome is one of *supported*, *promising*, *unclear*, *no effect
shown*, *harmful*. An idea inside the noise gets more runs by the looks
registered for it (2, 4, 8 draws per arm). Only *harmful* closes an
idea.

## What answers which earlier fault

| Fault in the September records | Here |
|---|---|
| Both earlier Ladons ran the completion agent | One baseline for every experiment: `experiments/fresh/models.py`, `candidate(<model>).job` |
| Screens of 8 to 16 problems; unchanged controls moved from 5 to 7 of 8 | 100-problem screen; the noise is measured first (`calibrate.py`) |
| Two candidates passed with their mechanism at zero firings | Firing count on recorded attempts; zero stops the candidate (`gate.py`) |
| A candidate's guidance never reached the model | Twin run on scripted conversations (`twin.py`) |
| Cost verdicts blocked by requests without usage | No login provider; a request without token counts is not priced (`tariff.py`) |
| The measuring rule moved during a study | Hashes of everything that measures (`guard.py`); rules registered as files before launch (`registry.py`) |
| Ideas judged once, inside the noise, and dropped | Registered looks; more runs before any discard (`verdict.py`) |
| Ladon's ideas never tested alone outside the loop | I1, in `experiments/fresh/l1_independent.py` |
| Nobody could list what Ladon produced | `ladon/KEPT.md`, generated from the log (`kept.py`) |
| No step curve | `python -m ladon.v3 curve` |

## The three free models

All runs go through the KIT gateway. The models hosted at KIT cost
nothing; what they spend is request quota.

- **GLM-5.3 Flash at reasoning effort low** is the workhorse since 30
  November: it carries the baseline records, every screen and every I1.
  On the probes it proved 25 of 40 problems, half of them after request
  8, with three quarters of its cost in attempts without a proof: the
  profile a cost idea can act on. Our quota of 1,000 requests a day
  gives it about 55 attempts a day.
- **DeepSeek V4 Flash** shares KIT's 2,000 requests a day with GLM. It
  proves 34 or 35 of the same 40, so it replicates the ideas that left
  Ladon (I2) and ranks nothing itself.
- **Mistral Small 4** has no stated rate limit but proved 6 of 40, each
  within 8 requests. It ran the first probes and judges nothing.
- **Luna** (`gpt-5.6-luna`), paid, is the transfer check.

Because a live screen of 400 attempts takes GLM a week, a candidate that
only cuts attempts is judged first by replay of the baseline records.

Because billed dollars are zero, cost is the tokens of an attempt priced
at Luna's KIT tariff, with the cache simulated from the conversation
(`tariff.py`). On the 109 requests Luna made through the gateway on 20
November the simulated cache gives $0.1211 and the provider's reported
cache $0.1235.

## Files

| File | Job |
|---|---|
| `panels.py`, `panels/` | The two halves of the Fit role; who may read what |
| `tariff.py` | The reference tariff and the simulated cache |
| `attempts.py` | A run's attempts; `trace`, the planner's only way to one |
| `verdict.py` | The judge: looks, outcomes, Holm |
| `calibrate.py` | The judge on unchanged arms: bands, detectable difference |
| `twin.py` | Baseline and variant on one scripted conversation |
| `gate.py` | Gate G0: firing count and exact replay |
| `registry.py` | Registrations and the cells of each look |
| `guard.py` | The freeze |
| `log.py`, `log.tsv` | Every reading, in order; the step curve |
| `kept.py` | Writes `ladon/KEPT.md` from the log |
| `ideas.tsv` | The ideas routed to Ladon, each with its old record |
| `candidates/` | One folder per variant the planner wrote |

Outside this folder: `experiments/fresh/programs.py` (what a variant
is), `experiments/fresh/solver.py` (`solve`, `fresh_policy`: what a
variant builds on), and the three campaign scripts
`experiments/fresh/l0_calibration.py`, `l1_search.py`,
`l1_independent.py`. Two worked variants, one of each kind:
`tests/ladon_v3_examples/`.

## Order of work

1. `l0_calibration`: platform check of the three models, baseline
   records, calibration, positive control. Its docstring is the
   registration.
2. `l1_search`: at most 12 candidates through G0 and 6 live screens.
3. `l1_independent`: I1 for every idea that left, then I2, then I3.

Each launch needs Guille's authorization. The first campaign is
supervised: the planner stops after every gate and reports.

## Not built

- A twin run on *recorded* attempts. The twin run uses scripted
  conversations; replaying a recorded baseline attempt through a variant
  needs the first records to be developed against.
- Problem families. The judge can group problems that are variants of
  one another into one unit, as `AGENTS.md` asks, but no grouping exists
  for the fresh panels, so each problem is its own unit.
- A picture of the step curve. `curve` prints the table.
- A planner cost. The planner is not billed through KIT; the curve
  counts candidates, not planner tokens.

## Checks

`make test` runs `tests/test_ladon_v3.py` and `python -m ladon.v3.panels
--check`. Neither calls a model or the prover.
