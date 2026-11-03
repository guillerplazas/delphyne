# Four Ladon follow-up runs — 2026-09-28

All four authorized opportunities are closed. Each passed six qualification
proofs and six exact unpaid replays. None completed its training panel, so
there is no candidate cost/coverage verdict or validation result.

## Outcomes and consumption

| Run | Terminal outcome | Benchmark attempts / registered | Requests | New normalized cost |
|---|---|---:|---:|---:|
| [1](run-1/aef8bb72955c0130/summary.md) | Host gate falsely rejected an unreachable successful-feedback history | 6 / 6 | 12 | $0.40853064 |
| [2](run-2/da0e4cc5881a574d/summary.md) | First training control timed out after a late inference admission; final usage unavailable | 7 / 78 | 37 | At least $0.45585272; one unknown receipt |
| [3](run-3/2b641e901c93de31/summary.md) | Quota-read RPC stalled before another inference admission | 7 / 78 | 13 | $0.41693052 |
| [4](run-4/c34260696d740738/summary.md) | One control completed unsolved; candidate #64 stopped after both bounded readiness checks timed out | 8 / 78 | 58 | $0.48159892 |

**New recorded usage: $1.76291280 plus one unresolved receipt.** Of 120
admitted requests, 119 have known usage. Research accounts for $1.54173600
across four fresh #79 requests; the 116 solver requests have a recorded
lower bound of $0.22117680. API charges are $0. These figures normalize
subscription token usage to the frozen API tariff; they are not cash bills.
Historical #64 preparation is $0.40988, counted once and kept separate.

The authorization allowed at most 952 benchmark attempts and four fresh
research requests. Actual benchmark attempts were **28**: 24 qualification
and four training. Of 240 registered cells, 25 completed, two are censored,
one has unknown usage, and 212 were not started. The sole completed training
cell exhausted its 32 decisions without a proof. No #79 benchmark cell ran.
Conditional validation was never registered. Failed opportunities were not
replaced, and no fifth run or API fallback was launched.

## Repairs and remaining issue

1. **Reachable feedback gate.** Run 1's candidate correctly used
   `FeedbackMessage` labels. Successful verification returns the proof
   before another query, making the rejected synthetic history unreachable.
   Preserve the original rejection; the separate post-stop audit passes.
   Runs 2–4 use the corrected gate, including failure-then-parse persistence.
2. **Time admission.** Run 2 admitted a decision with about five seconds
   left. A 60-second reserve is registered for runs 3–4, checked before and
   after startup. Expected time exhaustion can finish unsolved only when
   every admitted receipt is known. Provider timeouts and administrative
   interruptions remain incomplete. This reserve is a heuristic, and full
   replay of time-budget termination remains unsupported.
3. **Bounded readiness.** Run 4 limits each initialization/readiness attempt
   to 30 seconds and permits one retry only before inference admission.
   This recovered two earlier quota-read stalls. A later pair exhausted
   both attempts and stopped safely. No admitted inference was retried.

The recurrent `account/rateLimits/read` stall remains unresolved. Run 4's
post-stop observation reported 3% weekly usage with ordinary usage allowed;
the evidence does not establish quota exhaustion. The endpoint and its
update notification are documented in the
[OpenAI app-server protocol](https://learn.chatgpt.com/docs/app-server).
The next investigation is local hint #152: bounded read-only diagnosis of
the RPC/process lifecycle. Persistent server reuse is an untested hypothesis.
Existing quota checks must stay enforced. Further inference needs a new
run decision; none of these closed trials can be resumed or replaced.

## What this supports in the thesis

Use the [evaluation protocol](../../../docs/ladon_v2_experiments.md) to
report three separate layers:

- **Engineering validity:** 24/24 qualification proofs and replays; 0/4
  complete studies; 119/120 known receipts; explicit gate, time-admission
  and readiness failures. These are descriptive counts from four evolving
  development episodes on repeated tasks, not independent reliability trials.
- **Research productivity:** 4/4 fresh proposals retained; 3/4 passed the
  originally registered gates. The remaining rejection was adjudicated as
  a host false positive, with its original outcome preserved. The shared
  #64 candidate is reused preparation. Zero proposals reached validation.
- **Solver effect:** unavailable. Three incomplete training panels cannot
  estimate paired cost savings, coverage, cost per solve or significance.
  There is no basis for promotion or a generalization claim. testX and the
  protected challenge remained closed.

The cohort provides evidence about failure handling and accounting. A
complete matched panel is still required to measure optimization effects.
Source changes between runs are explicit protocol amendments; results must
not be pooled as four independent experiments with an unchanged controller.

## Reproduce and inspect

Both harnesses use the same read-only command:

```sh
python -m tools.reports.ladon_cohort followup-20260928 \
  --output report/ladon_v2/followup-20260928
```

- [Cohort summary](6739937d8b28bf88/cohort.md),
  [JSON](6739937d8b28bf88/cohort.json),
  [run table](6739937d8b28bf88/runs.csv).
- Consumption figure: [PDF](6739937d8b28bf88/consumption.pdf),
  [SVG](6739937d8b28bf88/consumption.svg),
  [PNG](6739937d8b28bf88/consumption.png). Run 2 explicitly marks unknown usage.
- [Authorization and amendments](../../../experiments/campaigns/ladon_v2/followup-20260928/authorization.json).
  Every run retains a stop record, native events, journal/export, source
  snapshots, candidate patches, diagnostics and a SHA-256 archive manifest.

Verification: 52 focused tests and 28 permitted legacy tests passed, as did
Ruff, pinned Pyright on the changed surface, and shared harness invariants.
The installed Pyright 1.1.409 passes the complete Omphalos scope. Root
`make pyright` with 1.1.406 still stops on 17 existing `why3py.simple`
diagnostics outside Omphalos. Closed-dataset aggregate targets were excluded.
No candidate was promoted. Implementation and evidence remain staged and
uncommitted after the earlier Guille checkpoint `8349f949`.
