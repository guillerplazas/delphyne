# Proposed third host repair

Status: prepared offline; **live authorization is pending**. The stopped
campaign and its frozen sources remain unchanged. No inference was issued
during this investigation or verification.

## Diagnosis

At 14:27:54 UTC on October 1, the control attempt for amc12a_2020_p21 reached
its admission reserve. An unadmitted request was recorded with 60.0275 seconds
left in the 600-second attempt. Startup subsequently gave `codex --version`
only 0.0076697 seconds before the 60-second reserve. The subprocess exceeded
that deadline. Python's `subprocess.TimeoutExpired` is not a `TimeoutError`,
so it escaped the broker's normal time-budget handler and stopped the whole
campaign. The failed attempt consumed 540.0844 seconds and fourteen known
responses, costing $0.03353852 in normalized inference units.

Three other workers stopped before their next admissions. Validation now
contains 52 completed, one failed and three censored attempts, with 184
unstarted cells. All 1,012 admitted validation responses have known receipts;
their total normalized cost is $2.47402736. Shared weekly usage was 49%.
This stop was not caused by the subscription guard.

## Exact proposed change

1. Convert a timeout from the local version-check subprocess into the
   existing `TimeoutError` contract, retaining the original exception as its
   cause. The broker then ends a cell normally if its admission reserve has
   expired. Earlier startup timeouts retain the existing bounded readiness
   policy. Version mismatches, missing binaries, unsuccessful exits and
   unresolved model usage retain their failures.
2. Permit exact continuation of the three collateral prefixes only after
   validating the trigger, known receipts, contiguous saved calls, no turn
   dispatch and remaining original time. Correct the dispatch check to read
   the actual native marker's `operation` field; also reject the older
   `method` spelling. Preserve both original journals and all four stopped
   attempts in a new immutable archive.
3. Add a separate, explicit authorization record for **one third revision**.
   Bind it to this study, the second revision, this stop and the original
   deadline. Keep the original registration unchanged. A fourth repair is
   rejected. This record will be created only after Guille approves.

The production patch touches `codex.py`, `cycle_recovery.py` and
`cycle_repairs.py` in `ladon/v2/`. It changes neither candidate code nor
model-visible requests. Proposed source bodies are under `candidate/`.

## Continuation and accounting

| Attempt | Known responses | Spent seconds | Original seconds left | Action |
|---|---:|---:|---:|---|
| control / amc12a_2020_p21 / draw 0 | 14 | 540.084400 | 59.915600 | Keep failed and consumed |
| h109_existing / mathd_numbertheory_64 / draw 0 | 9 | 93.000006 | 506.999994 | Replay exact prefix, then continue |
| control / amc12b_2002_p3 / draw 0 | 6 | 51.793823 | 548.206177 | Replay exact prefix, then continue |
| h109_existing / amc12b_2002_p3 / draw 0 | 3 | 28.651534 | 571.348466 | Replay exact prefix, then continue |

Replay consumes remaining time. No attempt, decision, receipt or budget is
replaced. The failed control remains in the comparison denominator. Resume
the remaining 184 unstarted cells in their frozen order after these prefixes.
The schedule remains 240 validation cells, with four workers, the 77%
admission stop, 79% ceiling, October 1 23:00 Berlin live deadline and midnight
audit/report deadline. The failure and repair pause remain operational costs.

## Verification and decision

Verification passed: 393 distinct permitted Ladon tests and 12 Rocq lifecycle
tests, plus scoped strict Pyright 1.1.406, Ruff and canonical-instruction
checks. The 75-test focused run includes the 22 new regressions and 53
existing readiness/budget checks also present in the full suite. All three
real paid prefixes reached the exact next request without fresh inference.
The source review is `proposed.patch`; hashes are in `review-manifest.json`.

The isolated package is tested by `../verify.sh offline-timeout-full`.
`verification.json` is written only after all tests and static checks pass;
its manifest describes the proposed production sources. It also verifies
that the stopped live host did not change. Tests cover the observed 8 ms
boundary, genuine earlier startup failures, missing/wrong/broken binaries,
all three real saved prefixes, unsafe recovery evidence, preservation of the
failed attempt, and rejection of a fourth revision. No model request is
permitted during prefix replay.

Apply only with passing verification and explicit authorization. A failed
prefix or unresolved receipt blocks continuation. Further unrelated faults
remain subject to the finite repair limit; this proposal does not change
default candidate behavior or authorize additional experiments.

The approved protocol says: “At most two tested host repairs retain the
original deadline and all consumed opportunities.” Both are consumed, so
the third live revision needs an explicit exception. See
[the campaign protocol](../../../../docs/ladon_night_20261001.md).

## Independent replay limitation

The completed-trajectory audit checked all 112 available completed attempts:
110 reproduced exactly and two failed strict fresh-prover replay. Both were
unsolved validation attempts. amc12_2001_p21 returned stack-overflow feedback
originally and connection-loss feedback during replay. mathd_numbertheory_43
originally lacked a goal state that fresh replay could recover. Original
results, costs and failed audit outcomes remain intact. These observations
support the separate recorded-transcript versus fresh-prover audit proposal
in hint #160; they do not change proof certification or justify relaxed
comparison. The timeout repair does not address this separate limitation.
