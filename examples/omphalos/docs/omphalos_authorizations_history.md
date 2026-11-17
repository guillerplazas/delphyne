# Omphalos campaign authorizations and superseded rules (history)

Moved verbatim on 2026-11-16 from `AGENTS.md`, as part of resolving
contradictions C1, C3-C7 and C11 of `docs/context_audit_20261116.md`. Every
campaign below is **closed**; none authorizes new work. The rules in force
are in `../AGENTS.md` (*In force*). Edits made while moving: "Current/
Latest/Active" labels became "(closed)", and "above/below/subsequent"
references got the referenced block's name or date in [brackets]. The
2026-09-19 independent ACE authorization never had a block in `AGENTS.md`;
see `memory/ace-independent-20260919-authorization.md`.

## Closed campaign authorizations, 2026-09-16 to 2026-09-18

Pre-move lines 173-242 (section "Running experiments"), newest first.

**X3 reproduction follow-up, Guille 2026-09-18:** implement the approved
exhaustive investigation plus exactly four fresh arms (original X3 versus
empty context, each at 32768 and 8192 output tokens), all 40 validationX
problems and two replicates: 320 attempts. At most **$20 additional within
the original $50 thesis ceiling**, $18 matrix + $2 infrastructure reserve.
Entry point for both harnesses: `python -m experiments.ace_x3_reproduction`.
Correct cache-write accounting in versioned sidecars, preserve historical
controller admission for reproduction, and enforce the ceiling using full
provider tariff liability. No extra seeds or unfavorable replacements;
unknown bills pause and censoring prevents a complete verdict. No training,
model/prompt/rule changes, artificial cache warmup, or default promotion.
testX and protected challenge remain closed. Keep sealed old code intact.
Stage deliverables uncommitted; local tracking remains unstaged.

**Authorization (closed), Guille 2026-09-18:** implement the approved exhaustive
ACE thesis audit and two development rounds under a **fresh $50 ceiling**,
independent of older ledgers. Entry point: `python -m experiments.ace_thesis`.
trainX supplies learning; validationX supplies the reused development benchmark.
testX and protected challenge data remain completely closed, including mixed
reports. Targets: +10 percentage points coverage OR at least 10% lower
all-attempt inference spend without pooled coverage loss. Learning is separate;
report preparation/amortization. No per-replicate veto or significance chasing.
The reference to inferior models concerns previous coding/review assistants,
not a request to replace the Luna solver. Two bounded training rounds, at most
four fresh interleaved validation arms, no default promotion. Stage uncommitted.
The historical authorizations [2026-09-16/17 blocks] did not limit this newly approved study.

**Authorization (closed), Guille 2026-09-17:** implement the sanitized ACE
audit and refinements with **at most $25 new experiment spend**, independent
of the older $50 campaign. trainX may supply learning and development;
validationX supplies the benchmark (40 problems, two replicates). testX and
protected challenge data remain completely closed. Use
`python -m experiments.ace_sanitized`; both harnesses use this entry point.
Ordinary agentic non-ACE without dropping is the headline comparator;
matched generic controls isolate the playbook contribution. No handoff,
summary, learned retrieval, failure notes or new tools for non-ACE. Report
coverage percent and all-attempt budget reduction; useful trade-offs are
allowed, with uncertainty disclosed. Include bounded playbook learning,
freeze it before validation, preserve sealed archives, and leave changes
staged and uncommitted. No default promotion. The older authorizations [2026-09-16 blocks]
describe historical campaigns and do not constrain this new trainX work.

**Campaign scope (closed), Guille 2026-09-16:** the latest correction [as of
2026-09-16] is
**"Never touch testX"**. It supersedes the earlier permission in this session [not recorded]
and restores the complete closure [testX closure, 2026-09-11], including hashing and mixed
artifacts. The ACE economics/advisor study and matched-budget follow-up
use **validationX exclusively**. No trainX or challenge work. The **same
combined $50 ceiling** covers both campaigns. Topic-based commits are
explicitly requested. Historical sealed protocols retain their original
wording as provenance; their test plans are revoked. Use the validation-only
continuation in `experiments/ace_economy_validation.py`, never the retired
main driver's mixed-scope verifier. This restriction applies to both
harnesses. No held-out confirmation or default promotion is authorized.

The user's subsequent request [2026-09-16] adds `ace_economy_session_20260916`: exactly
80 non-ACE runs with the frozen session reset on validationX, reusing the
paid ACE-reset controls. The same $50 ceiling covers all three campaigns;
the first two settled at $12.30419518 and make no further paid calls.

The subsequent refinement authorization [2026-09-17] adds at most **$20 new spend**
within that same cumulative $50 ceiling. Guille then explicitly allowed
**trainX for refinement pilots**; validationX remains the benchmark and
testX remains completely closed. Polish reset and compact prompts/feedback
independently, then test their combination in both ACE and non-ACE.
**Correction (closed campaign):** reset means history dropping only. Add no handoff,
summary, lookup memory, failure notes or new tool to non-ACE; the matched
reset treatment adds none to either agent. Preserve existing baseline tool
capabilities. Do not require resetting non-ACE when choosing fair cost/
coverage comparators. Code quality and numeric cost/coverage trade-offs
are separate. Topic commits remain authorized; no default promotion.

## Superseded standing text

### Statistics, pre-move lines 116-122

- For claims of statistical support use two-sided **p<0.10** and 90%
  confidence intervals. These are not mandatory pilot-expansion gates.
  Five all-favorable discordant independent problems are the minimum
  (p=0.0625). This is a significance minimum, **not statistical power**.
  Preserve original campaign gates and verdicts. Ladon keeps its legacy
  p<0.05 rule until hint #120 is addressed; Guille deferred that change. Register a meaningful effect and
  assess uncertainty; identical configs can disagree on 1–3 problems.

### Partitions, pre-move lines 128-129 and 136-137

- Partitions: train (tune), validation (check), test (one look per
  headline — never mine its failures for fixes).
...
  the original partitions. Same roles: trainX tunes, validationX selects
  (two seeds), testX gets one look per headline arm. The original

### testX closure (Guille, 2026-09-11), pre-move lines 157-169

The `make ladon-status` ban described the 2026-09-11 incident; the legacy
CLI's eager import became lazy in commit 8349f949 (2026-09-28), and both
Ladon CLIs now run under the testX guard.

## testX closure (Guille, 2026-09-11)

Guille explicitly forbids accessing testX again. This supersedes the older
one-look-per-headline-arm convention [X partitions, 2026-08-25]. Do not read its partition,
statements, cached results, reports or mixed aggregate artifacts, and do not
import modules that eagerly load it. New coverage work uses trainX and
validationX only; protected challenge data also remains excluded.
Use the development-only campaign entry point and `make test-coverage-cycle`.
`make ladon-status` also imports the eager X loader: inspect Ladon night
metadata directly instead of importing its CLI while this closure applies.
Aggregate `make test`, partition checks and repricing can access testX: run
explicitly scoped equivalents instead and document the exclusions. Keep
this restriction in both harnesses through this canonical instruction file.

### Workflow, pre-move lines 333 and 345

  meaningful milestones. Keep the existing Ladon in-flight restriction.
- Leave changes staged and uncommitted — Guille commits.

## Ladon section, pre-move lines 347-369

Legacy nights (2026-09-03 to 2026-09-21) are retired; current Ladon rules
are in `../ladon/AGENTS.md`.

## Ladon (overnight loop, since 2026-09-03)

**Superseded for new work, Guille 2026-09-21:** the approved v2 redesign is
implemented in `ladon/v2/`, with the same CLI for both harnesses. Read
`ladon/v2/README.md` and the v2 section of `ladon/AGENTS.md` [editorial note,
2026-11-17: that section is now in `docs/ladon_authorizations_history.md`;
the rules in force are in `ladon/AGENTS.md`]. Legacy launch
commands are retired; historical status/report remain read-only. New runs
use login-backed OpenAI research and solver decisions, explicit API fallback,
isolated candidates, independent kernel verification, complete clustered
evaluation at alpha=0.10, and human default promotion. The legacy rules
[bullets that follow] remain documentation of old nights and cannot authorize a new one.

- `ladon/` runs unattended nights: hint → arm → paired verdict →
  KEEP commit / DISCARD / INSPECT ("inspect with Fable") / HUMAN.
  Rules and frozen surface: `ladon/README.md`, `ladon/AGENTS.md`.
- **Nights run on Claude Code only** (decision 2026-09-08):
  `ladon/claude_driver.py` depends on that CLI's flag surface, its
  `--max-budget-usd` cap and the Max-plan rate windows. A Codex session
  may read Ladon and run `make ladon-status` / `ladon-report` /
  `ladon-test`, but never starts or resumes a night.
- Selection partition `ladon/ladonX.txt` + baseline
  `experiments/output/x_ladon_agentic`; testX is never run by Ladon.
- Never edit `HINTS.md` / `docs/CLOSED_HINTS.md` / `PROGRESS.md` while `make ladon-status`
  shows a night running.
