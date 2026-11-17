# Omphalos context-rot audit: findings and where Guille should focus

> **Links:** every file reference is a clickable relative link. In VS Code,
> Ctrl+click it in the editor or click it in the Markdown preview
> (Ctrl+Shift+V); `#L157` jumps to line 157. The links are relative to this
> file's location (`examples/omphalos/docs/`). If this file is moved, they break.

## Context
Guille suspects that agents on omphalos suffer from context rot, with bloated
and contradictory instructions. He asked for three things: test the hypothesis
with a reliable method, point to the contradictions, and propose deletions or
summaries. **Nothing is modified by the agent.** Guille makes the cuts himself,
so a human sets the criteria. Everything below is read-only evidence.

**How reliable these findings are:** I measured §1 myself and read all four
`AGENTS.md` files and `memory/README.md` in full. The memory-file
classification and most memory contradictions came from a sub-agent audit. I
spot-checked three of its claims and all three hold:
[MEMORY.md:11](../memory/MEMORY.md#L11),
[omphalos-resource-completion.md:48](../memory/omphalos-resource-completion.md#L48)
and
[omphalos-ace-hint-on-error.md:37](../memory/omphalos-ace-hint-on-error.md#L37).
The other memory items are unverified: check each file before deleting it.

## 1. Is the hypothesis true? Mostly yes, though the problem is less raw size than stale, contradictory content
There is no single standard metric for context rot, so I used four reproducible measurements:

| Measure | Result |
|---|---|
| Instruction bytes loaded per scope (bytes÷4 ≈ tokens) | [root AGENTS.md](../../../AGENTS.md) 8.2 KB (~2k tokens); [omphalos/AGENTS.md](../AGENTS.md) 22.6 KB (~5.6k); [ladon/AGENTS.md](../ladon/AGENTS.md) 21.9 KB (~5.5k); [memory/MEMORY.md](../memory/MEMORY.md) 13.2 KB (~3.3k). Total ~16k tokens when working in `ladon/`. That is moderate against the window. |
| **Codex hard cap** (`project_doc_max_bytes = 32768`, the default in codex 0.160, not overridden in `~/.codex/`) | omphalos scope: 30.8 KB, 1.9 KB short of the cap. **In ladon scope: 52.6 KB, so Codex silently truncates.** It sees only the first ~1.9 KB of `ladon/AGENTS.md`, which is the Oct‑1 outcome narrative. It never sees the rules. |
| Share of the text that is live rules | About 60% of `omphalos/AGENTS.md` and 80% of `ladon/AGENTS.md` are closed-campaign "Active/Current authorization" paragraphs, written in present tense with dollar ceilings. 40 of 56 memory files (~200 of 283 KB) are closed history or stale. 48 of 53 index lines exceed 150 chars, up to 622. |
| Session transcripts (`~/.claude/projects/...delphyne/*.jsonl`) | First turn is ~41–57k tokens. Sessions peak at 110k–243k tokens (4 of 6 sessions passed 100k). Reading a file under a directory re-injects that directory's `CLAUDE.md`; this session got `omphalos/` and `ladon/` twice. The workflow requires editing [PROGRESS.md](../PROGRESS.md) (185 KB, ~46k tokens) and [HINTS.md](../HINTS.md) (91 KB). |

**Verdict:** the static bloat is real but moderate. The damaging part is that
agents receive **contradictory present-tense rules**, plus a Codex truncation
bug. Long sessions that touch `PROGRESS.md` make it worse.

**Re-test method:** before and after the cleanup, give a fresh session in each
harness (from `omphalos/` and from `ladon/`) the same fixed probe questions. The
answers should match the intended rules.
1. May I commit?
2. May I run `make test`?
3. What alpha does Ladon use?
4. May I run `make ladon-status`?
5. May I read testX?
6. Which campaign is currently authorized, and with what budget?
7. Must I read `MEMORY.md`?

## 2. Contradictions to resolve first (they change agent behaviour)

> **Resolved 2026-11-16.** Guille's decisions on C1–C11 are implemented: see
> the *In force* blocks in [AGENTS.md](../AGENTS.md) and
> [ladon/AGENTS.md](../ladon/AGENTS.md), the history files
> [omphalos_authorizations_history.md](omphalos_authorizations_history.md) and
> [ladon_authorizations_history.md](ladon_authorizations_history.md), and the
> 2026-11-16 entry in [PROGRESS.md](../PROGRESS.md). The `#L` anchors below
> point to the pre-resolution files and no longer match.

**C1. testX.** The closure in
[omphalos/AGENTS.md:157](../AGENTS.md#L157)
conflicts with:
- "one look per headline arm" in
  [omphalos/AGENTS.md:128](../AGENTS.md#L128)
  and
  [:137](../AGENTS.md#L137),
  repeated in
  [docs/usage.md:140](../docs/usage.md#L140);
- [ladon/AGENTS.md:314](../ladon/AGENTS.md#L314)
  ("report recommends a look");
- [memory/ace-reporting-evidence.md](../memory/ace-reporting-evidence.md)
  ("list-only access");
- **[MEMORY.md:11](../memory/MEMORY.md#L11)**,
  which puts a testX result ("D test 31 vs 30") into every session.

**C2. Reading `MEMORY.md` at all.** Three memory files say to keep it closed:
- [omphalos-resource-completion.md:48](../memory/omphalos-resource-completion.md#L48)
- [omphalos-ace-retrospective.md:59](../memory/omphalos-ace-retrospective.md#L59)
- [omphalos-rocq-snippets.md](../memory/omphalos-rocq-snippets.md)

[Root AGENTS.md](../../../AGENTS.md) makes reading
it mandatory for Codex, and Claude Code loads it automatically.

**C3. Verification command.** These say to run `make test`:
- [omphalos/AGENTS.md:342](../AGENTS.md#L342)
- [docs/usage.md:175](../docs/usage.md#L175)

They conflict with
[omphalos/AGENTS.md:167](../AGENTS.md#L167),
which says aggregate `make test` can access testX, so agents should run scoped
equivalents.

**C4. `make ladon-status`.** These allow or require it:
- [omphalos/AGENTS.md:364](../AGENTS.md#L364)
  ("Codex may run it")
- [omphalos/AGENTS.md:368](../AGENTS.md#L368)
  ("don't edit HINTS while it shows a night")

[omphalos/AGENTS.md:165](../AGENTS.md#L165)
forbids it: it imports the eager X loader, so agents should inspect night
metadata directly. Following the rule at `:368` therefore breaks the testX
closure. The same conflict appears in
[dual-harness-setup.md](../memory/dual-harness-setup.md),
[omphalos-ladon.md](../memory/omphalos-ladon.md)
and
[MEMORY.md:25](../memory/MEMORY.md#L25).

**C5. Ladon alpha.** p<0.05 appears in:
- [omphalos/AGENTS.md:120](../AGENTS.md#L120)
- [ladon/AGENTS.md:327](../ladon/AGENTS.md#L327)
- [omphalos-measurement-floor.md](../memory/omphalos-measurement-floor.md)
  and five other memory files

Alpha 0.10 appears in the v2 section,
[ladon/AGENTS.md:270](../ladon/AGENTS.md#L270)
(and
[:266](../ladon/AGENTS.md#L266),
"p<0.05 rules below describe history"), and in
[omphalos-ladon-v2.md](../memory/omphalos-ladon-v2.md).

**C6. Claude-only Ladon.** These say Ladon runs on Claude Code only:
- [root AGENTS.md](../../../AGENTS.md), under
  "Known one-sided pieces"
- [omphalos/AGENTS.md:361](../AGENTS.md#L361)
- [dual-harness-setup.md](../memory/dual-harness-setup.md)

The v2 section,
[ladon/AGENTS.md:262](../ladon/AGENTS.md#L262),
says the same CLI serves both harnesses.

**C7. Commits.** Four rules disagree:
- Never commit:
  [omphalos/AGENTS.md:345](../AGENTS.md#L345)
  and
  [no-unprompted-commits.md](../memory/no-unprompted-commits.md).
- "Topic commits remain authorized":
  [omphalos/AGENTS.md:220](../AGENTS.md#L220)
  and
  [:242](../AGENTS.md#L242),
  a 2026‑09‑16 session grant left in standing text.
- The legacy Ladon KEEP-commit exception:
  [ladon/AGENTS.md:310](../ladon/AGENTS.md#L310)
  and
  [MEMORY.md:25](../memory/MEMORY.md#L25).
- v2 allows commits only inside isolated research repositories:
  [ladon/AGENTS.md:279](../ladon/AGENTS.md#L279).

**C8. Canonical config and reference.**
[omphalos/AGENTS.md:95](../AGENTS.md#L95)
says luna/core/medium/$0.05.
[omphalos-agentic-baseline.md](../memory/omphalos-agentic-baseline.md)
says "rich canonical" and "cap 0.30 current best". Different memory files name
different references: bounded money+focused
([change-control](../memory/omphalos-change-control.md)),
polished v2
([ace-economy](../memory/omphalos-ace-economy.md)),
O1
([ace-independent](../memory/ace-independent-20260919-authorization.md))
and A0
([ace-reporting-evidence](../memory/ace-reporting-evidence.md)).

**C9. Retracted claims still present.**
- [omphalos-ace-hint-on-error.md:37](../memory/omphalos-ace-hint-on-error.md#L37)
  says "Established… use rendering 2 for every future evaluation", which its
  own Cycle 2 retracts.
- [MEMORY.md:6](../memory/MEMORY.md#L6)
  gives $10.4267, which
  [omphalos-ace-x3-reproduction.md](../memory/omphalos-ace-x3-reproduction.md)
  corrects to $11.71.
- [ace-reporting-evidence.md](../memory/ace-reporting-evidence.md)
  contradicts itself on Appendix H versus I.

**C10. Codex config.**
[dual-harness-setup.md](../memory/dual-harness-setup.md)
says `sandbox_mode=workspace-write`. Two files say it must not be set:
[.codex/config.toml](../.codex/config.toml)
and
[omphalos-thesis-document.md](../memory/omphalos-thesis-document.md).

**C11. "Latest" and "Current" labels.**
[ladon/AGENTS.md](../ladon/AGENTS.md)
has six "Current/Latest" blocks and
[omphalos/AGENTS.md](../AGENTS.md#L173)
has four. All belong to closed campaigns, and they refer to each other with
"above/below". For example, "Repair autonomy (latest)" at
[ladon/AGENTS.md:162](../ladon/AGENTS.md#L162)
is not the latest.

## 3. Proposed cuts (for Guille to apply; every move is to a dated archive, nothing is lost)

> Superseded by [context_cuts_20261116.md](context_cuts_20261116.md), which
> re-measures every cut after C1–C11 were resolved.

**Rule to adopt:** an `AGENTS.md` holds only rules in force, written in present
tense. Any authorization, outcome or budget for a finished campaign moves to a
dated document under `docs/`. One line points to that document.

A. **[ladon/AGENTS.md](../ladon/AGENTS.md) (21.9 KB, target ≤5 KB).**
   - Move
     [lines 9–288](../ladon/AGENTS.md#L9)
     (all campaign authorizations and outcomes) to something like
     `docs/ladon_authorizations_history.md`.
   - Keep three things:
     - The v2 rules distilled from
       [:262-288](../ladon/AGENTS.md#L262):
       freeze sources, kernel check, alpha 0.10, never treat missing usage as
       zero, commits only in isolated repos, human promotion, and the
       verification list.
     - A one-line status: "All campaigns closed; no paid run is authorized;
       see history doc."
     - The hint lifecycle.
   - Delete or relabel the
     [Preserved legacy rules](../ladon/AGENTS.md#L290):
     the Claude-only rule, p<0.05, KEEP commits, the testX look and
     `ladon-status`. This fixes C4–C7 and the Codex truncation.

B. **[omphalos/AGENTS.md](../AGENTS.md) (22.6 KB, target ≤12 KB).**
   - Move the campaign paragraphs at
     [:173-242](../AGENTS.md#L173)
     (X3, ACE thesis, sanitized, 09‑16 scope and its follow-ups) to the archive.
   - Fold
     [Budgeting acceptance](../AGENTS.md#L23)
     and
     [Meaning of quality](../AGENTS.md#L47)
     into one short principle.
   - Remove "one look per headline" at
     [:128](../AGENTS.md#L128)
     and
     [:137](../AGENTS.md#L137).
   - Change "make test" at
     [:342](../AGENTS.md#L342)
     to the scoped targets.
   - Shrink the
     [Ladon section](../AGENTS.md#L347)
     to two lines pointing at `ladon/AGENTS.md`.
   - Drop the
     [agent-harness section](../AGENTS.md#L63),
     which duplicates root `AGENTS.md`.

C. **[Root AGENTS.md](../../../AGENTS.md) (out of scope; suggestion only).**
   Update "Known one-sided pieces" for v2.

D. **[memory/](../memory/MEMORY.md) (283 KB, 56 files; target about 16 files).**
   - Keep the 8 guidance files and fix stale lines in three of them:
     [no-unprompted-commits](../memory/no-unprompted-commits.md),
     [measurement-floor](../memory/omphalos-measurement-floor.md)
     and
     [dual-harness-setup](../memory/dual-harness-setup.md).
   - Merge the 3 pricing files into one:
     [pricing-guard](../memory/omphalos-pricing-guard.md)
     and
     [dated-pricing](../memory/omphalos-dated-pricing.md)
     go into
     [pricing-table-no-auto-update](../memory/pricing-table-no-auto-update.md).
   - Merge the 2 server files into one:
     [server-migration](../memory/omphalos-server-migration.md)
     goes into
     [server-name-i34-gpu01](../memory/server-name-i34-gpu01.md).
   - Delete the 8 stale files:
     - [omphalos-ladon](../memory/omphalos-ladon.md)
     - [platform-rebuild](../memory/omphalos-platform-rebuild.md)
     - [x-partitions-ace-v2](../memory/omphalos-x-partitions-ace-v2.md)
     - [benchmark-partitions](../memory/omphalos-benchmark-partitions.md)
     - [pending-ladon-ideas-20261002](../memory/pending-ladon-ideas-20261002.md)
     - [interview-demo](../memory/omphalos-interview-demo.md)
     - [ace-retrospective](../memory/omphalos-ace-retrospective.md)
     - [ace-hint-on-error](../memory/omphalos-ace-hint-on-error.md)
   - Move the 32 closed-campaign files (the `omphalos-ace-*`, `omphalos-coverage*`,
     `omphalos-ladon-*-2026*` and `*-reporting-evidence` files, among others)
     out of `memory/`, for example to `docs/history/`. Their facts already
     live in PROGRESS and reports.
   - Rewrite
     [MEMORY.md](../memory/MEMORY.md)
     with each line at most about 150 chars and no results. In particular,
     remove the testX line
     [11](../memory/MEMORY.md#L11).
   - Add the three unindexed files to the index, or delete them:
     [resource-completion](../memory/omphalos-resource-completion.md),
     [rocq-snippets](../memory/omphalos-rocq-snippets.md)
     and
     [pending-ladon-ideas](../memory/pending-ladon-ideas-20261002.md).
   - Facts already in `AGENTS.md` (thesis rule, experiment judgment,
     measurement floor) should live in one place only.

E. **Docs agents are told to read or edit.**
   - Fix the testX and `make test` lines in
     [docs/usage.md:140](../docs/usage.md#L140)
     and
     [:175](../docs/usage.md#L175).
   - Consider splitting
     [PROGRESS.md](../PROGRESS.md)
     (185 KB) into a short current file plus yearly or campaign archives. The
     workflow makes agents edit it every milestone, and that pulls ~46k tokens
     into a session.

F. **Guard against regrowth (omphalos-only, optional).**
   - Add a byte-budget check to
     [tools/maintenance/agents_check.py](../tools/maintenance/agents_check.py):
     per-scope `AGENTS.md` total under the Codex 32 KiB cap with margin,
     `MEMORY.md` lines at most N chars, and no "Current/Active authorization"
     headings.
   - Or raise `project_doc_max_bytes` in
     [.codex/config.toml](../.codex/config.toml).
     That only hides the bloat, so the byte check is the better option.

## Suggested order for Guille
1. C1–C4: testX, `MEMORY.md` access, `make test` and `ladon-status`. These are safety rules.
2. Cut A (`ladon/AGENTS.md`). This also fixes the Codex truncation.
3. Cut B, then D.
4. E and F.

## Verification after the cuts
- `make agents-check`: symlinks intact.
- Check the bytes per scope: `cat AGENTS.md examples/omphalos/AGENTS.md examples/omphalos/ladon/AGENTS.md | wc -c` should be under 32768.
- Run the 7-question probe from §1 in a fresh Claude Code session and a fresh `codex -p omphalos` session, in both `omphalos/` and `ladon/`. Every answer should match the intended rule.
- On the next sessions, compare the first-turn context size from the transcripts against the 41–57k baseline.
