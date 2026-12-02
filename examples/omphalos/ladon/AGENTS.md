# AGENTS.md — examples/omphalos/ladon

Ladon is the autonomous research loop (`README.md` here). Canonical
file for every agent harness; `CLAUDE.md` here is a symlink to it.

**Precedence.** This file is the authority for Ladon work: anything inside
`ladon/` and any Ladon campaign, from either harness. Its *In force* block
governs there; the omphalos `../AGENTS.md` rules apply to Ladon only where
this file says so.

## In force (as of 2026-11-25)

- **Current Ladon is v3** (built 2026-11-25, probes only):
  [`v3/README.md`](v3/README.md); the planner, an agent session, follows [`v3/PROGRAM.md`](v3/PROGRAM.md); `python -m ladon.v3`
  judges; runs go through the KIT gateway. Ladon v2 and the legacy
  nights are retired: frozen, never imported.
- **Only probes ran.** Every launch needs Guille's authorization; the
  docstring of its script is the registration
  (`experiments/fresh/l0_calibration.py`, `l1_search.py`,
  `l1_independent.py`). The first campaign is supervised: stop after
  every gate and report.
- **Scope: the program, never the prompt** (`../AGENTS.md`, *Two threads,
  two evaluations*). A candidate is a program variant
  (`experiments/fresh/programs.py`); it edits no template and no book.
- **One baseline**: `experiments/fresh/models.py`,
  `candidate(<model>).job` (`fresh_solver`, proofs as written, 32
  requests, no playbook), never the completion agent. A candidate's cell
  differs from it in `program` alone.
- **What measures is frozen** (`v3/guard.py`, `python -m ladon.v3
  freeze`): baseline program, templates, panels, tariff, judge. The
  planner writes only in `v3/candidates/` and `v3/ideas.tsv`. A fix to a
  frozen file goes to every configuration and starts a new campaign.
- **Data.** Search on `fit_design` (the planner reads attempts) and
  `fit_screen` (totals only); independent tests on `check` (totals and
  verdicts). Failures on the last two are never mined. testX and the ACE
  challenge stay closed under the full omphalos rule.
- **Reading a comparison** (`v3/verdict.py`): the omphalos statistics
  rule with registered looks (2, 4, 8 draws per arm, the level divided
  among them). Cost first, at the reference tariff, proofs beside it.
  Outcomes: supported, promising, unclear, no effect shown, harmful. **An
  idea inside the noise gets its next look; only a harmful one is
  closed.** No unregistered look; no verdict on incomplete data. Nothing
  on `fit_screen` or `check` is a thesis result.
- **Each idea alone before any merge**: I1 alone against the baseline,
  I2 on the other models, then merges of Ladon's ideas (I3), then the
  plan's X1 with ACE. A merge is compared with each part.
- **Results**: [`KEPT.md`](KEPT.md), one card per idea that left Ladon
  (switch, file, figures), generated from `v3/log.tsv`. Look there first.
- **Commits:** only when Guille asks. A candidate folder is never deleted
  or rewritten after its first gate. No default promotion on your own.
- **Repair autonomy** (Guille, 2026-09-28): within an authorized campaign
  fix routine failures and record them; ask about budget, scope, closed
  data, a frozen file or a registration.
- **Hints:** as in omphalos; the search's ideas are in `v3/ideas.tsv`.
- **Verification:** as in omphalos; never `make test-final`.

## History

Closed Ladon campaigns (2026-09-21 to 2026-10-02), the verbatim v2 approval
and the legacy rules: `../docs/ladon_authorizations_history.md`.
