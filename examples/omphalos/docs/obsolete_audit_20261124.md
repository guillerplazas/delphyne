# What stayed after the move to `obsolete/`: an audit (2026-11-24)

**Status: proposal. Nothing listed here has been moved.** Guille decides
each cut.

**Why.** On 24 November the experiments of July to October, their data and
their reports moved to `obsolete/` (`obsolete/README.md`). The tools,
tests, strategies and make targets that served them stayed, so that
`make test` covers what it covered before. Guille asked for an audit of
what stayed, because much of it was written by coding assistants for one
campaign and may serve nothing now.

## Result

| What | Used by the new plan | Ladon only | Only by the cached command tests | Only by its own tests | By nothing live |
|---|---|---|---|---|---|
| Python modules outside `tests/` | 49 | 7 | 14 | 12 | 118 |
| Lines | 19,300 | 2,700 | 4,200 | 5,600 | 33,200 |

- **Tests (101 files):** 30 test code of the new plan or of the platform,
  26 are Ladon's, 38 import an obsolete experiment (8 of them run in
  `make test`), 7 test a module that nothing else uses (2 in `make test`).
- **Make targets (124):** 12 make up `make test`; 59 run an obsolete
  script; 19 run a tool that nothing else uses; 11 are Ladon's.
- **The largest block** is `tools/reports/`: 55 report generators, 20,000
  lines, each written for one campaign whose report is final.

## Method

A module is *used* if it can be reached, by imports, from one of four
starting points:

1. **The new plan:** `experiments/fresh/`, the matrix and sequence tools,
   the November proposal's generator (`tools/reports/experiment_proposal.py`),
   the gateway check, bridge parity, and the maintenance tools every
   session runs (`agents_check`, `guarded`, `codex_setup`, `stop_launches`,
   the thesis tools).
2. **Ladon:** everything under `ladon/` and `experiments/ladon/`. It waits
   for Guille's decision, so nothing it reaches is proposed for a move.
3. **The cached command tests:** the strategies `delphyne.yaml` loads for
   the seven single-problem runs of `make test`.
4. **`make test`:** a module that only its own test reaches is counted
   apart. A test is not a use.

Imports inside functions and module names given as strings are followed.
Templates, demonstrations and documents are handled by hand below. The
script that produced the tables is not kept; the method is short enough to
repeat.

**Limits.** Reachability is not need. A module the new plan reaches may
still carry dead functions, and a module nothing reaches may hold the only
record of how a result was computed. The proposal column is a starting
point, not a verdict.

## Proposals that need a second look

- **`prove_economy`** holds the history-drop wrapper (`SessionWindow`)
  that the plan's H1 is modelled on. Keep it until H1 is built on the
  fresh solver.
- **`ace/rocq_snippets` and `ace/ace_verified_snippets`** are the lesson
  check the plan's V1 needs (plan, section 2, P9). Keep them.
- **The book learner.** The plan's F1 needs a learner that writes a book.
  The recorded ones are `obsolete/experiments/ace/ace_adaptation.py` and
  the audit's package. A fresh one has to be written when F1 is
  registered; `prove_ace` and `ace/` are what it would build on.
- **`ace/ace_store`** now points its default playbook folder at
  `obsolete/experiments/playbooks`. A new book must be frozen in its
  campaign folder (`campaign.Job.book_file`), not written there.
- **`experiments/common/ace_model_campaign`** stays in the live tree and
  imports from `obsolete/`. It belongs with the experiment it serves.
- **`tools/analysis/reprice`** prices the old OpenAI account's archives.
  Fresh runs are priced by `kit_gateway_cost`. It is listed as used by
  nothing; `AGENTS.md` still names `make reprice` as a guard.
- **Eight tests of `make test` import an obsolete experiment.** Moving
  them shrinks the gate. They test old campaign code, and through it
  parts of `ace/` and of the strategies.

## By area

Columns: what still uses the module, and the proposal. "Move" means to
`obsolete/`, beside the experiment it served.

### `strategies`

**Used by the new plan (3):** `prove_ace`, `prove_agentic`, `prove_standard`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `prove_applicability` | 334 | the cached single-problem tests of `make test` (`delphyne.yaml`); 2 test file(s) in `make test`; other candidates: `ace_applicability_report`, `change_control_report`, `prove_change_control`, `prove_continuation`… | keep while the command tests stay |
| `prove_change_control` | 169 | the cached single-problem tests of `make test` (`delphyne.yaml`); 2 test file(s) in `make test`; other candidates: `change_control_report` | keep while the command tests stay |
| `prove_continuation` | 216 | the cached single-problem tests of `make test` (`delphyne.yaml`); 1 test file(s) in `make test`; other candidates: `prove_applicability`, `prove_continuation_v2`, `prove_coverage`, `prove_coverage_cycle`… | keep while the command tests stay |
| `prove_coverage` | 430 | the cached single-problem tests of `make test` (`delphyne.yaml`); 1 test file(s) in `make test`; other candidates: `prove_coverage_cycle`, `prove_grounded`; 2 obsolete script(s) | keep while the command tests stay |
| `prove_coverage_cycle` | 322 | the cached single-problem tests of `make test` (`delphyne.yaml`); 1 test file(s) outside `make test`; other candidates: `coverage_cycle_audit`, `prove_coverage`, `prove_grounded`; 1 obsolete script(s) | keep while the command tests stay |
| `prove_grounded` | 1141 | the cached single-problem tests of `make test` (`delphyne.yaml`); 6 test file(s) in `make test`; other candidates: `ace_role_demos`, `ace_role_revision_demos`, `ace_sanitized`, `coverage_cycle_audit`…; 8 obsolete script(s) | keep while the command tests stay |
| `prove_stall` | 159 | the cached single-problem tests of `make test` (`delphyne.yaml`) | keep while the command tests stay |
| `prove_ace_learning` | 809 | 1 test file(s) outside `make test`; other candidates: `ace_learning_data`, `ace_learning_fixtures`; 4 obsolete script(s) | move |
| `prove_ace_role_revision` | 677 | 2 test file(s) outside `make test`; other candidates: `ace_learning_data`, `ace_role_revision_demos`, `prove_ace_learning`; 4 obsolete script(s) | move |
| `prove_ace_roles` | 469 | 3 test file(s) outside `make test`; other candidates: `ace_role_demos`, `campaign_pause`, `prove_ace_learning`, `prove_ace_role_revision`; 5 obsolete script(s) | move |
| `prove_capacity` | 118 | 1 obsolete script(s) | move |
| `prove_continuation_v2` | 61 | 1 test file(s) outside `make test` | move |
| `prove_economy` | 176 | 3 test file(s) outside `make test`; other candidates: `ace_sanitized`; 6 obsolete script(s) | move |
| `prove_evidence` | 166 | 1 test file(s) outside `make test`; other candidates: `resource_completion_evidence`; 7 obsolete script(s) | move |
| `prove_resource_completion` | 121 | 1 test file(s) outside `make test`; other candidates: `campaign_pause`; 7 obsolete script(s) | move |
| `prove_snippets` | 373 | 4 test file(s) outside `make test`; other candidates: `prove_ace_learning`, `prove_ace_role_revision`, `prove_ace_roles`, `prove_writer_drafts`…; 3 obsolete script(s) | move; imports from `obsolete/` |
| `prove_writer_drafts` | 365 | 3 test file(s) outside `make test`; other candidates: `ace_role_demos`, `prove_ace_learning`, `prove_ace_role_revision`, `prove_ace_roles`…; 7 obsolete script(s) | move |
| `prove_writer_receipts` | 189 | 1 test file(s) outside `make test`; other candidates: `role_contracts`; 6 obsolete script(s) | move |


### `ace`

**Used by the new plan (3):** `ace_evidence`, `ace_playbook`, `ace_triggers`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `ace_applicability` | 246 | the cached single-problem tests of `make test` (`delphyne.yaml`); 4 test file(s) in `make test`; other candidates: `ace_applicability_report`, `ace_mechanisms_audit`, `change_control_report`, `change_progress`…; 1 obsolete script(s) | keep while the command tests stay |
| `ace_goal_visibility` | 158 | the cached single-problem tests of `make test` (`delphyne.yaml`); 1 test file(s) outside `make test`; other candidates: `prove_grounded` | keep while the command tests stay |
| `ace_grounded` | 486 | the cached single-problem tests of `make test` (`delphyne.yaml`); 7 test file(s) in `make test`; other candidates: `ace_applicability`, `ace_applicability_report`, `ace_goal_visibility`, `ace_polish_report`…; 7 obsolete script(s) | keep while the command tests stay |
| `change_progress` | 131 | the cached single-problem tests of `make test` (`delphyne.yaml`); 2 test file(s) in `make test`; other candidates: `change_control_report`, `prove_continuation`; 1 obsolete script(s) | keep while the command tests stay |
| `rocq_snippets` | 206 | the cached single-problem tests of `make test` (`delphyne.yaml`); 7 test file(s) outside `make test`; other candidates: `ace_learning_audit`, `ace_learning_data`, `ace_learning_fixtures`, `ace_learning_results`…; 8 obsolete script(s) | keep while the command tests stay |
| `ace_verified_snippets` | 163 | 2 test file(s) outside `make test`; other candidates: `ace_capacity_quality`, `prove_evidence`, `resource_completion_evidence`; 1 obsolete script(s) | move |
| `learning_contracts` | 341 | 1 test file(s) outside `make test`; other candidates: `ace_learning_audit`, `ace_learning_data`, `ace_learning_fixtures`, `prove_ace_learning`; 1 obsolete script(s) | move |
| `role_contracts` | 148 | 4 test file(s) outside `make test`; other candidates: `ace_learning_data`, `ace_role_demos`, `ace_role_revision_demos`, `learning_contracts`…; 4 obsolete script(s) | move |
| `role_revision` | 521 | 3 test file(s) outside `make test`; other candidates: `ace_learning_audit`, `ace_learning_data`, `ace_learning_fixtures`, `ace_learning_results`…; 4 obsolete script(s) | move |
| `terminal_evidence` | 168 | 3 test file(s) outside `make test`; other candidates: `ace_role_demos`, `ace_role_revision_demos`, `prove_ace_learning`, `prove_ace_role_revision`…; 4 obsolete script(s) | move |
| `ace_dedup` | 220 | 1 test file(s) in `make test`; 3 obsolete script(s) | move with its tests |
| `ace_repairs` | 362 | 1 test file(s) in `make test`; other candidates: `make_digest_table`; 1 obsolete script(s) | move with its tests |
| `ace_store` | 280 | 1 test file(s) in `make test`; 2 obsolete script(s) | move with its tests |


### `runtime`

**Used by the new plan (14):** `admission_events`, `campaign_budget`, `development_only`, `interaction`, `model_registry`, `paths`, `proof_blocks`, `proof_safety`, `pytanque_utils`, `replay_admission`, `rocq_server`, `skills`, `stall`, `tool_budget`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `continuation_output` | 95 | the cached single-problem tests of `make test` (`delphyne.yaml`); 1 test file(s) outside `make test`; other candidates: `prove_ace_roles`, `prove_continuation_v2`, `prove_coverage`, `prove_resource_completion` | keep while the command tests stay |
| `grounded_control` | 141 | the cached single-problem tests of `make test` (`delphyne.yaml`); 2 test file(s) in `make test`; other candidates: `prove_change_control`, `prove_continuation`, `prove_continuation_v2`, `prove_coverage`… | keep while the command tests stay |
| `ace_learning_scope` | 82 | 1 test file(s) outside `make test`; other candidates: `ace_learning_artifacts`, `ace_learning_audit`, `ace_learning_data`, `ace_learning_failures`…; 1 obsolete script(s) | move |
| `ace_revision_scope` | 93 | 1 test file(s) outside `make test`; other candidates: `ace_revision_results`; 1 obsolete script(s) | move |
| `ace_role_journal` | 98 | 2 test file(s) outside `make test`; other candidates: `ace_learning_data`, `prove_ace_learning`, `prove_ace_role_revision`; 5 obsolete script(s) | move |
| `ace_roles_scope` | 119 | 3 test file(s) outside `make test`; other candidates: `ace_role_demos`, `ace_role_revision_demos`, `ace_roles_results`; 1 obsolete script(s) | move |
| `campaign_pause` | 91 | 2 test file(s) outside `make test`; other candidates: `prove_ace_learning`, `prove_ace_role_revision`, `prove_economy`; 9 obsolete script(s) | move |
| `completion_scope` | 126 | 2 test file(s) outside `make test`; other candidates: `resource_completion_evidence`, `resource_completion_results`, `snippet_scope`; 1 obsolete script(s) | move |
| `runtime_profiles` | 73 | other candidates: `ace_model_campaign`, `bench_ace_runtime`; 22 obsolete script(s) | move |
| `snippet_scope` | 66 | 4 test file(s) outside `make test`; other candidates: `reducer_tool_study`, `snippet_checks`, `snippet_demos`, `snippet_results`…; 3 obsolete script(s) | move |
| `campaign_embeddings` | 84 | 1 test file(s) in `make test`; other candidates: `ace_dedup` | move with its tests |


### `experiments/common`

**Used by the new plan (4):** `ace_pool`, `miniF2F_bench`, `minif2f_x`, `omphalos_launch`.

**Used by Ladon only, decide with Ladon (3):** `ace_bench`, `ace_pools`, `ace_x_eval`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `ace_learning_io` | 115 | other candidates: `ace_learning_results`; 7 obsolete script(s) | move |
| `ace_model_campaign` | 709 | 1 test file(s) in `make test`; 5 obsolete script(s) | move with its tests; imports from `obsolete/` |


### `experiments/smoke`

**Used by the new plan (1):** `kit_gateway_smoke`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `smoke_launch_experiment` | 46 | nothing | move |


### `tools/analysis`

**Used by the new plan (15):** `arm_names`, `audit_cells`, `bridge_parity`, `cascade`, `cell_records`, `failure_analysis`, `family_coverage`, `matrix`, `name_origin`, `noise_floor`, `paired_evaluation`, `rule_use`, `savings`, `stop_rule_replay`, `trace_facts`.

**Used by Ladon only, decide with Ladon (1):** `decision_audit`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `ace_economy_audit` | 213 | nothing | move; imports from `obsolete/` |
| `ace_learning_artifacts` | 140 | nothing | move; imports from `obsolete/` |
| `ace_learning_audit` | 146 | nothing | move; imports from `obsolete/` |
| `ace_learning_failures` | 204 | nothing | move; imports from `obsolete/` |
| `ace_power` | 74 | nothing | move |
| `analyze_probing` | 426 | nothing | move |
| `bench_ace_runtime` | 180 | nothing | move |
| `bench_rocq` | 152 | nothing | move |
| `budget_ablation` | 590 | other candidates: `ace_cap_report`, `ace_report_data`, `ace_x_report_data` | move |
| `compute_repeat_audit` | 113 | nothing | move |
| `export_economy_receipts` | 128 | 1 obsolete script(s) | move; imports from `obsolete/` |
| `goal_cap_audit` | 168 | nothing | move |
| `grounded_failure_audit` | 244 | nothing | move |
| `replay_economy` | 153 | 4 obsolete script(s) | move; imports from `obsolete/` |
| `replay_with_budget` | 369 | nothing | move |
| `reprice` | 527 | other candidates: `ace_attribution_diagnosis` | move |
| `ace_diagnosis` | 993 | 1 test file(s) in `make test` | move with its tests |


### `tools/data`

**Used by the new plan (1):** `ace_review_benchmark`.

**Used by Ladon only, decide with Ladon (2):** `make_partitions`, `make_pool`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `ace_learning_data` | 272 | other candidates: `ace_learning_fixtures`; 1 obsolete script(s) | move; imports from `obsolete/` |
| `ace_learning_fixtures` | 429 | other candidates: `ace_learning_data` | move; imports from `obsolete/` |
| `ace_role_demos` | 182 | nothing | move; imports from `obsolete/` |
| `ace_role_revision_demos` | 284 | 1 test file(s) outside `make test` | move; imports from `obsolete/` |
| `coverage_demo_repairs` | 48 | 1 obsolete script(s) | move |
| `grounded_demos` | 184 | nothing | move |
| `make_digest_table` | 186 | nothing | move |
| `materialize_demo` | 133 | nothing | move |
| `prepare_control_cycle_grounded` | 176 | other candidates: `ace_polish_report` | move |
| `prepare_grounded` | 178 | other candidates: `ace_polish_report`, `grounded_report` | move |
| `snippet_demos` | 163 | nothing | move; imports from `obsolete/` |
| `writer_draft_demos` | 60 | nothing | move; imports from `obsolete/` |


### `tools/maintenance`

**Used by the new plan (7):** `agents_check`, `codex_setup`, `guarded`, `move_obsolete`, `stop_launches`, `thesis_guard`, `thesis_setup`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `ace_thesis_kernel` | 69 | 1 test file(s) outside `make test`; 1 obsolete script(s) | move; imports from `obsolete/` |
| `ace_thesis_recovery` | 413 | 1 test file(s) outside `make test`; other candidates: `ace_thesis_validation_recovery` | move; imports from `obsolete/` |
| `ace_thesis_validation_recovery` | 122 | 1 test file(s) outside `make test` | move; imports from `obsolete/` |
| `ace_x_status` | 110 | nothing | move |
| `continue_ace_review` | 140 | nothing | move; imports from `obsolete/` |
| `probe_responses_api` | 171 | nothing | move |
| `rename_toolset` | 104 | nothing | move |
| `snippet_setup_repair` | 79 | nothing | move; imports from `obsolete/` |
| `snippet_transport_repair` | 128 | nothing | move; imports from `obsolete/` |


### `tools/reports`

**Used by the new plan (1):** `experiment_proposal`.

**Used by Ladon only, decide with Ladon (1):** `ladon_mechanism_exposure`.

| Module | Lines | What still uses it | Proposal |
|---|---|---|---|
| `ace_attribution_admission` | 129 | nothing | move; imports from `obsolete/` |
| `ace_attribution_diagnosis` | 837 | 1 test file(s) outside `make test`; other candidates: `ace_attribution_admission`, `ace_capacity_quality` | move; imports from `obsolete/` |
| `ace_attribution_report` | 538 | other candidates: `ace_attribution_diagnosis`, `ace_capacity_quality`, `ace_capacity_report`; 3 obsolete script(s) | move; imports from `obsolete/` |
| `ace_cap_report` | 173 | nothing | move |
| `ace_capacity_inventory` | 192 | nothing | move; imports from `obsolete/` |
| `ace_capacity_plots` | 132 | nothing | move |
| `ace_capacity_preflight` | 90 | nothing | move; imports from `obsolete/` |
| `ace_capacity_quality` | 270 | nothing | move; imports from `obsolete/` |
| `ace_capacity_replay` | 262 | nothing | move; imports from `obsolete/` |
| `ace_capacity_report` | 567 | nothing | move; imports from `obsolete/` |
| `ace_capacity_synthesis` | 351 | nothing | move; imports from `obsolete/` |
| `ace_economy_figures` | 124 | nothing | move; imports from `obsolete/` |
| `ace_economy_reassessment` | 195 | 1 test file(s) outside `make test` | move |
| `ace_economy_results` | 424 | 1 test file(s) outside `make test`; other candidates: `ace_economy_validation`; 2 obsolete script(s) | move; imports from `obsolete/` |
| `ace_economy_validation` | 159 | nothing | move; imports from `obsolete/` |
| `ace_learning_results` | 488 | 1 test file(s) outside `make test`; other candidates: `ace_learning_artifacts`, `ace_learning_failures`; 1 obsolete script(s) | move; imports from `obsolete/` |
| `ace_mechanisms_audit` | 299 | other candidates: `coverage_audit` | move; imports from `obsolete/` |
| `ace_meeting_materials` | 874 | nothing | move |
| `ace_report` | 206 | nothing | move |
| `ace_report_data` | 354 | nothing | move |
| `ace_retrospective` | 1459 | 1 test file(s) outside `make test` | move |
| `ace_review_report` | 361 | other candidates: `continue_ace_review` | move; imports from `obsolete/` |
| `ace_revision_results` | 326 | 1 test file(s) outside `make test`; 1 obsolete script(s) | move; imports from `obsolete/` |
| `ace_roles_results` | 589 | 1 test file(s) outside `make test` | move; imports from `obsolete/` |
| `ace_sanitized` | 786 | 1 test file(s) outside `make test` | move; imports from `obsolete/` |
| `ace_thesis` | 410 | 1 test file(s) outside `make test`; other candidates: `ace_thesis_retrospective`, `ace_x3_forensics`; 2 obsolete script(s) | move; imports from `obsolete/` |
| `ace_thesis_audit` | 476 | nothing | move; imports from `obsolete/` |
| `ace_thesis_figures` | 135 | nothing | move; imports from `obsolete/` |
| `ace_thesis_retrospective` | 429 | 1 test file(s) outside `make test`; other candidates: `ace_thesis_figures` | move; imports from `obsolete/` |
| `ace_x3_forensics` | 281 | 1 test file(s) outside `make test`; 3 obsolete script(s) | move; imports from `obsolete/` |
| `ace_x_report_data` | 1457 | nothing | move |
| `control_cycle_report` | 116 | nothing | move |
| `coverage_audit` | 150 | nothing | move; imports from `obsolete/` |
| `coverage_cycle_audit` | 245 | nothing | move; imports from `obsolete/` |
| `cvt_report` | 164 | nothing | move |
| `export_ace_review` | 169 | nothing | move |
| `freeze_control_cycle` | 78 | nothing | move |
| `frontier_report` | 139 | nothing | move |
| `grounded_report` | 453 | other candidates: `ace_applicability_report`, `ace_model_campaign`, `ace_polish_report`, `change_control_report`…; 1 obsolete script(s) | move; imports from `obsolete/` |
| `ladon_continuation_review` | 146 | nothing | move |
| `ladon_history_exposure` | 183 | nothing | move |
| `ladon_live` | 230 | nothing | move |
| `ladon_periodic_output` | 153 | nothing | move |
| `ladon_writing_brief` | 1345 | nothing | move |
| `ladon_writing_history` | 293 | other candidates: `ladon_writing_brief` | move |
| `plot_ace_review` | 113 | nothing | move |
| `reducer_tool_study` | 290 | 3 test file(s) outside `make test` | move; imports from `obsolete/` |
| `report_chart_data` | 569 | nothing | move |
| `resource_completion_evidence` | 121 | nothing | move; imports from `obsolete/` |
| `resource_completion_results` | 180 | nothing | move; imports from `obsolete/` |
| `responses_report` | 408 | nothing | move |
| `snippet_checks` | 140 | nothing | move; imports from `obsolete/` |
| `snippet_results` | 355 | other candidates: `writer_draft_results`, `writer_receipt_results` | move; imports from `obsolete/` |
| `writer_draft_results` | 311 | nothing | move; imports from `obsolete/` |
| `writer_receipt_results` | 253 | nothing | move; imports from `obsolete/` |
| `ace_applicability_report` | 685 | 2 test file(s) in `make test`; other candidates: `change_control_report`; 1 obsolete script(s) | move with its tests; imports from `obsolete/` |
| `ace_polish_report` | 691 | 1 test file(s) in `make test` | move with its tests; imports from `obsolete/` |
| `change_control_report` | 598 | 3 test file(s) in `make test`; 5 obsolete script(s) | move with its tests; imports from `obsolete/` |
| `ladon_cohort` | 287 | 1 test file(s) in `make test` | move with its tests |
| `ladon_development_report` | 211 | 1 test file(s) in `make test` | move with its tests |
| `stall_report` | 524 | 1 test file(s) in `make test` | move with its tests |


### `tests/`

| Group | Files | In `make test` | Lines | Proposal |
|---|---|---|---|---|
| Ladon | 26 | 26 | 8,662 | decide with Ladon |
| imports an obsolete experiment | 38 | 8 | 8,701 | move with the experiment |
| tests code of the new plan or the platform | 30 | 25 | 6,623 | keep |
| tests a candidate module | 7 | 2 | 519 | move with the module |

*Imports an obsolete experiment* (bold: in `make test`): **ace_applicability**, **ace_contenders**, **ace_driver**, **ace_mechanisms**, **ace_models**, **ace_repair_loop**, **change_control**, **control_cycle**, ace_attribution, ace_capacity, ace_economy, ace_learning, ace_repair_loop_final, ace_revision_campaign, ace_role_revision, ace_roles, ace_roles_reporting, ace_sanitized, ace_sanitized_headroom, ace_thesis, coverage_cycle, coverage_final, economy_budget, economy_recovery, economy_refinement, economy_refinement_report, economy_scope, economy_session, economy_transport, resource_completion, snippet_tool, terminal_evidence, thesis_kernel, thesis_recovery, thesis_validation_recovery, writer_drafts, writer_receipts, x3_reproduction.

*Tests a candidate module* (bold: in `make test`): **ace_repairs**, **change_control_rocq**, ace_retrospective, ace_sanitized_report, economy_reassessment, reducer_tool_study, thesis_reporting.


### Make targets

| Group | Targets |
|---|---|
| no Python module (aliases, thesis, housekeeping) (12) | `.PHONY`, `ace-x-matrix`, `clean`, `clean-experiments`, `launch-status`, `regen-ace-trig-cache`, `regen-command-caches`, `regen-stall-cache`, `sweep-train`, `thesis`, `thesis-clean`, `thesis-watch` |
| run an obsolete script (59) | `ace-adapt`, `ace-adapt-variant`, `ace-eval`, `ace-repairs`, `ace-test`, `ace-triggers`, `ace-x-adapt`, `ace-x-plan`, `ace-x-replay`, `ace-x-test`, `ace-x-val-trig`, `ace-x-validation`, `ace-x3-adapt`, `ace-x3-e3-adapt`, `ace-x3-e3-val`, `ace-x3-online-s0`, `ace-x3-online-s1`, `ace-x3-strong-adapt`, `ace-x3-strong-test`, `ace-x3-strong-val`, `ace-x3-test`, `ace-x3-test-offline`, `ace-x3-val-mono`, `ace-x3-val-noreflect`, `ace-x3-val-offline`, `ace-x3-validation`, `ace-x4-adapt`, `ace-x4-online-s0`, `ace-x4-test-offline`, `ace-x4-val-offline`, `ace-x5-adapt`, `ace-x5-test-offline`, `ace-x5-val-offline`, `defs-arm`, `replay-train-agentic`, `replay-train-standard`, `stall-arm`, `summary-probing-test`, `summary-probing-validation`, `summary-test`, `summary-train`, `summary-validation`, `summary-x-test`, `summary-x-train`, `summary-x-validation`, `sweep-luna-cvt`, `sweep-luna-train`, `sweep-probing-test`, `sweep-probing-validation`, `sweep-responses-test`, `sweep-responses-train`, `sweep-responses-validation`, `sweep-test`, `sweep-train-agentic`, `sweep-train-standard`, `sweep-validation`, `sweep-x-test`, `sweep-x-train`, `sweep-x-validation` |
| run a candidate tool (19) | `ace-cap`, `ace-diagnosis`, `ace-report`, `ace-report-data`, `ace-x-status`, `bench-rocq`, `budget-ablation`, `budget-replay`, `cvt-report`, `luna-cap`, `probe-responses`, `report-data`, `reprice`, `reprice-archive`, `reprice-write`, `responses-report`, `stall-parity`, `stall-tune`, `x-cap` |
| run kept code (11) | `ace-failures`, `bridge-parity`, `codex-setup`, `decision-audit`, `launches`, `stop`, `test-coverage-cycle`, `test-final`, `thesis-doctor`, `thesis-guard-setup`, `thesis-import` |
| in `make test` (12) | `agents-check`, `ladon-test`, `test`, `test-ace`, `test-ace-trig`, `test-agentic`, `test-luna`, `test-probing`, `test-rocq`, `test-stall`, `test-standard`, `test-unit` |
| Ladon (11) | `ladon-dry`, `ladon-night`, `ladon-partition`, `ladon-preflight`, `ladon-report`, `ladon-resume`, `ladon-selftest`, `ladon-status`, `ladon-v2`, `summary-x-ladon`, `sweep-x-ladon` |

### Templates, demonstrations, commands

| Item | Used by | Proposal |
|---|---|---|
| `prompts/baselines/{agentic,standard}`, `prompts/ace/generation`, `prompts/shared` | the fresh solver | keep |
| `prompts/ace/adaptation`, `prompts/ace/role_skills*` | the recorded book learners | keep until the fresh learner of F1 exists, then decide |
| `prompts/grounded/*` | `prove_grounded` and its campaigns | move with `prove_grounded` |
| `demos/agentic.demo.yaml`, `standard.demo.yaml` | the fresh solver, Ladon, the command tests | keep |
| `demos/grounded`, `polished`, `applicability` | the command tests' configuration, old report generators | keep while the command tests stay |
| the ten other demonstration files | tests and data tools of single campaigns | move with them |
| `commands/prove_one_{standard,agentic,probing,luna,ace,ace_triggered,stall}` | `make test` | keep, or cut the gate with the strategies |
| `commands/prove_one_kit_{luna,local}` | the gateway check of 20 November | keep |
| `commands/prove_one_agentic_responses`, `commands/previous/` | nothing | move |

### Documents

| Group | Files | Proposal |
|---|---|---|
| `docs/ace_*.md` (11: reports and protocols of the ACE campaigns) | 2,853 lines | move to `obsolete/docs/`; `memory/` keeps the index |
| `docs/ladon_*.md` (13) and its bibliography | 2,285 lines | decide with Ladon |
| `docs/omphalos_authorizations_history.md`, `docs/ladon_authorizations_history.md` | closed authorizations | keep: `AGENTS.md` points at them |
| `docs/context_*_20261116.md` (3) | the record of the instruction cuts | keep |
| `docs/usage.md` | sections on sweeps, ACE-X and the coverage campaigns describe obsolete runs | shorten once the targets are decided |
| `Makefile` | about 400 lines of targets that run obsolete scripts | move to a make file inside `obsolete/`, not included by default |

## If Guille approves the moves

One step per area, each with `make test` before and after, in this order:
report generators and data tools; the strategies and `ace/` modules that
nothing live uses; their tests and make targets; documents. The modules
reached only by the command tests go last, with a decision on whether
`make test` keeps those seven runs.
