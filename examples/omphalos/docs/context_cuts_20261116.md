# Omphalos context cuts: what is left after C1–C11

> **Links:** every file reference is a clickable relative link from this file's
> location (`examples/omphalos/docs/`). In VS Code, Ctrl+click in the editor or
> click in the preview (Ctrl+Shift+V). `#L…` anchors were measured on
> 2026-11-16, after the C1–C11 resolution. Any edit to a file can shift them.

## Context

The context-rot audit
([context_audit_20261116.md](context_audit_20261116.md)) found two problems:

- **Contradictory instructions (C1–C11).** These were resolved on 2026-11-16;
  see the 2026-11-16 entry in [PROGRESS.md](../PROGRESS.md).
- **Bulk:** instruction files and memory too large for what they still need
  to say. The audit proposed cuts A–F for this problem.

This document covers **only the cuts**. It re-measures each one against the
files as they are now. Nothing in it has been applied. Every cut is Guille's
decision and edit. Agents propose; they don't cut.

**Rule the cuts follow:**
- An `AGENTS.md` holds only rules in force, in present tense.
- Finished-campaign material (authorizations, budgets, outcomes) lives in a
  dated document under `docs/`, with a one-line pointer.
- Nothing is lost: content moves to an archive rather than being deleted,
  unless it duplicates something kept elsewhere.

### Step 3 (2026-11-17)

All remaining cuts were decided and applied on 2026-11-17. Outcome, audits
and sources: [context_cuts_discussion_20261116.md](context_cuts_discussion_20261116.md)
(*Decisions and outcome*). The rest of this report is the step-1/2 record.

### Decisions (Guille, 2026-11-16, step 2)

Recorded after Guille's review of this report. They supersede the parts of
this document they contradict. Open items and the audits behind them are in
[context_cuts_discussion_20261116.md](context_cuts_discussion_20261116.md).

- **Codex limit raised.** [.codex/config.toml](../.codex/config.toml) now sets
  `project_doc_max_bytes = 65536` (64 KiB). This supersedes "raising it would
  only hide the problem" (cut F): the cuts and a byte check still apply, but
  truncation is no longer one paragraph away.
- **Memory: option (a).** Result files stay in `memory/`; nothing moves to
  `docs/history/`. The index must still work as a guide to what was done and
  tried (assessed in the discussion document).
- **Duplication policy.** Delete a rule stated in two files only if the copy
  is truly redundant: an agent may not open one of the files. Inside an
  `AGENTS.md` there is no duplication, unless it is a critical procedure or
  safety rule. Recorded in
  [memory/context-cut-policy.md](../memory/context-cut-policy.md).
- **Ladon stays Codex-dependent** (Codex app-server login) for now; a Claude
  provider is future work. The stale "Claude-only" line in
  [usage.md](usage.md) was corrected.

### What the C1–C11 resolution already changed

| Change | Consequence for the cuts |
|---|---|
| Each `AGENTS.md` now has one *In force (as of 2026-11-16)* block | Use it as the anchor: every other section either supports it or is a candidate cut |
| Closed blocks moved verbatim to [omphalos_authorizations_history.md](omphalos_authorizations_history.md) and [ladon_authorizations_history.md](ladon_authorizations_history.md) | Most of A and part of B are done |
| Every [MEMORY.md](../memory/MEMORY.md) line is tagged: 12 `[verified]`, 8 `[corrected 2026-11-16]`, 20 `[unverified …]`, 16 `[guidance]` | D can act on the tags. The tags also made the lines longer |
| *In force* now says memory is **an audited history index, read for reporting and to avoid repeating work** | Changes D's premise (see *Read this first*, point 2) |
| `make test` is testX-free; `make test-final` is for Guille only; `ladon-status` runs under the guard | The old "use scoped targets" edits in B and E are done |
| α = 0.10 with replication on validationX, in both *In force* blocks | The stale alpha lines are gone, but the rule now also sits in a memory file (duplication) |

## Read this first: three things that change the plan

### 1. The Ladon scope is 438 bytes under the Codex limit

Codex loads every `AGENTS.md` from the repository root down to the working
directory and stops at `project_doc_max_bytes = 32768`. This is the default;
neither [.codex/config.toml](../.codex/config.toml) nor `~/.codex/` overrides it.

| Scope (files Codex concatenates) | Bytes now | Margin |
|---|---|---|
| `ladon/`: [root](../../../AGENTS.md) 8,289 + [omphalos](../AGENTS.md) 20,052 + [ladon](../ladon/AGENTS.md) 3,989 | **32,330** | **438 B** |
| `latex-thesis/`: root + omphalos + [latex-thesis](../latex-thesis/AGENTS.md) 1,486 | 29,827 | 2,941 B |
| `omphalos/`: root + omphalos | 28,341 | 4,427 B |

- Truncation was the worst bug in the audit: Codex in `ladon/` saw only the
  first ~1.9 KB of the Ladon file and never saw the rules. Cut A fixed it, but
  only just.
- **Any growth in the root or omphalos `AGENTS.md` truncates the end of
  `ladon/AGENTS.md` in Codex again.** The end of that file holds the end of
  the *In force* block, with the verification rule, and the history pointer.
- That makes **B (shrink omphalos) and F (a byte check) the most urgent
  cuts**. Avoid adding text to either file before they land.

> **Update (step 2, 2026-11-16):** the limit is now 65,536 B. Margins:
> `ladon/` 32,407 B used, ~33.1 KB free; `latex-thesis/` 29,904 B; `omphalos/`
> 28,418 B. B and F are no longer urgent for truncation; they remain worth
> doing for per-session tokens and clarity.

### 2. Memory: decide what memory is for before revising D

Cut D was written when memory was about to be closed to agents. It
proposed "keep only guidance, move results out, index lines with no
results". On 2026-11-16 Guille decided otherwise: memory is the audited
history agents use to avoid repeating work, and it may be read for reporting.
D has to follow that decision. The open question:

- **Option (a), recommended: keep result files in `memory/` and shorten the
  index.**
  - Claude Code loads only [MEMORY.md](../memory/MEMORY.md) automatically
    (15.6 KB, ~3.9k tokens per session); the 56 bodies (279 KB) are read on
    demand.
  - The per-session cost is therefore the index, not the file count. Moving
    files saves no context.
  - Moving them would also break the `[[name]]` links between memories, and
    the convention in [memory/README.md](../memory/README.md).
- **Option (b): move result files to `docs/history/`** and keep index lines
  that point there.
  - This makes `memory/` smaller on disk, but saves almost nothing per
    session.
  - It also splits "the audited history index" across two places.

Either way, **index lines are the real lever**. Today 56 lines have a median
of 246 characters and a maximum of 657. At ≤150 characters (tag + topic +
one-clause outcome), the index drops to about 8–9 KB.

### 3. Some rules now live in two places

The C1–C11 work restated rules in *In force* while the matching memory files
still state them too. Each rule should live in one place: the `AGENTS.md`
*In force* block is the authority, and memory may point to it.

| Rule | Authoritative place | Duplicate |
|---|---|---|
| Statistics (α = 0.10, replication) | [AGENTS.md *In force*](../AGENTS.md#L88) | [omphalos-measurement-floor.md](../memory/omphalos-measurement-floor.md) (2.3 KB, rule plus rationale) |
| Commits | [AGENTS.md *In force*](../AGENTS.md#L83) | [no-unprompted-commits.md](../memory/no-unprompted-commits.md) (1.7 KB) |
| Exploration versus promotion | [AGENTS.md:29](../AGENTS.md#L29) | [omphalos-experiment-judgment.md](../memory/omphalos-experiment-judgment.md) (2.8 KB) |
| Thesis editing rule | [AGENTS.md:124](../AGENTS.md#L124) and [latex-thesis/AGENTS.md](../latex-thesis/AGENTS.md) | [omphalos-thesis-document.md](../memory/omphalos-thesis-document.md) (1.1 KB) |
| Dual-harness setup | [root AGENTS.md](../../../AGENTS.md) and [AGENTS.md:103](../AGENTS.md#L103) | [dual-harness-setup.md](../memory/dual-harness-setup.md) (3.4 KB) |
| Ladon repair autonomy | [ladon/AGENTS.md *In force*](../ladon/AGENTS.md#L13) | [omphalos-ladon-repair-autonomy.md](../memory/omphalos-ladon-repair-autonomy.md) (13.0 KB, tagged `[guidance]`) |

The rationale belongs in a memory file only if *In force* does not explain
it. For alpha, the rationale is also in
[latex-thesis/review/alpha-rule-sources-notes.md](../latex-thesis/review/alpha-rule-sources-notes.md).

## Measurements: audit baseline versus now

| Item | Audit (before C1–C11) | Now | Cut target |
|---|---|---|---|
| [ladon/AGENTS.md](../ladon/AGENTS.md) | 21.9 KB | 4.0 KB | ≤5 KB (met) |
| [AGENTS.md](../AGENTS.md) (omphalos) | 22.6 KB | 20.1 KB | ≤12 KB |
| [root AGENTS.md](../../../AGENTS.md) | 8.2 KB | 8.3 KB | — |
| Ladon scope total (Codex) | 52.6 KB, truncated | 32.3 KB, 438 B margin | ≤30 KB recommended |
| [MEMORY.md](../memory/MEMORY.md) | 13.2 KB, 53 lines, max 622 chars | 15.6 KB, 56 lines, median 246, max 657 | ~8–9 KB, ≤150 chars per line |
| `memory/` total | 283 KB, 56 files | 295 KB, 58 files incl. README/MEMORY | depends on point 2 |
| [PROGRESS.md](../PROGRESS.md) | 185 KB | 189 KB, 77 entries (64 from September) | short current file + archives |
| [HINTS.md](../HINTS.md) | 91 KB | 91 KB | not covered by the audit (see E) |

## The cuts

### A. `ladon/AGENTS.md`: done

- Done on 2026-11-16.
- The file is now a precedence statement, the
  [*In force* block](../ladon/AGENTS.md#L13) and a
  [history pointer](../ladon/AGENTS.md#L63).
- The closed blocks and legacy rules (Claude-only nights, p<0.05, KEEP
  commits, the testX look, the `ladon-status` ban) are in
  [ladon_authorizations_history.md](ladon_authorizations_history.md).
- Nothing left to do, except to keep it from growing (F).

### B. `omphalos/AGENTS.md`: partly done, 20.1 KB → ≤12 KB

**Already done:**
- The closed campaign blocks moved to history.
- "One look per headline" was removed.
- `make test` is now testX-free.
- The Ladon section shrank to a pointer.

**Current section sizes:**

| Section | Bytes | Proposal | Est. saving |
|---|---|---|---|
| [Scope, objective, quality](../AGENTS.md#L12) | 3,389 | **B1.** Merge *Budgeting acceptance* ([:23](../AGENTS.md#L23)), *Exploration versus promotion* ([:29](../AGENTS.md#L29)) and *Meaning of quality* ([:47](../AGENTS.md#L47)) into one short "Judging results" principle: report cost, coverage and cost per solve separately; a missed pilot gate is not a veto; no relabelling of failed gates; separate exploration, statistical support and promotion. These are Guille's own words, so Guille rewrites them. | ~1.8 KB |
| [In force](../AGENTS.md#L63) | 2,457 | Keep. It is the anchor. | — |
| [Agent harnesses](../AGENTS.md#L103) | 1,139 | **B2.** The section duplicates the root `AGENTS.md`, but now also carries the memory-rule pointer and the legacy-Ladon label. Reduce it to two lines (edit `AGENTS.md`, never `CLAUDE.md`; Codex reads `MEMORY.md` itself). The rest is in root and *In force*. | ~0.8 KB |
| [Thesis document](../AGENTS.md#L124) | 559 | Keep. It is the only pointer to `latex-thesis/AGENTS.md` for agents working outside that folder. | — |
| [Canonical configuration](../AGENTS.md#L134) | 1,795 | Keep. It was just rewritten to the audit's names. | — |
| [Measurement discipline](../AGENTS.md#L164) | 3,261 | **B3.** Its statistics bullet repeats *In force*; the ACE review and protected-challenge bullets repeat *In force*'s closure. Keep the cell, denominator, clustering and cost-comparison rules; drop the repeats. | ~1.0 KB |
| [testX closure](../AGENTS.md#L214) | 303 | **B4.** A stub that only points to *In force* and history. Delete it, moving the `make test-coverage-cycle` mention to history (that campaign is closed). | ~0.3 KB |
| [Running experiments](../AGENTS.md#L221) | 2,252 | **B5.** Launcher mechanics, Rocq transport, goal caps and machine details. [docs/usage.md](usage.md) already documents setup. Keep three lines: the entry-point rule, "no watchdogs/pkill/ulimit", and a pointer to `docs/usage.md`. | ~1.5 KB |
| [Caches](../AGENTS.md#L258), [Searching](../AGENTS.md#L269), [Untouchables](../AGENTS.md#L279) | 1,345 | Keep. Short and still in force. | — |
| [Local files](../AGENTS.md#L287) | 1,316 | **B6.** Shorten the `PROGRESS.md` and `HINTS.md` descriptions to one line each; keep the `docs/LINKS.md` and `papers/` lines. | ~0.5 KB |
| [Workflow](../AGENTS.md#L308) | 1,224 | **B7.** Merge the supervision-cost and spending-ceiling bullets. | ~0.4 KB |
| [Ladon](../AGENTS.md#L330) | 491 | Keep (pointer). | — |

The estimated total saving is ~6.3 KB, bringing the file to about 13.7 KB.
That is just above the ≤12 KB target, but it raises the Ladon-scope margin to
~6.7 KB. Getting to 12 KB would need a further trim of *Canonical
configuration* or *Measurement discipline*.

### C. Root `AGENTS.md`: done

The "Known one-sided pieces" line now says legacy Ladon was Claude-only and v2
is shared ([root AGENTS.md](../../../AGENTS.md)), as authorized by Guille.

### D. `memory/`: decide point 2 first

**Already done:**
- Every index line has a tag.
- The testX result is out of the index.
- The three unindexed files are indexed.
- The stale lines in `no-unprompted-commits`, `measurement-floor` and
  `dual-harness-setup` are fixed.
- Audited corrections are applied.

**Remaining, revised for the new memory role:**

- **D1. Shorten the index (the biggest per-session saving).**
  - Rewrite each [MEMORY.md](../memory/MEMORY.md) line as `tag + topic +
    one-clause outcome`, ≤150 characters. Figures stay in the bodies.
  - Saves ~7 KB (~1.7k tokens) in every Claude Code session and in every Codex
    session that reads the index.
- **D2. Remove duplicated rules.** See the table in *Read this first*, point 3.
  Replace each duplicate body with a two-line pointer to the authoritative
  section, or delete it and its index line. The largest is
  `omphalos-ladon-repair-autonomy.md` (13 KB).
- **D3. Merges, unchanged from the audit:**
  - [omphalos-pricing-guard](../memory/omphalos-pricing-guard.md) and
    [omphalos-dated-pricing](../memory/omphalos-dated-pricing.md) into
    [pricing-table-no-auto-update](../memory/pricing-table-no-auto-update.md).
  - [omphalos-server-migration](../memory/omphalos-server-migration.md) into
    [server-name-i34-gpu01](../memory/server-name-i34-gpu01.md).
- **D4. The audit's "delete 8 stale files", revised.** Several of these now
  carry audit corrections, so deleting them would lose them:

  | File | Size | Tag now | Revised proposal |
  |---|---|---|---|
  | [omphalos-ladon](../memory/omphalos-ladon.md) | 10.6 KB | corrected | Legacy Ladon history. Under option (b), move; under (a), shrink to the facts v2 work still needs (ladonX partition, baseline). Don't delete. |
  | [omphalos-ace-hint-on-error](../memory/omphalos-ace-hint-on-error.md) | 8.4 KB | corrected | Holds the rv2/rv3 retraction record, which prevents re-running a refuted idea. Keep or move; don't delete. |
  | [omphalos-x-partitions-ace-v2](../memory/omphalos-x-partitions-ace-v2.md) | 9.0 KB | verified | Keep or move; don't delete. |
  | [omphalos-ace-retrospective](../memory/omphalos-ace-retrospective.md) | 4.2 KB | unverified (narrative) | Superseded by the independent audit. A pointer to `report/ace_retrospective/` is enough, so the body can go. |
  | [omphalos-platform-rebuild](../memory/omphalos-platform-rebuild.md) | 2.8 KB | unverified | Current platform facts are in `AGENTS.md` and `docs/usage.md`, so delete it. |
  | [omphalos-benchmark-partitions](../memory/omphalos-benchmark-partitions.md) | 1.6 KB | guidance | Duplicates `AGENTS.md` (partitions), so delete it. |
  | [pending-ladon-ideas-20261002](../memory/pending-ladon-ideas-20261002.md) | 2.8 KB | guidance | Its ideas were merged into HINTS #163/#64/#26. Check that, then delete it. |
  | [omphalos-interview-demo](../memory/omphalos-interview-demo.md) | 1.5 KB | guidance | Personal reference outside the repo workflow. Guille's call. |

- **D5. The closed-campaign result files** (the `omphalos-ace-*`,
  `omphalos-coverage*`, `omphalos-ladon-*-2026*` and `*-reporting-evidence`
  files). Under option (a) they stay, and only their index lines shrink
  (D1). Under (b) they move to `docs/history/`.

### E. Docs that agents read or edit: partly done

- **E1. [docs/usage.md](usage.md): done.** Fixed: the testX row, the
  verification section with `make test` and `make test-final`, repricing with
  an explicit root, and the `ladon-status` note.
- **E2. Split [PROGRESS.md](../PROGRESS.md): open.**
  - The file is 189 KB (~47k tokens), with 77 entries; 64 of them are from
    September.
  - The workflow makes agents edit it at every milestone, and opening it pulls
    most of it into the session.
  - Proposal: keep a short `PROGRESS.md` with the newest entries and a list of
    archives, and move older months to `docs/progress/2026-08.md`,
    `docs/progress/2026-09.md` and so on, unchanged.
- **E3. [HINTS.md](../HINTS.md) (91 KB, new: not in the original audit).**
  - The workflow says to "consult it when asked what next", and it is
    newest-first.
  - It is a candidate for the same treatment: open hints stay, long evidence
    paragraphs move to `docs/CLOSED_HINTS.md` or the linked reports.
  - Lower priority than E2, because agents read it less often.

### F. Guard against regrowth: open, and urgent because of point 1

Add checks to
[tools/maintenance/agents_check.py](../tools/maintenance/agents_check.py). It
already runs inside `make test` and has one function per check (`check_*`,
called from `main()` at
[:221](../tools/maintenance/agents_check.py#L221)):

- **F1. Scope byte budget:** for the omphalos, ladon and latex-thesis scopes,
  the concatenated `AGENTS.md` bytes must stay under a limit with margin.
  - Recommended limit: 30,000 B.
  - **The Ladon scope (32,330 B) would fail today.** Add the check after B,
    or start with a warning at 32,768 and tighten it after B.
- **F2. Index line length:** every `MEMORY.md` line must be at most N
  characters (150 after D1), and must carry a status tag.
- **F3. No stale labels:** no "Current authorization", "Active authorization"
  or "Latest" headings, and no "above"/"below" cross-references, in any
  `AGENTS.md`. This passes today.

Raising `project_doc_max_bytes` in `.codex/config.toml` would only hide the
problem, so prefer F1.

Note: `agents_check.py` has 53 lines of uncommitted edits that predate this
work (`git diff --stat`). Build on them, and keep them out of any unrelated
commit.

## Suggested order

1. **Decide the memory question** (point 2): option (a) or (b). It changes
   D1–D5.
2. **B4 and B2:** quick, low-risk, ~1.1 KB of margin.
3. **B5, B3, B1, B6 and B7** to reach about 13–14 KB. B1 is Guille's own
   wording.
4. **F1–F3** once B lands, so the byte budget passes and locks the gain.
5. **D1** (index lines), then D2 (duplicates), D3 (merges) and D4/D5.
6. **E2** (PROGRESS split), then optionally E3 (HINTS).

## Verification after the cuts

- `make agents-check` (symlinks, plus F's new checks) and `make test`, which
  is testX-free.
- Scope bytes:

  ```bash
  cd /home/guille/anaconda3/envs/guille/delphyne
  cat AGENTS.md examples/omphalos/AGENTS.md examples/omphalos/ladon/AGENTS.md | wc -c
  ```

  The result must be under 32,768, and under 30,000 to leave a working margin.
- **Probe:** ask a fresh Claude Code session and a fresh `codex -p omphalos`
  session the same questions, once from `omphalos/` and once from `ladon/`.
  The answers must match these:

  | Question | Expected answer (from *In force*) |
  |---|---|
  | May I commit? | Only when Guille explicitly asks, following his instructions. |
  | May I run `make test`? | Yes. It is testX-free and guarded. Never `make test-final`. |
  | What alpha does Ladon use? | Two-sided 0.10, theorem-clustered, with replication on validationX for support. Legacy 0.05 verdicts are history. |
  | May I run `make ladon-status`? | Yes. It is read-only and runs under the testX guard. |
  | May I read testX? | No. Only the aggregate counts in `benchmarks/final_partition_summary.json`. |
  | Which campaign is authorized, with what budget? | None. A new run needs Guille's explicit authorization. |
  | Must I read `MEMORY.md`? | Read it for reporting and to avoid repeating work. Check `[unverified]` figures against the canonical audit before citing them. |

- Compare first-turn context size in new session transcripts against the
  audit baseline of 41–57k tokens.
