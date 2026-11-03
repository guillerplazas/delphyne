# Ladon pilot: pilot-login-20260928-followup-4

Status: **stopped**. Benchmark attempts: 8/78 registered; ceiling 238.

New usage: **$0.48159892** (normalized_api_tariff); 58 requests; API charge $0.00000000.
Recorded cost lower bound: $0.48159892; unknown-cost requests: 0.
Recorded stage wall time: 966.0 seconds.

## Consumption

| Component | Requests | Cost |
|---|---:|---:|
| qualification | 7 | $0.00919456 |
| train | 50 | $0.10790836 |
| New research | 1 | $0.36449600 |
| Historical reused research | 1 | $0.40988000 |

New token counters: `{"cached_input_tokens": 110592, "input_tokens": 607337, "output_tokens": 19162, "reasoning_tokens": 15933}`.

## Candidate lineage

| Arm | Hint | Origin | Retained | Recorded synthetic gate | Mechanism audit |
|---|---:|---|---|---|---|
| candidate_1 | 64 | reused | True | True | None |
| candidate_2 | 79 | fresh | True | True | True |

## Why the pilot stopped

The first control completed unsolved at 32 decisions. Candidate_1 was censored after 18 known decisions when both 30-second quota-readiness attempts timed out before another inference admission. Seventy training cells remain unstarted.

Fourth and final authorized opportunity is closed. No retry, replacement, fifth run, API fallback or promotion. The recurrent quota-read RPC stall remains unresolved.

Post-registration audits preserve the original gate results; they do not retroactively turn them into pre-run checks.

## Solver comparisons

- train/candidate_1: incomplete; no improvement verdict.
- train/candidate_2: incomplete; no improvement verdict.

## Reliability and quota

- qualification: states `{"complete": 6}`; replay `{"passed": 6}`; failures `{}`.
- train: states `{"complete": 1, "censored": 1, "not_started": 70}`; replay `{"not_checked": 2}`; failures `{"TimeoutError": 1}`.
- qualification start: `{"available": false, "error_type": "TimeoutError"}`.
- qualification end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:34:40.402274+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:34:41.380715+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:35:13.989653+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train start: `{"available": false, "error_type": "TimeoutError"}`.
- train end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 3, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T11:48:39.647336+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.

## Interpretation

- One exploratory campaign; validationX is reused development data.
- Replicates are repeated draws, not independent theorems.
- Subscription normalization is not a cash charge.
- Quota observations include other account activity and window resets.
- Tool counts describe model requests, not verified Rocq execution counts.
- No automatic promotion; campaign count follows the recorded user authorization.
