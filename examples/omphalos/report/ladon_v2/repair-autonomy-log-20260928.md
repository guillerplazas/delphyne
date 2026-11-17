# Ladon repair-autonomy log, 2026-09-28 to 2026-09-30

Moved verbatim from `memory/omphalos-ladon-repair-autonomy.md` on 2026-11-17
(context cuts step 3): it is a running campaign log (R2, R3, R4), not
guidance. The rule itself is *Repair autonomy* in `ladon/AGENTS.md`. Memory
links of the form `[[name]]` refer to files in `memory/`. Running-status
sentences describe the moment they were written; the September 30 status
line near the top supersedes them.


On September 28, 2026, Guille objected to repeatedly stopping after routine
diagnostic failures. Inspect, understand and fix them, then continue the
original AutoResearch study. Ask only when a critical problem actually needs
his decision. Do not request another confirmation for each operational patch.

Latest status, September 30: R4 stopped at 01:01 UTC on a confirmed provider
capacity failure; earlier running checkpoints below are historical. All
training is consumed and 229 original validation cells remain unstarted.
The approved bounded concurrent-cycle plan and current implementation status
are in [[omphalos-ladon-cycles-20260930]].

This supersedes previous local instructions to seek a new authorization after
each failed Ladon gate. Preserve consumed opportunities and old archives;
record amendments before new inference. Login-only scope, closed testX and
challenge data, complete measurement denominators and no default promotion
remain in force. Never make an unknown receipt look known to advance a gate.

The first continuation separates an intentionally cancelled diagnostic from
normal-call qualification. It reuses the passing readiness/normal-role checks,
keeps the cancelled usage unknown, and runs four unstarted typed fixtures.
The original 12 qualification / 8 proposals / 264 train / 240 validation
schedule remains, with five unused diagnostics retired. Protocol:
`docs/ladon_research_continuation.md`. Command for both harnesses:
`python -m ladon.v2 continue-study research-continuation-20260928`.

That continuation passed all four fixtures, then a read-only quota RPC
returned HTTP 503 after 46 solver calls. Every one of its 50 admissions
has final usage; two cells completed and the third stopped before its
twelfth call. The next registered fork is `research-continuation-20260928-r2`,
command `python -m ladon.v2 resume-study research-continuation-20260928-r2`.
It carries all reservations/receipts, replays eleven saved responses and
matches 58 worker events plus the unadmitted request. Original remaining
time and decision/cost budgets apply. No replayed call reaches a provider.
The classifier now recognizes the pinned quota RPC's explicit HTTP 503
message envelope. See `docs/ladon_readiness_continuation.md`; the parent
remains sealed and must not be counted twice in cumulative usage.

R2 subsequently passed all twelve qualification cells (ten proofs, all six
easy proofs, twelve exact replays, 135 known solver requests). Five research
proposals completed, but the sixth real request reached 180 seconds and was
interrupted without a usage receipt. Local history/log inspection and a
read-only thread lookup cannot recover it. Logical-study total: 145 admissions,
144 known plus one unknown, $3.42429948 lower bound. The earlier cancellation
diagnostic retains another separate unknown. No jobs remain running.

Routine repairs continued: empty candidate sandbox mount points and a #143
gate bypassing actual prompt rendering were fixed. All five completed
proposals pass the corrected offline checks unchanged. The fixed #64 corpus
completed 120 parity-passing measurements, removing 20 tactic executions;
median ratios 1.00471 cold / 0.98776 warm show no 10% time gain. Training and
validation remain unstarted. Guille approved the explicit exception in
`docs/ladon_research_accounting_amendment.md` with “you have as much session
usage as you want continue”. R3 carries all 145 admissions once, keeps the
failed slot consumed with unknown preparation cost, and finishes only the
unstarted original work. Both harnesses use `python -m ladon.v2
resume-research research-continuation-20260928-r3`. No extra proposals or
qualification draws; original training/validation rules remain. Report: the R2 README under report/ladon_v2.

Related: [[omphalos-ladon-output-control-20260928]],
[[omphalos-ladon-strengthening-20260928]].

R3 ran in tmux `ladon-research-20260928-r3`. Both remaining #146
proposals completed with full receipts ($1.26503000 normalized) and passing
gates. All eight opportunities are consumed, seven valid proposals and one
censored. Training registered 240 cells (nine candidates plus shared control,
12 theorems × 2 draws). Source is frozen while the live study runs. The full
permitted suite passes 200 tests plus 28 legacy checks. Do not restart R3's
registration or add R2's inherited ledger again.

Early R3 evidence: the first training control's 22 decisions replay exactly.
The first #109 draw never crossed 24,000 canonical prefix characters; its
second draw did, kept raw history intact, and ended unsolved at the time
admission boundary after 27 known receipts. That boundary replay passes.
`tools/reports/ladon_history_exposure.py` verifies both source audits and
exports the figure/CSV. Prefix telemetry contains two empty fixed-example
reads followed by the live query prefix; a prepared but unadmitted query can
add another triple. Do not pair raw-prefix events one-to-one with paid calls.
Use the candidate's pydantic serialization for the character threshold.

Read-only live status for both harnesses: `python -m tools.reports.ladon_live
research-continuation-20260928-r3 --session ladon-research-20260928-r3`. It
confirms the actual driver beneath that tmux pane and separates pending
receipts from terminal unknown usage. Without process evidence, it reports
execution_not_confirmed rather than inferring liveness from reservations.
The old frozen summarize-study command says registered while running.

The first completed training cell from all ten arms replays exactly with
provider dispatch forbidden (including one normal unsolved time-budget stop).
`report/ladon_v2/research-continuation-20260928-r3/verify_first_arms.py`
reproduces this offline check. The read-only command
`python -m tools.reports.ladon_mechanism_exposure CAMPAIGN` audits completed
training/validation traces for #127/#109/#143/#79 exposure. It checks raw
history preservation and call hashes; it has no new inference or selection
rule. The early immutable snapshot covers twenty cells. #64/#146 live
differential exposure is unavailable, not reported as zero.

The first decision-budget stops prepare an unadmitted 33rd query. The
exposure helper distinguishes Delphyne decision/cost boundaries from host
time-admission stops; never count that extra prepared prefix as a paid call.
Saved #79 on the first AMC theorem used 32 searches and no proof attempt;
the full boundary replay passes. On the same theorem both #127 variants
had five suppressed-tool turns, all returning an empty action object.
Native completions are saved in `first-empty-suppression-actions.json`.
The wire schema allows emptiness but host semantics reject it as paid parse
feedback. Hint #155 records the follow-up; do not repair frozen candidates
or add replacements during the active comparison.

Correction: `h127-first-live-mechanism.json` labelled host-rendered nonempty
text as `proof_text`. Its seventh native action was actually empty; the host
rendered its JSON as parsing feedback. Preserve the old audit and read
`h127-first-live-interpretation-correction.json` for the corrected claim.
The cell eventually did earn a kernel proof. Proposal 2's first forced
decision did contain proof text. Native action auditing now distinguishes
wire validity, usable actions and empty responses; do not infer proof
submission solely from nonempty host response content.

At the 2026-09-29 01:10 CEST checkpoint, R3 training had fifty completed cells
and 39 certified proofs. The first forty completed
cells had 582 successful readiness checks, no retries; the source-hashed
snapshot is `training-readiness-first40.json`. Do not stop merely because
a healthy experiment takes hours.

R3 subsequently stopped at 01:45 CEST: 53 complete training cells/39 proofs,
one unknown-usage attempt and 186 unstarted cells. No inference job remains;
validation is unstarted. On h146_p1/mathd_numbertheory_629/draw 0, request 26
repeated closing braces until the work deadline. There were zero usage
notifications before or during acknowledged interruption and settlement.
Targeted local-history/log inspection and read-only thread/read recovered
nothing. Logical-study total is 909 admissions/907 known/two unknown,
$6.68525068 lower bound; do not add inherited R2 again.

All 53 completed cells now replay exactly (736 calls, zero inference).
Opt-in output-control-2 detects 512-character patterns of period 1–8;
it flags none of 903 completed responses and catches the failed trace
about 25.45 seconds before the recorded interruption. It is containment,
not recovered accounting. Default historical output-control-1 remains.
The full solver receipt requirement is outside the approved researcher
exception. Guille's September 29 instruction to resume pending progress approves the
bounded exception in docs/ladon_solver_accounting_amendment.md. R4 carries
the complete R3 ledger once and closes only confirmed interrupted solver
turns with unknown usage. Such cells remain consumed and cannot qualify
economic comparisons. Finish only 186 unstarted training cells and original
conditional validation; no repeated proposal, cell or timing measurement. Keep consumed cells, unknown
costs, source snapshots, closed partitions and original ceilings intact.

R3 is sealed at 8,270 files; archive-manifest SHA-256 is
`babe8ed9afca00401540e4656bcfd7cf655461a562c150bc1eb47c4e24f8650f`.
All frozen source/snapshots and the 2,368-file R2 seal verify unchanged.
The failed cell's 25-response prefix separately replays through 126 events
and reproduces its exact 26th request, without changing the journal.
The final permitted suite passes 226 tests plus 28 legacy checks; scoped
Pyright 1.1.406, Ruff and agents-check pass. Reports, code and the sealed
campaign are staged; local tracking is unstaged. HEAD stays 8349f949.
INTERRUPTION.md and interruption-verification.json in the R3 report contain
the final evidence. A standalone interruption timeline is available as
PDF/SVG/PNG/CSV; its dashed trigger is retrospective, not a live patched run.

R4 launched on 2026-09-29 at approximately 09:52 CEST in tmux
`ladon-research-20260929-r4`, driver PID 1178635 at launch. Both harnesses
use `python -m tools.reports.ladon_live research-continuation-20260929-r4
--session ladon-research-20260929-r4` for read-only process confirmation.
It resumed exactly at h146_p2/mathd_numbertheory_629/draw 0; new usage
receipts are being recorded. Do not restart registration, repeat prior
cells, or edit its frozen source while it runs. The launch source and all
11 qualification/training snapshots match registration. Its shell wrapper
writes summary.json and exports when the driver finishes or stops.

The solver closure verifies the single unknown terminal request against
matching native IDs, one acknowledged interruption, interrupted terminal
state, no provider/control/quota error and hashed evidence. It consumes
the cell, preserves costs as null, and permits other registered cells.
Missing/contradictory terminal evidence still blocks. Incomplete candidates
remain ineligible; missing validation tests retain their Holm family slots.
R4's tariff explicitly keeps September 28 prices/date. The exact full
archive transfer passed offline with provider calls disabled, nine valid
candidates and all 120 timing measurements reused. The safe suite passed
253 tests plus 28 legacy checks, scoped Pyright/Ruff pass; 17 pre-existing
Why3 errors remain at root. Report and reproducible check:
report/ladon_v2/research-continuation-20260929-r4/README.md.

The first resumed R4 cell finished normally, unsolved at the time-admission
boundary: 29 fully priced requests/$0.09462740, 574.31 seconds, no new
unknown receipt. All 29 native settlements confirm output-control-2. The
next original control cell started automatically. Training now has 54
complete cells/39 proofs plus the one carried censored cell.

Post-run reporting: the frozen legacy plot exporter assumes complete
validation comparisons. A separate read-only tool,
`python -m tools.reports.ladon_development_report CAMPAIGN --output PATH`,
exports full JSON/CSVs and tables with unavailable comparisons handled
explicitly. It preserves known request prefixes, censored cells and the
full comparison dictionary. Two regression tests and scoped Pyright pass.
Tmux `ladon-report-20260929-r4` runs finish-report.sh, which waits for
finished.json/stopped.json and then writes development-summary.json and
development-exports/. It makes no inference and never changes the running
host. The old summary/plot step may fail on incomplete validation results;
use the independent development export in that case. Correct the frozen
host's legacy formatter only after the running study ends.
