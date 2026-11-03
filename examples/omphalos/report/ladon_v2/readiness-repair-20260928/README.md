# Login readiness repair — September 28, 2026

The diagnostics and bounded recovery are implemented. The registered
readiness smoke passed **32/32** checks. Live qualification then stopped on
a generation loop with missing usage: **6 of 12 cells completed**, five
proofs verified, one cell has unknown usage and five cells never started.
All six completed cells replayed exactly without new inference.

**The campaign is permanently closed. No experiments are running.** Keep
the readiness repairs, but the pipeline has not passed this end-to-end
qualification. The observed failure does not call for user sign-in or an
account change. The unresolved output-control work is tracked as hint #153.

## Changes

- RPC failures preserve sanitized cause information and admission state.
  Unknown errors, including a bare `-32603`, stop with evidence.
- Brokers and diagnostics share two bounded readiness attempts, a one-second
  backoff and a 60-second total deadline. The cell admission reserve remains
  protected. Only explicitly classified transient failures can recover.
- `check-login` cannot send inference or authentication mutations.
  `qualify-login` requires successful readiness with matching sources/runtime
  and permits twelve fixed training cells, at most 384 model requests.
  Its registered allowance blocks proposals, optimization and validation.

Full design and acceptance rules: [protocol](../../../docs/ladon_login_repair.md).

## Readiness result

| Measure | Result |
|---|---:|
| Registered/completed checks | 32 / 32 |
| Solver/researcher checks | 16 / 16 |
| First failures / recoveries / terminal failures | 0 / 0 / 0 |
| Total time | 42.55 s |
| p95 check time | 2.89 s |
| Model requests | 0 |

This establishes current operability of the original per-request lifecycle.
No live recovery occurred; fault injection supplies the recovery evidence.
The earlier error's cause and the benefit of persistent server reuse remain
unknown. The prior 157/256 comparison remains incomplete and closed.

Readiness [registration](../../../experiments/campaigns/ladon_v2/readiness-repair-20260928/readiness-smoke/registration.json)
and [result](../../../experiments/campaigns/ladon_v2/readiness-repair-20260928/readiness-smoke/result.json)
include source hashes, per-operation timings, quotas and every check.

## Qualification result

The new registration allowed twelve fixed training cells and at most 384
model requests, with zero proposal, optimization or validation allocations.
It used the original per-request server lifecycle and login transport only.
All **80 solver preflights passed**, with no readiness failure or recovery.

| Cell | Draw | Outcome | Model requests | Known normalized cost |
|---|---:|---|---:|---:|
| amc12b_2002_p11 | 0 | Complete, unsolved; replay passed | 32 | $0.08094936 |
| mathd_numbertheory_403 | 0 | Verified proof; replay passed | 1 | $0.00137364 |
| aime_1988_p8 | 0 | Verified proof; replay passed | 8 | $0.02099528 |
| mathd_algebra_37 | 0 | Verified proof; replay passed | 1 | $0.00106944 |
| imo_1963_p5 | 0 | Verified proof; replay passed | 24 | $0.05533284 |
| mathd_numbertheory_35 | 0 | Verified proof; replay passed | 1 | $0.00109404 |
| amc12b_2002_p11 | 1 | Stopped; one unknown receipt | 13 | At least $0.02026704 |
| Remaining five theorems | 1 | Unstarted | 0 | — |

There are **79 known receipts and one unknown receipt**. Total normalized
cost is **at least $0.18108164**, with **zero API charges**. This measures
subscription usage at the frozen API tariff; it is not a cash bill. The
incomplete denominator prevents a complete qualification or an efficiency
comparison. No requests or cells were replaced, and the unused allowance
does not authorize another run.

The [saved qualification outcome](../../../experiments/campaigns/ladon_v2/readiness-repair-20260928/qualification-result.json)
retains the original failure. [summary.json](summary.json) and
[cells.csv](cells.csv) include all twelve expected cells and the six
subsequent read-only replays. Replay success does not change the failed gate.

### Why it stopped

The thirteenth request in cell seven streamed **116,845 visible characters**,
ending with at least **10,000 consecutive backslashes**. Its native trace
contains 29,209 text-delta events. This request ran for 532.04 seconds after
earlier decisions had consumed part of the cell's time. It exhausted the
600-second work deadline plus 60-second settlement grace without a
`turn/completed` or `thread/tokenUsage/updated` event.

The controller correctly retained unknown usage and stopped the study.
The earlier readiness error did not recur. A single bounded, read-only
`thread/read` recovery probe returned `-32600: thread not loaded` for the
ephemeral thread. It made no inference request and could not recover a
receipt. Partial output length cannot establish authoritative token usage.

Evidence: [native event audit](recovery/native-audit.json),
[generation audit](recovery/generation-audit.json), and
[receipt recovery probe](recovery/thread-read.json). The full native trace
remains in the sealed campaign. Its SHA-256 is
`92a8571a7ebe2939aa2abddf11aa6ce689fc2e29db50baee1b07f0c09ad3af62`.

## Decisions and next work

- **Keep** sanitized diagnostics and the shared readiness policy: the fault
  tests enforce the specified behavior, and the live checks establish
  operability. No live recovery occurred in this run, so a reliability gain
  remains unmeasured.
- **Keep** stopping on unknown usage, immutable failures and exact replay.
  These preserved the stopping rule and all completed evidence.
- **Rework** output control before another end-to-end qualification. Hint
  #153 covers bounded action sizes, stream monitoring and cancellation with
  receipt settlement. The supported
  [`turn/interrupt` operation](https://learn.chatgpt.com/docs/app-server)
  is a candidate mechanism; its documentation does not guarantee a final
  usage receipt after cancellation. No new output-control treatment or live
  allocation was added to this closed study.
- **Do not promote** process reuse or any optimization candidate. Readiness
  repair supplies no comparative evidence for either.

For the thesis, retain two separate endpoints: readiness availability
(32/32 smoke checks and 80/80 solver preflights) and complete, accounted,
replayable attempts (6/12 registered cells). The former passed here while
the latter did not. This is operational evidence, not a measured improvement
in theorem-solving efficiency or overall reliability.

## Verification

The full Ladon suite passed 121 tests plus 28 applicable legacy tests. A final
80-test regression pass includes the last quota-category tests. Scoped
Pyright 1.1.406 reports zero errors; Ruff and both-harness invariants pass.
Full Omphalos typing retains 27 existing errors in two unchanged ACE files;
root typing retains 17 existing Why3 errors. An initial stdin-based pytest
invocation failed its multiprocessing test; the shared make target corrected
the invocation and passed. Protected partitions were excluded throughout.

All **3,532** registered files from the four earlier runs and strengthening
study match their archived hashes. [Verification details](checks/verification.json).
The six completed cells also passed exact replay with no new model calls.
The [final integrity check](checks/final-state.json) verifies all 170 current
source files against the registration and all 176 qualification snapshot
files, including the six permitted training statements. It confirms the
closed outcome and absence of active Ladon processes.

Code and evidence are staged and left uncommitted; local tracking stays
unstaged. The prior
[assessment](../login-assessment-20260928/README.md) records the reasoning
before these repairs.
