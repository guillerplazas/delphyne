# Ladon pilot: pilot-login-20260928-followup-3

Status: **stopped**. Benchmark attempts: 7/78 registered; ceiling 238.

New usage: **$0.41693052** (normalized_api_tariff); 13 requests; API charge $0.00000000.
Recorded cost lower bound: $0.41693052; unknown-cost requests: 0.
Recorded stage wall time: 913.7 seconds.

## Consumption

| Component | Requests | Cost |
|---|---:|---:|
| qualification | 9 | $0.01192744 |
| train | 3 | $0.01384308 |
| New research | 1 | $0.39116000 |
| Historical reused research | 1 | $0.40988000 |

New token counters: `{"cached_input_tokens": 14336, "input_tokens": 116579, "output_tokens": 10855, "reasoning_tokens": 9530}`.

## Candidate lineage

| Arm | Hint | Origin | Retained | Recorded synthetic gate | Mechanism audit |
|---|---:|---|---|---|---|
| candidate_1 | 64 | reused | True | True | None |
| candidate_2 | 79 | fresh | True | True | True |

## Why the pilot stopped

Read-only quota lookup timed out before a fourth training request could be admitted. Three training receipts are known; the first control is censored and the panel incomplete.

Run 3 is closed without retry or replacement. Bound readiness checks and allow one read-only retry before admission in a new registration for the fourth authorized opportunity.

Post-registration audits preserve the original gate results; they do not retroactively turn them into pre-run checks.

## Solver comparisons

- train/candidate_1: incomplete; no improvement verdict.
- train/candidate_2: incomplete; no improvement verdict.

## Reliability and quota

- qualification: states `{"complete": 6}`; replay `{"passed": 6}`; failures `{}`.
- train: states `{"censored": 1, "not_started": 71}`; replay `{"not_checked": 1}`; failures `{"TimeoutError": 1}`.
- qualification start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:09:55.468795+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- qualification end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:14:36.194454+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research start: `{"available": false, "error_type": "TimeoutError"}`.
- research end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:15:40.502060+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:15:49.961682+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:25:57.710815+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.

## Interpretation

- One exploratory campaign; validationX is reused development data.
- Replicates are repeated draws, not independent theorems.
- Subscription normalization is not a cash charge.
- Quota observations include other account activity and window resets.
- Tool counts describe model requests, not verified Rocq execution counts.
- No automatic promotion; campaign count follows the recorded user authorization.
