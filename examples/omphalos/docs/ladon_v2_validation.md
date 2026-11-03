# Ladon v2 implementation evidence — 2026-09-21

**September 28 strengthening:** the new study protocol and runner are
implemented. The registered readiness comparison stopped after 157/256
checks on `account/read` error -32603; no lifecycle qualified and no model
request was dispatched. New solver/research effectiveness is unmeasured.
The [strengthening report](../report/ladon_v2/strengthening-20260928/README.md)
contains current offline checks, source hashes and the stopped registration.
New tests cover late settlement, budget-stop replay, event routing, shared
allowances, task-gate positive/negative controls, cold/warm verification
measurement, and report exports. Historical live qualification below does
not qualify the new controller.

**September 28 follow-up:** four additional opportunities are now closed.
Qualification passed 24 proofs/replays; no complete optimization panel was
obtained. Known normalized usage is $1.76291280 plus one unknown receipt.
The [cohort report](../report/ladon_v2/followup-20260928/README.md) records
operational repairs, the remaining quota-read stall, and current checks
(52 focused + 28 permitted legacy tests; scoped typing and Ruff pass).
The September 21 evidence below remains historical.

The implementation includes a working login-backed researcher and solver,
an explicit API fallback, isolated source/candidate execution, transactional
accounting, independent original-theorem verification, complete clustered
evaluation, historical hint reassessment and a bounded pilot driver.

## Live login qualification

The sealed qualification build is
`fbfa7ca1de4ce9c229e2ce6cb8adbfe33079f8833ba7b3cd3d41bc1563639e67`.
Artifacts are in
`experiments/campaigns/ladon_v2/pilot-login-20260921-v2/qualification/`.

| Measurement | Observed |
|---|---:|
| Unique development theorems | 3 |
| Replicates per theorem | 2 |
| Completed smoke attempts | 6/6 |
| Independently compiled and kernel-checked solves | 6/6 |
| Codex login decisions | 9 |
| Exact unpaid strategy replays | 6/6 |
| Input tokens | 59,520 |
| Cached input tokens | 0 |
| Output tokens, including reasoning | 2,059 |
| Reasoning subset of output | 1,698 |
| Normalized solver cost | $0.0143748 |
| Unknown receipts | 0 |
| API requests / API charges | 0 / $0 |

These are smoke results on three simple, permitted training theorems, not
six independent benchmark problems and not an optimization comparison.
Multi-decision trajectories also replayed exactly. All proofs were checked
again with the subsequently hardened independent verifier, without fresh
inference. See [`implementation-evidence.json`](../report/ladon_v2/implementation-evidence.json).

One login-backed GPT-6 Astra/high researcher request produced a bounded
#64 proposal, using $0.40988 in API-equivalent tokens. Its patch is retained
at `pilot-login-20260921-v2/candidates/candidate_1/`, on the isolated branch
`research/6ea79302e2f7053a`. It reuses an explicitly finished **single-goal**
probe state and retains the final Qed check; it does not install the unsafe
multi-goal state-threading shortcut. The synthetic correctness gates pass.
No performance gain is claimed, and it was not merged into the main code.

Combined normalized inference is **$0.4242548**, with no API spending.
Research cost is kept separate from solver cost. Normalization is not a
subscription invoice or a claim that subscription resources are unlimited.

## Offline verification

- `make ladon-test`: 32 new/budget tests plus 28 applicable historical tests
  pass. Four historical tests that load/regenerate old benchmark panels are
  explicitly excluded from the scoped target.
- Twelve real Rocq transport tests pass under the development-only access
  guard. One existing fork-in-a-multithreaded-process warning is reported.
- Bridge parity: all 13 calls in the three sampled validation configurations
  are byte-identical. Initial testing exposed an over-broad Ltac ban; local
  tactic definitions now remain available, while unsafe proof escapes stay
  rejected. This is sampled parity, not exhaustive archive certification.
- Scoped Omphalos Pyright and Ruff pass; dual-harness invariants pass.
- The edited implementation passes Git's whitespace check. Frozen source
  snapshots retain upstream whitespace verbatim, so including those evidence
  files in the check reports inherited warnings; changing them would invalidate
  their recorded identities.
- Root `make pyright` passes the main project, then stops at 17 errors in
  `examples/find_invariants/why3_utils.py` because `why3py.simple` is missing.
  That dependency/code is outside the authorized edit scope and was not changed.
- Aggregate example/partition tests were not run because they open protected
  data. No testX or ACE challenge statements/results were opened.

The new tests cover theorem replacement/admission attacks, failed goal
queries, same-size large-file mutations, unregistered/deleted files,
registration serialization, immutable receipts, missing/duplicate panels,
all-attempt costs, early native events, quotas, output limits, timeouts,
real isolated proof execution, retained candidate repositories, receipt
recovery and full candidate registration without inference. The API fallback
has mocked transport/tariff/archive coverage; it was not qualified with a
paid live API pilot.

## Scope and remaining work

There were **zero optimization-training and zero optimization-validation
attempts**. The 238-attempt protocol and larger thesis study are implemented
or specified in [`ladon_v2_experiments.md`](ladon_v2_experiments.md); their
scientific outcomes do not yet exist. The #64 candidate remains a research
artifact, not a demonstrated improvement.

An initial registration serialization defect was caught before admission:
`600` and `600.0` produced different canonical identities. That empty
registration was preserved and replaced, not edited in place. The sealed
live build was subsequently followed by offline hardening: bounded compiler
output, explicit API tariff checks, synthetic pre-benchmark gates and the
Ltac compatibility fix. Registrations retain their exact source identities.
Use a **new registration and qualification** for an optimization campaign
on changed code; the old pilot must not be silently continued against a
different controller. The existing #64 proposal can be re-retained against
that control without buying another research response.

No default was promoted. Main-checkout changes are staged for Guille and
uncommitted. Historical verdicts and measurements remain intact. Local
HINTS/PROGRESS/memory updates remain outside the staged deliverables.

The completed journals are retained alongside readable JSON exports, native
events, source snapshots and patches. The candidate's nested Git repository
stays local; its branch/commit identities, exact patch and manifests are archived.
