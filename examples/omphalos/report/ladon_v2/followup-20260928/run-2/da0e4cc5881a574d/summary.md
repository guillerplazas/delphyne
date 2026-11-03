# Ladon pilot: pilot-login-20260928-followup-2

Status: **stopped**. Benchmark attempts: 7/78 registered; ceiling 238.

New usage: **unknown** (normalized_api_tariff); 37 requests; API charge $0.00000000.
Recorded cost lower bound: $0.45585272; unknown-cost requests: 1.
Recorded stage wall time: 797.6 seconds.

## Consumption

| Component | Requests | Cost |
|---|---:|---:|
| qualification | 7 | $0.00896360 |
| train | 29 | unknown |
| New research | 1 | $0.39281000 |
| Historical reused research | 1 | $0.40988000 |

New token counters: `null`.

## Candidate lineage

| Arm | Hint | Origin | Retained | Recorded synthetic gate | Mechanism audit |
|---|---:|---|---|---|---|
| candidate_1 | 64 | reused | True | True | None |
| candidate_2 | 79 | fresh | True | True | True |

## Why the pilot stopped

Training control admitted a request with about five seconds remaining; the provider timed out without final usage. Native evidence and read-only thread recovery cannot settle the receipt.

Run 2 is permanently closed; no retry, replacement cell or inferred zero charge. Remaining authorized runs require new registrations after the operational repair.

Post-registration audits preserve the original gate results; they do not retroactively turn them into pre-run checks.

## Solver comparisons

- train/candidate_1: incomplete; no improvement verdict.
- train/candidate_2: incomplete; no improvement verdict.

## Reliability and quota

- qualification: states `{"complete": 6}`; replay `{"passed": 6}`; failures `{}`.
- train: states `{"usage_unknown": 1, "not_started": 71}`; replay `{"not_checked": 1}`; failures `{"TimeoutError": 1}`.
- qualification start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:40:39.329028+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- qualification end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:43:23.778142+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:43:24.779798+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:43:58.936300+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:44:08.264924+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:54:09.966036+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.

## Interpretation

- One exploratory campaign; validationX is reused development data.
- Replicates are repeated draws, not independent theorems.
- Subscription normalization is not a cash charge.
- Quota observations include other account activity and window resets.
- Tool counts describe model requests, not verified Rocq execution counts.
- No automatic promotion; campaign count follows the recorded user authorization.
