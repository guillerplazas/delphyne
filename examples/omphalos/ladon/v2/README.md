# Ladon v2

**Retired on 2026-11-25.** Current Ladon is [v3](../v3/README.md). This
package ran the completion agent through the Codex login and cannot run
the baseline of the experiment plan (`../../memory/ladon-and-fresh-runs.md`).
Its code and records stay as they were; nothing new imports them.

Ladon proposes bounded Omphalos changes, runs isolated paired experiments,
and retains patches and evidence for review. Codex and Claude Code use the
same commands. Neither harness owns the loop. Main-checkout commits and
default promotion remain human decisions.

## Current strengthening study

The subsequent [login readiness repair](../../docs/ladon_login_repair.md)
adds sanitized RPC evidence and shared bounded recovery. `check-login`
runs 32 fixed read-only checks; `qualify-login` conditionally registers twelve
live qualification cells under a separate, smaller allowance. Both commands
work from either harness and preserve earlier closed studies.

The approved eight-proposal study is implemented in
[the strengthening protocol](../../docs/ladon_v2_strengthening.md).
`diagnose-login`, `prepare-study`, `run-study --through validation` and
`summarize-study --output DIRECTORY` are shared by both harnesses.
The new study allows 12 qualification, 264 training and 240 conditional
evaluation attempts, plus eight single-request proposals. A shared allowance
spans both roles and every stage. Invalid proposals consume their slots.

`strengthening-20260928` stopped after 157/256 read-only readiness checks:
`account/read` returned error -32603. No process lifetime qualified, and no
new model request was dispatched. See the
[result](../../report/ladon_v2/strengthening-20260928/README.md).
Restarting the stopped study returns its record without inference.

New `ladon-v2.2` trials retain original histories, request intents and
worker progress, permit 60 seconds solely to settle an already admitted
late response, and replay recorded budget stops without extra inference.
Late answers are charged but never delivered to the solver. Reused processes
still create one ephemeral thread per decision; all readiness checks remain.
The sections below preserve the earlier pilot protocol and its commands.

## What runs through login

Both the researcher and the experimental solver can use the installed
Codex app server with its cached ChatGPT login. The researcher returns
structured text edits. The solver returns a proof proposal or Delphyne tool
calls as JSON. Delphyne still executes the strategy, tools and search;
the trusted parent admits requests, records receipts and verifies proofs.

The adapter pins Codex CLI **0.158.0**, checks account type, requested model
and effort, and stops before a request when any reported quota window is
90% used or usage is unavailable. It disables native shell, browser, MCP,
plugins, hooks, skills and delegation capabilities. Unexpected native
activity, rerouting or transport errors halt the attempt. No browser
automation or exported login tokens are used. A parent-death signal stops
the provider process if its broker disappears.

Every decision starts an ephemeral Codex thread containing the explicit
Delphyne transcript. This preserves host-controlled actions and permits
exact *decision replay*. It does not reproduce an API request byte for byte
or preserve hidden provider reasoning state between decisions. Native
events and token receipts are saved; they are not raw Responses API envelopes.
Do not pool login and API cells into one matched comparison. See the
[official app-server protocol](https://learn.chatgpt.com/docs/app-server)
and [authentication documentation](https://learn.chatgpt.com/docs/auth).

## Commands

Run from `examples/omphalos` in the configured Python 3.12/opam environment.
Linux bubblewrap and prlimit are required. There is no unsandboxed fallback.

```sh
make ladon-test
python -m ladon.v2 preflight                 # no inference
python -m ladon.v2 reassess                   # read-only legacy lineage

# Explicit registration precedes inference; directory names cannot be reused.
python -m ladon.v2 prepare my-pilot --hints 64 79
python -m ladon.v2 pilot my-pilot --through qualification
python -m ladon.v2 pilot my-pilot --through research
python -m ladon.v2 pilot my-pilot --through train
python -m ladon.v2 pilot my-pilot --through validation

python -m ladon.v2 status my-pilot/qualification
python -m ladon.v2 report my-pilot/train --arm candidate_1
python -m ladon.v2 replay my-pilot/qualification  # no fresh model calls

# One login-only pilot approved on 2026-09-28; reuse a sealed research slot.
python -m ladon.v2 prepare pilot-login-20260928 --hints 64 79 \
  --reuse-candidate 64=pilot-login-20260921-v2/candidates/candidate_1
python -m ladon.v2 pilot pilot-login-20260928 --through validation
python -m ladon.v2 summarize pilot-login-20260928 \
  --output report/ladon_v2/pilot-login-20260928
```

`--reuse-candidate` freezes the original proposal, hint, registration and
journal identities. The host reapplies its exact edits to the new control and
runs the current correctness gates. It creates no new research journal and
buys no replacement proposal. The remaining slot permits one fresh researcher
request. A restart validates both origins and skips completed requests.

`summarize` reads only the named study, its registered stages and candidate
origins. With `--output`, it exports JSON, Markdown, complete-cell CSV,
consumption CSV and PDF/SVG/PNG figures into a content-addressed subdirectory.
The report includes unfinished studies and unknown receipts. Historical
research consumption is separate from new consumption and proposal yield.
Sanitized quota windows are captured at stage boundaries and per request;
account identifiers and credit details are not archived. Window resets and
other account activity prevent exact attribution of quota changes to Ladon.

After the first stopped September 28 pilot, Guille authorized **four additional
login-only pilots**: at most 952 benchmark attempts and four fresh research
requests in total. Each reuses #64 and requests one fresh #79 proposal.
Failed runs consume their opportunity; operational fixes require new source
registrations for the remaining runs. The fixed manifest is
`experiments/campaigns/ladon_v2/followup-20260928/authorization.json`.
Use `python -m tools.reports.ladon_cohort followup-20260928 --output
report/ladon_v2/followup-20260928` for a read-only cohort export from either
harness. API fallback below describes a separate historical authorization
and is not enabled for this cohort.

`pilot` defaults to qualification. Subsequent phases reuse existing receipts,
proposals and cells; they do not resample them. The maximum is 6 qualification
attempts, 72 training attempts, and 160 validation attempts if one candidate
passes the training selection rule. There are two researcher requests total,
one per slot. An invalid proposal consumes its slot and requires review.
An incomplete panel cannot produce an improvement verdict.

The lower-level `register`, `run --limit N`, `research`, `retain`, `report`,
`replay` and `recover` commands support diagnosis and explicitly registered
experiments. `--candidate ARM=FOLDER` requires a sealed candidate record.
`retain --source CAMPAIGN --proposal FILE` can preserve an existing proposal
against a new control without buying another model response. A changed
control or runtime requires a new registration; old registrations are not
silently migrated. The training selector and all expected cells are frozen
before training inference. Model names and replication indices are recorded;
an index does not promise identical provider random-number streams.

For API fallback, explicitly prepare a separate pilot with
`--backend responses_api`. It must pass its own qualification. Both roles
then use the Responses adapter. All fallback requests share
`experiments/campaigns/ladon_v2/_budgets/pilot-20260921.sqlite3`, capped at
$25. Starting another directory does not replenish this authorization.
Native Responses objects are archived, SDK retries are disabled, and each
request reserves a conservative upper bound. The fallback requests the
default service tier, limits its context envelope, and halts on unqualified
tariffs or missing billing data. It is never silently substituted for login.

## Accounting and recovery

Login cost is **API-equivalent token cost**, calculated from the frozen dated
tariff and native input, cached-input and output counters. Reasoning tokens
are already part of output. This is not a subscription invoice or a claim
about marginal cash cost. Subscription quota, latency and normalized usage
are separate resources. A per-cell normalized budget is a stopping rule:
the final admitted response can cross it. Evaluation reports qualified
solves at the registered cutoff and charges all attempts, including failures.

The SQLite journal atomically admits attempts and requests, stores immutable
receipts, and refuses conflicting registrations or repeated admissions.
Unknown usage remains unknown and blocks further inference in that trial.
Every admitted
request has a stable ID; restarts never implicitly resend it. One unfinished
request is enough to make the panel incomplete.

```sh
python -m ladon.v2 recover my-pilot/qualification \
  --attempt 'CELL_HASH:0' --reason 'Interrupted host; sealed for audit'
```

Recovery may append a correction only when a saved final provider receipt
supports it. It preserves the original unknown receipt and records the
evidence hash. The interrupted cell remains censored. Missing receipts cannot
be invented; recovery does not release shared API liabilities, refill budgets,
or authorize replacement cells. A crash after a completed journal result is
safe to resume: the cell is skipped. Read-only status creates no files.

New registrations for follow-up runs 3 and 4 reserve 60 seconds before
admitting another request, checking both before and after app-server startup.
The existing 600-second cell ceiling, 32-decision allowance and $0.10
normalized stopping rule stay in force. An expected time-budget stop is a
terminal unsolved attempt only when every admitted request has known usage;
provider timeouts, missing receipts and administrative interruptions remain
incomplete. This prospective policy does not relabel earlier failed cells.
The reserve reduces late admissions; it does not guarantee that any provider
request will finish within 60 seconds. Saved decisions remain available, but
full strategy replay of time-budget stops is unsupported and such cells
cannot satisfy qualification's full-replay requirement.

Follow-up 3 exposed a stalled `account/rateLimits/read` before admission.
Run 4 additionally limits login initialization and readiness checks to 30
seconds, with at most two attempts. Only timeout of those checks permits
the second attempt, using a fresh app-server process. Unknown/unavailable
quota and model/auth mismatches still halt immediately. Both attempts share
the cell clock; the 60-second reserve is checked again before admission.
There is no retry after admission. Native evidence includes the timed-out
RPC name and each readiness timeout, without archiving private RPC arguments.

## Trust boundary and artifacts

Snapshots contain a positive list of code, prompts, demos, skill references,
frozen framework files and only the registered development statements.
Full streamed SHA-256 hashes cover large files as well as small ones. New,
deleted, symlinked and out-of-surface candidate files are rejected. Candidate
patches live on `research/*` branches in **separate repositories** with no
remote or main-checkout history. Source and benchmark mounts are read-only;
network, credentials and the host repository are absent from worker namespaces.

The parent supplies the original theorem source to an independent verifier.
Only its admitted proof hole is replaced. Declaration escapes and unchecked
proof commands are rejected. A fresh `rocq compile` and `coqchk` run must
succeed, and assumptions must belong to the registered standard-library
allowlist. The candidate cannot write this certificate or its inference ledger.
Compiler output is bounded. Synthetic candidate gates precede paid benchmarks.

OS/library installations and the host account remain trusted. Relevant binary
hashes and package versions are checked, but this is not a reproducible image
of the whole operating system. Per-process limits are hard; aggregate memory,
process count and scratch limits are sampled because this host has no
delegated cgroup. They can briefly overshoot. Fully adversarial denial-of-service
containment needs a delegated cgroup/container quota before broader unattended
deployment. This does not weaken filesystem or network isolation.

Artifacts under `experiments/campaigns/ladon_v2/` include registration,
snapshots, journals, native events, normalized calls, Delphyne traces,
certificates, replay checks, research patches and comparison reports. Failed
and inconclusive work is retained. No command automatically updates HINTS,
rewrites historical verdicts or promotes a candidate.

See the [audit](../../docs/ladon_v2_audit.md),
[experiment protocol](../../docs/ladon_v2_experiments.md) and
[implementation evidence](../../docs/ladon_v2_validation.md).

## Bounded cycles and concurrent attempts

The September 30 protocol adds three development cycles within four live
hours, with at most four independent attempts at a time. A counterbalanced
24-attempt qualification compares serial and concurrent execution before
selecting the worker count. Both agent harnesses use these commands:

```bash
python -m ladon.v2 prepare-cycles cycles-20260930
python -m ladon.v2 check-cycles cycles-20260930
python -m ladon.v2 run-cycles cycles-20260930
python -m ladon.v2 summarize-cycles cycles-20260930
python -m ladon.v2 resume-validation validation-continuation-20260930 --cycles cycles-20260930
```

The first two commands perform registration and offline replay only.
`run-cycles` starts the four-hour clock. Confirmed capacity failures consume
their opportunities with unknown usage; an unresolved reservation is never
redispatched. The validation continuation carries R4's accounting once and
runs only its 229 unstarted cells after the new batch finishes. See the
[protocol and evaluation rules](../../docs/ladon_cycles.md).

While a campaign is running, inspect it without taking its execution locks:

```bash
python -m tools.reports.ladon_live cycles-20260930 --session ladon-cycles-20260930
```

Use `summarize-cycles` after execution finishes; it takes the campaign and
login locks. The observer above reports active reservations and a dated
heartbeat, including when a sandbox cannot see the host process.

### Versioned provider input and mechanism reports

For a separately registered future cycle, `prepare-cycles NAME
--action-contract typed-actions-3` opts into removing the worker's opaque
cache namespace from model-visible `options.model`. The trusted registration
still selects the actual provider model. Raw requests, cache keys, receipts
and exact replay retain their original identities. Version 3 also preserves
version 2's nonempty submission requirement when tools are unavailable.

The default remains `typed-actions-2`. Existing registrations keep their
stored contract, and an explicit conflicting choice is rejected. Versions
1 and 2 preserve their historical provider input. Version 3 has offline
regression coverage; its effects on live outputs and cache reuse have not
been measured. This option does not authorize a new study.

Future history-trimming tasks and gates now share the candidate's explicit
Unicode-preserving Pydantic serialization at the 24,000-character boundary.
Historical tasks, gates and measurements remain intact. The reporter uses
the same size convention independently of action-schema validation, and
`nonempty_action_content` describes text presence only. It does not claim
that a proof parsed or passed kernel checking.

## September 28 pilot outcome

The authorized single login-only pilot is stopped: six qualification proofs
and six replays passed, but a post-registration audit found the fresh #79
proposal permanently omitted guidance. One training control cell was
censored; no candidate or validation cells ran. New usage was $0.46609328
API-equivalent, with zero API charges and no unknown usage. See the
[report](../../report/ladon_v2/pilot-login-20260928/README.md).

Future #79 candidates must pass `guidance_gate.py` before training
registration: actual feedback histories must activate the unchanged pitfalls
block after failed/incomplete verification and retain it on later tool turns.
The research prompt now includes the frozen framework chat types and their
conversion code as read-only context. These fixes require a new registration;
the stopped campaign and its saved candidate remain unchanged. A
`stopped.json` record prevents accidental pilot redispatch.

## Four additional September 28 runs

The four follow-up opportunities are now closed: 24 qualification proofs
and replays, four retained fresh proposals, and no complete training panel.
Run 1 exposed an overstrict host gate, run 2 a late admission with unknown
usage, and runs 3–4 quota-read RPC stalls. Bounded readiness retries recovered
two stalls in run 4 before a later pair exhausted the allowance. This
remaining integration issue is local hint #152. No fifth run is authorized.

New normalized usage has a $1.76291280 recorded lower bound and one unknown
receipt, with zero API charges. Historical #64 preparation is separate.
See the [cohort report](../../report/ladon_v2/followup-20260928/README.md)
for complete denominators, protocol amendments, exports and thesis limits.
