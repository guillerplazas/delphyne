# Ladon: bounded cycles and concurrent execution

Approved September 30, 2026. This protocol follows the time investigation
and the user's choices: short cycles first, three cycles within four live
hours, then the remaining original validation. Confirmed provider capacity
failures may consume an opportunity with unknown cost while other attempts
continue. No failed attempt or proposal is replaced.

## Why R4 took so long

The original training screen consumed 240 attempts. Its 3,830 solver
requests account for 17.644 aggregate hours, averaging 16.58 seconds per
request. Recorded attempt time totals 20.229 hours. Readiness checks account
for about 71.4 minutes and recorded prover work for about 21.4 minutes.
Unsolved completed attempts averaged 488.9 seconds, versus 219.8 for solved
attempts. These measurements include the inherited R3 training prefix;
they are not all fresh R4 work. Fresh R4 training took 16.424 active hours
for 186 attempts. Serial execution and long unsuccessful trajectories
dominate this time.

Administrative downtime added further delay. R4 stopped at 01:01 UTC on
September 30, after ten completed validation attempts and one consumed
failure. It was not waiting for a subscription threshold. The failed
request received `serverOverloaded`, followed by a native failed terminal.
The host unnecessarily tried to interrupt the dead turn, received
`no active turn to interrupt`, and obscured the primary capacity error.
There was no final usage receipt. Its cost remains unknown.

The recorded account percentage is shared, rounded subscription telemetry.
It is not a Ladon billing meter. The existing 90% admission threshold means
90% **used**, leaving a reserve; this stop happened around 21% used.

## Execution and accounting

Version `ladon-v2.4` adds process-local worker ownership. One coordinator
holds the campaign lock, login lock and four shared machine stream slots.
Each attempt has an isolated worker, scratch directory, broker and provider
threads. Decisions within one proof attempt stay sequential. Pending
receipts are allowed only when the live owner and both ledgers agree.
Restart never reconstructs ownership from a reservation or redispatches an
admitted request. A crash between local and shared writes blocks admission.

Limits remain 32 decisions, 600 seconds and a $0.10 normalized stopping
budget per solver attempt, with the existing 60-second admission reserve
and settlement allowance. Queueing does not consume attempt time. New
attempts stop launching 720 seconds before the four-hour deadline. The
deadline includes cooldown and operational repair downtime.

Output control version 3 preserves the provider error and avoids
interrupting a failed or completed turn. A capacity closure requires the
exact request, thread and turn; one `serverOverloaded` error with no native
retry; one matching failed terminal; no output, usage or contradictory
evidence; and a matching settlement record. The narrow R4 importer also
checks its exact rejected-interrupt sequence. Unknown cost is never zero.
Confirmed interrupted turns retain the previous evidence requirements.

Consecutive capacity failures pause launches for 60, 120 and 240 seconds;
a known settlement resets this streak. Three capacity failures within
fifteen minutes stop admission. Authentication, quota, missing terminal events,
identity contradictions and isolation failures stop new inference.
Existing work settles within its bounds.

The new action contract requires nonempty content when no tools are
offered and supplies explicit submission wording. This shared host repair
addresses hint #155; its effect is distinct from the model-generated #127
candidate. The original validation retains its old action contract and
frozen worker/candidate sources.

## Finite experiment schedule

| Stage | Panel | Arms or profiles | Draws | Maximum attempts |
|---|---:|---:|---:|---:|
| Scheduler qualification | 6 existing qualification theorems | 1 and 4 workers | 2 | 24 |
| Three training screens | 8 each | control and candidate | 1 | 48 |
| Conditional validation | 8 each | control and candidate | 1 | 48 |
| Total solver allowance | | | | 120 |

There are exactly three one-request research slots, for #109, #127 and
#146. Total admission ceiling: `120 × 32 + 3 = 3,843`. Solver stays
`gpt-5.6-luna/medium`; researcher stays `gpt-6-astra/high`, using the cached
login and per-request app-server lifecycle. No API fallback.

Training and validation panels each contain four competition and four
Mathd theorems, selected by a fixed hash independently of outcomes.
Registration freezes both panels, tariffs, sources and gates before
inference. Qualification alternates profile order by draw: 1/4 then 4/1.
Training and validation rotate control/candidate order. Every cycle has
contemporaneous controls. Research prompts contain a supplied research
direction and frozen code, with no validation results from earlier cycles.

Each generated patch passes the existing independent correctness and task
mechanism gates before its screen. Malformed or invalid proposals consume
their slot. Candidate patches are never manually repaired into a success.
Offline replay of the twelve saved qualification trajectories runs with
provider dispatch forbidden before the live clock starts.

Keep concurrent execution only if both live profiles pass all existing
easy-proof, receipt and exact-replay gates and four workers produce at
least twice the serial throughput on the matched qualification. Otherwise
use the qualified serial profile for the remaining schedule. There is no
replacement qualification. If neither qualifies, investigate the stop.

At most two tested host repairs may continue this new batch. Each records
the diagnosis, exact source manifest and verification evidence. Frozen
worker sources, consumed opportunities and the original deadline remain.
An unresolved admission cannot be cleared by a code patch.

### Operational revision 1: startup version mismatch

The first launch at 16:22 UTC stopped at the version check: the installed
binary was Codex 0.159.2, while the adapter allowed only 0.158.0. One
qualification attempt was reserved and zero inference requests were admitted.
Its saved request was never sent. Revision 1 extends the host adapter after
comparing generated protocol schemas, testing its event handling, and checking
login readiness. The launcher pins 0.159.2 for the new batch and 0.158.0 for
the original validation, whose runtime registration retains that binary.
Both versions are explicitly allowed only by the concurrent host adapter.

The single pre-admission stop can continue the same attempt once, using the
existing exact-prefix continuation mechanism. Both original ledgers, failure,
intent and readiness event are sealed first. The worker must reproduce the
identical request before admission; elapsed attempt time, the attempt count,
all request ceilings and the original four-hour deadline remain. There is
no replacement cell. Other censored or admitted requests cannot use this rule.
Startup readiness now runs before any further attempt reservations.

Qualification reports active block time and repair downtime separately. The
throughput gate excludes the recorded repair pause so a startup failure in
the serial block cannot artificially qualify concurrency. The four-hour
limit and end-to-end productivity still include that pause. This clarification
was registered before the first model admission.

## Candidate decisions and thesis evaluation

The training expansion rule remains `task_contracts.practical`: at least
10% lower cost without lost solves; or at least 20% lower cost with at most
five percentage points of coverage loss and at least 10% better cost per
solve; or increased coverage at no more than 10% extra cost. Validation
uses the same practical rule. A small, inconclusive screen remains
inconclusive. A useful pilot result means keep for review, with no automatic
default promotion. Statistical support is reported separately.

Use theorem-clustered, two-sided 90% intervals and alpha 0.10, with proof
method family sensitivity. Holm correction covers all three preregistered
candidate endpoints; missing endpoints retain a p=1 slot for correction
and cannot support a claim. A missing cost or administratively censored
cell prevents a complete economic verdict. Seeds do not create additional
independent theorems. These reused development panels do not establish
generalization.

On an eight-theorem panel, one proof is 12.5 percentage points. The existing
five-point loss allowance therefore permits no lost proof in these small
screens. This is a consequence of the registered denominator; the rule is
unchanged. If a coverage endpoint is the only informative endpoint in the
three-test family, six favorable theorem differences with none unfavorable
are needed to pass its Holm threshold: raw two-sided p=0.03125, adjusted
p=0.09375. This minimum
does not establish adequate power for modest improvements. Practical
screening decisions and descriptive uncertainty remain the useful pilot
outputs when statistical support is unavailable.

The research directions and mechanism contracts are supplied to Ladon.
Credit the model for its generated implementations and the pipeline for
testing them. This batch leaves discovery of new research directions
unmeasured. The scheduler comparison also uses independent live solver
trajectories: its observed throughput ratio includes variation in request
counts and proof outcomes. Report those alongside elapsed time before
attributing the entire difference to scheduling.

Evaluate the research method and solver changes separately:

- **Pipeline speed:** time to a reviewable screen, completed matched pairs
  per hour, aggregate request time, and administrative downtime. Concurrent
  worker seconds are not wall-clock time.
- **Robustness:** complete receipts per admission, closed unknown failures,
  orphaned reservations, independent proof certificates, replay passes,
  actual replay failures and replays not yet run. Count supervised host
  repairs and their downtime separately from automatic failure recovery.
- **Research productivity:** consumed proposals, valid patches, task
  mechanism gates, live mechanism exposure, screened candidates and useful
  validation outcomes per cycle. Record supplied ideas separately from
  model-authored implementations.
- **Solver effects:** qualified solve coverage, all-attempt normalized
  cost, cost per qualified solve and prover time, with uncertainty and
  complete denominators.

The live clock includes qualification, research, benchmarking, cooldown and
repairs after launch. Initial implementation and offline verification are
outside that clock. Normalized usage covers Ladon's admitted model requests;
coding-assistant supervision and initial engineering effort are unmeasured.
Report these boundaries when discussing the productivity of the full method.

Reports retain an idea catalogue with origins, patch hashes, gates,
exposure, estimates and dispositions. Initial historical leads are
`h109_p1` (18/24 versus 17/24, about 2.3% lower cost), `saved_64` (equal
17/24 coverage, lower live prover time without corroborating offline timing)
and `h146_p2` (18/24 versus 17/24 at about 11% more cost). They are leads for
review; none has been promoted.

## Original validation continuation

After the short batch, a separate continuation seals R4 and carries its
4,091 admissions once, including four unknown costs and 263 consumed solver
attempts. It closes the confirmed capacity failure as consumed and
unpriced. Only 229 original validation cells can start. The one remaining
cell in a partly executed matched block stays serial; the 228 cells in
wholly unstarted blocks use the qualified worker count. Report results by
execution epoch and disclose the timing change. The original ceiling stays
516 solver attempts and 16,524 admissions; the selected schedule uses 492
solver attempts. The new 120-attempt batch has a separate ledger.

`h109_p1` retains one unknown validation cost, so its full original economic
verdict stays inconclusive even after the remaining cells finish. No
qualification draw, candidate proposal or consumed solver attempt repeats.
R4 and all earlier archives remain closed. testX and the protected challenge
remain completely excluded.

## Shared commands

Run from `examples/omphalos` after sourcing `~/.config/omphalos/env.sh`:

```bash
python -m ladon.v2 prepare-cycles cycles-20260930
python -m ladon.v2 check-cycles cycles-20260930
python -m ladon.v2 run-cycles cycles-20260930
python -m tools.reports.ladon_live cycles-20260930 --session ladon-cycles-20260930
python -m ladon.v2 summarize-cycles cycles-20260930
python -m ladon.v2 resume-validation validation-continuation-20260930 --cycles cycles-20260930
```

Claude Code and Codex use the same commands. The reporting command is
read-only with respect to experiment evidence. Launch scripts and reports
live under `report/ladon_v2/`; deliverables stay staged and uncommitted.

Use `tools.reports.ladon_live` during execution. `summarize-cycles` acquires
the campaign and login locks and belongs after the live run finishes.

## Repairs after this registered batch

The completed batch keeps its original registrations and observations.
Future #109 tasks and gates now specify the exact prefix serialization:
`pydantic_dump(dp.AnswerPrefix, prefix)`, JSON with `ensure_ascii=False`,
sorted keys and compact separators. Unicode fixtures check both 24,000 and
24,001 characters. The corrected reporter uses this convention independently
of the action contract and is included in the host source identity.

The opt-in `typed-actions-3` contract removes only the opaque worker cache
namespace from model-visible provider input. It preserves raw requests,
ledger identities, historical replay, trusted provider-model selection and
version 2's nonempty no-tools submission schema. Both harnesses can register
a future study with `prepare-cycles NAME --action-contract typed-actions-3`.
The default remains version 2; existing registrations are not rewritten.
The change has offline regression coverage and no fresh live qualification.

Future report fields `nonempty_action_content` and
`nonempty_actions_after_trigger` describe usable actions containing text.
They do not establish proof parsing or correctness. The original seven
forced responses were separately checked with the unchanged proof parser;
that finding remains intact. Corrected sidecars preserve the original
machine reports and comparisons.
