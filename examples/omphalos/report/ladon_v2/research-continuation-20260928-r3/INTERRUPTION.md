# Training interruption and repair

R3 stopped on September 29, 2026, at 01:45 CEST. No inference job remains
running. Training has 53 completed cells, 39 kernel-certified proofs, one
attempt with unknown usage and 186 unstarted cells out of 240 registered.
Validation is unstarted. All 53 completed training cells replay exactly
with provider dispatch forbidden; qualification already has twelve replays.

The logical study has 909 admissions: 907 known receipts and two unknown.
Known normalized usage is **$6.68525068**, a lower bound. The earlier approved
unknown researcher receipt is one of these two; the new missing receipt is
from a solver. API cash charges remain zero. Earlier separate diagnostic
usage is not included in this logical-study total. Never add the inherited
R2 ledger again.

## What failed

The cell was `h146_p1`, `mathd_numbertheory_629`, replicate 0. Its first
25 requests completed with known usage. Request 26 began a proof proposal,
then generated a run of repeated closing braces while still inside the
unfinished JSON content string. The final action was never decoded or
delivered to the strategy. The immediate failure was generation and receipt
settlement; no exception from the candidate's proof-fence parser caused it.
This observation does not establish the model's internal cause or isolate a
causal effect of the candidate.

Those 25 settled decisions comprised twelve proof-content responses, twelve
`SearchRocq` calls and one `ReadSkill` call, costing $0.07881440. The failed
request's input had 67,163 canonical characters and no 512-character short
periodic run; its longest closing-brace pattern was two characters. The
long repetition was introduced in the generated response. This trajectory
had already attempted proofs repeatedly, unlike the earlier search-only
AMC trajectory. See the [full action audit](failure-trajectory.json).

The first 25 saved responses also replay exactly through 126 worker events
and reproduce the exact input to the failed 26th request, with dispatch
forbidden and the journal unchanged. This rules out a replay/input mismatch
at that boundary; it does not generate a replacement response.

| Event | Observation |
|---|---:|
| Readiness | Passed first try in 1.086 s; quota permitted at 18% |
| Time remaining at request admission | 66.867 s |
| Native text deltas | 2,103 |
| Captured visible output | 4,901 characters; 1,673 closing braces |
| Longest contiguous closing-brace pattern | 3,338 characters |
| Largest gap between text deltas | 0.421 s |
| Work deadline interruption | 66.816 s after output-controller start |
| Additional settlement | 60 s |
| Usage notifications | Zero |

The 60-second admission reserve was respected. It is a heuristic, not a
completion guarantee. The request was interrupted at the cell's 600-second
work boundary, before its separate 120-second generation limit. Increasing
the reserve would decline this particular request but would also reduce
available search opportunities; it would not fix cancellation accounting or
guarantee that a future loop completes.

There was one interrupt RPC, its acknowledgement and a matching
`turn/completed` with status `interrupted`. The provider was then silent
through settlement. The two discarded events were agent-text deltas: the
control lane containing usage and terminal events remained separate. An
offline regression verifies that text disposal cannot discard either usage
or a terminal notification. There was no recorded control-buffer error.

Recovery found no persisted thread or turn and no usage record among the
30 matching local log rows. A bounded, read-only `thread/read` returned
`thread not loaded` in 0.026 s. It issued no inference. None of this supplies
the missing input, cache or output token counts. Visible characters and
quota percentages cannot substitute for a receipt.

The pinned client's locally generated schema has no explicit turn output
token cap or final-usage flag for cancellation; see the earlier
[schema audit](../output-control-assessment-20260928/schema-observations.json).
Official documentation describes interruption and usage notifications but
does not promise a final usage receipt on interruption. Its stored-thread
read operation is read-only. The current documentation is supporting context;
the pinned schema and this run's events establish the observed limitation.
[OpenAI App Server documentation](https://learn.chatgpt.com/docs/app-server).

## Implemented containment repair

`output-control-2` adds a bounded detector for 512 consecutive characters
forming a repeated pattern of one to eight characters. It handles split
deltas, separates items and does not count a completed snapshot as newly
streamed text. It retains the byte, time and backslash guards. A registration
must explicitly select version 2; historical registrations default to
version 1. The R3 sources and generated candidates remain unchanged.

Replaying the saved corpus finds the new trigger at 41.314 seconds from
turn start, about 25.45 seconds before the recorded interrupted terminal.
It flags **zero of 903 completed responses** in the same corpus. Two
interrupted responses and one pre-admission event stream are counted
separately. This is retrospective containment evidence on observed traces,
not a measured future false-positive rate, provider-cost saving or proof
that cancellation will supply usage.

![Observed output and retrospective trigger](interruption-figure/timeline.png)

Standalone [PDF](interruption-figure/timeline.pdf),
[SVG](interruption-figure/timeline.svg) and
[CSV](interruption-figure/timeline.csv) retain the source hashes in the
[figure manifest](interruption-figure/manifest.json). The dashed line is
an offline trigger; the blue curve remains the original measured stream.

The state-machine tests confirm one interrupt, bounded settlement, unknown
usage remaining unknown, and late successful completion charged without
delivering an action after a stop. Ordinary completed traces and all prior
version-1 behavior are retained. **The patch does not repair the missing
receipt or qualify the current client for complete cancellation accounting.**

The permitted suite passes 226 tests plus 28 legacy checks; four checks
that access closed data remain excluded. Scoped Pyright 1.1.406, Ruff and
the dual-harness instruction/memory checks pass. Root Pyright retains the
previously reported 17 Why3 errors outside this work's scope.

## Consequence for the original study

The approved [accounting amendment](../../../docs/ladon_research_accounting_amendment.md)
allowed one identified unknown research cost and explicitly retained complete
solver receipts. Its paragraph 6 says: “Another unknown receipt stops
expansion for reconciliation.” That rule now applies. None of the ten arms
has a complete registered training panel, so no keep/discard economics
verdict or finalist is available. The 39 proofs are partial execution
evidence, not the final coverage denominator for the planned comparison.

The concrete bounded continuation option is documented in
[the proposed solver accounting amendment](../../../docs/ladon_solver_accounting_amendment.md).
It needs Guille's decision because retaining missing solver costs changes
which economic conclusions the study can support. Additional operator
session time cannot supply absent provider measurements. No new request,
replacement cell, candidate repair or default promotion has been issued.

## Reproducible evidence

- [Cell, request, timing and accounting audit](interruption-audit.json).
- [Local receipt lookup](receipt-recovery-local.json) and
  [read-only RPC lookup](receipt-recovery-rpc.json).
- [53 exact training replays](completed-training-replays.json).
- [Exact replay up to the failed request](failure-prefix-replay.json).
- [Guard corpus and source hashes](periodic-guard-corpus.json).
- [Final mechanism audit of the 53 completed cells](mechanism-exposure-final53.json).
- [Guard tests](periodic-guard-tests.log),
  [permitted suite](periodic-guard-suite.log) and
  [pinned scoped Pyright](periodic-guard-pyright.log).

Both harnesses can reproduce the guard audit without inference:

```sh
python -m tools.reports.ladon_periodic_output research-continuation-20260928-r3
```
