# Ladon login readiness repair

Guille approved implementing the [failure assessment](../report/ladon_v2/login-assessment-20260928/README.md)
on September 28, 2026. This is a separate operational repair and qualification.
The earlier pilots and strengthening study remain closed.

## Error handling

`AppServer.rpc` records `ladon/rpc_error` before raising `RPCError`. Evidence
includes operation, request ID, error code, sanitized message, classification,
optional structured HTTP status, elapsed time and admission state. It excludes
request parameters and arbitrary error data. Messages are bounded; credential
assignments, bearer tokens, URLs, email addresses, paths, identifiers and quoted
values are redacted. Raw startup stderr remains unarchived.

The shared `readiness.ready` policy controls broker readiness and diagnostic
checks. It permits at most two attempts, each at most 30 seconds, within one
60-second deadline including startup, cleanup and a one-second backoff.
Process teardown may finish after that deadline; it cannot authorize another
operation. Broker readiness also ends before the cell's 60-second admission
reserve. A fresh process follows a recoverable failure. Model admission and
completion happen outside the retry handler.

Recovery requires a timeout, the documented overload code/message pair,
`serverOverloaded`, or an explicit `httpConnectionFailed` status 502/503/504.
Structured authentication, access and quota errors take precedence and stop.
Invalid protocol requests and unknown failures stop. A bare `-32603`, or HTTP
digits in free text, never qualifies. Unsupported/missing structured details
remain unknown. These are conservative client rules, not a claim that the
earlier failure had any of these causes.

The pinned CLI's generated schema confirms the structured error names. Its
JSON-RPC error data is untyped, so the classifier uses those fields only when
actually supplied. The official [app-server documentation](https://learn.chatgpt.com/docs/app-server)
describes overload and structured upstream status reporting. Neither source
establishes the cause of the old `-32603`.

## Fixed evaluation

### Offline acceptance

Fault tests must establish:

- Transient failures recover within the fixed count/deadline and use a fresh
  process; persistent failure stops.
- Unknown, authentication, quota, model and protocol errors do not obtain
  automatic inference permission.
- Redacted evidence retains the cause and excludes private payloads.
- An admitted request is never retried; unknown usage stays unknown.
- An interrupted diagnostic cannot be resampled. Failed and unstarted checks
  remain in the denominator.
- Qualification cannot start after failed/incomplete readiness. Its smaller
  registered allowance blocks proposals, training and validation.

### Live readiness

`check-login` registers **32 checks**, alternating Luna/medium and Astra/high
(16 each). Every check starts a fresh server and uses the same recovery policy
as the broker. A wire-level allowlist permits initialization, account, quota
and model reads only, capped at 16 messages per process. No inference, login,
logout or forced token-refresh request can be sent.

Pass requires **32/32 ready**. The first terminal failure ends the run; report
the unstarted checks. Record first failures, recoveries, terminal failures,
total elapsed time and p95. Passing demonstrates current operability. With
no randomized comparator and this small sample, it does not establish a
reliability improvement. No server-reuse treatment is selected.

### Conditional live qualification

After readiness passes, `qualify-login` verifies the transport source hashes
and runtime again, then seals a new qualification registration. It uses the
existing six-theorem training panel (three easy, three harder), two draws:
**12 attempts**, at most **384 model requests**, zero research proposals,
training or validation allocations. Each attempt retains 32 decisions, the
600-second work clock, 60-second settlement-only grace and $0.10 normalized
stopping allowance. This allowance is not a hard billing cap; final-call
overshoot is retained. Login usage is API-equivalent normalization, not an
API charge. No API fallback is used.

Pass requires all twelve cells complete with known usage and exact replay,
including six independently kernel-certified easy proofs within the stopping
allowance. A harder case may end unsolved at its budget. Failure or interruption
consumes the opportunity and cannot be replaced. The qualification closes
after its outcome; it does not open an optimization study automatically.

## Keep, rework or discard

Keep the diagnostics if redaction and error-evidence tests pass. Keep bounded
recovery if the fault tests enforce timing and accounting and the live checks
show operability. Report whether live recovery was actually exercised; a
clean smoke run validates only the happy path. Rework or discard any recovery
rule that hides a permanent failure, consumes the reserve or repeats an
admitted request. Retain failed observations unchanged. A process-reuse
comparison remains separate future work.

## Shared commands

From `examples/omphalos`, in either harness:

```sh
make ladon-test
python -m ladon.v2 check-login readiness-repair-20260928
python -m ladon.v2 qualify-login readiness-repair-20260928
```

Completed commands return their saved outcome; an interrupted registration
cannot dispatch again. `check-login` is a finite smoke check, while
`diagnose-login` remains a separately registered process-lifetime comparison.
New comparisons count recovered RPC failures as well as timeouts when choosing
a lifecycle. Historical registrations and their verdicts remain unchanged.
