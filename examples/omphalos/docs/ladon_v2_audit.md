# Ladon audit and redesign — 2026-09-21

The implementation needed stronger experimental and execution boundaries.
The useful part of AutoResearch is a bounded, repeatable propose–measure–retain
cycle with a fixed evaluator. It is not sufficient evidence that the best
observed candidate generalizes or that an agent obeyed a prose-only boundary.
No AutoResearch paper was supplied or assumed to exist. Earlier handoffs were
treated as leads; the findings below were checked against source and targeted
reproductions.

## Reference comparison

The primary reference is Karpathy's
[`program.md` at 228791fb](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md).
It concentrates edits in `train.py`, fixes the evaluator in `prepare.py`,
establishes a baseline, runs time-bounded training and records candidate
commits and outcomes. Ladon transfers that discipline to proof search while
replacing a scalar training metric with verified solves, total resource use
and uncertainty. Our retention policy also preserves rejected patches.

[autoresearch.lol](https://autoresearch.lol/) and the
[DataCamp guide](https://www.datacamp.com/tutorial/guide-to-autoresearch)
were reviewed as explanations. Implementation claims were checked against
the original repository, not inferred from those summaries. In particular,
a prose prohibition on modifying the evaluator does not establish OS
isolation. The fixed experiment budget does not by itself control repeated
selection bias or reproduce stochastic provider behavior.

The local Delphyne paper (`papers/2502.05310v5 (1).pdf`) supplies the relevant
architectural distinction: strategies specify business logic and policies
control exploration and resource use. Ladon v2 leaves theorem-proving actions
inside that separation. The model never gets to declare its own score,
charge, budget, proof certificate or promotion decision.

## Verified findings and changes

| Priority | Finding in the legacy implementation | Consequence | Implemented response |
|---|---|---|---|
| Critical | The online checker accepted `Abort. Goal True. exact I.` and analogous admission/replacement payloads while asked to prove `False`. | Closing a different proof could be mistaken for the target theorem. | Conservative proof-body boundary before execution; independent original-source compilation, named constant and kernel check. |
| Critical | Candidate execution and parts of re-verification relied on the live checkout and instructions. | Candidate authority overlapped evaluator, credentials and filesystem authority. | Parent broker plus bubblewrap workers, positive source snapshots, frozen framework, read-only mounts and separate research repositories. |
| High | The old guard substituted size for content hashing above 4 MiB and did not fully cover nested outputs/deletions or protected data. | A same-size mutation could evade drift checks; output metadata was insufficient. | Streamed full hashes, exact file-set equality, symlink rejection, positive data access and independent certificates. |
| High | Retries, append-only text bookkeeping and interrupted transitions could lose or duplicate usage/state. | Incorrect cost and unsafe resumption. | SQLite transactions, unique admission IDs, receipts, immutable artifacts, no implicit retries, explicit receipt-backed recovery. |
| High | Repeated theorem/seed rows were pooled as independent observations. Cost analysis emphasized jointly solved cells. | Anti-conservative inference and biased economic conclusions. | Complete expected panels, theorem clusters with method-family sensitivity, all-attempt cost and cost per qualified solve, alpha=.10 for new v2 decisions. |
| High | Symmetric missing cells could disappear from pairing, and status could initialize an unintended panel. | Incomplete work could look complete; inspection could change the experiment. | Registered cell identities and exact matching; read-only status; mismatches and censored cells fail closed. |
| High | Legacy CLI imports reached the eager benchmark loader. | Even inspection could open a closed partition. | No eager benchmark imports on the new path; historical CLI status/report made safe; legacy execution targets retired. |
| High | Failed goal queries could return an empty list used to infer logical progress. | Transport failure could fabricate a closing tactic. | Unknown goal counts stay unknown; feedback reports query failure; tests cover this regression. |
| Medium | The #77 optimization assumed independently successful goal probes could safely share resulting state. | Existential assignments couple goals; feedback/completions can change. | Counterexample retained, multi-goal patch not installed, #64 remains a mechanism question. |
| Medium | Timeout/pipe handling could leave descendants or block on stderr. | Unbounded wall time and unreliable supervision. | Process groups, drained bounded pipes, parent-death signal for provider process, OS namespaces, hard per-process limits and monitored aggregate limits. |

These are demonstrated vulnerabilities and correctness defects, not evidence
that a historical Ladon run exploited them. Legacy KEEP/DISCARD/INSPECT/HUMAN
labels remain historical. A new checker rejecting an old result would require
a separately scoped artifact audit, not retrospective relabeling by assumption.

## Proof-checking boundary

`runtime/proof_safety.py` masks nested comments and Rocq strings before checking
the proof body. `Abort`, `Admitted`, declarations, unchecked casts, external
execution and similar escapes are rejected. `split_into_tactics` no longer
silently removes abort/admission commands. The filter is intentionally
conservative and is not claimed to be a complete Rocq parser.

The definitive decision is `ladon/v2/verifier.py`: the parent reads the
registered original source, replaces exactly its one target proof hole,
compiles a fresh module, checks the named theorem's assumptions and runs
`coqchk`. Its certificate binds source, theorem, proof, imports, compiler,
checker, compiled object and the allowed-axiom policy. Compile/check failures,
unparseable assumptions, unregistered axioms and truncated output fail closed.

This checks the formal statement under explicitly allowed standard real and
classical assumptions. It does not establish that an informal benchmark
description was translated correctly, nor eliminate trust in Rocq, its
installed libraries, the OS or the host operator.

## Login and provider fidelity

OpenAI's public [app-server protocol](https://learn.chatgpt.com/docs/app-server)
exposes structured turns, usage events and account/model/rate-limit checks.
Its [authentication documentation](https://learn.chatgpt.com/docs/auth)
distinguishes ChatGPT login from API-key billing. The adapter uses that
supported transport and the existing cached login, with a pinned local CLI.
No scraped cookies, browser-driving workaround or private billing endpoint
is involved.

The fresh-thread JSON-action adapter is a distinct inference backend. It
retains Delphyne's action boundary and exact replayable decisions; it does
not expose raw server requests or preserve opaque reasoning state across
turns. CLI/server instructions, provider caching and model aliases can differ
from the API. Therefore compare fresh login control and login candidate
under the same protocol. API equivalence is an accounting normalization,
not a claim that sampling trajectories or cash prices are equal.

The API fallback is explicit and separately qualified. Its shared admission
ledger reserves before dispatch and retains uncertain liabilities. It requests
the default service tier, records raw Responses objects, bounds context and
rejects unsupported tariff details. Flat normalized login tariffs are dated
research choices; they do not estimate subscription invoices.

## Archived hint reassessment

`python -m ladon.v2 reassess` reads hint entries and `night.yaml` metadata,
not protected result panels. Its evidence is at
`experiments/campaigns/ladon_v2/reassessment-20260921.json`. It tracks IDs,
successors, outcomes and unresolved blockers without reopening everything.

| Original IDs | Appropriate next action |
|---|---|
| 64, 77 | Correctness repair first; separately measure probe work. Preserve the shared-evar counterexample and the old verdict. A new single-goal-only reuse candidate is retained for review. |
| 17 → 78 | Retain the four-lost-solves screen as evidence against that candidate. It does not establish that every skill-delivery alternative fails. |
| 19 → 72 | Missing candidate artifacts are a pipeline failure, not a measured rejection. Prototype before inference. |
| 16 → 115; 58; 69 → 58 | Refresh applicability on permitted training data. Do not buy a benchmark on which the mechanism never triggers. |
| 68 → 109; 44 → 83 | Keep character truncation, probing limits and monetary admission as distinct mechanisms. Refresh thresholds offline for the current backend. |
| 80; 84 → 80 | Reuse the prompt-tax analysis offline before proposing prompt removals. Fewer tokens alone do not show preserved solves. |
| 73 → 81; 81; 120 | The v2 artifact, panel and clustered-evaluation repairs resolve the orchestration defects for new runs; legacy rules remain unchanged. |
| 74 → 87 | Flush support already exists. Better parity-case selection is a separate remaining task. |
| 70 → 111; 1 → 14; 18 → 111 | Preserve successor lineage and matched controls; do not reopen protected data to rescue an idea. |
| Remaining HUMAN/skipped entries | Recheck the named blocker. HUMAN, missing and skipped are not unsuccessful experimental results. |

The #77 counterexample is `exists n : nat, n = 0 /\ n = 1` after
`eexists. split.`. Either goal can independently instantiate `n` and close.
Those assignments conflict when combined. A returned state is consequently
not interchangeable with the original probe state for other goals.

## Remaining limits

The model/tool/version qualification is empirical and local. Requalify after
a client, model contract, runtime or adapter change. Hard aggregate cgroup
and filesystem quotas remain an infrastructure improvement; current sampled
aggregate limits can overshoot. A fully hermetic OS image is also outside
this scoped implementation. Neither limitation permits credential/network
access, relaxed kernel checks or automatic default promotion.

The operator commands and evidence are documented in
[`ladon/v2/README.md`](../ladon/v2/README.md) and
[`ladon_v2_validation.md`](ladon_v2_validation.md). The thesis experiment
design is in [`ladon_v2_experiments.md`](ladon_v2_experiments.md).
