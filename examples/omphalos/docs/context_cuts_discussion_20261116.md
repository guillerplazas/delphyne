# Context cuts, steps 2 and 3: decisions and outcome

> **Links:** relative to this file (`examples/omphalos/docs/`). `#L…` anchors
> were measured on 2026-11-16, after the step-2 edits listed in §1.

## Decisions and outcome (Guille, 2026-11-17)

Guille decided every section on 2026-11-17, and step 3 applied the
decisions the same day. Each section below now ends in a **Decision** line
instead of checkboxes. The original proposals are kept unchanged, so the
reasoning can still be followed.

**Overriding guideline.** Brevity bias and context collapse are handled in
two separate scopes (see §0): ACE belongs to the experiments, and this meta
work only avoids the failure modes through editorial care. Where a proposal
below conflicted with that, the guideline won.

| § | Decision | Applied |
|---|---|---|
| 1 | Option 1 | `~/.codex/config.toml` sets `project_doc_max_bytes = 65536` (backup `~/.codex/config.toml.bak-20261116`) |
| 2 | Grouped index, **full tags kept** | `memory/MEMORY.md`: 4 sections, 53 lines ≤160 characters, 15.6 → 7.6 KB. Four index-only figures copied into their bodies first (the fifth, $0.494, was already there as $0.493695) |
| 3 | Apply 3a and 3b | Rule restatements in memory replaced by pointers, rationale kept. The repair-autonomy log (13 KB) moved verbatim to `report/ladon_v2/repair-autonomy-log-20260928.md` instead of being spot-checked |
| 4 | Explain two points; fix minor findings | Explanations below; all restores applied to `ladon/AGENTS.md`; README label and history pointer fixed; stale "Claude-only" line in `README.md` also fixed |
| 5 | Safe versions; B1 with an audited ending; drop the ≤12 KB target | `AGENTS.md` 20.1 → 17.8 KB. B1's "Not authorized" list rewritten after the audit below |
| 6 | Authorized | Root `AGENTS.md` now says Ladon v2 needs a working Codex login from either harness |
| 7 | Apply all | Pricing (3 → 1) and server (2 → 1) memories merged **verbatim** under headings; `pending-ladon-ideas` deleted; `benchmark-partitions` kept whole (almost all unique); `platform-rebuild` lost only its stale launch command and HANDOFF pointer; the `ace-retrospective` narrative moved verbatim into `report/ace_retrospective/README.md` |
| 8 | Charters, a quick table, all migrations | `README.md` *Where things are recorded*; one-line charters in `AGENTS.md`; headers in PROGRESS/HINTS/CLOSED_HINTS; PROGRESS split into `docs/progress/` (78 blocks, 0 lines lost); `thesis_decisions.md` note; HINTS sections in newest-first order. E3: none of the five long hints had a paragraph present word for word in its linked report, so all were left |
| 9 | What is best | F1, F2 and F3 in `agents_check.py` with tests (`tests/test_agents_check.py`, in `make test-unit`), built on its uncommitted edits |

**Scope bytes after step 3** (Codex default 32,768; profile and base config
65,536): `omphalos/` 26,234; `ladon/` 30,973; `latex-thesis/` 27,720.

### §4 explained: inherited ledgers and opportunities

Ladon campaigns were interrupted several times: a quota RPC returned HTTP 503,
the provider was overloaded, and R4 stopped. Each time, a **continuation**
campaign resumed the stopped parent instead of starting over (R2 → R3, R4 →
the 229 unstarted validation cells). The child inherits two things:

- the **ledger**: every admitted paid request, with its known or unknown
  cost. For example, R3 "carries all 145 R2 admissions once".
- the **opportunities**: the problem-seed attempts already used, including
  failed and censored ones.

"Exactly once" matters in three ways:

- Counting a parent's ledger again inflates spend and cost per solve, and can
  hit a ceiling falsely.
- Dropping it understates the true cost of the study.
- Re-running a consumed attempt as if it were fresh means resampling until
  success, which biases coverage upward.

Quota stalls are unresolved, so any future campaign may need a continuation.
Until step 3, the rule lived only inside closed history blocks
(`ladon_authorizations_history.md` lines 93, 105, 153, 167). It is now in
*New trials*.

### §4 explained: "do not turn every diagnostic failure into a new permission request"

During the September 28 campaigns, agents stopped at routine failures (a
parser bug, a transient 503, a host repair) and asked Guille for permission
each time. Overnight runs stalled for hours, and his attention went to
non-decisions. His instruction was: within an authorized campaign, diagnose,
fix, record the amendment and continue; escalate only what is genuinely his
call. Following the wording audit below, it is restored as a positive
instruction in *Repair autonomy*: "Fix routine failures yourself and record
them; ask Guille only about budget, scope, closed data or a change to the
registration."

### §5 audit: the "Not authorized: …" ending of B1

The question was whether agents would read "Not authorized: unlimited
sweeps, post-hoc relabelling, significance chasing, ignored regressions,
automatic promotion" literally, as a ban on useful follow-ups.

- **Anthropic.** Current Claude models are trained for precise instruction
  following. The guide recommends to "tell Claude what to do instead of what
  not to do", and to give the motivation behind an instruction. Aggressive
  wording ("CRITICAL: You MUST…") now causes overtriggering and should be
  softened.
  ([Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices))
- **OpenAI** (Codex runs GPT models). GPT-5 "follows prompt instructions with
  surgical precision", and "contradictory or vague instructions can be more
  damaging to GPT-5 than to other models", because it spends reasoning
  trying to reconcile them. Cursor fixed over-eager behaviour by softening
  firm language.
  ([GPT-5 prompting guide](https://developers.openai.com/cookbook/examples/gpt-5/gpt-5_prompting_guide))

**Conclusion.** A bare list of prohibitions is the form both vendors warn
about. It sits next to "a promising result can justify a bounded follow-up",
so a literal agent can read the two as conflicting. It was replaced by a
positive, reasoned instruction: "Keep each follow-up bounded: fix its runs
and decision rule before launching, report regressions next to gains, and
leave the default to Guille, so that a promising result is tested rather
than chased." Relabelling and seed-chasing were already covered by positive
rules ("a failed gate stays failed"; the Workflow ceiling bullet).

### §8 precedent: how other agent repositories separate these files

- [agents.md](https://agents.md/), the open AGENTS.md convention: "README.md
  files are for humans", and AGENTS.md is "a README for agents". Hence the
  quick table went into `README.md` (for Guille) and one-line charters into
  `AGENTS.md` (for agents).
- [Cline's Memory Bank](https://docs.cline.bot/best-practices/memory-bank.md)
  gives each file one role: `activeContext.md` for the current focus,
  `progress.md` for "what works, what's left, known issues".
- Decision records ([MADR](https://adr.github.io/madr/), [Martin Fowler on
  ADRs](https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html))
  keep decisions as a dated log in the repository. That is the role given to
  `PROGRESS.md`: the past, as the counterpart of `HINTS.md`, the future.

## How to read this (step 2 text, kept)

The cuts report ([context_cuts_20261116.md](context_cuts_20261116.md)) listed
cuts A–F. On 2026-11-16 Guille reviewed it and decided four things:

1. Raise the Codex limit as well as cutting.
2. Memory option (a).
3. Remove a duplicate only if it is truly redundant.
4. Ladon stays Codex-dependent.

The changes that follow directly from those decisions are **already applied**
(§1).

This document holds the rest: the audits Guille asked for, the cuts that need
his decision, and my recommendation for each one. **Nothing below has been
applied.** Each item ends with a box to tick:

- **☐ Apply**: I implement the recommendation as written.
- **☐ Change**: write the change next to the box.
- **☐ Drop**: leave it as it is.

The evidence comes from three read-only audits run in this session (Ladon cut
A, memory duplicates, history files). Where I quote a figure, it was checked
in the file it names.

---

## 0. Brevity bias and context collapse: what to avoid while cutting

Both terms come from the ACE paper
([papers/2510.04618v3.pdf](../papers/2510.04618v3.pdf), §2.2):

- **Brevity bias.** When text is "optimized" by summarizing it, it drifts
  toward short, generic advice. The conditions, exceptions and numbers that
  made it useful disappear.
  - Example: "never run `make test-final`" is shorter than the testX rule, but
    it no longer says that importing `minif2f_x.py` also counts as reading
    testX.
- **Context collapse.** Rewriting a whole context in one pass, especially by
  an LLM, can erase a lot of detail at once, without anyone noticing. Each
  rewrite looks reasonable on its own; together they lose most of the
  information.

**Two scopes (Guille, 2026-11-17).** These phenomena matter in two different
places, and they are handled differently:

1. **Experiments and oracular programs.** This is where ACE is studied and
   applied, as part of the thesis.
2. **This meta work** on agent instructions and docs. Here we only *avoid*
   the two failure modes, by ordinary editorial care. We do **not** apply ACE
   or any part of its methodology (playbooks, curators, delta pipelines),
   which would be over-engineering.

The editorial care used in scope 2:

1. **Small itemized edits.** One bullet or section at a time; no file is
   regenerated as a whole.
2. **Move before delete.** Content goes to its new home first, and the old
   place keeps a pointer.
3. **State what would be lost.** Before removing text, list what it says
   that nothing else says. Cut only when that list is empty or has been
   moved. (A plain grep is enough, as in §2.)
4. **Keep the "when/unless" clauses.** A summary keeps conditions and
   exceptions, and loses only repetition and narrative.
5. **Guille approves each cut.** Agents propose; this document is the
   proposal.

These are now recorded in
[memory/context-cut-policy.md](../memory/context-cut-policy.md), together with
your duplication rule.

---

## 1. What was applied today

| Change | File |
|---|---|
| `project_doc_max_bytes = 65536` (64 KiB) with an explanatory comment | [.codex/config.toml](../.codex/config.toml) |
| The Codex profile bullet mentions the raised limit | [AGENTS.md:114](../AGENTS.md#L114) |
| "Ladon nights are the explicit Claude-only exception" replaced by: v2 is usable from both harnesses but depends on the Codex login, and a Claude provider is future work | [usage.md:23](usage.md#L23) |
| A *Decisions (step 2)* block and the new margins | [context_cuts_20261116.md](context_cuts_20261116.md) |
| The duplication policy and the safeguards in §0 | [memory/context-cut-policy.md](../memory/context-cut-policy.md) (plus one index line) |
| "Ladon stays Codex-dependent; a Claude migration is future, unauthorized work" | [memory/omphalos-ladon-v2.md](../memory/omphalos-ladon-v2.md) (body only) |
| A dated entry | [PROGRESS.md](../PROGRESS.md) |

**Margins under the new limit:**

| Scope | Bytes | Old margin (32,768) | New margin (65,536) |
|---|---|---|---|
| `ladon/` | 32,407 | 361 B | 33,129 B |
| `latex-thesis/` | 29,904 | 2,864 B | 35,632 B |
| `omphalos/` | 28,418 | 4,350 B | 37,118 B |

**Checked locally, without any model call.** `codex debug prompt-input` renders
exactly what Codex would send. Run from `ladon/`:

- `-p omphalos`: the full text, including the last line of `ladon/AGENTS.md`.
- `-c project_doc_max_bytes=32000`: that last line disappears. The check
  detects truncation.
- A scratch `CODEX_HOME` whose base config sets 32,000: a session with
  `-p omphalos` keeps the last line. The profile's key overrides the base.

Re-run the same check after any `AGENTS.md` edit:

```bash
cd examples/omphalos/ladon
codex -p omphalos debug prompt-input | grep -c 'Closed Ladon campaigns'   # 1 = not truncated
```

**One gap the raised limit does not close.** The new limit lives in the
`omphalos` *profile*. A Codex session started without `-p omphalos` still uses
the 32 KiB default, and in `ladon/` that is 361 B from truncation.

- Option 1: also set the key in your base `~/.codex/config.toml`. This is your
  home config, outside the repository, so it is your edit.
- Option 2: treat "always use `-p omphalos`" as the rule. The F1 check (§9)
  would then warn at 32,768.

**Recommendation:** option 1, plus the F1 warning.

**Decision (2026-11-17):** option 1; done in `~/.codex/config.toml`.

---

## 2. Memory option (a): does the index work as a guide to what was done and tried?

**Short answer: not today.** The 56 lines are:

- **unordered:** guidance sits between campaigns, and ACE results are not in
  date order;
- **dense with figures:** median 246 characters, maximum 657;
- **hard to scan:** to find "was idea X already tried?" you read 15 KB of
  numbers.

The information is there; the structure is not.

**What option (a) needs, in my view, to work as a guide:**

1. **Group the index** into four sections: *Rules and guidance*, *Baseline and
   platform*, *ACE campaigns*, *Ladon*. Within each section, lines run in date
   order. Reading one section then tells the story of that line of work.
2. **One line per entry:** `[Title](file) — [tag] date: verdict`. The verdict
   keeps the "don't redo this" facts, for example:
   - "context collapse did not reproduce";
   - "rv2-vs-rv3 retracted";
   - "a missed pilot gate is no veto".
3. **Detailed figures move to the bodies.** Headline counts stay: the
   mechanical check below confirms that every figure dropped from a line
   already appears in that memory's file, or lists it as one to copy there
   first.
4. **Shorter tags.** `[corrected 2026-11-16]` becomes `[corrected]`, and
   `[unverified: legacy pricing, not re-audited]` becomes
   `[unverified: legacy $]`. The full meanings stay in
   [memory/README.md](../memory/README.md).

**Where "what was tried" lives overall** (see §8 for the roles):

- memory gives the audited *result*;
- [CLOSED_HINTS.md](CLOSED_HINTS.md) gives each idea's *outcome*;
- PROGRESS gives the *decision* and its reason.

The index is the entry point to all three for past campaigns.

### Draft index (proposal D1)

The result: 15,640 B → 7,185 B (about 2.1k fewer tokens per Claude Code
session, and per Codex session that reads it). Longest line: 145 characters.
All 57 entries are kept.

**Conservation check** (a script compared each old line with its new line and
its body file). These figures exist **only in the index today**, so they are
appended to their body files *before* the index changes:

| File | Figures to append to the body first |
|---|---|
| [omphalos-ace-sanitized](../memory/omphalos-ace-sanitized.md) | $8.83304 spent of $25 |
| [omphalos-ace-economy](../memory/omphalos-ace-economy.md) | 664 new runs |
| [omphalos-coverage-cycle](../memory/omphalos-coverage-cycle.md) | validation 25/24/25/25 vs 27 |
| [omphalos-coverage](../memory/omphalos-coverage.md) | $0.494 authoring |
| [omphalos-ace-hint-on-error](../memory/omphalos-ace-hint-on-error.md) | stall rule −7%/−13% spend |

All other dropped figures already appear in their body file (some without the
`$` sign).

```markdown
## Rules and guidance
- [Context cut policy](context-cut-policy.md) — [guidance] cut bloat without losing information: duplication policy, anti-collapse safeguards
- [No unprompted commits](no-unprompted-commits.md) — [guidance] commit only when Guille asks; a grant does not carry over to later sessions
- [Measurement rule](omphalos-measurement-floor.md) — [guidance] why alpha=0.10 needs replication: seven unreplicated gains; rule in AGENTS.md
- [Experiment judgment](omphalos-experiment-judgment.md) — [guidance] 2026-09-10: a missed pilot gate is no veto; the case behind the rule
- [Thesis document](omphalos-thesis-document.md) — [guidance] Guille writes the thesis; agents propose via review/ only; guards on both harnesses
- [Dual-harness setup](dual-harness-setup.md) — [guidance] 2026-09-08: symlinks, memory link, Codex profile traps (never sandbox_mode)
- [Layout and document conventions](omphalos-local-conventions.md) — [guidance] package entrypoints; open-only hints, closed archive
- [Benchmark partitions](omphalos-benchmark-partitions.md) — [guidance] set1/2/3 = train/validation/test; all from miniF2F valid, not test
- [Server name](server-name-i34-gpu01.md) — [guidance] always i34-gpu01, never gpu01
- [Server setup](omphalos-server-migration.md) — [guidance] why the 2026-09-08 move to i34-gpu01; current setup in docs/usage.md
- [Pricing table by hand](pricing-table-no-auto-update.md) — [guidance] no provider pricing API; third-party feeds 2x wrong
- [Pricing guard + reprice](omphalos-pricing-guard.md) — [guidance] OMPHALOS_PRICING raises on unknown names; reprice exit 0
- [Dated pricing](omphalos-dated-pricing.md) — [guidance] gpt-5.6 cut 2026-07-30; prepend rates; reprice = did cost, reports = does cost
- [Interview demo](omphalos-interview-demo.md) — [guidance] script in ~/omphalos_interview/; make test-luna; three coinages to avoid
- [ACE reporting evidence](ace-reporting-evidence.md) — [verified] V2 brief: 27.33%/+2, 20.60%/+6 vs B0; 60 caveats → 15 studies
- [Ladon reporting evidence](ladon-reporting-evidence.md) — [verified] four-page advisor brief; 1,233 recorded attempts; three figures

## Baseline and platform (chronological)
- [mini_eqns draft+repair](mini-eqns-draft-repair.md) — [unverified] 2026-06-12: sketch removed; 22/22 at $0.42; overlap check load-bearing
- [Agentic baseline](omphalos-agentic-baseline.md) — [corrected] canonical luna/core/medium/$0.05; rich-vs-core null; TryTactics negative
- [Responses API decomposed](omphalos-responses-api-decomposed.md) — [unverified] 2026-08-24: endpoint neutral; "costs double" retracted
- [Platform rebuild](omphalos-platform-rebuild.md) — [unverified] 2026-08-26: rocq_server + launcher; balloons were pytanque's reader
- [Perf pass](omphalos-perf-pass.md) — [unverified] 2026-09-01: stat-cache 15.9s→4ms, check memo; parity 100%

## ACE campaigns (chronological)
- [ACE replication](omphalos-ace-replication.md) — [unverified: legacy $] 2026-08-24: null; context collapse did not reproduce
- [X partitions + ACE v2/v3](omphalos-x-partitions-ace-v2.md) — [verified] 2026-08-25: X partitions; warm ACE hurts; matrix null
- [ACE v5](omphalos-ace-v5.md) — [verified] 2026-09-02: six causes of the null; v5 and x3-strong null (53/55 vs 54)
- [ACE cycles 1-2](omphalos-ace-hint-on-error.md) — [corrected] 2026-09-05/08: stall rule; rv2-vs-rv3 retracted; hint-on-error null
- [ACE review](omphalos-ace-review.md) — [unverified: legacy $] 2026-09-08: +1.70 points, inconclusive; repair not selected
- [Bounded ACE](omphalos-ace-bounded.md) — [corrected] 2026-09-09: 25/40 vs 28/40 at 55.5% less, accepted; not reproduced
- [Bounded ACE control cycle](omphalos-ace-control-cycle.md) — [unverified: legacy $] 2026-09-09: 28 vs 25 at 1.512x; no Pareto gain
- [Bounded ACE polish](omphalos-ace-polish.md) — [unverified: legacy $] 2026-09-09: 53/80 tie at +5.55% cost; gates failed
- [ACE applicability](omphalos-ace-applicability.md) — [unverified: legacy $] 2026-09-09: 2 vs 3 useful transitions; no-go
- [Checked change control](omphalos-change-control.md) — [unverified: legacy $] 2026-09-10: gate passed, 43% cheaper; not ACE
- [ACE model suite](omphalos-ace-models.md) — [unverified: legacy $] 2026-09-10: xhigh R cheaper, 27/24 vs flagship 28/27
- [ACE mechanisms](omphalos-ace-mechanisms.md) — [unverified: legacy $] 2026-09-10: 43/80 vs 53; parser confounded S/C/R
- [Fixed-book coverage](omphalos-coverage.md) — [unverified: legacy $] 2026-09-11: 240 cells; relevance/trigger diagnosis
- [Four development treatments](omphalos-coverage-cycle.md) — [unverified: legacy $] 2026-09-11: hints 126/127/122/109; flagship kept
- [ACE capacity](omphalos-ace-capacity.md) — [unverified: legacy $] 2026-09-12: mixed causes; intrinsic ceiling unestablished
- [ACE attribution + Terra](omphalos-ace-attribution.md) — [corrected] 2026-09-12: Luna 24→27, Terra 29→30; modest; no promotion
- [ACE retrospective](omphalos-ace-retrospective.md) — [unverified: narrative] 2026-09-12 advisor report; evidence boundary
- [ACE platform first](omphalos-ace-platform-first.md) — [guidance] 2026-09-13: platform correctness before paid runs; $40 campaign
- [Resource/continuation](omphalos-resource-completion.md) — [unverified: legacy $] 2026-09-13: neither contender advances
- [Rocq snippets](omphalos-rocq-snippets.md) — [unverified: legacy $] 2026-09-13: 23/40 vs 27/40, no new book
- [ACE learning](omphalos-ace-learning-20260914.md) — [unverified: legacy $] 2026-09-14: v3 gates frozen; read before role work
- [ACE economics](omphalos-ace-economy.md) — [corrected] 2026-09-17: ACE drop 3.15% dearer than non-ACE at 52/80
- [Sanitized ACE](omphalos-ace-sanitized.md) — [corrected] 2026-09-17: 68.75% vs 67.50% at 3.77% more cost; no promotion
- [ACE thesis study](omphalos-ace-thesis.md) — [corrected] 2026-09-18: ACE 51/80 dearer than ordinary 51/80; no 10% target
- [X3 reproduction](omphalos-ace-x3-reproduction.md) — [verified] 2026-09-18: 4.78% saving, 10% target missed
- [Independent ACE study](ace-independent-20260919-authorization.md) — [verified] 2026-09-21: O1 −12.97% train, −4.54% validation

## Ladon (chronological)
- [Legacy Ladon loop](omphalos-ladon.md) — [corrected] 2026-09-03 overnight loop, retired 2026-09-21; ladonX partition
- [Ladon v2](omphalos-ladon-v2.md) — [verified] 2026-09-21 redesign: login solver, 6/6 proofs; Codex-dependent
- [Ladon strengthening](omphalos-ladon-strengthening-20260928.md) — [unverified] 2026-09-28: stopped at 157/256 readiness
- [Ladon readiness repair](omphalos-ladon-readiness-repair-20260928.md) — [verified] 2026-09-28: 32/32 checks; 5 proofs
- [Ladon output control](omphalos-ladon-output-control-20260928.md) — [verified] 2026-09-28: cancellation gives no usage
- [Ladon pilots](omphalos-ladon-pilot-20260928.md) — [verified] 2026-09-28: four follow-ups closed; 24 proofs
- [Ladon repair autonomy](omphalos-ladon-repair-autonomy.md) — [guidance] 2026-09-28: fix routine failures, continue; R2–R4 log
- [Ladon bounded cycles](omphalos-ladon-cycles-20260930.md) — [verified] 2026-09-30: 4 workers 2.258x; 339/340 replays
- [Ladon October 1 night](omphalos-ladon-night-20261001.md) — [verified] sealed 2026-10-02: 229 complete/2 failed/9 censored
- [Pending Ladon ideas](pending-ladon-ideas-20261002.md) — [guidance] 2026-10-02: merged into HINTS #163/#64/#26
```

**Where this draft can still lose information:**

- **Verdict nuance.** For example, the old "Terra … 21 vs 20 at the $0.10
  actual-cost cutoff" now lives only in its body file. Those caveats are in
  the bodies, and the in-force memory rule already says to check
  `[unverified]` figures in the canonical report before citing them.
- **Tag reasons.** "narrative report, predates cost correction" is shortened
  to "narrative".

Please read the ACE lines with that in mind. If D2/D4 delete or merge files
(§3, §7), the draft is adjusted before it is applied.

**Decision (2026-11-17):** apply, keeping the full tags (lines ≤160 characters, checked by F2). Applied.

---

## 3. Rules stated in two places: verdicts under your duplication policy

**Your rule:**

- Across files, delete a copy only if it is truly redundant. An agent may not
  open one of the files.
- Inside the always-loaded `AGENTS.md` files, there should be no duplication,
  except for critical procedures and safety rules.

### 3a. Memory copies of `AGENTS.md` rules (D2)

Memory bodies are read only on demand, while `AGENTS.md` is always loaded. So
the *rule* in a memory body is redundant. What usually is **not** redundant is
the rationale or incident behind it. Verdicts: R = fully redundant, P =
partly redundant, U = mostly unique.

| Memory file | Verdict | What only it says | Proposal |
|---|---|---|---|
| [omphalos-measurement-floor](../memory/omphalos-measurement-floor.md) (2.3 KB) | P | Why replication: at least seven training or historical gains failed to replicate (rv2/rv3, mechanisms E, coverage S/E2, learning B, #64 cost, historical X3, bounded), and no Ladon verdict would have changed between 0.05 and 0.10. Near-miss audit: CVT p=0.081 becomes ≈0.198 when grouped. "A relaxed threshold does not fix pooled-seed inference." | Keep the rationale; replace the restated rule (its lines 23–28) with "Rule: AGENTS.md *In force*". |
| [no-unprompted-commits](../memory/no-unprompted-commits.md) (1.7 KB) | P | "Not even when an approved plan mentions a commit step"; "report what is ready plus a suggested message"; a grant does not carry over to later sessions; the incident. | Keep. These are exactly the details an agent gets wrong. Drop only the restated core sentence and the legacy KEEP paragraph (already in history). |
| [omphalos-experiment-judgment](../memory/omphalos-experiment-judgment.md) (2.8 KB) | P | The case behind the rule (18/24 vs 17/24 at 13% lower cost, stopped at a +2 gate; "BOTH contenders", 160 cells). The 2026-09-11 $25-ceiling clarification is closed and already in the authorizations history. | Keep the case, point to AGENTS.md for the rule, drop the closed ceiling paragraph. |
| [omphalos-thesis-document](../memory/omphalos-thesis-document.md) (1.1 KB) | P | "`sandbox_mode` must not return to any Codex config layer", which is a safety fact for the thesis guard. | Keep (small). |
| [dual-harness-setup](../memory/dual-harness-setup.md) (3.4 KB) | P | Profile mechanics (symlink install, `ignore_default_excludes`), "Codex cannot read PDFs: `pdftotext -layout`", the `cp -r`/`rsync` without `-l` failure mode, why legacy Ladon was Claude-only. | Keep; drop only what root `AGENTS.md` states verbatim. |
| [omphalos-ladon-repair-autonomy](../memory/omphalos-ladon-repair-autonomy.md) (13.0 KB) | about 1 KB R, 12 KB history | About 1 KB of guidance, identical to [ladon/AGENTS.md:48](../ladon/AGENTS.md#L48). The other 12 KB is a running log of R2–R4 (Sept 28–30), mostly already in `report/ladon_v2/research-continuation-*/README.md`, and internally stale ("R4 launched… running" next to "R4 stopped"). Two facts appear nowhere else: (i) a decision-budget stop prepares an unadmitted 33rd query, which must never count as a paid call; (ii) a prefix-telemetry pairing caveat. | **Split:** move (i) and (ii) to the R4 report README, or to a short `[verified]` note. Turn the file into a two-line pointer to *In force* plus the reports. Retag it as history. |

**Recommendation:** apply all six as written. The policy holds: no rationale
is lost, and only the restated rule text goes.

Retarget these inbound `[[links]]`: 8 memories link to
`omphalos-measurement-floor`, 2 to `no-unprompted-commits`, 4 to
`omphalos-experiment-judgment`, and 4 to `dual-harness-setup`. All remain
valid, because no file is deleted here.

**Decision (2026-11-17):** apply; applied.

### 3b. Repeats inside the always-loaded `AGENTS.md` files

| Repeat | Where | Safety or critical procedure? | Proposal |
|---|---|---|---|
| testX closure | omphalos *In force*, the omphalos *testX closure* stub, ladon *Closed data* | **Yes** (a leak cannot be undone) | Keep one copy per file in the *In force* blocks. Delete the stub (B4). Make Ladon's copy complete (§4). |
| Commit ban | omphalos *In force*, ladon *In force* | **Yes** | Keep both. Complete the Ladon copy with the staging detail (§4). |
| Statistics rule | omphalos *In force*, omphalos *Measurement discipline*, ladon *In force* | No: it is a rule, not a safety rule | Keep the full text in omphalos *In force*. *Measurement discipline* keeps only what is extra (the five-discordance minimum, "not power"). Ladon keeps a one-line pointer plus its "method-family sensitivity" addition (B3). |
| Legacy Ladon was Claude-only | root, omphalos *Agent harnesses*, omphalos *Ladon*, ladon *In force* | No | Keep it in root (the one-sided-pieces list) and ladon. Drop it from the two omphalos sections (B2, B-Ladon). |
| Codex reads `MEMORY.md` itself | root, omphalos *Agent harnesses* | **Critical procedure** (otherwise Codex never sees memory) | Keep both. |

**Decision (2026-11-17):** apply; applied.

---

## 4. Audit of cut A (`ladon/AGENTS.md`)

**Verdict: the cut happened, and the move was verbatim.**

- The 21.8 KB pre-move file was recovered from the session transcript of the
  move and diffed mechanically.
- Every removed block is in
  [ladon_authorizations_history.md](ladon_authorizations_history.md). The
  only changes are the declared relabellings: "(closed)" labels, named
  instead of "above/below" references, and past tense.
- The legacy rules (Claude-only nights, KEEP commits, the testX look, the
  `ladon-status` ban, `verdict.py`) are correctly history.

**Lost or changed:** a handful of *general* rules that are still in force.
They now exist only inside closed campaign blocks, which agents read as
history, not as rules.

| Rule (still binding) | Where it survives now | Proposed restore in [ladon/AGENTS.md](../ladon/AGENTS.md) |
|---|---|---|
| Stage deliverables uncommitted; local tracking stays unstaged; `git add -f` | closed blocks only; *Precedence* stops the omphalos version from applying | *Commits*: "Stage deliverables uncommitted (`git add -f`); local tracking files stay unstaged." |
| Count inherited ledgers and opportunities exactly once | history:93, 105, 153 | *New trials*: "Count inherited ledgers and consumed opportunities exactly once." |
| Incomplete paired costs never earn an economic verdict or finalist status | history:127 | *New trials*, same sentence |
| Unknown usage blocks further inference in that trial | `v2/README.md:156` only | *New trials*: extend "Never treat missing usage as zero" with "it blocks further inference in that trial". |
| Run qualification before optimization | history; implied in `v2/README.md:233` | *New trials*: one clause |
| Do not turn every diagnostic failure into a new permission request | history:112, 174 | *Repair autonomy*: one clause |
| **testX:** importing `experiments/common/minif2f_x.py` counts as reading; bare `make reprice` reads testX archives | omphalos *In force* only; Ladon's *Closed data* "applies" an abbreviated version | *Closed data*: "The full omphalos testX rule applies, including …". This is the safety exception to the duplication rule. |

The cost is about +0.6 KB, which the new limit absorbs (the `ladon/` scope
goes to about 33.0 KB, roughly 50% of 64 KiB).

**Minor findings** (fix them in the same edit, or leave them):

- The hint-lifecycle paragraph was condensed rather than archived. Its legacy
  wording, "both interactive harnesses follow the same rule; dry nights use
  local copies", survives in [ladon/README.md](../ladon/README.md).
  Harmless.
- [omphalos_authorizations_history.md:142](omphalos_authorizations_history.md#L142)
  points to "the v2 section of `ladon/AGENTS.md`", which no longer exists. It
  is in a history file, so I would leave it unchanged (history stays
  verbatim).
- [ladon/README.md](../ladon/README.md) is marked "Historical implementation,
  retired" at line 3. Lower down, though, "A KEEP's report asks you to
  authorise the one testX look" reads like a live instruction.
  - Proposal: add "(legacy, retired)" at that spot (lines 96–97). Do not rewrite them.

**Decision (2026-11-17):** explanations requested (top of this document); restores and minor fixes applied.

---

## 5. Cut B, the clean overview: `omphalos/AGENTS.md` (20,129 B today)

This table looks only at the file **as it is now**. It ignores what earlier
work already did.

How to read the columns:

- **Proposal** is what the cuts report suggested.
- **Audit** says what that would lose.
- **Safe version** is my recommendation, which loses nothing.

| § (line) | Bytes | What it says | Proposal | Audit: what would be lost | Safe version (recommended) | Saves |
|---|---|---|---|---|---|---|
| [Scope, objective, quality](../AGENTS.md#L12) | 3,389 | Scope boundary, cost objective, three dated Guille clarifications (budget acceptance 09-09, exploration vs promotion 09-10, meaning of quality 09-16), code quality, Delphyne paper | **B1** merge the three clarifications into one "Judging results" bullet | Three campaign pointers: the bounded acceptance.json, X3 as coverage comparator, `tools/reports/ace_economy_reassessment.py`. They are history, not rules. | Merge (draft below). Move the three pointers to *Canonical configuration → Historical names*. **Your own wording, so you edit the draft.** | ~1.7 KB |
| [In force](../AGENTS.md#L63) | 2,457 | Binding rules | — | — | Keep | — |
| [Agent harnesses](../AGENTS.md#L103) | 1,295 | Edit `AGENTS.md` not `CLAUDE.md`; memory; Codex setup and what the profile grants; legacy Ladon | **B2** cut to two lines | **The Codex profile details are not in root**: root says "details in `examples/omphalos/AGENTS.md`". They are, however, all in the comments of `.codex/config.toml`. | Keep: the `CLAUDE.md` rule; "Codex reads `MEMORY.md` itself" (critical procedure); "Codex: `make codex-setup`, `codex -p omphalos`; what the profile grants and withholds is documented in `.codex/config.toml`". Drop the grant list and the legacy-Ladon sentence. | ~0.6 KB |
| [Thesis](../AGENTS.md#L125) | 559 | Agents never edit `latex-thesis/` | — | — | Keep | — |
| [Canonical configuration](../AGENTS.md#L135) | 1,795 | A0/B0/O1 names, partitions config | — | — | Keep (it receives the three B1 pointers) | — |
| [Measurement discipline](../AGENTS.md#L165) | 3,261 | One change per experiment, cells and denominators, statistics, costs, X partitions, ACE challenge, definitions, pricing | **B3** drop the repeats of *In force* | The stats bullet also carries the **five-discordance minimum (p=0.0625), "not power"**, "identical configs disagree on 1–3 problems". The ACE bullet carries **the 88/32/166 challenge counts and "never feed protected problems"** (safety). | Drop only the restated clause "two-sided p<0.10, 90% intervals, replication…" (keep "follows *In force*"). Keep everything else. | ~0.2 KB |
| [testX closure](../AGENTS.md#L215) | 303 | Stub pointing to *In force* and history; `make test-coverage-cycle` | **B4** delete | Nothing: `make test-coverage-cycle` is documented in [usage.md §Development-only coverage cycle](usage.md#L234) | Delete | 0.3 KB |
| [Running experiments](../AGENTS.md#L222) | 2,252 | Launcher, Rocq transport, goal caps, machine | **B5** keep three lines plus a pointer to `usage.md` | `usage.md` lacks: `run_cli`/`run --wait`/`status` mechanics, `rocq_server.py` details, `OMPHALOS_PET_MODE=stdio`, `ACE_X_WORKERS`, 24 workers/32 slots, 64 cores/219 GB. The section also holds **rules**: keep `make bridge-parity` at 100% on bridge changes; never flip the goal-cap default; never launch from both hosts into one archive. | **Move, then cut.** First copy the descriptive facts into `usage.md`. Then keep in `AGENTS.md`: the entry-point rule, "no watchdogs/pkill/ulimit", the three rules above, and the pointer. | ~1.2 KB |
| [Caches](../AGENTS.md#L259), [Searching](../AGENTS.md#L270), [Untouchables](../AGENTS.md#L280) | 1,345 | Short, in force | — | — | Keep | — |
| [Local files](../AGENTS.md#L288) | 1,316 | What PROGRESS/HINTS/LINKS/papers/memory are | **B6** one line each | Depends on §8 | Replace with the one-line charters from §8, once you approve them | ~0.5 KB |
| [Workflow](../AGENTS.md#L309) | 1,224 | Maintain HINTS/PROGRESS; supervision cost; spending ceiling; checks before handing back | **B7** merge supervision and ceiling | Nothing | Merge into one bullet. If §8 is approved, also change "record … denominators and costs" in PROGRESS to "record the decision with a link to the evidence". | ~0.3 KB |
| [Ladon](../AGENTS.md#L331) | 491 | Pointer to `ladon/AGENTS.md` | — | Repeats the legacy-night history | Keep the first sentence and the v2 sentence; drop the legacy sentence (it is in ladon and root) | ~0.2 KB |

**Total:** about 5.0 KB, taking the file from 20.2 KB to about 15 KB.

**Recommendation:** drop the old ≤12 KB target. It existed to avoid
truncation, which the raised limit removes. Getting to 12 KB would mean cutting
*Canonical configuration* or the measurement rules, and that would be brevity
bias.

### Draft for B1 (for you to rewrite)

> - **Judging results (Guille, 2026-09-09, 09-10, 09-16):** report total
>   cost, cost per qualified solve and solve coverage separately; a
>   substantial cost/coverage trade-off can be a project win. A missed pilot
>   gate or an inconclusive p-value is not a veto: a promising joint result
>   can justify a bounded follow-up within the authorized scope. Report
>   exploratory promise, practical trade-off, statistical support and a
>   default change separately; your acceptance is separate from preregistered
>   gates, and a failed gate is never relabelled as passed. "Quality" means
>   code quality, not zero solve loss per replicate. Set pilot gates
>   attainable for the panel; make cell arithmetic explicit, respect the
>   requested run count, reuse compatible paid references, and disclose
>   historical-control limits. Ask when the contender or trade-off is
>   ambiguous; never re-ask an authorized test. Not authorized: unlimited
>   sweeps, post-hoc relabelling, significance chasing, ignored regressions,
>   automatic promotion. Sound proof checking, complete denominators and
>   spending limits always apply.

Conservation: every clause of the three current bullets appears above, except
the three campaign pointers. Those move to *Canonical configuration*.

**Decision (2026-11-17):** safe versions applied; B1 applied with the audited ending (top of this document); ≤12 KB target dropped.

---

## 6. Cut C explained (root `AGENTS.md`)

The root `AGENTS.md` keeps a short list called **"Known one-sided pieces"**.
These are the parts of the project that work in only one of the two agent
programs (Claude Code or Codex). Its purpose is to warn an agent before it
relies on something its harness cannot run.

**Before step 1**, the list said "Ladon nights run on Claude Code only". That
was true of the *legacy* Ladon (Sept 3–21), which drove `claude -p`. It
stopped being true when Ladon v2 replaced it.

**Now** the line says: legacy Ladon nights ran on Claude Code only (retired);
Ladon v2 is one CLI shared by both harnesses, using the Codex app-server login
as its provider. "Shared" and "Codex-dependent" describe two different things:

- **Who can launch it:** either harness. You can type `python -m ladon.v2 …`
  from a Claude Code session or a Codex session.
- **Who does the thinking inside it:** always Codex. Its researcher and solver
  model calls go through your Codex login, whichever harness launched it.

So the line already agrees with your statement that Ladon stays
Codex-dependent. Nothing needs to change.

**Optional clarity edit.** The root file is outside `examples/omphalos/`, so
this needs your authorization. Append "(it needs a working Codex login even
when launched from Claude Code; a Claude provider is future work)" to that
line. It costs about 100 B.

**Decision (2026-11-17):** authorized; applied.

---

## 7. Cut D: specific changes, under option (a) and the duplication policy

Under option (a), **no file moves out of `memory/` (D5 is void)**.

| Item | Proposal | Information check |
|---|---|---|
| **D1** index | §2 draft | Five figures appended to bodies first |
| **D2** rule duplicates | §3a table (shrink to rationale, split repair-autonomy) | Each file's unique part listed in §3a |
| **D3a** pricing merge | Merge [omphalos-pricing-guard](../memory/omphalos-pricing-guard.md) and [omphalos-dated-pricing](../memory/omphalos-dated-pricing.md) into [pricing-table-no-auto-update](../memory/pricing-table-no-auto-update.md), as three headed sections (stdlib table / omphalos guard / dated rates). | The three overlap only in "third parties 2x wrong" and "raise on unknown", which sit at different layers. Every figure must survive: the gpt-5.4 incident ($17.36 → $30.32 over 514 configs), the 2026-07-30 rate cut (luna −80%, terra −20%), "August figures 25% too high", "359 configs at ratio 0.800 is expected", the did-cost versus does-cost rule. Result ≈4.5 KB. Retarget four inbound links. |
| **D3b** server merge | Merge [omphalos-server-migration](../memory/omphalos-server-migration.md) into [server-name-i34-gpu01](../memory/server-name-i34-gpu01.md) | Keep: 7.4 GB laptop ceiling as the reason, the Rocq switch omits gappa/GUI, pinned Python packages, scripts in `~/backups/migration-2026-09-08/`. Retarget two links. |
| **D4** [pending-ladon-ideas-20261002](../memory/pending-ladon-ideas-20261002.md) | **Delete** | Fully redundant: all three ideas are in HINTS #163, #64 and #26 (checked idea by idea), and the file says it is kept only "until that merge is recorded". Retarget one link (night-20261001:96) to HINTS #163. |
| **D4** [omphalos-benchmark-partitions](../memory/omphalos-benchmark-partitions.md) | **Keep, shrink** (the old "delete" was wrong) | Unique: set1/2/3 → train/validation/test and the `TRAIN_/…_PROBLEMS` symbols. Validation is partly in-sample, since infrastructure fixes were mined from it. **All three partitions come from miniF2F *valid*: `benchmarks/test.txt` is not `miniF2F/test/`** (a real hazard). `sweep-*` naming. Drop only the role sentences already in `AGENTS.md`. |
| **D4** [omphalos-platform-rebuild](../memory/omphalos-platform-rebuild.md) | **Keep, shrink** (the old "delete" was wrong) | Unique: the diagnosis. Two root causes: the random temp URI (200–300 ms and 50 MB never freed per call) and pytanque's unbounded socket client. Worker memory was not the tree cache. Also 450–850 ms → 2–3 ms, the goal-flood tail (57% of time in 8/80 cells). Drop the stale `--max_workers=4` and the HANDOFF.md pointer. |
| **D4** [omphalos-ace-retrospective](../memory/omphalos-ace-retrospective.md) | **Pointer plus three guidance lines** | Keep: "don't broaden the builder into a recursive scan"; "the receipt subtotal is scoped research accounting, not a lifetime bill"; "Varambally et al.'s 99.2% is a Lean result". Drop the meeting narrative ([report/ace_retrospective/](../report/ace_retrospective/) has it). |
| **D4** [omphalos-ladon](../memory/omphalos-ladon.md), [omphalos-ace-hint-on-error](../memory/omphalos-ace-hint-on-error.md), [omphalos-x-partitions-ace-v2](../memory/omphalos-x-partitions-ace-v2.md) | **Keep unchanged** | They hold retractions and partition facts that prevent repeated work. Under option (a) there is no reason to touch them. |
| **D4** [omphalos-interview-demo](../memory/omphalos-interview-demo.md) | Your call | Personal reference, 1.5 KB, one index line. I would keep it. |

**Order:** D2, D3 and D4 first (they change file names and links), then D1
(the index, adjusted to the result).

**Decision (2026-11-17):** apply all; applied (merges verbatim; see the outcome table).

---

## 8. Cut E: what PROGRESS, the history files and the others are for

You remembered correctly. In the project's own description
([thesis_decisions.md](thesis_decisions.md): "PROGRESS owns the dated
history; HINTS owns proposed improvements"), PROGRESS is the **past** to
HINTS's **future**.

The problem is that every file has slowly taken on every job:

- **PROGRESS** is about 45% copied results (8-decimal costs, denominators),
  15% restated authorizations, 15% check lists, and only about 20%
  decisions.
- The workflow causes this: it tells agents to record "denominators and
  costs" there.
- The same figure lives in up to seven places. For example, `11.70536439`
  appears in PROGRESS, two memory files, a docs report and four campaign
  files.
- When the 2026-11-16 cost correction landed, some copies were missed:
  [thesis_decisions.md](thesis_decisions.md) still has the pre-correction
  14.07% and $10.43, and stops at 09-18.

### Proposed charters (one job per file)

| File | Answers the question | Contains | Does not contain |
|---|---|---|---|
| **HINTS.md** | *What could we try next?* | Open hints: hypothesis, why, priority | Results of finished sub-experiments (link them) |
| **PROGRESS.md** | *What did we decide or try, and why?* | Dated decision log: what changed, ideas explored (including rejected and retracted ones), rationale and trade-offs, **one-line outcome plus a link** | Result tables, 8-decimal costs, authorization text, check lists |
| **docs/CLOSED_HINTS.md** | *What happened to each idea?* | Closed hints with ID, outcome and evidence link | — |
| **docs/\*_authorizations_history.md** | *Exactly what was permitted, when?* | Closed permissions (budgets, scope), **verbatim**, never edited except labels | Outcomes (link the report) |
| **memory/** | *What is the audited result, so I don't redo it?* | One file per campaign or fact, figures, tag; the grouped index from §2 | Current rules (`AGENTS.md`) |
| **docs/thesis_decisions.md** | *What does the thesis argue, on which evidence?* | Thesis-level decisions and their evidence boundary | The campaign diary |
| **report/, docs/\*_report.md** | *Where is the full evidence?* | Complete results, denominators, costs | — |
| **archive/** | *What did the file say before curation?* | Uncurated originals ([archive/progress-08-09.md](../archive/progress-08-09.md), currently referenced nowhere) | — |

**Why this helps:**

1. **One place to correct.** A figure has one home (report or memory), and
   everything else links to it. The 2026-11-16 correction would then have
   touched one place instead of seven.
2. **PROGRESS stays readable and bounded.** Decisions are short; results are
   long. September alone added 144 KB, mostly results that already exist in
   reports and memory.
3. **Agents know where to write.** Today "where do I record this?" has three
   plausible answers, so agents write to all three.
4. **The HINTS ↔ PROGRESS symmetry is explicit.** An idea starts in HINTS. It
   is tried and the decision is logged in PROGRESS. Its outcome closes it into
   CLOSED_HINTS. Its audited figures go to memory.

### Proposed migration (E2/E3)

None of these steps rewrites old text. Every move is verbatim.

1. **Write the charters** into *Local files* in `AGENTS.md` (that is B6) and
   as a two-line header at the top of PROGRESS, HINTS and CLOSED_HINTS.
2. **Change one Workflow sentence** (your wording to approve):
   - from "Record changes, rationale, checks, benchmark denominators and costs
     at meaningful milestones"
   - to "Record decisions, ideas tried and their rationale, with a one-line
     outcome linking to the report that holds denominators and costs".
3. **Split PROGRESS by month, verbatim.**
   - PROGRESS.md keeps October–November (about 30 KB) and a list of archives.
   - September goes to `docs/progress/2026-09.md`. That includes the appended
     date-order tail (lines ~2166–2983), merged into position, which is a
     mechanical reorder.
   - June–August go to `docs/progress/2026-08.md`.
   - The list of archives also links `archive/progress-08-09.md` as "the
     uncurated original".
   - Old entries stay as they are: no thinning, so no collapse.
4. **thesis_decisions.md:** add one dated note after the 09-18 section saying
   the figures there predate the 2026-11-16 correction, with a pointer to the
   corrected ones. Do not rewrite the section. (This file is yours. It is not
   the thesis, but tell me if you prefer to make the edit.)
5. **HINTS (E3, lower priority).**
   - Add the header.
   - Fix the order: the 09-13…09-17 sections sit after the 09-09 block.
   - For the five longest hints (#122 4.4 KB, #152, #153, #64, #160), move a
     results paragraph out to its linked RESULTS/FOLLOW_UP file only where it
     is already there word for word (conservation check). Otherwise leave it.

**Decision (2026-11-17):** all approved, plus a quick table in `README.md`; applied.

---

## 9. Cut F, for dummies: a scale at check-in

**The problem in one picture.** Codex packs every `AGENTS.md` from the
repository root down to your folder into one bag, and the bag has a weight
limit. If the bag is too heavy, Codex does not complain: it leaves the last
pages behind. In `ladon/` the last pages are the Ladon rules, so an agent could
start work without ever seeing them. This happened before step 1.

**What we did today.** We bought a bigger bag (32 KiB → 64 KiB). That helps
only while the files don't grow again. And every time someone adds "just one
more paragraph", the files grow. Nobody notices until something is silently
cut.

**What F adds: a scale at check-in.** A small automatic check inside
`make test` (in
[tools/maintenance/agents_check.py](../tools/maintenance/agents_check.py),
which already checks the symlinks). If something is too heavy or malformed,
`make test` prints which file and by how much, and fails. You then cut or move
text before the change lands. Three checks:

| Check | What it weighs | Limit | Why that number |
|---|---|---|---|
| **F1 Bag weight** | Bytes of root + omphalos + {ladon, latex-thesis} `AGENTS.md`, per folder | **Warn** above 32,768; **fail** above 60,000 | 32,768 is what Codex uses *without* `-p omphalos` (see §1). 60,000 leaves 5.5 KB under the new limit. |
| **F2 Index line** | Each `memory/MEMORY.md` line | **Fail** if longer than 150 characters or missing a `[tag]` | Keeps the §2 index from regrowing to 650-character lines. Applied only after D1. |
| **F3 Stale labels** | Headings in every `AGENTS.md` | **Fail** on "Current authorization", "Active authorization", "Latest", or "see above/below" | These phrases made closed campaigns look like live rules (contradictions C1–C11). Passes today. |

**Cost:** about 40 lines of Python in an existing file. No API calls, and a
fraction of a second per `make test`.

**One caution:** `agents_check.py` has 53 lines of uncommitted edits from
earlier work. F builds on them and stays out of any unrelated commit.

**Decision (2026-11-17):** apply what is best: F1 (warn 32,768 / fail 60,000), F2 (≤160 characters, tag, existing file, pointers only) and F3. Applied with tests.

---

## 10. Decision checklist

| # | Decision | My recommendation |
|---|---|---|
| §1 | Also raise the limit in base `~/.codex/config.toml` (your home config) | Yes |
| §2 / D1 | Grouped, shortened memory index | Apply (append the five figures first) |
| §3a / D2 | Shrink rule duplicates in memory to their rationale; split repair-autonomy | Apply |
| §3b | Duplication inside `AGENTS.md`: keep testX, commits, Codex-memory; drop the rest | Apply |
| §4 | Restore the six Ladon rules plus the full testX clause; label legacy README lines | Apply |
| §5 | B safe versions (B2–B7, Ladon section); B1 merge | Apply B2–B7; you rewrite B1 |
| §5 | Drop the ≤12 KB target | Yes |
| §6 | Root `AGENTS.md` clarity edit (out of scope) | Optional |
| §7 | D3 merges; D4: delete one file, shrink three, keep the rest | Apply |
| §8 | File charters; Workflow sentence; PROGRESS split; thesis_decisions note; HINTS order | Approve the charters first, then the split |
| §9 | F1 (warn 32,768 / fail 60,000), F2, F3 | Apply F1 and F3 now, F2 after D1 |

**Suggested order** once approved:

1. §4 (Ladon restores, which are safety rules).
2. §5 B and §3b.
3. F1 and F3.
4. §7 D2–D4, then §2 D1, then F2.
5. §8.

After each step:

- run `make agents-check` and `make test`;
- re-measure the scope bytes;
- for §4 and §5, run the seven probe questions from the cuts report in a fresh
  session of each harness.
