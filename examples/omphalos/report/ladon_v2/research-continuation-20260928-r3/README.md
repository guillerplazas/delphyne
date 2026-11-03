# Original Ladon study: accounting continuation

**Current status, September 29: stopped; no inference job is running.**
Training completed 53/240 cells with 39 certified proofs. A further cell
was interrupted with unknown usage; 186 are unstarted. All 53 completed
cells replay exactly. Validation is unstarted. The logical-study cost is
at least $6.68525068, with two unknown receipts and zero API cash charges.
See the [failure investigation and tested containment repair](INTERRUPTION.md).
The earlier progress checkpoints below remain historical observations.

Guille approved carrying one closed research request with unknown usage on
2026-09-28. This continuation preserves all 145 R2 admissions exactly once:
135 qualified solver requests, four diagnostics, five completed proposals
and one censored proposal. It reuses all twelve completed qualification
cells and the fixed offline #64 measurements. Only the two unstarted #146
proposals can consume new research opportunities.

The original train screen and conditional validation remain registered.
No replacement draws, extra seeds, API fallback or default promotion.
Full preparation cost remains unknown. Complete paired solver measurements
can still establish solver cost/coverage differences on development data.

## Check the live process

Both harnesses can inspect the current phase and confirmed driver process:

```sh
python -m tools.reports.ladon_live research-continuation-20260928-r3 \
  --session ladon-research-20260928-r3
```

This command is read-only. Pending receipts are distinguished from terminal
unknown usage; stale database reservations alone do not establish that a job
is running. The existing frozen study summary labels unfinished campaigns
as registered, so use this status command for process confirmation.

## Research outcome and registered benchmark

Both remaining #146 proposals completed, with full receipts totalling
$1.26503000 normalized usage. Each passes ten parser fixtures and the
independent correctness gate. Both implement a forward scan of complete
proof fences, leaving tool parsing and proof verification intact. They
are distinct code patches, so the frozen deduplication rule retains both.
Seven of eight fresh opportunities now have valid implementations; the
cancelled sixth remains in the denominator. This describes a curated,
dependent four-task cohort, not a population success probability.

Training has registered **240 cells**: nine candidates plus one shared
control, twelve training theorems and two replicates. The frozen selection
rule permits at most two finalists from different hints. Conditional
validation has at most 240 cells. The failed proposal is not replaced.

## Verification

- The full permitted suite passes 200 tests plus 28 legacy checks (four
  closed-data checks excluded). Ten new accounting regressions cover limits, no retry,
  wrong-role/pending receipts and a later unknown receipt.
- Offline carry verification preserves the ledger, passes seven candidate
  gates and registers all available training arms without model inference.
- Scoped Pyright 1.1.406 reports zero errors; root Pyright still reports the
  17 existing Why3 errors outside this work's permitted scope.
- All original failure/gate records remain in sealed R2. Reapplied proposals
  must produce the same changed-file hashes.

Both harnesses use `python -m ladon.v2 resume-research
research-continuation-20260928-r3`. The tmux launcher is `run.sh`; execution
writes `live.log`, then exports a complete `summary.json` on termination.
Protocol: [accounting amendment](../../../docs/ladon_research_accounting_amendment.md).

## First live training check

The first control cell completed `imo_1968_p5_1` with a kernel-certified proof
after 22 decisions, $0.07549868 normalized usage and 531.40 active seconds.
Its full strategy replay passed with provider dispatch disabled and zero fresh
inference: [replay record](first-training-replay.json). This is an execution
check, not a candidate-comparison result. The full panel remains incomplete.

The first #127 live trajectory also exercised its submission mechanism:
six tool-only decisions were followed by a request advertising no tools and
an empty native action, retained as parsing feedback. The
[original audit](h127-first-live-mechanism.json) preserves the seven
request/response hashes, but its `proof_text` flag only detected nonempty
host-rendered text and was misinterpreted. The
[correction](h127-first-live-interpretation-correction.json) links the actual
native completion. Tool suppression was exercised; useful submission was
not established at that decision. The cell later earned a certified proof.

The first #109 proposal completed its first training cell without crossing
the 24,000-character history trigger (maximum 18,535 characters under the
candidate's actual serialization). Its raw history stayed append-only.
Consequently any cost difference in that cell cannot be attributed to
trimming. The [exposure audit](h109-first-live-mechanism.json) retains each
call hash and separates the two empty fixed-example prefixes from the live
query prefix. Exposure and economic outcome are separate measurements.

The second #109 cell crossed the trigger on seven admitted decisions. The
rendered chat shrank from 44 to 28 messages while raw history remained intact.
It finished unsolved after 27 calls, $0.08993332 normalized usage and 542.44
seconds: 57.58 seconds remained, below the 60-second admission reserve. All
receipts are known. The [exact replay](first-time-stop-replay.json) reproduced
the termination with zero inference. This is a measured unsolved result,
not missing benchmark data.

![History exposure](history-exposure/history.png)

These two first cells illustrate activation and non-activation on the same
theorem. They do not estimate economic benefit or independent variance.
Exportable [PDF](history-exposure/history.pdf),
[SVG](history-exposure/history.svg), and
[CSV](history-exposure/trajectories.csv) are provided. Both harnesses can verify
the source audit and export with `python -m tools.reports.ladon_history_exposure`.

For descriptive exposure counts across all completed cells, both harnesses
can run `python -m tools.reports.ladon_mechanism_exposure
research-continuation-20260928-r3`. It checks raw-history preservation,
#127 tool suppression, #109 omitted history messages, #143 truncation hashes
and #79 guidance timing. It labels incomplete panels, retains each call's
hash and excludes prepared queries that were never admitted. Unmeasured
mechanisms are reported as unavailable. These counts do not change the
registered economic decisions or estimate causal benefit.

The [early snapshot](early-mechanism-exposure.json) covers the first twenty
completed cells. All raw histories remain append-only. Both #127 variants
have exercised suppression; #109 proposal 2 has seven admitted requests with
omitted history, and proposal 1 has none. Neither #143 cell has truncated
feedback. Delayed #79 guidance is omitted on the first decision and appears
after failed proof feedback in both observed cells. This is a partial-panel
description, not a comparison of arm effectiveness.

The first training cell of every arm also passes exact replay, including
the unsolved time-budget boundary: [ten replay results](first-training-arm-replays.json).
The replay script disables both login readiness/dispatch and API dispatch;
all results report zero fresh inference. Reproduce from the Omphalos root
with `PYTHONPATH=. python report/ladon_v2/research-continuation-20260928-r3/verify_first_arms.py`.

The first decision-limit failure is also fully accounted for and replayed:
saved #79 on `amc12b_2002_p11` used 32 `SearchRocq` calls, submitted no proof,
and performed no proof verification. Its normalized usage is $0.06397636;
all responses were delivered and every receipt is known. See the
[trajectory audit](first-decision-stop.json) and
[32-call replay](first-decision-stop-replay.json). This is a complete unsolved
cell in the denominator. It illustrates the behavior targeted by #127,
without establishing a causal effect of delayed guidance.

Both #127 variants subsequently suppressed tools on five decisions of that
same theorem. All ten native completions returned an empty action object.
The wire schema accepts it, but the host correctly rejects it and retains
the paid response as parsing feedback. The cells completed unsolved after
32 decisions each; they performed one and zero proof checks respectively.
The [native completion audit](first-empty-suppression-actions.json) verifies
the schema/semantic distinction against the actual requests. This identifies
an interface weakness for follow-up (local hint #155), while preserving the
current frozen candidates and their measured failures.

The exposure command also audits native action validity for typed-action
studies, using the registered schema source. It separates schema rejection
from semantically empty actions. A usable action still needs a well-formed
proof script and successful independent verification; these are different
steps in the pipeline.

The [23-cell exposure audit](mechanism-exposure-23-cells.json) also accounts
for Delphyne preparing one final query before the decision budget rejects it.
Such a prepared query is excluded from admitted-request exposure counts,
just like the host's time-admission boundary. No thirty-third call was sent.

The first forty completed training cells have
[582 successful readiness checks](training-readiness-first40.json), with
zero retries and a longest observed check of 5.97 seconds. These are saved
checks from actual calls, with source hashes; no extra probes were issued.
The active cell is excluded from this snapshot. This supports operability
during that interval, not a causal reliability gain or disappearance of the
earlier intermittent provider failure.
