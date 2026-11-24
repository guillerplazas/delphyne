# Obsolete experiments (July to October 2026)

**Everything here is obsolete as an experiment.** It is the collection of
runs, scripts and reports made before the campaign of
[`docs/experiment_plan.md`](../docs/experiment_plan.md). Guille moved it
here on 2026-11-24: all runs are being redone through a new gateway, with
corrected programs and more models, and the old collection tells no
single story.

It is kept because it was paid for and because the plan was built on its
lessons.

## What it is still for

- **Evidence of the November proposal.** `report/experiment_proposal/`
  (which stays in the live tree) reads the audit's cell exports and the
  recorded conversations from here.
- **Planning figures.** Cost per attempt, how often a change would fire,
  the run-to-run band. Never as a control.
- **Deciding the route of an idea.** The plan sends an idea that showed an
  improvement here to the regular pipeline, and one that did not to Ladon
  (plan, *Ideas already tested*).
- **History.** What was run, with which program, and what was claimed.

## What it is not for

- **No run here is a control for a fresh run.** The billing party, the
  rates and the programs differ (plan, section 1).
- **Nothing is launched from here.** The scripts are a record of what
  ran. The account they billed has no funds.
- **New code does not import from here.** A tool that still reads these
  records names `OBSOLETE_ROOT` (`runtime/paths.py`), so the dependency
  is visible.

## Rules

- **Frozen.** These are paid measurements. Never edit or delete them;
  migrate with a script (`tools/maintenance/move_obsolete.py` is the one
  that made this folder).
- **Closed data stays closed.** Outputs of testX and of the protected ACE
  challenge are in here. The rule of `AGENTS.md` (*In force*) applies
  unchanged: do not read, list or mix them. The guard
  (`runtime/development_only.py`) matches these paths as before.
- **Paths are relative to this folder.** The tree below mirrors the
  project: `experiments/output/...`, `experiments/campaigns/...`,
  `report/ace_independent_audit/...`. A path written in an old report, a
  hash manifest, a memory entry, `HINTS.md` or `PROGRESS.md` before
  2026-11-24 is read from here.

## What is here

| Folder | Content |
|---|---|
| `experiments/<package>/`, `experiments/*.py` | The experiment scripts: baselines, ablations, the ACE campaigns, the independent audit |
| `experiments/output/` | Run folders of the launcher (130) |
| `experiments/campaigns/` | Campaign folders with ledgers, books and receipts (29) |
| `experiments/previous/` | Runs archived before August |
| `experiments/playbooks/` | Frozen ACE playbooks |
| `experiments/logs/` | Launcher logs up to 2026-11-20 |
| `report/` | The independent ACE audit, the ACE retrospective, four HTML reports |

The audit's long report (`report/ace_independent_audit/long_report.md`)
remains the naming standard for the recorded configurations (`AGENTS.md`,
*Canonical configuration*).

## What changed in the move

- **Data and reports:** nothing. They were renamed into this folder.
- **Scripts:** two mechanical rewrites, so that the tools and tests of
  the live tree keep working. Module names `experiments.<package>` became
  `obsolete.experiments.<package>`, and path strings of the moved folders
  gained the prefix `obsolete/`. The byte-exact scripts that the old hash
  manifests name are in the commit before the move.
- **Paths held in data:** a frozen configuration or a manifest still
  holds `experiments/...`. Code that opens such a path uses
  `runtime.paths.recorded`, which looks in this folder first. Only the
  lookups that `make test` exercises were changed
  (`experiments/ace/ace_bounded_experiment.py`, and
  `experiments/common/ace_model_campaign.py` in the live tree). Other
  scripts here may fail on such a path; they are a record and are not
  expected to run.
- **A consequence:** the old report generators that write a hash manifest
  would now record the new paths. Regenerating an old report is not
  supported; the reports here are final.

## What did not move

- Ladon: its code (`ladon/`), its runs and its reports. Guille decides
  about Ladon separately.
- The tools, tests, strategies and make targets that served these
  experiments. `docs/obsolete_audit_20261124.md` lists which of them
  nothing else uses; Guille decides each.
