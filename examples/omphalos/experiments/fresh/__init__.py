"""
Programs and campaign plumbing for the fresh runs of
`docs/experiment_plan.md` (proposal of 2026-11-23).

Why a new package: the plan's runs are all new, on new models, through
the KIT gateway. The recorded baseline (B0) exists only inside the
independent audit's package, bound to that campaign's paths, ledger and
OpenAI endpoint. This package holds one definition of the solver for new
campaigns, with the corrections the plan lists in its section 2 applied
to every configuration:

- `solver`: the baseline and the completion agent as one strategy, the
  conversation loop that checks a proof sent with a tool call, the
  proof-block reader, bounded verifier feedback, and the policy.
- `panels`: the problem panels by the role the plan gives them. testX and
  the protected challenge are never named here.
- `campaign`: configurations, cells, the ledger and the launcher.
- `recheck`: the independent re-check of every reported proof.
- `records`: the matrix of attempts read from a finished run.
- `programs`: what a cell runs when it does not run the baseline: one
  change to the program, written by Ladon (`ladon/v3/README.md`). The
  solver gives it two hooks (`solve`, `halt` and `sent`) and one policy
  wrapper (`fresh_policy`).
- `models`: one row per model, and the baseline cell of each. Every
  control of every experiment is built from it.
- The registered campaigns: `q0_qualification`, `e1_matrix`, and Ladon's
  `l0_calibration`, `l1_search`, `l1_independent`.

Nothing here has been run against a model. Launching anything needs
Guille's authorization (`AGENTS.md`, *Running experiments*).
"""
