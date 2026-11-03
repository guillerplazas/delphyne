# Original Ladon study: R4 continuation

R4 resumed the remaining registered training work on September 29, 2026,
after the approved solver-accounting amendment. At launch it carried
**53 complete training cells, 39 certified proofs, one censored cell and
186 unstarted cells**. All eight research slots were already consumed.
No finished or failed opportunity is repeated.

The terminal closure did not lose results: R3 had already stopped on an
interrupted solver turn with no final usage. R3 remains sealed. R4 carries
its 909 admissions once, including both unknown receipts; $6.68525068 was
the known normalized lower bound before any new R4 inference.

## Running and checking progress

The detached tmux session is `ladon-research-20260929-r4`. Its script is
[run.sh](run.sh). A terminal closure does not stop this session. Both agent
harnesses can check the actual driver and journal with:

```bash
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
source ~/.config/omphalos/env.sh
python -m tools.reports.ladon_live research-continuation-20260929-r4 \
  --session ladon-research-20260929-r4
```

The [launch status](launch-status.json) is a historical snapshot; use the
command for current progress. `live.log` records completed cells. The driver
exports its final or stopped accounting to `summary.json` and `exports/`.
Do not launch a second driver or change frozen source while it is running.

The first resumed cell completed unsolved at the normal time-admission
boundary: 29 requests, all authoritative receipts, $0.09462740 normalized
cost and 574.31 seconds. All 29 native settlements identify output-control-2.
The driver advanced to the next registered control cell. See
[first-resumed-cell.json](first-resumed-cell.json) and the historical
[resumed status](resumed-status.json).

A separate **read-only** postprocessor runs in tmux
`ladon-report-20260929-r4`; [finish-report.sh](finish-report.sh) waits for the
study's terminal artifact and exports `development-summary.json` plus
`development-exports/`. It performs no inference. This exporter handles
incomplete validation comparisons, which the frozen legacy plot exporter
assumes are complete. Full summaries and every registered cell survive;
missing values remain unavailable, including in CSV. Two reporting
regression tests and scoped type checks pass. The independent command is:

```bash
python -m tools.reports.ladon_development_report research-continuation-20260929-r4 \
  --output report/ladon_v2/research-continuation-20260929-r4/development-exports
```

## What changed and how it was checked

- Output-control-2 interrupts short repeated output patterns. Its saved
  audit flagged none of 903 completed native responses and detected the
  observed failed response earlier. This does not establish restored usage
  accounting or a randomized effect on performance.
- A confirmed native interruption can permanently censor its cell while
  preserving missing cost. The gate requires an acknowledged interruption,
  matching identities, a terminal interrupted status, consistent native
  evidence and hashed artifacts. Other failures still stop for inspection.
- No admission, cell or proposal allowance is replenished. Missing costs
  remain unavailable. Incomplete paired panels cannot qualify a candidate.
- The original tariff date, runtime, candidate edits and cell order carry
  forward unchanged. Validation remains conditional on the original gates.

[Verification](verification.json): 253 permitted tests and 28 legacy checks
passed; four protected-data checks were excluded. Scoped Pyright 1.1.406,
Ruff and instruction-file checks pass. Root Pyright retains 17 pre-existing
Why3 errors outside Omphalos.

The [full transfer rehearsal](offline-continuation.json) ran with provider
entry points disabled. It passed all nine candidate gates, preserved 909
requests and 74 attempts, retained both unknown receipts, and reused all
120 offline timing measurements. The parent archive stayed unchanged.

Protocol: [solver accounting amendment](../../../docs/ladon_solver_accounting_amendment.md).
Thesis methods: [evaluation design](../../../docs/ladon_thesis_evaluation.md).
No default implementation is promoted; testX and protected challenge data
remain closed. Subscription usage is normalized cost, with zero API charges.
