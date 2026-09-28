# AGENTS.md — examples/omphalos/ladon

Ladon is the autonomous overnight loop (`README.md` here). Canonical
file for every agent harness; `CLAUDE.md` here is a symlink to it.
Rules for any interactive session working in or around it:

## Ladon v2 supersedes new-run instructions below (2026-09-21)

Guille approved implementing the audited redesign, including login-backed
researcher **and solver** experiments, API fallback, and historical hint
reassessment. Use `python -m ladon.v2` from either harness and read
[`v2/README.md`](v2/README.md). Old nights are retired; legacy status/report
are read-only. The Claude-only and p<0.05 rules below describe history.

New trials: freeze sources and expected cells before inference; use the
independent original-statement compiler/kernel check, complete panels,
theorem-clustered alpha=0.10 inference and method-family sensitivity.
Never treat missing usage as zero, retry an unresolved admission, relax
isolation, or mix backends into one matched comparison. Subscription usage
is API-equivalent normalization, not a cash charge. The optional API fallback
shares one $25 ceiling across pilot stages and both model roles.

The bounded pilot has at most 238 benchmark attempts (6 qualification,
72 training, 160 validation) and two single-request research slots. Run
qualification before optimization. Preserve failed/inconclusive candidates
and evidence; commits are permitted only inside isolated research
repositories. Changing the main/default implementation requires Guille's
review. No autonomous merging, pushing, publishing, or default promotion.
testX and ACE challenge are closed, including statements and mixed reports.

Verify with `make ladon-test`, scoped Omphalos Pyright, root `make pyright`,
Ruff, `make agents-check`, and permitted Rocq/bridge-parity checks. Do not
run aggregate targets that access closed datasets to satisfy an old rule.
Keep local tracking and canonical instructions updated; never replace the
CLAUDE.md symlink with a copy.

## Preserved legacy rules

- **Nights run on Claude Code only** (decision 2026-09-08, the single
  deliberate exception to the dual-harness rule in the root
  `AGENTS.md`). `claude_driver.py` is built on that CLI's `-p` flag
  surface (`--max-turns`, `--permission-mode`, `--allowedTools`, the
  `stream-json` result envelope), on `--max-budget-usd` for the
  per-session money cap, and on the Max-plan 5 h / 7 d rate windows that
  decide when a night waits. None of that has a Codex equivalent that
  has been measured, and the loop spends real money unattended, so it
  was left alone rather than half-ported. A Codex session may read
  Ladon, run `make ladon-status` / `ladon-report` / `ladon-test`, and
  work on the arms Ladon produced — but never starts or resumes a
  night, and never edits the driver expecting Codex to run it.
- **Frozen for the loop, editable by Guille**: everything in this
  directory except `nights/`. Ladon's guard rejects an arm that changes
  Ladon; changes to the loop are made by hand, in daylight.
- **Never edit a night in flight**: `HINTS.md`, `PROGRESS.md`, `docs/CLOSED_HINTS.md`,
  `experiments/output/ladon_*` and `ladon/nights/<date>` are being
  written by the running orchestrator (`make ladon-status`).
- **Commits**: a KEEP commit (`Hint N: …`, co-authored by Ladon) is
  the one standing exception to "leave changes uncommitted — Guille
  commits", authorised 2026-09-02 for Ladon nights only. Interactive
  sessions still never commit.
- **testX** stays a human decision: the report recommends a look; the
  loop never runs it.
- Decision rules live in `verdict.py` and are quoted in `LADON.md`;
  change them in both places, never mid-night.
- Verification before handing back: `make ladon-test` (in `make
  test-unit`), `make pyright` at the repository root, `ruff format` /
  `ruff check` on touched files, `make ladon-selftest` when the Claude
  driver or the re-verifier changed (that one needs `claude` on PATH).

- Hint lifecycle: HINTS contains unresolved work only. The orchestrator moves
  KEEP/DISCARD entries to docs/CLOSED_HINTS.md; INSPECT/HUMAN remain pending.
  Allocate IDs across both files, and preserve IDs when reopening. Both
  interactive harnesses follow the same rule; dry nights use local copies.
- Statistical migration is deferred by Guille (2026-09-09): retain Ladon's
  current p<0.05 decision behavior until the repeated-seed grouping defect
  is corrected separately (HINTS #120). Non-Ladon alpha is now 0.10.
