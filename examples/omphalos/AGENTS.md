# AGENTS.md — examples/omphalos

Complements the repo-root `AGENTS.md` with omphalos-specific rules.
Canonical file for every agent harness; `CLAUDE.md` here is a symlink
to it.
Omphalos is Guille's Master's thesis project: an LLM agent that proves Rocq
theorems from miniF2F, built on Delphyne, with two research threads, ACE
(a playbook learned from experience) and Ladon (AutoResearch on the solver).
**Core domain: the control and budgeting mechanisms Delphyne offers** — cost,
budgets and nuanced control are the subject of study, not an afterthought.
The original proposal (`archive/thesis_proposal.md`, a Hilbert adaptation) is
obsolete and kept only as a legacy record: take no goals or research
questions from it (Guille, 2026-11-17).

## Scope, objective, quality (Guille's standing instructions)

- **Scope boundary (critical):** modify code only inside
  `examples/omphalos/`. When a change elsewhere (stdlib, docs, tests)
  would help, outline it as a suggestion instead of implementing it —
  Guille authorizes out-of-scope edits case-by-case (precedent: the
  stdlib `ReasoningEffort` literal fix).
- **Optimization objective:** cost efficiency, nuanced control and
  budget optimization beat raw brute-force performance. Spending more
  reasoning at design time is encouraged exactly when it buys a
  cheaper, more economical runtime solution.
- **Judging results (Guille, 2026-09-09, 09-10, 09-16):** report total
  cost, cost per qualified solve and solve coverage side by side; a substantial
  cost/coverage trade-off can be a project win. A missed pilot gate or an
  inconclusive p-value is not a veto: a promising joint result can justify a
  bounded follow-up within the authorized scope. Report exploratory promise,
  practical trade-off, statistical support and a default change separately.
  Guille's acceptance is separate from preregistered gates; a failed gate
  stays failed, prior gates and results are preserved as recorded, and a new
  authorization or follow-up protocol is recorded separately.
  "Quality" means code quality: a replicate losing a proof does not veto a
  promising aggregate. Set pilot gates attainable for the panel, without
  requiring confirmatory evidence before buying a useful benchmark. Make
  cell arithmetic explicit, respect the requested run count, reuse
  compatible paid references instead of adding seeds or fresh controls, and
  disclose historical-control limits. Ask when
  the contender or trade-off is ambiguous; do not ask again for an already
  authorized test. Keep each follow-up bounded: fix its runs and decision
  rule before launching, report regressions next to gains, and leave the
  default to Guille, so that a promising result is tested rather than
  chased. Sound proof checking, complete denominators and spending limits
  always apply.
- **Code quality:** production-grade thesis code. No shallow
  solutions, quick hacks or temporary shortcuts.
- **Reference publication:** the Delphyne paper,
  <https://arxiv.org/pdf/2502.05310> — the standing reference for
  architecture, theoretical foundations and design patterns. Consult
  it (PDF in `papers/`, or fetch it with whatever web tool the harness
  offers) before substantial design work on policies or budgets.

## In force (as of 2026-11-16)

Only the rules binding today. Closed campaign authorizations are in
`docs/omphalos_authorizations_history.md`; Ladon rules in `ladon/AGENTS.md`.

- **testX** is the final held-out partition. Guille alone opens it, for the
  final experiments. Until then no run, script, test or agent reads its
  problem list, statements, cached results, reports or mixed aggregate
  artifacts, or imports a module that eagerly loads it
  (`experiments/common/minif2f_x.py`). Allowed: the aggregate metadata in
  `benchmarks/final_partition_summary.json` (counts by source, competition
  share; no problem names). New work uses trainX and validationX. The
  protected ACE challenge (`benchmarks/ace_challenge_20260908.json`) is
  closed the same way.
- **Verification** means `make test`: testX-free, with every Python step
  under the `runtime/development_only.py` guard, which raises on any testX
  or challenge path. `make test-final` holds the checks that need testX
  (partition/pool regeneration, loader-dependent tests); only Guille runs
  it, when testX opens. Bare `make reprice` reads testX archives: reprice an
  explicit output root (`docs/usage.md`).
- **Commits:** never commit on your own initiative. Commit only when Guille
  explicitly asks, following his instructions (topic split, message); this
  tree needs `git add -f`. Otherwise leave changes uncommitted (staging is
  fine; local tracking files stay unstaged). Ladon v2's commits inside its
  isolated per-candidate research repositories are not project commits.
- **Statistics**, one rule for omphalos and Ladon: two-sided alpha=0.10,
  exact theorem-clustered tests (`tools/analysis/paired_evaluation.py`),
  90% confidence intervals, preregistered, Holm within a declared family.
  Rigor comes from replication: a training or pilot result at p<0.10 only
  earns a validation run; a claim of statistical support needs p<0.10 on an
  independent panel (validationX); changing the default additionally needs
  Guille. Campaigns preregistered at p<0.05 keep that rule as history;
  their verdicts are not re-judged.
- **Memory:** `memory/` is an audited history index. Read it for reporting
  and to avoid repeating finished work. A figure tagged `[unverified]` must
  be checked against the canonical report (*Canonical configuration*)
  before it is cited.
- **Promotion:** no default promotion without Guille.
- **Reference proofs** (`reference_proofs/`, 2026-12-08): encrypted,
  checked proofs of the open problems, for ACE with ground truth. No
  agent reads, decrypts or releases one; only the Reflector of a listed
  experiment gets one. Agents add proofs and run `audit` and `scan`
  (`tools/data/reference_proofs.py`); a hook guards the rest. Never a
  plain proof in this tree. Rules: `reference_proofs/README.md`.
- **Ladon:** `ladon/AGENTS.md` governs all Ladon work; its results are
  in `ladon/KEPT.md`.

## Two threads, two evaluations (Guille, 2026-11-25)

Ladon and ACE have distinct scopes and evaluations. Keep them apart in
code, experiments and reports.

| | Ladon | ACE |
|---|---|---|
| Changes | the **program**: stopping, history, checking, search, budgets | the **prompt**: a playbook's content |
| Frozen meanwhile | templates and playbooks | the program |
| Evaluated | one program variant against the baseline (`Job.program`) | one frozen book against the same program without it (`Job.book_file`) |
| Own checks | firing count, exact replay, twin run | unseen problems, writing cost, compiled snippets |
| What leaves | a switchable variant, with a card in `ladon/KEPT.md` | a frozen book with its hash |

- A text that a rule of the program sends to the model is program. Learned
  or hand-written guidance in the prompt is ACE. An idea that needs both
  is split.
- **One baseline for both**: the cell built by `experiments/fresh/models.py`
  (`candidate(<model>).job`). A Ladon cell differs from it in `program`,
  an ACE cell in its book, in nothing else. No script defines its own.
- **Order**: each idea alone against the baseline, in its own line; then
  merges within a line; the lines meet last (the plan's X1). A merge is
  compared with each part (the October bundle could credit no gain).
- **Not too strict inside the noise**: earlier gates dropped good ideas.
  An inconclusive comparison gets more runs, by looks registered before
  launch (`ladon/v3/verdict.py`). Unregistered runs stay forbidden.

## Agent harnesses (since 2026-09-08)

Both Claude Code and Codex CLI work in this tree; the full rules are in
the repo-root `AGENTS.md`. What matters here:

- Edit `AGENTS.md`, never `CLAUDE.md` (a symlink). `make agents-check`
  guards this and runs inside `make test-unit`.
- Durable facts live in `memory/` (index `memory/MEMORY.md`, format in
  `memory/README.md`). Claude Code loads the index automatically; **a
  Codex session reads it itself before starting work**. Both write new
  entries there. Use it under the memory rule in *In force*.
- Codex setup: `make codex-setup`, then `codex -p omphalos` (or `codex exec
  -p omphalos`). What the profile grants and withholds (network,
  `OPENAI_API_KEY`, no Anthropic credentials, rocq-mcp, thesis read-only
  paths, the 64 KiB `AGENTS.md` limit) is documented in `.codex/config.toml`.

## The thesis document (`latex-thesis/`, since 2026-11-06)

**Guille writes the thesis personally: agents never edit it directly.** Agents
may read and compile it, and may write only to `latex-thesis/review/` (notes and
`.patch` proposals), `latex-thesis/generated/` (script-made figures and tables) and
`latex-thesis/build/`. Revision and reference fixes are proposals for Guille to apply.
Rules: `latex-thesis/AGENTS.md`. Enforced by `tools/maintenance/thesis_guard.py`
(Claude Code hook) and the Codex profile's read-only paths; never work around
either.

## Canonical configuration

- **Naming standard:** the independent ACE audit,
  `obsolete/report/ace_independent_audit/long_report.md` (arm table under
  *Experimental contracts*, results under *Complete frozen-book results*,
  pipeline versions under *Several different baselines had become mixed
  together*). Corrected figures come from its V2 evidence index,
  `obsolete/report/ace_independent_audit/writing_brief_v2/sources.md`. Use its names;
  names in older documents are historical.
- **Original 20-problem partitions:** `gpt-5.6-luna`, `toolset="core"`,
  `reasoning_effort="medium"`, Responses API, `LUNA_DOLLAR_CAP = 0.05` per
  problem. Smoke test: `make test-luna` (cached, no API calls).
- **X partitions** (naming by Guille, 2026-11-18): the **baseline** is
  **B0**, the simplest agent run on them: Luna, medium reasoning, Responses
  API, 32 requests, a $0.10 stopping allowance (`X_DOLLAR_CAP`, not a hard
  bill cap), 32,768 output tokens, `ReadSkill` and `SearchRocq`, proofs
  checked exactly as written, no playbook. **A0** is the baseline plus
  automatic completion (the assisted checker): never call it the baseline.
  A new modification (a playbook, history resets, a stop rule) is tested
  alone on the baseline, the one control, and merged with others only
  afterwards. A configuration that stacks modifications is also compared
  with each of its parts (a book on top of completion with A0), so a gain
  is never credited to one of several changes. Report cost first, with
  proofs beside it: savings are the thesis' main line, coverage the second.
  **O1** (A0 plus the online adaptive book, then frozen) is the best
  measured recipe; it is not promoted. Plain names live in
  `tools/analysis/arm_names.py`. Do not describe X-partition measurements
  as $0.05 runs.
- **Historical names**, defined in the audit: flagship X3 (the X3 book on
  the bounded money+focused grounded controller), bounded money+focused,
  polished v2, rv2/rv3. The ACE review campaign additionally scored
  successes at actual charged cost <=$0.10, including retries.
  Bounded money+focused is retained as the budget reference (Guille's
  acceptance: the bounded campaign's `acceptance.json`); X3 remains a
  coverage comparator. Current interpretations of the three ACE economics
  campaigns, superseding a mistakenly inferred per-replicate veto, come from
  `tools/reports/ace_economy_reassessment.py`.
- `"rich"` is the *strategy default* and what every terra archive used;
  the toolsets (`core` / `rich` / `probing`) are documented in
  `prove_agentic.py`'s module docstring.
- Re-sweep reasoning effort on every model change — the optimum does
  not port (it rises as the model gets cheaper).

## Measurement discipline (non-negotiable)

- One change per experiment. Pre-register the primary metric and
  decision rule in the script docstring *before* running.
- Match every expected problem-seed cell; keep platform failures in the
  denominator and refuse a verdict on missing or administratively
  censored cells. Cluster repeated seeds and duplicate theorem families
  together for inference (`tools/analysis/paired_evaluation.py`). Seeds are
  repeated measurements, not additional independent theorems.
- Statistical support follows the rule in *In force*; it is not a
  mandatory pilot-expansion gate. Five all-favorable discordant
  independent problems are the minimum (p=0.0625). This is a significance
  minimum, **not statistical power**. Preserve original campaign gates and
  verdicts. Register a meaningful effect and assess uncertainty; identical
  configs can disagree on 1–3 problems.
- Compare costs on the same complete panel, including failed attempts.
  Report paired cost differences and uncertainty: heavy tails make an
  unexplained aggregate sum unreliable. Nominal dollar budgets stop
  after a crossing request and are not hard billing ceilings. Paid ACE
  review calls, embeddings and retries require `runtime/campaign_budget.py`.
- Partitions: train (tune), validation (check), test (held out — never
  mine its failures for fixes).
- **X partitions (since 2026-08-25):** `benchmarks/{trainX,validationX,
  testX}.txt`, 40 problems each, 50% competition problems, generated by
  `tools/data/make_partitions.py` (`--check` in `make test-final`), registered
  in `experiments/common/minif2f_x.py`. **Reserved for pipelines at luna's cost
  class** (the canonical config and what is built on it: ACE, two-tier
  policies, ...); the terra/sol frontier and chat-completions arms keep
  the original partitions. Same roles: trainX tunes, validationX selects
  (two seeds), testX is closed (*In force*). The original
  partitions are saturated (train 20/20; test 16/20 with the same
  sixteen for every luna-class arm) and cannot rank luna-class work.
- **ACE review (2026-09-08):** validationX is development data after
  repeated selection. The frozen `benchmarks/ace_challenge_20260908.json`
  defines 88 previously unexposed challenge problems, 32 fixed Terra
  comparators and 166 reserved Mathd problems. Never feed protected
  problems to adaptation, failure mining, curation or prompt edits.
  Choose and hash the artifact before confirmation; a null result does
  not authorize tuning on its failures. Protocol and accounting are in
  `obsolete/experiments/campaigns/ace_review_20260908/README.md`.
- Definitions: `show_definitions=True` (`XAgenticConfig` default) renders
  the problem file's own `Definition`/`Fixpoint`/`Notation` preamble;
  the frozen strategies keep it off so archived prompts replay. Never
  A/B it again — measured once (defs arm, +1 of 8 cells).
- Costs: recompute from token counts via `model_registry.pricing_for`;
  never trust the archived `price` column or the stdlib prefix-fallback
  pricing. Rates are dated — prepend new rates, never edit old ones.
  Guard: `make reprice` on an explicit output root must exit 0.

## Running experiments (since 2026-08-26)

No campaign is open. Closed authorizations (2026-09-16 to 2026-09-18) are
in `docs/omphalos_authorizations_history.md`. The proposal for the next
campaign is `docs/experiment_plan.md` (2026-11-23, revised 11-25): fresh
runs through the KIT gateway, program fixes first. It routes each idea
tested before to the regular pipeline, the ACE comparison or Ladon. It
authorizes nothing; Guille launches.

- Every experiment script ends in `ol.OmphalosExperiment(...).run_cli()`
  (`experiments/common/omphalos_launch.py`); use its `run --wait`, `status`
  and `rebuild` commands. No watchdog scripts, no `pkill`, no `ulimit`
  prefixes: the launcher supervises and limits workers itself.
- Any change to the Rocq bridge (`runtime/rocq_server.py`) must keep `make
  bridge-parity` at 100% identical on non-crash cells.
- Runaway-goal caps are a pre-registered treatment, off by default: keep the
  default off.
- The tree lives on **i34-gpu01**; long runs go in tmux. The laptop copy is a
  read-only mirror: never launch from both hosts into the same archive.
- Launcher, transport, worker and machine details: `docs/usage.md`.

## Caches

- LLM caches are keyed by rendered prompts and located by config
  *directory paths*. Prompt/query-field changes invalidate them;
  identifier renames do not (strategy-arg names never reach the model).
- Prove prompt-neutrality with `cache_mode: replay` (raises on any
  cache miss) instead of asserting it — and remember replay never
  re-executes Rocq: bridge neutrality is `tools/analysis/bridge_parity.py`.
- Archived outputs are paid measurements: migrate them with scripts
  (`tools/maintenance/rename_toolset.py` is the model), never hand-edit or delete.

## Searching this tree

- Most of it is gitignored AND the whole directory sits in
  `.git/info/exclude`: use `rg --no-ignore`, and remember `git status`
  will NOT show new files here — `git add -f` anything that must be
  committed.
- Grep traps: "cleanly" appears ~49k times in caches (never grep a bare
  substring like `lean`); `_` is a word character, so `__segment__`
  names escape `\b` patterns and need their own regex.

## Untouchables

- `rocq_skills_data/` — vendored repository, never modify.
- `miniF2F/` — benchmark statements, never modify.
- `obsolete/` — the experiments of July to October 2026 with their
  outputs, campaigns and reports (moved 2026-11-24): frozen paid
  measurements and no control for a fresh run. Never edit or delete;
  nothing is launched from it and new code does not import from it. A
  path in a record older than the move (`experiments/output/...`,
  `report/ace_...`) is read relative to it (`obsolete/README.md`).
- `experiments/output/`, `experiments/campaigns/`, `report/ladon_v2/` —
  measurements of Ladon and of the fresh runs: frozen once written. Never
  run a formatter or a rewrite over a whole folder; name the files.
- No functional rocq-mcp references in product files; MCP-discovered
  capabilities count only once reproduced as Delphyne tools.

## Local files (all gitignored / excluded)

Each file has one job; the table in `README.md` (*Where things are
recorded*) shows them side by side.

- `HINTS.md` — *what could we try next?* Open hints only, newest-first =
  working priority; consult it when asked "what next". All improvement
  suggestions, including ACE findings, go here; other documents link to hint
  IDs. Check Delphyne capabilities first: verified examples are
  demonstrations.
- `docs/CLOSED_HINTS.md` — *what happened to each idea?* Completed, rejected
  or merged hints move here with ID and outcome. New IDs exceed both files.
- `PROGRESS.md` — *what did we decide or try, and why?* Dated decision log,
  newest first (earlier months in `docs/progress/`): what changed, ideas
  tried (including rejected and retracted ones), rationale and trade-offs,
  and a one-line outcome linking to the evidence. Curate obsolete
  discussion but keep consequential corrections; never silently rewrite
  historical verdicts.
- `docs/thesis_decisions.md` — *what does the thesis argue, on which
  evidence?*
- `docs/*_authorizations_history.md` — *what exactly was permitted?* Closed
  authorizations, verbatim.
- `docs/LINKS.md` — references needing further reading or verification. Add anything
  you could not fetch; Guille studies these and feeds them back.
- `papers/` — local store for reference PDFs (see `papers/README.md`).
- `ladon/KEPT.md` — *what did Ladon produce, and where is it?* Generated.
- `memory/` — *what is the audited result, so I don't redo it?* One file per
  campaign or fact, indexed by `memory/MEMORY.md`; shared by both harnesses
  and symlinked from Claude Code's memory directory (`memory/README.md`).
- `report/`, `obsolete/report/`, `docs/*_report.md` and campaign READMEs —
  the full evidence (results, denominators, costs).
- `AGENTS.md` (this file) and the root one, each with a `CLAUDE.md`
  symlink beside it.

## Workflow

- Maintain `HINTS.md` and `PROGRESS.md` as part of implementation and
  experimentation, without waiting for a separate reminder. Add new
  evidence-backed hints, record investigated hints with their actual outcome
  (including null or inconclusive), archive closed ones, and link progress.
  Record decisions, ideas tried and their rationale in `PROGRESS.md`, with a
  one-line outcome linking to the report that holds denominators and costs.
- Supervision and spending have costs. Keep commentary concise: no repeated
  status narration or rapid polling; batch routine results into the final
  report and message only about a substantive finding, failure, budget issue
  or needed decision, keeping mandatory harness updates minimal (both
  harnesses). A spending ceiling is not a target:
  reuse compatible paid evidence, register bounded pilots before launching,
  and add runs or seeds only as registered, never to cross a significance
  threshold.
- Before handing work back: `make pyright` at the repo root, `make
  test` here (testX-free; never `make test-final`), and `ruff format`/
  `ruff check` on touched files. (`make test-unit` includes
  `agents-check`, the dual-harness invariants.)
- Commits: see *In force*.

## Ladon

Ladon work follows `ladon/AGENTS.md`. Current Ladon is v3 (`ladon/v3/`,
built 2026-11-25, probes only).
