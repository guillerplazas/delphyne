# Ladon pilot: pilot-login-20260928-followup-1

Status: **stopped**. Benchmark attempts: 6/6 registered; ceiling 238.

New usage: **$0.40853064** (normalized_api_tariff); 12 requests; API charge $0.00000000.
Recorded cost lower bound: $0.40853064; unknown-cost requests: 0.
Recorded stage wall time: 276.2 seconds.

## Consumption

| Component | Requests | Cost |
|---|---:|---:|
| qualification | 11 | $0.01526064 |
| New research | 1 | $0.39327000 |
| Historical reused research | 1 | $0.40988000 |

New token counters: `{"cached_input_tokens": 10752, "input_tokens": 108213, "output_tokens": 2999, "reasoning_tokens": 2109}`.

## Candidate lineage

| Arm | Hint | Origin | Retained | Recorded synthetic gate | Mechanism audit |
|---|---:|---|---|---|---|
| candidate_1 | 64 | reused | True | True | None |
| candidate_2 | 79 | fresh | True | False | False |

## Why the pilot stopped

Original mechanism gate rejected candidate_2 only on an unreachable successful-feedback history. The host gate was overstrict; all reachable histories pass an unpaid post-stop audit. Original rejection is preserved, with no training or validation attempted.

Run 1 is closed; correct the gate prospectively for the remaining three authorized runs. No replacement or resume.

Post-registration audits preserve the original gate results; they do not retroactively turn them into pre-run checks.

## Solver comparisons


## Reliability and quota

- qualification: states `{"complete": 6}`; replay `{"passed": 6}`; failures `{}`.
- qualification start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:32:33.032524+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- qualification end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:36:35.174094+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research start: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:36:40.612483+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.
- research end: `{"available": true, "buckets": {"codex": {"primary": {"resetsAt": 1791191895, "usedPercent": 2, "windowDurationMins": 10080}}}, "observed_at": "2026-09-28T10:37:20.744968+00:00", "ordinary_usage_allowed": true, "quota_ok": true}`.

## Interpretation

- One exploratory campaign; validationX is reused development data.
- Replicates are repeated draws, not independent theorems.
- Subscription normalization is not a cash charge.
- Quota observations include other account activity and window resets.
- Tool counts describe model requests, not verified Rocq execution counts.
- No automatic promotion; campaign count follows the recorded user authorization.
