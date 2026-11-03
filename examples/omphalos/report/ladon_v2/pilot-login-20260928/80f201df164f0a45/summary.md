# Ladon pilot: pilot-login-20260928

Status: **stopped**. Benchmark attempts: 7/78 registered; ceiling 238.

New usage: **$0.46609328** (normalized_api_tariff); 35 requests; API charge $0.00000000.
Recorded cost lower bound: $0.46609328; unknown-cost requests: 0.
Recorded stage wall time: 822.4 seconds.

## Consumption

| Component | Requests | Cost |
|---|---:|---:|
| qualification | 8 | $0.01149428 |
| train | 26 | $0.05443900 |
| New research | 1 | $0.40016000 |
| Historical reused research | 1 | $0.40988000 |

New token counters: `{"cached_input_tokens": 26624, "input_tokens": 323480, "output_tokens": 11982, "reasoning_tokens": 9775}`.

## Candidate lineage

| Arm | Hint | Origin | Retained | Recorded synthetic gate | Mechanism audit |
|---|---:|---|---|---|---|
| candidate_1 | 64 | reused | True | True | None |
| candidate_2 | 79 | fresh | True | True | False |

## Why the pilot stopped

The #79 delayed-guidance implementation checks dp.Error, but AnswerPrefix contains FeedbackMessage; guidance stays absent after failed and incomplete proofs. Missing mechanism gate found during the first training control.

SIGTERM at an accounted request boundary; no replacement or further inference.

Post-registration audits preserve the original gate results; they do not retroactively turn them into pre-run checks.

## Solver comparisons

- train/candidate_1: incomplete; no improvement verdict.
- train/candidate_2: incomplete; no improvement verdict.

## Reliability and quota

- qualification: states `{"complete": 6}`; replay `{"passed": 6}`; failures `{}`.
- train: states `{"censored": 1, "not_started": 71}`; replay `{"not_checked": 1}`; failures `{"KeyboardInterrupt": 1}`.
- qualification start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 1, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T09:52:42.995488+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- qualification end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 1, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T09:55:37.600384+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 1, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T09:55:38.526198+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 1, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T09:58:34.400626+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 1, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T09:58:42.481945+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- train end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 1, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:06:37.501451+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.

## Interpretation

- One exploratory campaign; validationX is reused development data.
- Replicates are repeated draws, not independent theorems.
- Subscription normalization is not a cash charge.
- Quota observations include other account activity and window resets.
- Tool counts describe model requests, not verified Rocq execution counts.
- No automatic promotion or additional campaign is authorized.
