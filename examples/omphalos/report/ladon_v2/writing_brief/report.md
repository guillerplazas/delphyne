# 1 AutoResearch in Omphalos

**Ladon proposes and evaluates changes to a Rocq proof solver.** It adapts
the propose–measure–retain loop in
[Karpathy's AutoResearch repository](https://github.com/karpathy/autoresearch/blob/228791fb499afffb54b46200aca536f79142f117/program.md).
The objective is to improve verified proof coverage and resource use.

## Elements of the research loop

A **hint** states a possible improvement. The `Researcher` receives this
hint and the permitted source files. It proposes a bounded change to the
solver, its tools or its instructions.

**Each candidate starts from a frozen copy of the baseline in a separate
repository.** The proposed edit is applied to this copy. The working project
and unchanged control remain protected. This gives both experimental arms a
common starting point and preserves the exact change for inspection.

### Figure 1 A shared baseline and an isolated candidate

![](figures/research_flow.png){width=100%}

Local checks reject invalid changes before benchmarking. Control and candidate
then attempt the same problems under matched budgets. **Delphyne controls proof
search and tool use; Rocq checks proofs.** An evaluator outside the candidate
repository verifies each success against the original statement. Results and
patches are retained for review before a change becomes the default.

## Main differences from the reference repository

| Design choice | AutoResearch reference | Ladon |
|:---|:---|:---|
| **Objective** | Lower validation loss after model training. | Verified proofs, inference cost and prover time. |
| **Candidate** | Edit the training program on a research branch. | Edit a separate baseline copy; keep evaluation protected. |
| **Evaluation** | Compare a scalar training result. | Compare matched proof attempts, costs and uncertainty under explicit budgets. |

## Execution through the subscription

Both model roles use the
[Codex app server](https://learn.chatgpt.com/docs/app-server) with an existing
[ChatGPT login](https://learn.chatgpt.com/docs/auth). An adapter sends the
Delphyne conversation and receives proof proposals or tool requests.
Delphyne executes the requested tools. The controller checks subscription
quota and study budgets before admitting requests, then records token usage.
**Normalized dollar costs compare token consumption; they are not subscription
invoices.** API-backed measurements are identified separately.

\newpage

# 2 Experiments and runs

Ladon grew from informal AutoResearch experiments into recorded research
cycles. The informal work produced the automatic-completion idea evaluated
in Section 3. Its full run count is unavailable. **The recovered archives
contain 1,233 solver attempts**, including qualification and smoke checks.

<!-- report-table: census -->

| Research stage | Solver attempts | Research record |
| --- | --- | --- |
| Informal AutoResearch | Not fully recorded | Automatic completion idea |
| Early automated research | 289 | 5 nights; 9 hint outcomes |
| Qualification and pilots | 48 | 6 implementation requests |
| Broad candidate study | 492 | 8 implementation requests |
| Focused research cycles | 104 | 3 implementation requests |
| Scaled validation study | 300 | 2 implementation requests |

<!-- /report-table -->

The early automated work comprises **80 shared baseline attempts, 200 candidate
attempts and nine smoke checks**. Its nine hint outcomes include six offline
analyses and three benchmarked changes. The later subscription-backed records
contain **944 solver attempts and 19 implementation requests**. Reused patches
and resumed attempts are counted once; offline analyses add no solver attempts.
These activity counts do not measure independent research ideas or unique
problems.

## Matched validation results

::: config
Comparative studies: **Luna-medium solver · Astra-high researcher** ·
Per solver attempt: **32 decisions, 600 seconds, $0.10 normalized allowance**
:::

Each arm below contains **forty problems and two draws**. Proofs must pass
independent certification and the registered cost cutoff. Costs include
unsuccessful attempts. “Unknown” counts attempts with unresolved usage.

<!-- report-table: validation -->

| Panel | Method | Proofs / 80 (%) | Known $ | Unknown |
| --- | --- | --- | --- | --- |
| Broad study | Control | 42/80 (52.5%) | 3.206 | 0 |
| Broad study | History removal | 43/80 (53.8%) | ≥2.885 | 2 |
| Broad study | Single-goal closer reuse | 44/80 (55.0%) | ≥3.006 | 2 |
| Scaled study | Control | 43/80 (53.8%) | ≥2.932 | 3 |
| Scaled study | Existing history removal | 43/80 (53.8%) | ≥2.979 | 2 |
| Scaled study | Existing submission rule | 41/80 (51.2%) | ≥3.220 | 4 |

<!-- /report-table -->

**Compare methods within each study.** Missing costs prevent complete economic
verdicts for these panels. The fresh submission candidate in Section 3 has
training evidence only; the registered time rule excluded it from validation.
Earlier pilots exposed gate and transport failures before completing their
optimization comparisons. Historical outcomes retain their original rules.

## Efficiency and evaluation

Four workers achieved **2.26× the observed throughput** of one worker on the
same qualification panel, with different sampled trajectories. Operational
interruptions still limited turnaround. Saved-response replay retained four
mismatches across 629 audited attempts; detailed diagnostics accompany the
report.

We assess **valid proposals, complete comparisons, proof coverage, total cost,
cost per proof and elapsed time**. Current comparisons group repeated draws
by theorem, report 90% intervals and use two-sided tests at 0.10. Practical
retention is separate from statistical support and default promotion.
The validation data have been reused for development.

\newpage

# 3 Effective and promising ideas

## Automatic completion after a proof proposal

The early informal AutoResearch work suggested integrating tactic automation
into verification. After an incomplete proposal, the checker retains the
valid prefix and tries a bounded tactic battery on the remaining goals.
If all goals close, Rocq checks the assembled proof. **Routine goals can
finish without another model decision.**

This origin was supplied by the project author. The general recipe has
predecessors in
[Rocq-MCP's automation tools](https://github.com/LLM4Rocq/rocq-mcp/commit/c27b9e2f9c5fd59db8be41638e8a38f8d6ac0f6f)
and the
[Rocq skill's repair workflow](https://github.com/LLM4Rocq/rocq-skills/blob/11cbe8807e6e572530bd56905e65b6861ec47dd3/plugins/rocq/skills/rocq/references/compiler-guided-repair.md).
The contribution is its **integration and evaluation in the proof loop**.

### Figure 2 Evidence for automatic completion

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

These are **160 attempts from the independent ACE audit**, used here to
evaluate an early AutoResearch idea. They are separate from the Ladon activity
count. Both arms use Luna-medium through the API. Checker assistance and
its matching instructions change together.

Automatic completion raises observed coverage by **8.75 percentage points**,
with **5.82% lower inference cost**. Cost per proof falls by **17.59%**.
Both draws favor completion: 28 versus 25 proofs, and 28 versus 24.
The saving remains uncertain: its theorem-grouped 90% interval is
**−19.3% to +25.2%**, with cost p = 0.690.

::: infobox
**Automatic completion has the strongest reproduced solver result in this report.**
It improves the observed cost–coverage balance. The experiment measures the
integrated checker and guidance. It does not isolate individual tactics or
establish a universal benefit.
:::

\newpage

## Reserve an opportunity to submit a proof

Long tool sequences can exhaust the search budget before a proof is submitted.
**Submission control temporarily removes tools and asks for a proof.**
The six-tool version exercised seven such submissions; all parsed. Its small
validation screen tied coverage at lower observed cost.

### Figure 3 Submission control remains a promising candidate

![](figures/candidates.png){width=100%}

<!-- report-table: candidates -->

| Candidate and panel | Proofs: control → candidate | Cost ratio (90% CI) | Practical decision |
| --- | --- | --- | --- |
| Six-tool submission · validation | 7 → 7 / 8 | 0.907 [0.705, 1.192] | Inconclusive |
| Three-tool submission · training | 8 → 9 / 16 | 1.019 [0.890, 1.173] | Keep for review |
| Earlier history removal · training | 8 → 7 / 16 | 0.934 [0.829, 1.051] | Inconclusive |

<!-- /report-table -->

The six-tool version narrowly missed its 10% validation-saving gate.
The three-tool version gained one training proof and passed its practical
coverage gate. **Neither result has statistical support.** The latter version
also changes submission wording and empty-body handling, so the experiment
does not isolate the trigger threshold.

## Shorter history and cheaper prover work

**History removal retains the current proof state while dropping older
dialogue.** The earlier-trigger version activated on eight training theorems.
It cost 6.6% less but produced seven proofs versus eight. A previous screen
showed a 12.86% saving while removing nothing. That saving cannot be credited
to the mechanism. The evidence remains mixed.

**Closer reuse avoids repeating a successful tactic for a single remaining
goal.** A 120-measure offline comparison removed twenty duplicate tactic
executions. Median runtime ratios were 1.005 cold and 0.988 warm, missing the
10% target. Larger validation yielded 44 proofs versus 42, with incomplete
costs. A runtime benefit remains unestablished.

# 4 Conclusion

**Ladon turns proposed proof-search changes into controlled experiments.**
Its outputs include candidate implementations, checked proofs and evidence
about unsuccessful ideas. Isolated candidates, matched budgets and independent
evaluation make these results inspectable.

Automatic proof completion has the strongest reproduced solver result.
Submission control is the clearest recent lead. Parallel execution improved
observed throughput, while interruptions limited turnaround. **The recent
candidates remain under review.** Further comparisons should verify mechanism
activation and obtain complete costs before promotion. All reported findings
use development data.

*Sources, historical accounting and audit details: [evidence notes](sources.md).*
