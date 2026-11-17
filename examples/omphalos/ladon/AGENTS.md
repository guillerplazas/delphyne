# AGENTS.md — examples/omphalos/ladon

Ladon is the autonomous research loop (`README.md` here). Canonical
file for every agent harness; `CLAUDE.md` here is a symlink to it.

**Precedence.** This file is the authority for Ladon work: anything inside
`ladon/` and any Ladon campaign, from either harness. Its *In force* block
governs there; the omphalos `../AGENTS.md` rules apply to Ladon only where
this file says so. The Ladon v2 model itself never reads any `AGENTS.md`
(`v2/codex.py` sets `project_doc_max_bytes=0`): it runs on fixed prompts in
a read-only sandbox whose allow-list excludes `benchmarks/`.

## In force (as of 2026-11-16)

- **Current Ladon is v2** (approved 2026-09-21): `python -m ladon.v2` from
  either harness; read [`v2/README.md`](v2/README.md). Researcher and solver
  decisions are login-backed through the Codex app server; the API backend
  is an explicit opt-in. Legacy nights (2026-09-03 to 09-21, Claude Code
  only) are retired; legacy `make ladon-status` / `ladon-report` remain
  read-only and, like the v2 CLI, run under the testX guard
  (`runtime/development_only.py`).
- **No campaign is open.** Every earlier authorization is closed and its
  unused allowances are retired. A new run needs Guille's explicit
  authorization and its own registration (ceilings, cells, deadlines).
- **Closed data**, applied from the omphalos *In force* block: testX and the
  protected ACE challenge are never read, run or mixed into reports; Ladon
  works on trainX/validationX (and the legacy ladonX). The full omphalos
  testX rule applies, including: importing `experiments/common/minif2f_x.py`
  counts as reading testX, and bare `make reprice` reads testX archives
  (reprice an explicit output root). Aggregate testX metadata is in
  `../benchmarks/final_partition_summary.json`.
- **New trials:** freeze sources and expected cells before inference; use
  the independent original-statement compiler/kernel check and complete
  panels. Run qualification before optimization. Never treat missing usage
  as zero (an unknown receipt blocks further inference in that trial), retry
  an unresolved admission, relax isolation, or mix backends into one matched
  comparison. Incomplete paired costs earn no economic verdict or finalist
  status. A continuation carries its parent's ledger (admitted requests,
  known and unknown costs) and consumed opportunities forward exactly once:
  never add a parent's ledger again, never rerun a consumed cell as fresh.
  Subscription usage is API-equivalent normalization, not a cash charge.
  Each authorization sets its own API-fallback ceiling.
- **Statistics**, the omphalos rule: two-sided alpha=0.10, exact
  theorem-clustered tests with method-family sensitivity, 90% intervals,
  preregistered, Holm within a declared family. A training result at
  p<0.10 only earns validation; statistical support needs p<0.10 on an
  independent panel; changing the default also needs Guille. Legacy nights
  were judged at p<0.05 (`verdict.py`); those verdicts stand as history.
- **Commits:** preserve failed and inconclusive candidates and evidence;
  v2 commits only inside its isolated per-candidate research repositories,
  which are not project commits. In the project repository, never commit
  on your own initiative: commit only when Guille explicitly asks, following
  his instructions; stage deliverables uncommitted (`git add -f`), local
  tracking files stay unstaged. Changing the main/default implementation requires
  Guille's review. No autonomous merging, pushing, publishing or default
  promotion.
- **Repair autonomy** (Guille, 2026-09-28): within an authorized campaign,
  inspect, understand and fix routine failures, then continue the
  registered plan. Fix routine failures yourself and record them; ask
  Guille only about budget, scope, closed data or a change to the
  registration. Record amendments before new inference, preserve consumed
  opportunities and closed archives, and never make an unknown receipt
  look known to advance a gate. New paid studies still need their own
  authorization.
- **Hint lifecycle:** HINTS contains unresolved work only. Closed entries
  move to `docs/CLOSED_HINTS.md`; INSPECT/HUMAN remain pending. Allocate IDs
  across both files, and preserve IDs when reopening.
- **Verification:** `make ladon-test`, scoped Omphalos Pyright, root `make
  pyright`, Ruff, `make agents-check`, and permitted Rocq/bridge-parity
  checks. Never run `make test-final` (testX). Keep local tracking and
  this file updated; never replace the `CLAUDE.md` symlink with a copy.

## History

Closed Ladon campaigns (2026-09-21 to 2026-10-02), the verbatim v2 approval
and the legacy rules: `../docs/ladon_authorizations_history.md`.
