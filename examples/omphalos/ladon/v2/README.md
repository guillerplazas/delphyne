# Ladon v2

Ladon proposes bounded Omphalos changes, runs isolated paired experiments,
and retains patches and evidence for review. Codex and Claude Code use the
same commands. Neither harness owns the loop. Main-checkout commits and
default promotion remain human decisions.

## What runs through login

Both the researcher and the experimental solver can use the installed
Codex app server with its cached ChatGPT login. The researcher returns
structured text edits. The solver returns a proof proposal or Delphyne tool
calls as JSON. Delphyne still executes the strategy, tools and search;
the trusted parent admits requests, records receipts and verifies proofs.

The adapter pins Codex CLI **0.155.1**, checks account type, requested model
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
```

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
Unknown usage remains unknown and blocks further inference. Every admitted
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
