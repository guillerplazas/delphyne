# Ladon strengthening — implementation and stopped readiness study

**The implementation is complete; the optimization experiment did not open.**
The registered readiness comparison stopped after **157/256 checks** on
`Halt: App-server rejected account/read: -32603`. Neither process lifetime
qualified. There were **zero new model requests, solver attempts, normalized
inference usage, or API charges**. The provider cause remains unknown.

The study is permanently closed by its preregistered stopping rule. No
diagnostic checks, proposal slots or solver cells were replaced. No candidate
was promoted, and testX/protected challenge data stayed closed.

## Delivered

- Gates based on real Delphyne interaction histories, with positive/negative
  controls for the four new proposal contracts.
- Request intents, raw progress/history, settlement of late completions
  without solver credit, and exact replay of recorded budget boundaries.
- Per-request/per-attempt process support with fresh decision threads,
  quota/auth/model checks, and receipt routing by thread and turn.
- Shared attempt/request allowances across every stage and both roles;
  immutable receipts, append-only recovery, and no replacement attempts.
- Eight-proposal orchestration, duplicate-patch grouping, shared controls,
  two-finalist selection, the accepted coverage trade-off, prover timing,
  theorem-clustered uncertainty and Holm correction.
- Cold/warm #64 benchmark and reproducible thesis reports/CSV/figures.

The full [protocol and evaluation rules](../../../docs/ladon_v2_strengthening.md)
explain the design and interpretation. The shared CLI is documented in
[`ladon/v2/README.md`](../../../ladon/v2/README.md).

## Observed readiness

| Lifetime | Checks | Initial timeouts | Exhausted retries | Other errors | p95 seconds |
|---|---:|---:|---:|---:|---:|
| Per request | 93 | 3 | 0 | 1 | 10.623 |
| Per attempt | 64 | 3 | 0 | 0 | 5.636 |

All six timeouts recovered within the permitted two attempts. The terminal
error occurred at block 4/cycle 28, using zero-based indices. The unequal,
incomplete ABBAABBA schedule cannot establish a lifecycle improvement.

| Conditional work | Maximum | Actually attempted |
|---|---:|---:|
| Qualification | 12 solver cells | 0 |
| Fresh research | 8 single-call proposals | 0 |
| Training | 264 solver cells | 0 |
| Development evaluation | 240 solver cells | 0 |

The saved #64 and #79 origins account for **$0.774376** of historical
API-equivalent preparation. That usage was already reported in earlier work;
it is not a new charge and must not be added to those earlier totals again.
The previous four-run cohort still has its original unknown receipt.

## Evidence and thesis exports

- [Summary and interpretation](f263a2e7534f33f7/summary.md),
  [machine-readable summary](f263a2e7534f33f7/summary.json).
- [Readiness figure](f263a2e7534f33f7/readiness.pdf),
  [consumption figure](f263a2e7534f33f7/consumption.pdf),
  [readiness observations](f263a2e7534f33f7/readiness.csv),
  [proposal denominators](f263a2e7534f33f7/opportunities.csv).
- [Authorization](../../../experiments/campaigns/ladon_v2/strengthening-20260928/authorization.json),
  [sealed study](../../../experiments/campaigns/ladon_v2/strengthening-20260928/study.json),
  [readiness result](../../../experiments/campaigns/ladon_v2/strengthening-20260928/login-diagnostics/result.json),
  [stop record](../../../experiments/campaigns/ladon_v2/strengthening-20260928/stopped.json).
- [Verification](../../../experiments/campaigns/ladon_v2/strengthening-20260928/checks/verification.json),
  [archive hashes](../../../experiments/campaigns/ladon_v2/strengthening-20260928/archive-manifest.json).

The source used by the live readiness check is captured under
`login-diagnostics/source/`. Later controller work was verified offline.
After sealing the stopped study, a final offline selection correction
ensured that a #64 proof/feedback parity failure excludes the candidate from
every economic route. Its [before/after evidence](../../../experiments/campaigns/ladon_v2/strengthening-20260928/offline-amendments/64-parity/amendment.json)
preserves the sealed registration. The
[final implementation manifest](../../../experiments/campaigns/ladon_v2/strengthening-20260928/checks/final-implementation.json)
identifies the delivered code. It has no live qualification.

## Verification

| Check | Result |
|---|---|
| Scoped Ladon/budget suite | 82 passed |
| Final selection/report/closed-study regression checks | 3 passed, including one new parity test |
| Applicable legacy tests | 28 passed, 4 excluded because of closed data |
| Real Rocq transport tests | 12 passed; one existing fork warning |
| Sampled development bridge parity | 13/13 calls byte-identical |
| Ladon and new-test Pyright, pinned 1.1.406 | Zero errors |
| Ruff and dual-harness invariants | Pass |
| Four earlier archives | 3,187/3,187 file hashes unchanged |

The full Omphalos type check reports **27 existing errors** in unchanged
`ace_adaptation.py` and `rate_recovery.py`. Root `make pyright` passes the
main project, then fails on **17 existing Why3 example errors**. Logs are
retained with the verification record. Aggregate dataset/repricing targets
were excluded to preserve the data boundary. Read-only pytest temporary
directory cleanup warnings did not fail the scoped tests.

These tests establish offline behavior. They do not establish provider
reliability, a useful optimization, unseen generalization, or a causal
advantage over another AutoResearch framework. The eight fresh research
opportunities remain unissued because readiness failed.

Code and evidence are staged for review. No new main-checkout commit or
default promotion was made; local instructions/tracking remain unstaged.
