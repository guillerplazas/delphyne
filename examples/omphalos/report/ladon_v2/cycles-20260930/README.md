# Ladon: three bounded cycles

**Finished September 30, 2026, at 19:40 UTC.** Read the
[thesis review](THESIS_REVIEW.md) for interpretation, limitations and figures.

- **Time:** 3 h 17 min 30 s, including a 45.56-minute startup repair.
- **Work:** 104/120 solver attempts, 3/3 research requests and 40 complete
  matched pairs (12.15 per live hour).
- **Accounting:** all 1,183 receipts known; no pending or terminal unknown
  requests. Normalized usage **$4.90435464**; API charges **$0**.
- **Execution:** retain four workers. The qualification measured **2.258×**
  serial throughput, with all easy-proof and receipt checks passing and
  all 24 qualification trajectories replaying exactly.

## Generated implementations

| Candidate | Validation evidence | Registered decision | Interpretation |
|---|---|---|---|
| #109: history trimming | 7/8 proofs in both arms; 12.86% lower cost | Keep for review | Trimming never activated; no trimming benefit demonstrated |
| #127: reserve proof submission | 7/8 in both arms; 9.34% lower cost | Inconclusive | All seven forced submissions across both panels parsed; efficacy unresolved |
| #146: typed proof-block parser | Training: 7/8 in both arms; 7.87% lower cost | Inconclusive | Fixtures pass; observed proof extraction unchanged; validation not run |

No new primary hypothesis gained statistical support. No solver default
changed. The unused sixteen-attempt validation allowance was not spent.
Directions were supplied to Ladon; the model authored the implementations.

## Evidence

- [Registered protocol](../../../docs/ladon_cycles.md) and
  [thesis evaluation framework](../../../docs/ladon_thesis_evaluation.md).
- [Original live summary](summary.json), [attempts](attempts.csv) and
  [generated ideas and historical leads](ideas.json). The
  [reviewed catalogue](ideas-reviewed.json) adds final evidence and
  dispositions for six ideas without changing the registered results.
- [Scheduler figure](scheduler-qualification.pdf),
  [candidate comparisons](cycle-evaluation.pdf) and
  [paired history-candidate costs](cycle1-validation-pairs.pdf).
- [Repeated-control diagnostic](control-variation.json) and
  [provider-input audit](review-checkpoints/all-first-requests.json).
- [Final host verification](postrun-verification/verification.json):
  331 permitted tests, scoped pinned Pyright, Ruff and instruction checks.
- [Exact replay audit](postrun-replays.json): all 104 cycle trajectories
  pass; original validation passes 235/236. The
  [one retained prover mismatch](replay-investigation/README.md) remains a
  failure. No fresh model calls were used.
- [Archive summary](archive-summary.json): both completed campaigns sealed,
  with the combined replay limitation explicit and three candidate Git
  histories verified by restoring their bundles.

The original study's 229 remaining validation opportunities also finished,
at 00:18 UTC on October 1: 226 completed and three censored with unknown
usage. Its full original denominator is 240, with 236 completions and four
censored attempts. Results and failure audits are in
[the validation continuation](../validation-continuation-20260930/README.md).
Control, historical #109 and saved #64 achieved 42, 43 and 44 proofs out of
80 each. Both candidate economic comparisons are incomplete. No live
inference remains and no solver default changed.
