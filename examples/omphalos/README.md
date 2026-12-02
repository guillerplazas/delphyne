# Omphalos

Omphalos studies reliable Rocq proof search on miniF2F using Delphyne.
The thesis focuses on **control and budgeting**: how strategies, search
policies, verified feedback and demonstrations affect cost and coverage.

## Start here

From this directory, with the project Python/Rocq environment active:

```sh
make test-unit            # deterministic Python checks, no model calls
make test-rocq            # local Rocq transport checks
make test-luna            # cached canonical example
make test                 # complete local suite and cached examples
make reprice              # audit recorded costs from token counts
```

On i34-gpu01, `~/.config/omphalos/env.sh` configures the environment.
See [usage and evaluation](docs/usage.md) for setup, experiment commands,
cache semantics, partition restrictions and verification.

## Strategies and current references

| Strategy | Purpose |
|---|---|
| [prove_standard.py](prove_standard.py) | Propose a whole proof, verify, revise from feedback |
| [prove_agentic.py](prove_agentic.py) | Add Rocq exploration tools and assisted verification |
| [prove_ace.py](prove_ace.py) | Learn and apply playbook advice through typed query roles |
| [prove_stall.py](prove_stall.py) | Stop repeated failed states under a policy cutoff |
| [prove_grounded.py](prove_grounded.py) | Compose verified advice, focused decisions and bounded tool operations |

The canonical cached baseline is Luna, `core`, reasoning `medium`,
Responses API and a $0.05 per-problem stopping budget. X experiments use
$0.10. Historical Terra configurations keep their original defaults so
existing archives retain their identities.

The bounded money+focused configuration is also retained as a budgeting
reference: 25/40 qualified solves at $0.6780 versus X3's 28/40 at $1.5238.
Guille accepted this cost/coverage trade-off; the original no-fewer-solves
experimental gate still failed. See the [ACE findings](docs/ace_review.md)
and [recorded acceptance](obsolete/experiments/campaigns/ace_bounded_20260908/acceptance.json).

## Layout

| Directory | Contents |
|---|---|
| `ace/` | Playbooks, evidence, triggers, repair mining, storage and deduplication |
| `runtime/` | Rocq bridge, model/pricing registry, skills, budgets and shared paths |
| `prompts/` | Baseline, ACE and grounded templates grouped by query role |
| `demos/`, `commands/` | Executable demonstrations and cached command examples |
| `experiments/` | The fresh runs (`fresh/`), shared launcher and configuration (`common/`), smoke entrypoints, Ladon's scripts |
| `obsolete/` | The experiments of July to October 2026 with their outputs, campaigns and reports: frozen, kept as evidence ([README](obsolete/README.md)) |
| `tools/` | Offline analysis, reports, data preparation and maintenance utilities |
| `tests/` | Deterministic unit and Rocq tests with their fixtures |
| `docs/`, `report/` | Usage/research documents and presentation reports |
| `benchmarks/`, `miniF2F/` | Partition definitions and the categorized Rocq benchmark |
| `ladon/` | Overnight orchestration, its instructions and historical night records |
| `memory/`, `papers/` | Local shared agent memory and reference papers |

Everything under `obsolete/` is paid research evidence: its contents are
preserved, and a path in an older record (`experiments/output/...`,
`report/ace_...`) is read relative to it. The outputs of Ladon and of the
fresh runs stay under `experiments/` and `report/`.
Scripts run as packages from this directory, for example
`python -m tools.analysis.decision_audit`; Make targets remain stable.

## Reading and development

- [Usage](docs/usage.md): current commands and evaluation conventions.
- [ACE findings](docs/ace_review.md): the completed review and bounded study.
- [Original thesis proposal](archive/thesis_proposal.md): obsolete (Hilbert
  adaptation); kept as a legacy record only.
- [Thesis document](latex-thesis/README.md): the LaTeX project, build commands and the
  rule that agents propose changes instead of editing it.
- Local-only [LINKS](docs/LINKS.md): references still needing study.

### Where things are recorded

Each record has one job. An idea starts in HINTS; trying it is logged in
PROGRESS; its outcome closes it into CLOSED_HINTS; its audited figures go to
memory; the full evidence stays in the reports. The files marked *local* are
gitignored.

| File | Answers | Contains | Does not contain |
|---|---|---|---|
| [HINTS.md](HINTS.md) (local) | What could we try next? | Open hints: hypothesis, motivation, priority (newest first) | Results of finished sub-experiments (link them) |
| [PROGRESS.md](PROGRESS.md) (local) | What did we decide or try, and why? | Dated decision log: changes, ideas tried (including rejected and retracted ones), rationale, trade-offs, a one-line outcome with a link. Earlier months in [docs/progress/](docs/progress/) | Result tables, 8-decimal costs, authorization text, check lists |
| [docs/CLOSED_HINTS.md](docs/CLOSED_HINTS.md) (local) | What happened to each idea? | Closed hints with ID, outcome and evidence link | Open work |
| [memory/](memory/MEMORY.md) (local) | What is the audited result, so it is not redone? | One file per campaign or fact, with a status tag; a grouped index | Current rules (those are in `AGENTS.md`) |
| [docs/*_authorizations_history.md](docs/omphalos_authorizations_history.md) | Exactly what was permitted, and when? | Closed authorizations (budgets, scope), verbatim | Outcomes (link the report) |
| [docs/thesis_decisions.md](docs/thesis_decisions.md) (local) | What does the thesis argue, on which evidence? | Thesis-level decisions and their evidence boundary | The campaign diary |
| `report/`, `obsolete/report/`, `docs/*_report.md`, campaign READMEs | Where is the full evidence? | Complete results, denominators, costs | — |
| [obsolete/](obsolete/README.md) | What was run before November 2026? | Scripts, outputs, campaigns and reports of the old experiments | Controls for fresh runs |
| [ladon/KEPT.md](ladon/KEPT.md) | Which program changes did Ladon produce, and where are they? | One card per idea that left Ladon: its switch, its file, its figures at each step; one line per idea judged and not kept. Generated from `ladon/v3/log.tsv` | Ideas of ACE (frozen books); rules (`ladon/AGENTS.md`) |
| [docs/experiment_plan.md](docs/experiment_plan.md) | What is proposed to run next? | Experiments, panels, models, cost, how each result is read; program fixes that come first | Results, authorizations |
| `AGENTS.md` (each scope) | What must an agent do now? | Rules in force, present tense | History (moved to the authorization histories) |
| [archive/](archive/) | What did a file say before curation? | Uncurated originals, such as `archive/progress-08-09.md` | — |

Both Claude Code and Codex use the canonical `AGENTS.md` instructions and
shared `memory/` index. `CLAUDE.md` is a symlink, never a second copy.
`make codex-setup` installs the existing profile; `make agents-check`
checks the shared setup. Ladon v2 runs from either harness but depends on
Codex: its model calls go through the Codex app-server login (a Claude provider
is future work). The legacy Claude-only nights are retired.

## Provenance

The 488 categorized problems derive from
[LLM4Rocq/miniF2F-rocq](https://github.com/LLM4Rocq/miniF2F-rocq).
The standing architectural reference is the
[Delphyne paper](https://arxiv.org/abs/2502.05310).
Benchmark statements and vendored Rocq reference material are not edited
as part of ordinary Omphalos development.
