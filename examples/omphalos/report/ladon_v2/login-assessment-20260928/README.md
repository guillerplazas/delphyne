# Ladon login failure assessment — September 28, 2026

**No login repair by Guille is indicated now.** One fresh, read-only
preflight passed in 1.924 seconds at 14:22 UTC. It verified the ChatGPT
account, quota access, and `gpt-5.6-luna` / medium availability. The reported
weekly quota window was 6% used and ordinary usage was allowed. The installed
CLI is `0.158.0`, matching Ladon's pin; `codex login status` reports ChatGPT.
This is a point-in-time health observation, not evidence of sustained
reliability. No Ladon experiment is running.

Evidence: [health-1.json](health-1.json). This user-requested assessment used
one process, a 45-second deadline, no host retry, `refreshToken: false`, and
an explicit allowlist of initialization, account, quota and model-list
messages. It sent no inference or login requests. The record includes the
transport source hash and RPC timings. It is separate from the closed
strengthening comparison and does not change its denominator or result.

## What failed, and what remains unknown

- In the [strengthening study](../strengthening-20260928/README.md), six
  initial `account/rateLimits/read` timeouts recovered on the permitted
  retry. The terminal failure was different: `account/read` returned
  `-32603` after about 15.4 seconds for that readiness check.
- The transport's `AppServer.rpc` raises `Halt` containing only the numeric
  code. It discards the corresponding server error message/data and emits
  no RPC-error event. Consequently, the saved evidence cannot distinguish
  an authentication problem from a transient server/network/client problem.
- Both readiness loops retry `TimeoutError` only. That accounts for the
  recovered quota stalls and the immediate stop on the account error.
  The old stopping rule was applied as registered; changing it now would
  not retrospectively complete the study.
- Today's successful account/quota/model checks do not establish the cause
  of the earlier failure. Neither quota exhaustion, a required login renewal,
  nor a client-version mismatch is demonstrated. Persistent server reuse
  also remains an unqualified hypothesis.

## Recommended repair, in order

1. **Preserve useful error evidence.** In `ladon/v2/codex.py`, record the
   operation, RPC ID, code, bounded sanitized message, elapsed time and
   whether inference has been admitted. Exclude credentials, account
   identities and arbitrary error-data payloads. Emit an error event before
   raising a typed exception so callers can act on a supported cause.
2. **Recover only diagnosed transient readiness failures.** Share the
   classification between `inference.py` and `login_diagnostics.py`. Keep
   at most two read-only attempts within a fixed total time budget, with a
   short bounded backoff and a fresh process after transport failure. All
   time counts against the original cell clock and admission reserve.
   Do not classify every `-32603` as transient. Confirmed authentication
   requirements, quota rejection, model mismatch and unknown errors stop
   with distinct, actionable reasons. No admitted inference is retried.
3. **Verify before another research campaign.** Add offline fault tests
   for timeout/recovery, persistent failure, required login, quota denial,
   unknown error, redaction and exhausted cell time. Verify zero inference
   dispatch while readiness is failing. Then register a bounded read-only
   smoke test with fixed counts and deadlines before launching it; report
   first failures, recoveries, final failures and latency separately.
   Only after readiness succeeds should a fresh study registration open
   live qualification. Retain every failure; do not resample until it passes.

Keep error instrumentation if the fault tests show complete diagnostics and
successful redaction. Keep an expanded retry classification only for causes
supported by evidence, with bounded recovery and unchanged accounting.
Rework or discard it if it masks permanent errors, violates the time reserve
or permits duplicate inference. A small smoke test demonstrates operability,
not a statistically established reliability improvement. Compare process
lifetimes separately before promoting reuse; the old partial comparison
cannot choose one.

These are proposed source changes, not implemented repairs. This assessment
adds evidence and documentation only. The stopped study stays closed and
its unused allowance is not transferred to a new campaign.

## When Guille would need to act

There is no evidence-based reason to log out, replace credentials, change
subscriptions, or upgrade the pinned CLI now. If a later diagnostic explicitly
requires sign-in, Guille would run `codex login --device-auth` on this host
and complete the browser approval. Device-code login may need to be enabled
in ChatGPT security or workspace settings. Authentication files and tokens
should remain on the host. See the official
[authentication documentation](https://learn.chatgpt.com/docs/auth).

The official [app-server documentation](https://learn.chatgpt.com/docs/app-server)
describes `account/read`, its optional forced refresh, and quota reads. A
successful read today is sufficient to avoid forcing a login change merely
to investigate a past error. Further experiment allocation is separate from
account repair; see the current [Ladon instructions](../../../ladon/AGENTS.md).
