# Using and evaluating Omphalos

[README](../README.md) is the entry point. This document owns current
operating instructions; dated results belong in campaign records and
local [PROGRESS](../PROGRESS.md), with proposed changes in [HINTS](../HINTS.md).

## Environment and entrypoints

Use Python 3.12 in the `guille` conda environment, the project's Delphyne
installation, pytanque and the Rocq opam switch. The canonical host is
**i34-gpu01**; its environment is loaded by `~/.config/omphalos/env.sh`.
The switch is `CP.2025.08.0~9.0~2025.08`. Long jobs run in tmux; the laptop
copy is a read-only mirror. Never launch both hosts into the same archive.

Run Make targets and `python -m ...` commands from `examples/omphalos`.
Package entrypoints replace the former flat script paths. Root strategy
names, query names, command YAML paths and experiment output paths are stable.

Claude Code uses the shared AGENTS files through CLAUDE symlinks. Codex reads
`memory/MEMORY.md` at session start; `make codex-setup` installs its checked-in
profile for `codex -p omphalos`. Both harnesses use the same commands below.
Credentials remain in the environment, never in documentation or profiles.
Ladon v3 (2026-11-25) is the same from both harnesses: the agent session
plans, `python -m ladon.v3` judges, and runs go through the KIT gateway
below; see [its instructions](../ladon/AGENTS.md) and
[its README](../ladon/v3/README.md). Ladon v2, which depended on the Codex
app-server login, and the legacy Claude-only nights are retired.

### KIT gateway (since 2026-11-20)

A model name of the form `kit:<gateway-model-id>` is served by KIT's
KI-Toolbox instead of the provider's own endpoint, for example
`kit:azure.gpt-5.6-luna` or `kit:kit.glm-5.3-flash`. Everything else about
a run is unchanged; both harnesses use it the same way.

- **Key:** create it in the KI-Toolbox web interface (Einstellungen > Konto >
  API-Schlüssel) and export it as `KIT_LLM_API_KEY` in the launching shell.
  A key made in the MyLiteLLM portal is a different key for a different
  endpoint and is not what this uses.
- **Endpoint:** `https://ki-toolbox.scc.kit.edu/openai`, overridable with
  `KIT_LLM_BASE_URL`. KIT documents `/api/v1`, which offers Chat Completions
  only; the Responses API that the baseline uses is served under `/openai`.
- **Models and rates:** only gateway IDs listed in `KIT_GATEWAY_PRICING`
  (`runtime/model_registry.py`) can be run. Add a model there first, with the
  rate from KIT's [model table](https://www.scc.kit.edu/en/services/ki-toolbox.php).
- **Limits:** cloud models draw on a personal budget of $5 per month, shown at
  <https://my.litellm.scc.kit.edu>. Models hosted at KIT (`kit.*`) are free
  but limited to 60 requests per minute and 2,000 per day. KIT asks to be
  told at `ki-toolbox@scc.kit.edu` before automated projects with thousands
  of calls.
- **Where the rules are** (read 2026-12-01). The request for notice is in
  the ZML API guide (<https://www.zml.kit.edu/downloads/KI.Toolbox_API.pdf>,
  version 12.11.2026, *Fair-Use-Prinzip*), not in the terms of use. The
  [terms](https://www.scc.kit.edu/dienste/ki-toolbox-termsofuse.php)
  (11.11.2026) allow use in an examination context only with the
  examiners' express permission, forbid personal data on cloud models,
  and let the SCC set individual limits on heavy users. The
  [service page](https://www.scc.kit.edu/dienste/ki-toolbox.php)
  (16.11.2026) gives the limits of DeepSeek and GLM, per account with
  all its keys together: 60 requests a minute and 2,000 a day; 600,000
  tokens a minute, 6 million an hour, 50 million a day, 400 million a
  month. Mistral has none. Not stated: whether cached input counts and
  whether the two models share one allowance. KIT documents only
  `/api/v1`; omphalos uses `/openai`.
- **Checks:** `commands/prove_one_kit_luna.exec.yaml` and
  `commands/prove_one_kit_local.exec.yaml` (one problem each), and
  `python -m experiments.smoke.kit_gateway_smoke run` (five trainX problems
  on three models). All three run `prove_theorem_agentic`, the solver with
  automatic completion (A0's program), not the baseline B0. They make live
  calls on a cache miss, and
  `make regen-command-caches` deletes the two command caches without
  rebuilding them.
- **State on 2026-11-20:** `kit:azure.gpt-5.6-luna` passed the five-problem
  check. The two local models did not: `kit.glm-5.3-flash` times out, and
  `kit.deepseek-v4-flash` returns more parallel tool calls than Delphyne's
  Responses translation handles (`PROGRESS.md`, 2026-11-20). Since
  2026-11-23 a fresh run can ask for one tool call per reply, cap the tool
  calls it acts on and set the request timeout (next section); this is
  untried on the gateway.

### Fresh runs (since 2026-11-23)

`experiments/fresh/` holds the solver and the plumbing for the runs of
[experiment_plan.md](experiment_plan.md). Nothing in it has been run
against a model: launching needs Guille's authorization. Both harnesses
use it the same way.

- **Registered, not launched:** `experiments/fresh/q0_qualification.py`
  (does each model run; which reasoning effort; does the recorded cost
  match the bill) and `experiments/fresh/e1_matrix.py` (every model on
  120 problems, four draws). The models are one table,
  `experiments/fresh/models.py`. Every campaign script has the same
  command line:

  ```sh
  python -m experiments.fresh.e1_matrix cells            # no ledger needed
  python -m experiments.fresh.e1_matrix open <ceiling>   # authorized ceiling
  python -m experiments.fresh.e1_matrix main run --wait  # or status, rebuild
  ```

  A batch refuses to start while one of its models has no hand-checked
  price in `runtime/model_registry.py`.

- **Solver:** `fresh_solver` with `assisted=False` is the baseline and
  with `assisted=True` the agent with automatic completion. Same prompts as
  the recorded runs; the differences are listed in the plan, section 2.
- **A campaign** is a folder `experiments/campaigns/<name>/` with a
  ledger. A script builds its cells with `campaign.Job` and
  `campaign.jobs`, names its batches, and ends in
  `campaign.run_cli(<name>, <batches>)`, which creates the ledger with
  the authorized ceiling (`open`) and hands a batch to the launcher.
- **Panels:** `fit`, `check`, `matrix`, or one partition (`trainX`,
  `validationX`, `ladonX`). testX cannot be named.
- **Rate-limited models:** set `parallel_tool_calls=False`,
  `max_tool_calls`, `request_timeout` and `daily_requests` on the cell. A
  cell that would pass the daily quota raises before its first request;
  retry it the next day.
- **After a run:** `python -m experiments.fresh.recheck <name> <batch>`
  re-checks every reported proof (compile, assumptions, `coqchk`), then
  `python -m experiments.fresh.records <name> <batch> --csv matrix.csv`
  writes the matrix. `python -m tools.analysis.cascade` scores sequences
  of configurations on it.

## Strategies, policies and demonstrations

`prove_standard` uses full-script proposals with plain verification.
`prove_agentic` exposes tools and an assisted verifier that can complete
routine remaining goals. Toolsets are:

| Toolset | Exploration |
|---|---|
| `core` | ReadSkill and SearchRocq; partial proposals expose verified progress |
| `rich` | ReadSkill, InspectAt and TryAutomation at a reached proof state |
| `probing` | Adds model-proposed candidate tactic probing |

`rich` remains the strategy default for historical compatibility. The
current Luna reference explicitly chooses `core` and reasoning `medium`.
The original Terra reference uses reasoning `low`. Re-evaluate effort when
changing models; the measured optimum did not transfer between tiers.

ACE's reflection, curation, reduction, auditing and reference grounding are
already standalone strategies. Grounded search composes focused reference,
bridge and structure decisions with typed evidence and bounded computation.
An atomic claim is accepted through a Rocq check, not through model approval.
See [ACE findings](ace_review.md) for what the completed studies established.

Delphyne demos are executable specifications and sources of few-shot
examples. The workspace loads `demos/standard.demo.yaml`,
`demos/agentic.demo.yaml` and `demos/grounded.demo.yaml`. Example-marked query
answers are selected through existing `dp.few_shot`/example-selector policies;
long traces are not automatically useful examples. The grounded selectors
attach examples to the relevant typed decision. A demonstration teaches the
role; a verified solution for the current training problem is separate input.

```sh
for demo in demos/*.demo.yaml; do delphyne check "$demo" || break; done
make test-standard
make test-agentic
make test-probing
make test-luna
make test-ace
make test-ace-trig
make test-stall
```

Cached demo smokes are machinery checks, not held-out solve-rate evidence.
The configured prompt directories are listed explicitly in `delphyne.yaml`;
filenames and cross-template includes keep their query-based names.

## Experiment commands and supervision

```sh
# Cached/local checks and offline reports
make test-unit                  # testX-free, guarded (part of make test)
make test-rocq
make bridge-parity
make bench-rocq
make reprice                    # bare form reads testX archives: Guille only;
                                # agents reprice an explicit output root
python -m tools.analysis.decision_audit
python -m tools.analysis.failure_analysis --help
make ace-x-status
make ladon-status

# Examples of paid launches: only use with a registered panel and budget
make WORKERS=16 sweep-train
python -m obsolete.experiments.baselines.x_train_experiment run --max_workers=16 --wait
```

All experiment entrypoints use `OmphalosExperiment` in the common package:
per-directory locks, process supervision, machine-wide Rocq stream slots,
retained caches and statuses rebuilt from per-config ground truth. Existing
Make targets retain their arguments. `launch-status SCRIPT=<new script path>`
uses a module invocation; other scripts expose `status`, `rebuild`, `run`
and replay commands through the existing launcher.

Machine-wide capacity is `OMPHALOS_MAX_STREAMS` (the server environment sets
16); ordinary Make targets default to four workers unless overridden.
Registered review configurations retain their measured 24-worker/32-slot
profile. Slots bound concurrent Rocq work; they do not make a sequential
adaptation chain parallel. Do not revive watchdog, pkill or ulimit rituals.

The Rocq bridge uses private warm servers, stable augmented paths, deadlines,
reply bounds, memory limits and prefix/check memoization. `GoalCaps` remains
an explicit off-by-default legacy treatment. Whole-operation `ToolLimits`
in grounded search bounds different work from a single RPC timeout.

Launcher and runtime details (moved from `AGENTS.md`, 2026-11-17):

- Every experiment script ends in `ol.OmphalosExperiment(...).run_cli()`
  (`experiments/common/omphalos_launch.py`). Supervision kills a broken pool
  as a group, rebuilds statuses from `configs/*/result.yaml` and retries the
  attempt; each worker has an address-space limit; exports are lean. Several
  experiments may launch at once: `run --wait` queues for slots.
- Rocq transport: `runtime/rocq_server.py` runs a private warm `pet-server`
  per process, with stable augmented paths under `.rocq_cache/aug/`,
  deadlines, a reply cap, `RLIMIT_AS`, recycling and a prefix memo. The
  socket transport is the default; `OMPHALOS_PET_MODE=stdio` is the archived
  one. A bridge change must also keep `make test-rocq` green.
- Goal caps (`pytanque_utils.GoalCaps`, `XAgenticConfig.goal_caps`) are the
  pre-registered treatment `obsolete/experiments/ablations/x_goalcap_experiment.py`;
  `tools/analysis/goal_cap_audit.py` sizes the constants offline.
- Machine: `ssh i34-gpu01` (64 cores / 219 GB, shared, no sudo, no user
  systemd), conda env `guille`. ACE X targets inherit `OMPHALOS_MAX_STREAMS`
  unless `WORKERS` or `ACE_X_WORKERS` is set explicitly; per-prover memory
  limits are unchanged by the 24-worker/32-slot review profile.

## Budgets and cache compatibility

- The Luna smoke stopping budget is $0.05; X configurations use $0.10.
  Request, tool-time, output and monetary allowances have different semantics.
- Legacy dollar stopping limits can admit a crossing request. Delphyne's
  stream admission supports hard bounds when estimates are conservative;
  the default model estimate does not itself supply dollar liability.
- The campaign ledger reserves conservative monetary liability, including
  retries and embeddings. Unknown charges remain charged at their reserved
  bound until resolved. It is separate from the per-problem search policy.
- A smaller stopping budget can be studied as a prefix of a recorded trace.
  A restart, different rendered feedback or different advice cannot be
  inferred from that trace. Exact prior-spend/request thresholds matter.
- Cache identity depends on rendered prompts and configuration directory
  names. Renaming a module is different from renaming a strategy argument or
  changing a serialized configuration default.
- Prove neutral changes using `cache_mode: replay`, which fails on a miss.
  A replay does not re-execute Rocq; use bridge parity for verifier changes.
- Do not edit templates while a running experiment renders them. Keep prompt
  bytes, query contracts and settings pinned until that run is complete.
- Preserve paid outputs, caches, frozen playbooks, campaign manifests and
  historical source snapshots. New source paths/hashes describe a new code
  revision, not rewritten provenance for an old measurement.

## Evaluation and evidence boundaries

| Data | Role |
|---|---|
| Original train/validation/test | Historical frontier and API studies; preserve their recorded configurations and exposure history |
| trainX | Development and adaptation at Luna's cost class |
| validationX | Development/selection after repeated use, not fresh confirmation |
| testX | Final held-out partition, closed until Guille opens it for the final experiments; agents use only the aggregate counts in `benchmarks/final_partition_summary.json` |
| Frozen ACE challenge | 88 previously unexposed problems at registration; protected against subsequent tuning |
| Frozen Mathd reserve | 166 reserved problems; do not expose through adaptation or diagnostics |
| ladonX | Selection by the legacy Ladon and one ACE confirmation; since the plan of 23 November part of the check panel with validationX |
| fit_design, fit_screen | The 200 Fit problems (trainX, adapt_pool, the original 60) dealt once into two halves for Ladon v3: the planner reads attempts of fit_design only (`ladon/v3/panels.py`) |

The frozen challenge manifest also identifies 32 Terra comparator problems.
Keep whole theorem families together. Demonstration/training solutions must
not enter protected evaluation prompts; existing example eligibility checks
remain part of the suite. Do not regenerate partitions during routine cleanup.

For new decisions, omphalos and Ladon alike, use **two-sided p<0.10** with
exact theorem-clustered tests, preregistered, Holm within a declared family,
and report 90% descriptive intervals, effect sizes, total panel cost, cost per qualified
solve and coverage. Match all expected cells, retain platform failures in the
denominator, and cluster repeated seeds and duplicate theorem families.
Five all-favorable independent discordances can meet this significance
threshold (four one-sided); this is not a statistical-power guarantee.

The original ACE review retains p<0.05/95% intervals and its >=5-point
improvement requirement. The bounded study already used p<0.10/90% intervals.
Historical decisions stay identified by their original rules: legacy Ladon
nights were judged at p<0.05 and are not re-judged (hint #120, closed
2026-09-21, moved Ladon v2 to clustered alpha=0.10). Rigor comes from
replication: a training or pilot result at p<0.10 only earns a validation
run; statistical support needs p<0.10 on an independent panel
(validationX); changing a default also needs Guille.

Use `tools.analysis.paired_evaluation` for new grouped comparisons. Older
reporting scripts expose historical descriptive comparisons; pooling seeds
or reaching a discordance minimum does not establish power or equivalence.
Changing alpha does not change a cost budget or a minimum useful effect.

Prices are recomputed from recorded tokens using dated entries in
`runtime/model_registry.py`. Prepend rate changes; never rewrite old rates.
Distinguish billed-at-the-time costs from later repricing. Bare `make reprice`
reads every archive, testX ones included, so agents reprice an explicit
output root instead (as in the coverage cycle below); dated-rate differences
in its output are expected. The aggregate run is for Guille once testX opens.

## Verification and local records

Before handing back code, run Ruff on touched Python files, Omphalos
`make test`, direct `pyright -p examples/omphalos` and repository-root
`make pyright`. `make test` is testX-free: every Python step runs through
`tools/maintenance/guarded.py`, which installs the
`runtime/development_only.py` guard (it raises on any testX, protected
challenge or mixed-scope path and on importing the eager X loader).
`make test-final` holds the checks that need testX or the challenge
(partition and pool regeneration, loader-dependent tests); only Guille runs
it, when he opens testX for the final experiments. A failure elsewhere is reported separately rather than
silently changing another example. Verifier changes also need meaningful
bridge-parity cases; a first-three sample may miss multi-goal behavior.

AGENTS is canonical; never replace CLAUDE symlinks with copies. Current
local notes, closed-hint history and shared memory remain untracked.
Tracked files stay tracked after moving. The blanket Git exclude hides new
files, so review intentional new source files explicitly before staging.

HINTS contains unresolved work only. Closing an item moves its numbered
outcome to `docs/CLOSED_HINTS.md`; PROGRESS holds the important dated finding.
Allocate IDs across both files and preserve them on reopening. Neither
harness edits these records during an active Ladon night.

### Fixed-book coverage variants (2026-09-11)

The opt-in coverage campaign uses `python -m obsolete.experiments.coverage_experiment`
from this directory after sourcing `~/.config/omphalos/env.sh`. Both Claude
Code and Codex use the same commands; no harness driver or MCP dependency.
See `obsolete/experiments/campaigns/coverage_20260911/README.md` and its immutable
registration before resuming. A benchmark run is 40 problems at seed 0,
with $0.10 per problem; this campaign does not run a second seed.

D uses the ordinary grounded strategy with `coverage_policy(bank_file=...)`
and a context that includes only its frozen `demos/coverage.demo.yaml` as
additional examples. E uses `bounded_exploration=True` with `coverage_policy`
and the incumbent demonstration context. Use that matching policy: it routes
`ExploreProof` to the 4096-token nested prompting model. The ordinary model
keeps its 32768-token allowance. The shared sub-search limits are $.025,
six requests (three per branch), and 120 verifier seconds, all inside the
parent's limits. `nofail` returns the original search state if exploration
produces nothing usable. No default or ACE playbook has been changed.

`demos/exploration.demo.yaml` exercises checked continuation and fallback
navigation; `tests/test_coverage.py` checks inherited money/request limits.
Authoring uses a separate ledger; all actual prover comparisons and retries
belong to the experiment ledger. Do not repurchase completed runs or alter
frozen inputs to reinterpret their results.

Campaign findings and the final comparison are recorded in
[`RESULTS.md`](../obsolete/experiments/campaigns/coverage_20260911/RESULTS.md).

### Development-only coverage cycle (2026-09-11)

Guille forbids further testX access (the standing rule is in `AGENTS.md`,
*In force*). Use
`python -m obsolete.experiments.coverage_cycle_experiment` and
`make test-coverage-cycle`; these install the development-only guard before
imports. The shared minif2f_x module eagerly reads testX and is forbidden
in this workflow. Do not run aggregate partition checks or aggregate
repricing. Reprice only the explicit coverage_cycle_20260911 output root.
Both harnesses use the same runner and standard supervised launcher.

Four independent arms D2/E2/S/H implement hints 126/127/122/109, with 40
seed-0 training cells and 40 validation cells each. No test stage exists.
See `obsolete/experiments/campaigns/coverage_cycle_20260911/README.md` for the frozen
limits, manifests and interpretation. Existing policies remain the defaults.

The initial planning `make ladon-status` check was found to import the eager
X loader before the guard existed, reading testX's path list and checking
file existence. No theorem contents/results were read or used. See campaign
access_incident.json. Since then the legacy CLI imports `ladon.bench` lazily
(commit 8349f949), and since 2026-11-16 `make ladon-status` and
`make ladon-report` run through the guarded runner on both the legacy and
v2 paths, so they are safe to call; `tests/test_ladon_isolation.py` pins this.
