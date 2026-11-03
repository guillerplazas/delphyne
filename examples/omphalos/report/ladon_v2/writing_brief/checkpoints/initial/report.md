# 1 AutoResearch in Omphalos

**Ladon proposes and evaluates changes to a Rocq proof solver.** It adapts
the propose–measure–retain loop in
[Karpathy's AutoResearch repository](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md).
The aim is to improve verified proof coverage and resource use. The current
implementation is Ladon v2; earlier nights used a less isolated controller.

## Elements of the research loop

A **hint** states a possible improvement. The `Researcher` receives the
hint, permitted source files and a bounded proposal task. It returns
structured edits. Code applies the patch in a separate repository and checks
its scope, correctness and intended behavior.

Accepted patches enter **matched control–candidate experiments**. The
`Solver` is a Delphyne program. It proposes proof scripts or requests tools;
Rocq returns checked feedback. Delphyne policies select the model, search
procedure and budgets. A separate controller owns request admission,
accounting, experiment scheduling and recovery.

### Figure 1 From a supplied hint to reviewable evidence

![](figures/research_flow.png){width=100%}

An independent verifier compiles a proposed proof against the **original
statement** and checks it with the Rocq kernel. The candidate cannot write
its own certificate or usage ledger. Failed proposals and inconclusive
experiments remain in the archive.

## Main changes from the reference repository

| Design choice | AutoResearch reference | Ladon v2 |
|:---|:---|:---|
| **Objective** | Lower validation loss after fixed-time model training. | Checked proofs, total cost and execution time. |
| **Editable surface** | The agent edits `train.py`; instructions freeze `prepare.py`. | Structured patches in isolated snapshots; the host owns evaluation. |
| **Experiment control** | Repeated training runs on a dedicated branch. | Registered panels, finite allowances and isolated parallel workers. |
| **Decision** | Keep an improved result; revert an unsuccessful change. | Apply a practical rule, report uncertainty, retain evidence for human review. |

The controller checks spending and deadlines **before admitting each request**.
Receipts arrive afterward, so the last response can cross a nominal allowance.
A resumed attempt retains its earlier decisions, costs and elapsed time.
Missing usage remains unknown. Default changes require human review.

::: infobox
**The main contribution is controlled experimentation around proof search.**
The recent studies supplied research directions to Ladon. The model authored
the implementations; these studies do not measure autonomous invention of
research questions.
:::

\newpage

# 2 Experiments and runs

The early ledger records **five nights and nine hint outcomes** in September
3–5: six offline analyses and three benchmarked changes. Seven entries ended
in review and two were discarded. These historical labels use the older
evaluation rules. The quantitative overview below covers three later studies.

::: config
Recent solver: **Luna-medium** · Researcher: **Astra-high** · Backend: ChatGPT login ·
Per solver attempt: **32 decisions, 600 seconds, $0.10 normalized allowance**
:::

## Three later studies

<!-- report-table: census -->

| Study | Attempts (Q / T / V) | Research | Known $ | Unknown |
| --- | --- | --- | --- | --- |
| Original study (Sep 28–Oct 1) | 492 (12 / 240 / 240) | 8 | ≥24.204 | 7 |
| Three cycles (Sep 30) | 104 (24 / 48 / 32) | 3 | 4.904 | 0 |
| Night (Oct 1–2) | 300 (12 / 48 / 240) | 2 | ≥12.870 | 9 |

<!-- /report-table -->

**Q / T / V** means qualification, training and validation attempts.
The original study includes its resumed stages once. It excludes older pilot
runs and the earlier preparation of reused patches. Four diagnostic requests
are included in its cost. A research request asks for one implementation.
“Unknown” counts requests without an authoritative usage receipt.

The listed studies contain **896 solver attempts and 13 research requests**.
Twelve research requests produced implementations that passed their gates;
one ended with unknown usage. These counts measure engineering output, not
thirteen independent research ideas. Several proposals address the same hint.

**Cost includes unsuccessful attempts and proposal generation.** Normalized
dollars apply a fixed tariff to recorded login tokens. They are not
subscription invoices. Unknown receipts make the marked totals lower bounds.
Human supervision and server compute are outside these ledgers.

## Figure 2 More parallel work; substantial repair time

![](figures/execution.png){width=100%}

The serial/four-worker qualification used six theorems and two draws per
profile. Throughput rose from **19.10 to 43.13 attempts/hour**; mean request
latency stayed near fourteen seconds. The observed ratio is **2.26×**.
The trajectories differ, so this is an operational comparison rather than
an identical-workload scheduling experiment.

The October 1 night lasted **12.82 hours**. Intervals from a stop to its first
resumed prefix totaled **8.60 hours**. They include diagnosis, testing,
approval/preparation and the final canary. Ordinary model requests averaged
16.08 seconds. The long duration mainly reflects interrupted operation.

::: infobox
**Parallelism improved observed throughput, but reliability limited turnaround.**
The September 30 batch produced three complete training screens in 3.29 hours.
The following night required five supervised host repairs. Those repairs are
external engineering work, not discoveries made by Ladon's researcher.
:::

\newpage

## Validation schedules and observed proof yield

Each arm below has **forty problems and two draws: eighty opportunities**.
A proof counts only after independent certification and the registered cost
qualification. Censored attempts remain in the denominator. “Unknown” counts
opportunities with an unresolved usage receipt.

<!-- report-table: validation -->

| Panel | Method | Proofs / 80 (%) | Known $ | Unknown |
| --- | --- | --- | --- | --- |
| Original | Control | 42/80 (52.5%) | 3.206 | 0 |
| Original | History removal | 43/80 (53.8%) | ≥2.885 | 2 |
| Original | Single-goal closer reuse | 44/80 (55.0%) | ≥3.006 | 2 |
| Oct 1 | Control | 43/80 (53.8%) | ≥2.932 | 3 |
| Oct 1 | Existing history removal | 43/80 (53.8%) | ≥2.979 | 2 |
| Oct 1 | Existing submission rule | 41/80 (51.2%) | ≥3.220 | 4 |

<!-- /report-table -->

The first panel belongs to the original study. The second is the October 1
night, with a newer host and contemporaneous controls. **Compare within each
panel.** The extra observed proofs in the original study do not establish
a cost benefit while candidate costs remain incomplete.

The October 1 validation schedule used the existing history and submission
variants. Its fresh earlier-submission finalist was excluded by the registered
time-fit rule. That finalist therefore has **training evidence only**.

## Audit and operational recovery

<!-- report-table: replay -->

| Audit scope | Exact | Mismatched | Unrun |
| --- | --- | --- | --- |
| September 30 cycles | 104/104 | 0 | 0 |
| Original study: validation | 235/236 | 1 | 0 |
| October 1 night | 286/289 | 3 | 0 |

<!-- /report-table -->

These checks replay saved model decisions through a fresh prover; they do not
sample new model responses. The original-study audit row covers validation
only. Four retained mismatches involve prover failure feedback or a resumed
time boundary. **Proof certification and exact trajectory replay are separate
checks.** A replay mismatch remains a failure even when accounting is intact.

The last night's validation ended with **229 complete, two failed and nine
censored attempts**. The final host repair corrected retry-notification
handling. After the patch, all **39 requests with 120 retry notices** completed
with authoritative usage. The nine earlier interrupted costs remain unknown.
This verifies the repaired path on observed traffic; it is not a general
reliability estimate.

## How we evaluate Ladon

| Question | Measurement |
|:---|:---|
| **Can it run trustworthy experiments?** | Complete receipts, certified proofs, replay results and interventions. |
| **How fast is it?** | Time to a complete comparison, including qualification and repair pauses. |
| **What does the researcher produce?** | Valid patches, activated mechanisms and completed comparisons. |
| **Does a candidate help the solver?** | Coverage, all-attempt cost, cost per proof and prover time. |

Current comparisons group repeated draws by theorem. They report **90%
intervals**, use two-sided tests at **0.10**, and check theorem-family
sensitivity. Planned validation hypotheses receive Holm correction.
Practical retention, statistical support and default promotion are distinct.
ValidationX is reused development data. No held-out result is claimed.

\newpage

# 3 Effective and promising ideas

## Automatic completion after a proof proposal

An idea from the **early informal AutoResearch work, before the Ladon name**,
was to integrate tactic automation into verification. After an incomplete
proposal, the checker retains the valid prefix. It tries a bounded battery
on usable remaining goals. If they all close, Rocq checks the assembled proof.
Routine goals can finish without another model decision.

This origin was supplied by the project author. The general recipe has
predecessors in
[Rocq-MCP's automation tools](https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f)
and the
[Rocq skill's repair workflow](https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md).
The contribution is its **integration and evaluation in the proof loop**.

### Figure 3 Reproduced evidence for automatic completion

::: config
Both agents: no ACE playbook · Tools: `ReadSkill`, `SearchRocq` ·
**Completion: plain → automatic** · Limits: 32 decisions / $0.10
:::

![](figures/completion.png){width=100%}

<!-- report-table: completion -->

| Setting | Proofs (%) | Cost ($) | $ / proof | Coverage Δ (%) | Saved (%) |
| --- | --- | --- | --- | --- | --- |
| Plain checking | 49/80 (61.2%) | 1.863 | 0.0380 | +0.0 | +0.0 |
| Automatic completion | 56/80 (70.0%) | 1.754 | 0.0313 | +14.3 | +5.8 |

<!-- /report-table -->

**Coverage Δ** is the relative coverage change. **Saved** is the reduction in
total inference cost, including unsuccessful attempts.

These are **160 model attempts from the independent ACE audit**, reused here
as evidence for an early AutoResearch idea. They are separate from the 896
Ladon attempts in Section 2. Both arms use Luna-medium through the API.
Checker assistance and its matching instructions change together.

Automatic completion raises observed coverage by **8.75 percentage points**,
with **5.82% lower inference cost**. Cost per proof falls by **17.59%**.
Both draws favor completion: 28 versus 25 proofs, and 28 versus 24.
The saving remains uncertain: its theorem-grouped 90% interval is
**−19.3% to +25.2%**, with cost p = 0.690.

::: infobox
**Automatic completion is the strongest reproduced solver example in this report.**
It improves the observed cost–coverage balance. The experiment measures the
integrated checker and guidance, and does not isolate each tactic or establish
a universal benefit.
:::

## Reliability improvements already exercised

The current controller preserves exact paid prefixes across repairs and
contains oversized requests within their own attempts. A shared allowance
covers concurrent workers. Independent proof certificates prevent a candidate
from assigning its own success label. The measured throughput and retry
results in Section 2 support these engineering changes.

\newpage

## Reserve an opportunity to submit a proof

Long tool sequences can consume the search budget before the solver submits
a proof. **Hint #127 temporarily removes tools and asks for a proof.**
The September 30 implementation exercised seven such submissions; all parsed.
Its small validation screen tied coverage at lower observed cost.

### Figure 4 Submission control is a lead, with limited evidence

![](figures/candidates.png){width=100%}

<!-- report-table: candidates -->

| Candidate and panel | Proofs: control → candidate | Cost ratio (90% CI) | Practical decision |
| --- | --- | --- | --- |
| Six-tool submission · validation | 7 → 7 / 8 | 0.907 [0.705, 1.192] | Inconclusive |
| Three-tool submission · training | 8 → 9 / 16 | 1.019 [0.890, 1.173] | Keep for review |
| Earlier history removal · training | 8 → 7 / 16 | 0.934 [0.829, 1.051] | Inconclusive |

<!-- /report-table -->

The six-tool version narrowly missed its registered 10% validation-saving
gate. The fresh three-tool version gained one training proof and passed its
practical coverage gate. **Neither has statistical support.** The fresh
version also changes submission wording and empty-body handling; this is an
implementation comparison, not a threshold-only ablation.

## Shorter history and cheaper prover work

**Hint #109 retains the current proof state while removing older dialogue.**
The October 1 version activated on eight training theorems. It cost 6.6% less
but produced seven proofs versus eight. An earlier small screen showed a
12.86% saving while trimming nothing. That saving cannot be credited to the
proposed mechanism. The idea remains open, with mixed evidence.

**Hint #64 reuses an already checked closer for a single remaining goal.**
A 120-measure offline comparison removed twenty duplicate tactic executions.
Median runtime ratios were 1.005 cold and 0.988 warm, missing the 10% target.
The original validation yielded 44 proofs versus 42, with incomplete costs.
The patch is worth preserving; a runtime improvement is unestablished.

# 4 Conclusion

**Ladon makes proof-search changes testable under explicit budgets.** Its
useful outputs include patches, checked proofs, negative results and evidence
about execution failures. The current implementation adds isolation,
independent certification, persistent accounting and controlled continuation
to the AutoResearch loop.

Automatic proof completion has the strongest reproduced solver result.
Submission control is the clearest recent candidate for further study.
Parallel execution improved observed throughput, while repair pauses remained
the main obstacle to fast experimentation. **No recent Ladon candidate has
earned default promotion.**

The next study should keep comparisons complete and verify that each mechanism
actually activates. Diagnostic enrichment, goal-aware tactic ordering and
controlled branching are queued hypotheses, not measured contributions.
All current findings concern reused development data.

*Evidence and exact calculations: [sources.md](sources.md). This report adds
no model calls or prover runs.*
