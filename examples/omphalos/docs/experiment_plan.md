# Experiment plan (proposal of 2026-11-23, revised 2026-11-25, 2026-12-08 and 2026-12-09)

**Status: proposal. Nothing in it has been run and nothing is authorized.**
Guille decides what is launched and when. This file is the working plan for
Guille and the coding agents; the advisors do not read it.

**What it is.** The plan for the next paid campaign of omphalos: which
experiments, on which problems and models, at what cost, and how each result
is read. It replaces `report/experiment_proposal/` (round 4, 18 Nov) as the
plan to work from. That proposal remains the source of the evidence and of
every parameter this file does not restate.

**What changed since round 4.**

1. All runs are fresh, through the KIT gateway (`docs/usage.md`, *KIT
   gateway*). The OpenAI account has no funds. No earlier run serves as a
   control.
2. The programs are fixed before any run (section 2).
3. More models: the KIT gateway offers free and cheap ones (section 3).
4. The partitions are regrouped by what each problem was already used for
   (section 4).
5. The advisor's ensembling experiment is added as E1 and E2, and absorbs
   the old noise run M1 (section 6).
6. Since 24 Nov: every model's baseline runs four times (two for the
   strong model), and each idea that was already tested is routed by its
   old record to the regular pipeline, to the ACE comparison or to Ladon
   (section 6, *Ideas already tested*).
7. Since 24 Nov: the experiments of July to October, their outputs and
   their reports lie in `obsolete/` (`obsolete/README.md`). They are
   evidence and planning figures, never a control.

8. Since 25 Nov: Ladon is rebuilt as v3 (`ladon/v3/README.md`) and L1
   is specified (section 6). The three free models can now run: a zero
   price no longer stops the ledger, and a timeout of a free model no
   longer stops a campaign (section 2, P7). Ladon and ACE are kept apart
   as program and prompt, each idea is tested alone before any merge,
   and an idea inside the noise gets more runs by registered looks
   (`AGENTS.md`, *Two threads, two evaluations*).
9. Since 8 Dec: checked reference proofs of the open problems exist,
   sealed (`reference_proofs/`, section 4). The ACE paper's setting with
   ground truth is added as G1 and tested alone (section 6). V1 needs no
   paid teacher any more. Since 9 Dec: a proof is handed out only to the
   Reflector of an experiment listed in the store, and the re-check
   accepts `imo_1966_p5`.

**Reading order for an agent.** Section 1 for the rules, section 6 for the
experiment you were asked about, section 8 before launching anything.

**Words used here.**

- *Attempt*: one configuration on one problem, once.
- *Draw*: one pass of a configuration over a panel. Draws of the same
  configuration differ because the provider samples afresh (no seed).
- *Panel*: a fixed list of problems.
- *Configuration*: program, model and settings together.
- *Baseline*: B0 with the fixes of section 2. Luna (`gpt-5.6-luna`), medium
  reasoning, Responses API, 32 requests, tools `ReadSkill` and `SearchRocq`,
  proofs checked exactly as written, no playbook.
- *Completion*: the checker that closes routine goals itself (A0).
- *Band*: the range covering 90% of the differences between two draws of
  one unchanged configuration.

## 1. Rules, and the mistake behind each

Each rule answers a mistake this project already made. The evidence is in
`memory/omphalos-measurement-floor.md`,
`report/experiment_proposal/noise_floor.md` and
`memory/advisor-feedback-20261002.md`. The runs these mistakes come from
are in `obsolete/`.

| Rule | Mistake it answers |
|---|---|
| State what a design can detect before running it. Do not report a difference below that. | Panels of 80 attempts were read for savings of 5 to 10%. Their band is ±4 proofs and ±23% of cost. |
| A result on development problems only earns a run on the next panel. Support is claimed on the confirmation panel. | At least seven gains did not reproduce (rv2/rv3, mechanisms E, coverage S/E2, learning B, #64 cost, historical X3, bounded). |
| More problems before more draws. | In validationX, 22 problems are solved in every recorded attempt and 10 in none. Coverage differences rest on about 8 problems. |
| One change per comparison, tested alone on the baseline. A merge is compared with each of its parts. | The October bundle mixed a halved allowance, completion and a book. |
| One fixed limit per attempt (32 requests). Lower limits are read by exact replay of the recorded attempt. | Configurations were compared across different dollar limits. |
| The control runs in the same session as its treatments, with attempts interleaved. No earlier run is reused as a control. | Controls from other weeks were compared with new runs. The billing party, the rates and now the programs differ. |
| Program fixes go to every configuration. | A parser repair was confounded with the ACE roles (mechanisms campaign). |
| The draws are fixed before launch: one number, or a schedule of looks with the test level divided among them (`ladon/v3/verdict.py`). A look that was not registered is never added. | Seeds must never be added to cross a threshold. Since 25 Nov a schedule is allowed, because single fixed looks inside the noise dropped ideas that deserved more runs. |
| A failed platform call stays in the denominator as unsolved and is flagged. No verdict on missing attempts. | Local models time out. Dropping those attempts would flatter them. |
| Every proof is re-checked outside the run. An attempt counts as solved only if that check passes. | Until 28 Sept the online checker accepted `Abort. Goal True.`. The audit's re-check never read the assumptions it printed. |
| The recorded cost is compared with the bill before a campaign. | `gpt-5.4` was billed 1.75× too cheap for months. KIT's cache-write surcharge is not in the recorded price. |
| Holm correction within each declared family of comparisons. | Among 19 recorded comparisons about two fall outside the band by chance. |
| A sequence or setting chosen from many candidates is scored on problems that did not choose it. | New here: E2 searches about 1,800 candidates. |
| Design from traces of specific attempts, not from panel totals. | Guille's correction of 17 Nov. |
| One question and one primary number per experiment. | The old collection: 19 panels of 80 attempts, each read for several effects, and no story. |
| Configuration names come from one list (`tools/analysis/arm_names.py`). | Names multiplied with the campaigns (rv2, rv3, X3, S1, B1). |
| An experiment that cannot be read (a missing cost, an incomplete panel) is reported as unreadable. It is not repaired with more runs. | Unknown receipts and continuations in Ladon's studies; seeds added after the fact. |
| Count on recorded attempts how often a change fires before paying for it. | Two Ladon candidates passed their screen with the mechanism at zero firings. |

The project's statistics rule is unchanged (`AGENTS.md`, *In force*):
two-sided alpha 0.10, exact tests clustered by problem
(`tools/analysis/paired_evaluation.py`), 90% intervals, pre-registered.

## 2. Program fixes before any run

Built on 2026-11-23 inside `examples/omphalos/`, tested offline (scripted
replies, the prover, recorded attempts; no model call). They change the
solver, so the baseline of this plan is not the recorded B0, and no
recorded attempt is a control for a fresh run. Its name is an open
decision (section 7).

The solver for fresh runs is one strategy, `fresh_solver`
(`experiments/fresh/solver.py`), with a switch for completion. Its
prompts are the recorded ones, by template inclusion; a test compares
them.

| # | Fault | Fix and where | State |
|---|---|---|---|
| P1 | No single definition of the baseline for a fresh run. The KIT check of 20 Nov ran the completion program under the label B0. | `fresh_solver`, `fresh_solver_policy`; cells, ledger and launcher in `experiments/fresh/campaign.py`; panels in `panels.py` | built |
| P2 | A fresh run has no independent re-check. The audit's passed on the compiler's return code and never read the assumptions. | `experiments/fresh/recheck.py`: Ladon v2's verifier (one hole replaced, assumptions against an allow-list, `coqchk`) plus the axioms the problem file declares | built |
| P3 | A proof sent in the same reply as a tool call is never checked, and the model is not told. | `runtime/interaction.py`: the proof is checked; a rejection is appended to the tool result | built |
| P4 | A reply cut off inside its last block makes the parser return text that is not the proof. Feedback has no size bound. | `runtime/proof_blocks.py`; `bounded` in the solver | built |
| P5 | A proof refused for a forbidden command is reported as "Failed to start session". Bridge parity was not re-run after 28 Sept. | Label `refused` with a plain message, in the fresh solver only; parity re-run | built |
| P6 | The recorded price has three rates; KIT charges 25% more for cache writes and more above a context size. | `kit_gateway_cost` and `KIT_GATEWAY_SURCHARGES` in `runtime/model_registry.py`; the matrix carries both costs | built |
| P7 | GLM times out at 600 s; DeepSeek returns up to 436 parallel tool calls. A zero price made the ledger refuse the first request of a free model, and one timeout or rate-limit answer stopped the whole campaign (found 25 Nov by reading the code). | `parallel_tool_calls`, `max_tool_calls` and `request_timeout` on `CampaignResponsesModel`; a daily request quota per cell. Since 25 Nov: a free request reserves nothing and is repeated when the gateway is busy (`busy_retries`); a cell stopped by the quota is deferred, not failed (`<batch> retry-deferred`); Mistral has its price entry | built, untried on the gateway |
| P8 | No tool builds the matrix or scores a sequence. | `tools/analysis/matrix.py`, `tools/analysis/cascade.py`, `experiments/fresh/records.py` | built |
| P9 | ACE: no lesson is ever compiled. | Part of V1, not of the baseline | not built; see below |
| P10 | Found by the platform check of 25 Nov. KIT's Mistral server refuses tool-call ids that are not nine letters or digits. Mistral calls the tool Delphyne's translation invents to carry feedback, and the attempt crashed. A reply cut off at the output limit while the model was still reasoning ended the attempt without a word (two of five GLM attempts). | `alnum9_call_ids` (Mistral only) in `runtime/campaign_budget.py`; `without_feedback_calls` in the solver; `reasoning_only_cut_off` with `NO_ANSWER` in `runtime/proof_blocks.py`: the turn is rejected and the model is told. The last two go to every configuration | built, run on the gateway |

What was measured while building them (recorded trainX and validationX
attempts only):

- **P3.** B0's 160 attempts hold 137 proofs sent with a tool call. Checked
  now, 6 are correct (all in attempts that were solved later anyway), 118
  fail on a tactic whose error the model never saw, 6 are refused, 6 hit
  a transport failure, 1 leaves goals open. So the fix adds no proof on
  the recorded attempts; it gives the model a verdict one request
  earlier, about 0.9 times per attempt.
- **P4, parser.** On the 14,235 recorded replies the new reader and
  Delphyne's agree on 14,175. The other 60: 59 replies cut off in their
  last block, where the old reader returned other text, and one where it
  returned an empty string and the new one finds the proof.
- **P4, bound.** Feedback is cut at 100,000 characters of error text and
  goals. Of 13,196 recorded checks, 68 (0.5%) exceed it; the median is
  329 and the largest 4.7 million. HINTS #143 and #162 asked for such a
  bound to be registered as a treatment. Here it is a guard on every
  configuration, placed where it leaves ordinary feedback alone. Guille
  may move or remove it; the goal caps of `GoalCaps` stay off.
- **P5.** `make bridge-parity`: 13 of 13 archived prover calls identical
  on the default three cells. On the first twelve cells, 320 of 321 are
  identical. The other one is a script with `admit`: the archive, made in
  August, ran it and failed at a tactic; the guard of 28 September now
  refuses it before running. The parity tool reported it as a possible
  regression; it now has a class `refused` for this case and still raises
  the alarm if the archive had *accepted* such a script. A run over 40
  cells was stopped at the thirteenth, which had been computing for a
  quarter of an hour.
- **P2.** Four certified proofs pass, among them one that uses the
  problem's own axiom and one whose axiom Rocq prints without its
  module. Wrong proofs and proofs with `admit`, `Admitted`, `Abort` or a
  new axiom are rejected.
- **P8.** The matrix reproduces the published totals of B0 and A0 on
  validationX (49 and 56 proofs, $1.86 and $1.75). The sequence tool was
  tried on the recorded B0, A0 and O1 attempts as a check of the
  pipeline; those are three programs on one model, so its output there is
  not a result.

Open points:

- **P3 and P4 change what the solver does.** They are applied as
  corrections to every configuration, because an unchecked proof is a
  fault of the harness and not a design choice. Their own effect is not
  measured by this plan.
- **P6.** It is unknown whether KIT reports cache writes in the usage
  block. If not, the tariff cost is a lower bound with an upper bound
  beside it, and Q0's comparison with the MyLiteLLM figure decides.
- **P7.** No stdlib change was needed. The ledger adapter supports the
  Responses API only: if Claude or Gemini through KIT accept only Chat
  Completions, a second adapter is needed. Q0 finds out.
- **P9.** The check exists since the campaign of 13 September:
  `ace/rocq_snippets.py` (a snippet run in its source context, with a
  receipt) and `ace/ace_verified_snippets.py`. That campaign offered the
  check to the writers as a tool, and none of 18 called it. V1's learner
  must therefore run the check by program on every rule and keep an
  unchecked rule as a hypothesis. It is built with V1, if D1 lets V1 run.

## 3. Models

The KIT table (read 2026-11-23 through an automated summary) lists 33
models. **Every price below must be checked by hand on
<https://www.scc.kit.edu/en/services/ki-toolbox.php> before it enters
`KIT_GATEWAY_PRICING`.** Prices are dollars per million input / output
tokens; a cache hit costs 10% of input.

| Run name | Host | Price | Role |
|---|---|---|---|
| `kit:kit.mistral-small-4-119b-a8b` | KIT, free | 0 | cheap stage |
| `kit:kit.deepseek-v4-flash` | KIT, free, rate-limited | 0 | cheap stage, needs P7 |
| `kit:kit.glm-5.3-flash` | KIT, free, rate-limited | 0 | cheap stage, needs P7 |
| `kit:azure.gpt-5-nano` | Azure | 0.06 / 0.44 | cheapest paid |
| `kit:google.claude-haiku-5.5` | Google Cloud | 0.11 / 0.55 | cheap; price ×5 above 100,000 tokens |
| `kit:azure.gpt-6-luna` | Azure | 0.12 / 0.60 | cheap; possible new baseline model |
| `kit:azure.gpt-5.6-luna` | Azure | 0.22 / 1.32 | reference: the baseline's model |
| `kit:azure.gpt-6.1-terra` | Azure | 1.20 / 6.00 | the one stronger model, as last stage |

Left out because a listed model is both cheaper and rated higher:
`azure.gpt-5-mini`, the Gemini Flash Lite models, `azure.gpt-5.6-terra`.
One Gemini model can be added if a third provider family is wanted.

Limits and conditions:

- Cloud models: $5 per person per month. Employees can set a higher budget
  in MyLiteLLM, up to $500, approved by the budget manager. The budget
  resets each month.
- Rate-limited local models (DeepSeek, GLM): 60 requests per minute, 2,000
  per day, 50 million tokens per day, 400 million per month, per account.
- Use in an examination context needs the examiner's permission. KIT asks
  to be told before automated projects with thousands of calls
  (`docs/usage.md`).
- Claude and Gemini are served through an OpenAI-compatible route. Whether
  they accept the Responses API and a reasoning setting is unknown until Q0.

A zero price makes a dollar limit inert. Free models are bounded by the 32
requests alone. For the same reason their billed cost cannot rank two
programs: Ladon prices their tokens at the baseline model's KIT tariff,
with the cache simulated from the conversation (`ladon/v3/tariff.py`).

## 4. Problems and partitions

### What the records show

| Set | Problems | From miniF2F valid / test | Already used for |
|---|---|---|---|
| train, validation, test (original) | 20 each | 60 / 0 | tuning; saturated (20/20, 16/20, 16/20) |
| adapt_pool | 100 | 67 / 33 | ACE adaptation |
| trainX | 40 | 28 / 12 | tuning, book learning, stop rules |
| validationX | 40 | 27 / 13 | selection, 19 recorded panels |
| ladonX | 40 | 18 / 22 | Ladon selection, one ACE confirmation |
| testX | 40 | not read | nothing; closed |
| ACE challenge | 88 | not read | run once, by the ACE review of 8 Sept |
| Mathd reserve | 166 | not read | nothing |

Three corrections to earlier statements:

- "All partitions come from the miniF2F valid split" holds only for the
  original 60 problems. The X partitions and ladonX contain problems from
  the miniF2F test split. No result of this project is a "miniF2F-test
  score", and none should be reported under that name.
- The "254 never-exposed problems" of round 4 are 166 never run plus 88
  that were run once.
- The X partitions were dealt round-robin by category with no random seed
  and no difficulty measure. Category is the only difficulty proxy.

### Roles proposed

| Role | Problems | Used for |
|---|---|---|
| Fit | trainX 40, adapt_pool 100, original 60 | tuning, choice of reasoning effort, learning books |
| Check | validationX 40 + ladonX 40 = 80 | comparing finished configurations (W2) |
| Matrix | trainX + validationX + ladonX = 120 | E1 and E2 |
| Confirmation | testX 40 + challenge 88 + reserve 166 = 294 | T1, once, opened by Guille |

Reasons:

- **Roles follow exposure.** Everything already used for a decision is
  development data. Only problems that never informed a decision confirm.
- **Larger panels.** The test's unit is the problem. With 120 problems the
  matrix has three times the informative problems of validationX.
- **The confirmation panel is unbalanced.** The reserve is all Mathd, so
  the 294 problems hold far fewer competition problems than the X
  partitions (50%). T1 reports competition and Mathd problems separately
  and a headline with weights fixed in advance.
- **The 88 challenge problems** were evaluated once and, by the records,
  never mined. T1 gives its result with and without them.
- **Not fixable:** miniF2F is public, and newer models may have seen Rocq
  proofs of its problems. Differences between models can partly reflect
  that. It is stated as a limit, not corrected.

Agents never open testX or the challenge file (`AGENTS.md`, *In force*).
T1's script takes its problem list as a path that Guille supplies.

### Reference proofs (since 8 Dec)

`reference_proofs/` holds one checked Rocq proof per open problem,
encrypted (`reference_proofs/README.md`; tool
`tools/data/reference_proofs.py`). They are the correct answers of the
ACE paper's setting with ground truth (G1, V1).

| Part | Problems | Proved | False as stated | Open |
|---|---|---|---|---|
| Fit (trainX, adapt_pool, original 60) | 200 | 198 | 2 | 0 |
| Check (validationX, ladonX) | 80 | 80 | 0 | 0 |

- **Source.** 226 proofs were found by earlier runs of this project
  and re-checked (162 Fit, 64 Check); 52 were written for the store on
  7 Dec by a Claude Code session (36 Fit, 16 Check). No public set of
  Rocq proofs of miniF2F was found.
- **Check.** Each proof passed the independent re-check
  (`experiments/fresh/recheck.py`: compile, assumptions, `coqchk`)
  before it was sealed, and again from the sealed files (`audit`).
- **One reader: the Reflector of a listed experiment** (Guille, 9 Dec;
  `reference_proofs/README.md`). As in the ACE paper, the Reflector
  alone is shown the correct answer.
  - `release` works only for a run inside a campaign named in
    `reference_proofs/EXPERIMENTS.txt`. The list is empty: a name is
    added when Guille authorizes the experiment (G1, V1).
  - The learner calls it for the Fit problems it trains on (all of
    them, as in the paper, or only the failed ones: open, G1). The
    proofs come back in memory, no file is written, and every release
    is logged (`RELEASES.jsonl`: experiment, run, role, names).
  - The learner puts a proof into the Reflector's request only, next to
    a fixed line (`REFLECTOR_MARK`). The Generator, the Curator and the
    book never hold a proof; what the Reflector writes about it reaches
    the Curator, as in the paper.
  - The Check part cannot be released: no book may contain anything
    learned from a Check proof.
- **Who else is kept out, and how** (8 Dec).
  - The solver reaches the disk only through Rocq commands, and those
    cannot decrypt. Encryption alone keeps it out; no passphrase is
    involved, so nothing is typed during a campaign.
  - Agent sessions are barred by the rule in `AGENTS.md` and, on Claude
    Code, by a hook. This is not cryptographic. Guille can make it so
    at any time with a passphrase on the keys.
- **With the KI-Toolbox.** Nothing of the store is uploaded. A released
  proof leaves i34-gpu01 in one way: inside the Reflector's request, to
  the gateway and the model's provider. That is limited to the Fit
  problems in the release log. No proof is pasted into the web
  interface.
- **Proof that this held.** A run records every request it sends to
  the gateway (`cache.yaml`, the transport snapshots).
  `reference_proofs scan <run>` reads those records and must pass after
  each run (section 8). It fails on a proof written for the store
  outside the run it was released to, and on a released proof anywhere
  but in a Reflector's input.
- **Keys.** Without passphrase, in `~/.config/omphalos/`; a backup of
  9 Dec is in `~/backups/` on the same disk. A copy on another machine
  is Guille's to make (`reference_proofs/README.md`).
- **False as stated** (`imo_1987_p6`, `mathd_numbertheory_126`, both
  in Fit): no reference proof can exist. The store holds a refutation
  of each, accepted by the checker: with the statement as the only
  extra assumption, `False` follows. A learner skips them. Upstream
  has the same two statements (read 8 Dec).
- **`imo_1966_p5`** (Fit): its statement file holds two theorems, and
  the re-check refused every proof of it. Since 9 Dec
  (`experiments/fresh/recheck.py:statement_source`, decided by Guille)
  the file is cut after the first theorem, the solver's. No campaign
  was frozen and no recorded cell is of this problem, so no certificate
  changes. A Ladon campaign frozen from now on has the fix.
- The three defects are described for the upstream repository in
  `docs/minif2f_statement_defects.md`; not sent.
- testX, the challenge and the reserve have no reference proofs.

**Ladon's use of the Fit role (25 Nov).** Ladon searches on all 200 Fit
problems, dealt once into two halves of 100 (`ladon/v3/panels.py`):
`fit_design`, whose attempts the planner reads, and `fit_screen`, where
candidates are screened and the planner gets totals only. The original
`test` list lies whole in `fit_screen`, so its failures are still never
mined. Check stays blind to the planner.

## 5. What the designs can detect

Two-sided alpha 0.10, power 0.8, sampling noise only, scaled from
`report/experiment_proposal/noise_floor.md` (to be recomputed with
`tools/analysis/noise_floor.py` on E1's Luna row, which replaces the
recorded figures).

| Design | Attempts per side | Cost | Coverage |
|---|---|---|---|
| 120 problems × 4 draws (E1) | 480 | 14% at best | 3.3 points at best |
| 80 problems × 3 draws (W2) | 240 | 20% | 4.6 points |
| 294 problems × 2 draws (T1) | 588 | 13% | 2.9 points |
| 294 problems × 4 draws (T1, extended) | 1,176 | 9% | 2.1 points |

E1's figures are "at best": the test's unit is the problem, and two more
draws add no problems. They hold only if most of the noise is between
draws of one problem.

Consequence: on development problems only large effects show. A saving of
10% can be supported only by the extended T1.

## 6. Experiments

Costs are estimates at KIT rates. One Luna attempt of the baseline is taken
as $0.028 (the recorded $0.0233, plus KIT's 10% and the cache-write
surcharge). Other models are scaled by price, which assumes equal token
use. Q0 replaces every estimate with a measured one.

| ID | Question | Panel | Cost |
|---|---|---|---|
| Q0 | Does each model run, and is the recorded cost the billed cost? | 5 and 20 trainX problems | $8 |
| E1 | What does each model solve, at what cost? How much do identical runs differ? | Matrix, 120 | $69 |
| E2 | Which sequence of models is cheapest at the baseline's coverage? | E1's records; then Matrix, 120 | $4 |
| W2 | Do completion, a history drop, a stop rule, an ACE book and a short note save, each alone? | Check, 80 | $55 |
| G1 | Does a book save more when the Reflector sees a correct proof of each training problem, as in the paper's setting with labels? | Check, 80 | $9.4, as F1's book |
| V1 | Does ACE save once its lessons are checked? | Check, 80 | $25, conditional; less now, since no teacher is paid (not re-costed) |
| L1 | Does Ladon find a change that saves, among the ideas that showed nothing by hand? | trainX records; then Check, 80 | $27 reserved |
| X1 | Do the savings add up? | Check, 80 | $6 |
| T1 | Does it hold on untouched problems? | Confirmation, 294 | $42; $84 with four draws |

Total about $184 without G1, V1 and L1, about $211 with L1's reserve. By
month: Q0, E1, E2 about $81; W2 about $55 (plus about $9 with G1, and
V1's $25 less its teacher); L1, X1 and T1 about $75 (or $117 with four
draws in T1).

Order: Q0, then E1, then E2 offline. W2 can run as soon as E1 has fixed the
reference model. G1 with W2 or right after it. V1 after D1 (inside W2). L1 when Ladon is rebuilt. X1
after W2 and L1. T1 last, once.

### Ideas already tested: where each goes

Guille's rule of 24 Nov. Many of these ideas were run between July and
October. Their records are no control for a fresh run (section 1), but
they decide which route an idea takes now:

- **The record shows an improvement: regular pipeline.** The idea becomes
  one hand-specified configuration and is tested alone on the baseline
  in W2.
- **The record shows none: Ladon.** The idea is not run by hand again.
  Ladon, which Guille rebuilds in a separate session, revisits it (L1).
- **ACE is its own line**: the book comparison inside W2, then V1.
- **X1 merges** what the regular pipeline, ACE and Ladon each kept.

"Shows an improvement" means one of three things in the old records: a
paired test at p < 0.10 on problems that did not tune the idea; the same
direction in at least three matched comparisons; or a saving by exact
replay that loses at most 2% of proofs on problems that did not choose
the rule.

| Idea | Old record | Route |
|---|---|---|
| Automatic completion | +7 proofs of 80 on validationX (p = 0.03); cost 6% lower, not supported | Regular pipeline (C1) |
| Plain history drop | +3 to +7 proofs of 80 in all four matched comparisons, 1 to 12% dearer; on a 64-request agent with completion | Regular pipeline (H1), read for cost and for proofs |
| Stop rule read from the traces | By replay on validationX: 9.6% saved on the baseline, 25.5% with completion, no proof lost | Regular pipeline (SR1): replay on E1's records first, then live |
| ACE book | No supported saving: the first book 29% dearer (p = 0.07); the best recipe 4.5% cheaper than completion alone, inside the band | ACE comparison (F1, D1, D2, then V1) |
| Sliding window trimmed at every step | 25 against 27 and 27 against 28 proofs of 40, inside the band | Ladon |
| History trimming as Ladon wrote it | Fired on 0 of 153 decisions; later 7 against 8 proofs of 16 | Ladon |
| Earlier or forced submission | Tie at 7 of 8 with 9% lower cost, gate missed; later 9 against 8 of 16 | Ladon |
| Change to how the proof is extracted | Changed 0 of 69 extractions | Ladon |
| Reuse of the prover state after a failed goal query | The cost gain did not reproduce | Ladon |
| Hint on error, repair rules for syntax errors | 53 against 54 proofs; 56 against 54 at about 13% more cost | Ladon |
| Checked-change control | A local gate on 24 episodes; never run on full problems | Ladon |
| Ideas never run (notes carried across a history drop, a one-line answer to a resent proof, a warning on large naturals, no charge for a prover crash, the nearest existing names after a failed lookup) | None | Ladon |
| `TryTactics`, the rich toolset, showing definitions | Negative; null; measured once, not to be tested again | Closed |

Sources: `report/experiment_proposal/savings.md` and `details.md`
(section 4) for the first four rows; `memory/omphalos-ladon-*.md` and
`docs/CLOSED_HINTS.md` for the rest. A row moves only on Guille's word.

### Q0 — Qualification

- **Platform check.** Each model of section 3 on the first five trainX
  problems in file order, one draw, baseline program. A model passes if all
  five attempts finish without a platform error and record their token use.
  A failing model gets one retry after a fix (P7), then is dropped.
- **Reasoning effort.** For each passing model with an effort setting: the
  first 20 trainX problems, one draw each at *low* and *medium*. Keep the
  setting with the lower cost per proof unless it loses more than 2 proofs
  of 20. This is a choice, not a result, and is not reported as one.
  `gpt-5.6-luna` is left out: its medium setting defines the baseline.
- **Script.** `experiments/fresh/q0_qualification.py`, batches `platform`
  (40 cells) and `effort` (120 cells). Registered, not launched.
- **Billing.** After Q0 Guille reads the spend in MyLiteLLM. The reporting
  tariff (P6) must agree within 5%. If not, the tariff is corrected before
  E1.
- **Then.** Models that pass form E1's rows. The measured cost per attempt
  re-prices E1 to T1; if the total passes the approved budget, the stronger
  model or a paid row is cut before launch, not after.

### E1 — The matrix (the advisor's proposal; absorbs M1)

- **Script.** `experiments/fresh/e1_matrix.py`, batches `main` (3,360
  cells) and `late` (Luna's last two draws, 240 cells). The models are the
  table `experiments/fresh/models.py`. Registered, not launched.
- **Rows.** The qualified models, all on the baseline program.
- **Columns.** The 120 Matrix problems.
- **Draws.** Four per model, two for the stronger model. For
  `gpt-5.6-luna`, two at the start and two at the end of the campaign.
  Four draws give every model its own band (two draws against two) and a
  standard deviation, and let E2 score three restarts of one model
  without using a draw twice.
- **Limit.** 32 requests for every model. The dollar allowance is set per
  model so that it does not bind.
- **Record per attempt** (`experiments/fresh/records.py` writes the rows
  of `tools/analysis/matrix.py`): configuration, model, problem, draw,
  solved, re-check passed, platform failure, requests, input and output
  tokens, recorded cost, tariff cost, wall time, and the price of every
  request in order, from which the cost at any cut-off follows.
- **Readings.**
  1. Per model: cost of the panel, proofs, share of cost spent on
     failures, platform failures.
  2. Noise: each model's band from its own four draws, with the
     standard deviation of cost and of proofs. If Luna's two late draws
     fall outside the band of the two early ones, the provider drifted
     and nothing from different weeks may be pooled.
  3. Each model against Luna: paired test on cost and on proofs, Holm over
     the models.
  4. Which problems only some models solve, and what no model solves.
- **Then.**
  - A model with more than 10% platform failures is reported as not usable
    at these limits and is left out of E2.
  - A model cheaper than Luna and not below it in proofs outside the band
    is proposed to Guille as the reference model for W2.
  - Problems no model solves, the stronger one included, are listed for a
    check of their statements.
- **Cost.** 480 attempts each: Luna $13.4; `gpt-6-luna` $6.8; Haiku
  $6.8; `gpt-5-nano` $6.2. Stronger model, 240 attempts: about $36 (the
  least certain figure). Free models $0; they need about 8,600 requests
  each, so four to fourteen days under the daily cap.

### E2 — Sequences of models (the advisor's proposal)

- **Idea.** Try a cheap model first. If it has no proof after some
  requests, discard its work and start the next model afresh. A sequence is
  a list of stages, each a model and a cut-off in requests.
- **Offline, $0.** From E1's records, compute for every candidate sequence
  its expected cost and proofs per problem
  (`tools/analysis/cascade.py`). This is exact, not a model: attempts on
  one problem are independent given the problem, and a recorded attempt cut
  at request *r* is what a stage with cut-off *r* would have produced, as
  long as the stage's prompt still announces 32 turns. Stages with the same
  model use different draws.
- **Candidates.** At most three stages, in non-decreasing price, cut-offs
  8, 16 or 32 requests. About 1,800 sequences, restarts of one model
  included.
- **Choice.** Split the 120 problems in two halves by category. On one
  half, take the cheapest sequence whose proofs are at most 2.5 points
  below Luna alone at 32 requests. Score it on the other half. Swap the
  halves. Only the scores on the half that did not choose are reported.
- **References.** The best single model; Luna followed by Luna (a plain
  restart); the best possible choice per problem, as an upper bound.
- **Two cost units.** Billed dollars first: free models cost nothing, so
  the question becomes what to put after them. Beside it, requests and
  wall time, and as a sensitivity the same sequences with the free models
  priced at a public list price.
- **Real run, $4.** The chosen sequence is written as a Delphyne policy
  (stage policies under request budgets; look in
  `src/delphyne/stdlib/search/` and the Delphyne paper before writing a new
  combinator) and run on the 120 problems, two draws. It checks that the
  offline figure predicts the real one.
- **Then.**
  - Real cost and proofs inside the band around the prediction: the
    sequence goes to T1.
  - Outside: the stages are not independent in practice (cache, rate
    limits) or the cut differs from a real stop. Find which before any
    claim.
  - No sequence beats the best single model on the half that did not
    choose: reported as such. The matrix still gives the model comparison.
- **What it reuses.** The plain restart is the reference H1 lacked. The
  cut-offs are simple stop rules; the rule of SR1 (W2) can end a stage
  instead of a fixed cut-off once W2 has kept it.

### W2 — Modifications, each alone on the baseline

- **Panel and draws.** Check, 80 problems × 3 draws per configuration, all
  in one session with attempts interleaved.
- **Configurations.** Control (baseline). Regular pipeline: completion
  (C1); plain history drop (H1); stop rule (SR1). ACE comparison: book
  written by Luna on the baseline (F1); completion with a book learned on
  it (F1, compared with completion); six-line note on tactics and syntax
  (D2, compared with the book).
- **Parameters.** As in `report/experiment_proposal/details.md`, sections
  C1, F1, D2 and H1. Books are learned on trainX and never evaluated on it.
- **SR1.** Stop when the same proof is sent three times, or `admit` is
  sent, or a request exceeds an input size. The thresholds are selected
  again by replay on E1's trainX attempts of the baseline, keeping 98% of
  the proofs, and read on E1's validationX and ladonX attempts
  (`tools/analysis/stop_rule_replay.py`, no cost). It runs live only if
  that reading still saves. The live run checks that a stopped attempt
  costs what the replay says. (S1 is already a name in the audit.)
- **D1** runs beside it: hand-written, compiled notes for the seven
  knowledge-limited failures, on the 18 hard validationX problems, four
  draws (details.md, D1).
- **Family.** Six comparisons on cost, Holm-corrected; proofs beside each.
- **Then.**
  - A modification that saves with p < 0.10 and loses no proofs outside the
    band goes to X1 and T1.
  - One with a large but unsupported saving is put to Guille as a bounded
    follow-up; it is not dropped for missing the threshold.
  - D1 flips at least 4 of 7 failures: V1 runs. Fewer: knowledge is not
    what the failures lack, and V1 is not bought.
- **Cost.** Control $6.7; completion $6.3; drop $7.0; stop rule $6.0;
  book $9.4 with learning; completion with book $9.0; note $6.7; D1 $3.5.

### G1 — A book learned with ground truth, alone (added 7 Dec)

- **Why.** The ACE paper evaluates two settings: the Reflector is shown
  the correct answer, or only the feedback of the execution (column "GT
  labels"; audit in `latex-thesis/review/ace-ground-truth-audit.md`).
  Every book of this project was learned in the second, weaker one. G1
  is the first setting, as one change on F1.
- **Reference: what ACE does** (Guille, 9 Dec: the paper's experiment
  is the reference; official code read that day at commit `82709de`,
  `ace/ace.py:_train_single_sample` and `ace/prompts/`).
  1. The Generator answers a training sample with the book. The
     environment compares the answer with the label, in both settings.
  2. The Reflector runs on every sample, right or wrong. With labels,
     its prompt holds the field "Ground Truth Answer" on every call.
  3. After a wrong answer: up to three rounds (`max_num_rounds`), each
     one reflection and then a new attempt of the Generator on the same
     sample with that reflection, until the answer is right.
  4. The Curator receives the last reflection, the question's context
     and the book, not the label. Its prompt says that the reflection
     was made with ground truth that will not be available when the
     book is used.
  5. The Generator never receives the label. It receives reflections,
     in the attempts of step 3 only.
- **Configuration.** F1's learner and parameters, and one changed
  input: the Reflector also receives the reference proof, as in step 2,
  on every training problem that has one. The Curator's prompt carries
  the warning of step 4. Nothing else receives a proof.
- **Adaptations, open for discussion with Guille** (none decided).
  1. *Proof on every problem, or only on failed ones.* The paper: every
     sample. There a label on a right answer says nothing new. Here it
     does: the reference is a second proof, possibly a shorter one,
     which is what a book about cost could learn from. Default: as the
     paper. "Only on failed problems" (the plan of 7 Dec) stays possible
     as an ablation, if G1 shows an effect.
  2. *The repeated attempts of step 3.* Each is a full solver run, so
     three rounds can more than double the cost of learning, and with a
     proof in view the Reflector can dictate the answer, so "right
     after reflection" says little. Whatever is chosen holds for F1 and
     G1 alike: one input differs between them.
  3. *A whole proof copied out by the Reflector.* The paper has no rule
     against it. Here `scan` fails if a released proof stands, whole,
     anywhere but in the Reflector's input: a rule that carries a
     training proof is memorization, and the claim that only the
     Reflector was given the proofs can then be checked. Relaxing it is
     one line of the scan.
  4. *Problems without a label.* Two Fit statements are false and have
     no proof. The paper has a label for every sample. For these the
     Reflector gets the prompt without ground truth.
  5. *Where the labels come from.* The paper's are dataset labels (for
     AppWorld, reference code). Ours are proofs found by earlier runs
     of this project (226) or written by a stronger model (52). A gain
     is reported as distillation.
  6. *Online adaptation with labels* (the paper's second mode, on the
     test split) is not run: no Check proof is ever released.
- **Panel and draws.** As W2: Check, 80 × 3, one session, interleaved
  with the control and with F1's book.
- **Comparisons.** G1's book against F1's book (the effect of ground
  truth) and against the baseline (the effect of the book). Cost first,
  proofs beside it. Two comparisons, Holm-corrected.
- **Before launch.** The campaign's name is in
  `reference_proofs/EXPERIMENTS.txt`. One prompt template holds
  `REFLECTOR_MARK`, the Reflector's, and a test of the learner says so.
- **Checks before any outcome is read.** The release log lists exactly
  the training problems of the run that have a proof, with role
  `reflector`.
  `reference_proofs scan` passes on the learning run (a proof only in
  the Reflector's input) and on the evaluation (no proof at all, of a
  Fit or a Check problem). No rule of the book names a training
  problem.
- **What it can show.** The new information is largest on the failed
  training problems (about a third of trainX by the older 40-problem
  runs; E1 will measure it), so the difference between the two books is
  probably inside the noise of Check 80 × 3 (section 5). An inconclusive result
  gets its registered looks, or the larger training set of V1 (140
  problems), before it is called a null.
- **Then.**
  - G1 saves and F1 does not: the books lacked correct answers, as the
    paper's finance tasks did. V1 runs with ground truth regardless of
    D1, and the gain is reported as distillation from a stronger model.
  - Both equal the baseline: feedback quality is not what limits a book
    here. This is the stronger null: it holds in the paper's best
    setting.
  - G1 gains on trainX only: memorization; report the gap.
  - G1 costs more or loses proofs: list the rules that came from
    reference proofs and where they fired.
- **Cost.** Learning and three draws as F1's book in W2: $9.4. No teacher.
- **Not built.** The learner of F1 (`docs/obsolete_audit_20261124.md`),
  the new Reflector query and the campaign script. The reference proofs
  are ready.

### V1 — ACE with checked lessons (conditional on D1)

As details.md, V1, with two changes. The teacher proofs come from the
sealed store (`reference_proofs/`, section 4), released to the Reflector
for the training problems Luna fails: neither E1's records nor a paid Terra
teacher is needed (details.md's teacher parameters and the $23.10 line
of budget.md no longer apply). Every rule carries a snippet that compiled
(P9). Evaluated on Check, 80 × 3, against W2's control only if run in
W2's session; otherwise with its own interleaved control. Its change (b)
is G1; V1's ablation "without b" is then read against G1.

### L1 — Ladon over the ideas that showed nothing by hand

Specified on 25 Nov; `ladon/v3/README.md` has the design and
`ladon/AGENTS.md` the rules. Registered and not launched:
`experiments/fresh/l0_calibration.py`, `l1_search.py`,
`l1_independent.py`.

- **In.** The ideas routed to Ladon in *Ideas already tested*, listed
  with their old records in `ladon/v3/ideas.tsv`.
- **Scope.** Ladon changes the program, never the prompt. A candidate is
  a program variant: the baseline cell with one field set
  (`experiments/fresh/programs.py`).
- **Who does what.** An agent session plans and writes the variant. Code
  the planner cannot edit judges it (`python -m ladon.v3`). Runs go
  through the KIT gateway.
- **Models.** GLM-5.3 Flash at reasoning effort low carries the
  baseline records, the screens and I1 (decided 30 Nov on L0's probes;
  until then Mistral Small 4, which proved 6 of 40 problems). DeepSeek
  shares KIT's 2,000 requests a day with it and replicates only the
  ideas that left Ladon. Luna is the paid transfer check.
- **Cost.** Tokens at Luna's KIT tariff with a simulated cache; proofs
  beside it.
- **Calibration first** (L0). The baseline on fit_design, fit_screen and
  check, four draws. The judge is run on the baseline against itself: it
  gives the proof band and the detectable difference of every later
  comparison, and it must keep its level. A positive control (a stop at
  16 requests, by replay and live) checks that the replay predicts a
  live stop.
- **Inside the search.**
  - G0, no request: the files that measure are unchanged; on scripted
    conversations the variant is the baseline wherever its mechanism
    does not act; the mechanism acts on recorded baseline attempts (zero
    stops the candidate); for a variant that only ends attempts
    earlier, the exact replay.
  - G1, the screen on fit_screen: a live comparison with an interleaved
    control, or the exact replay for a variant that only ends attempts.
- **Reading.** Looks at 2, 4 and 8 draws per arm, the level divided
  among them. Outcomes: supported, promising, unclear, no effect shown,
  harmful. Promising or unclear: the next look. Supported, or still
  promising at the last look: the idea leaves Ladon. Only harmful
  closes it.
- **Outside the search**, by `l1_independent.py`, on Check:
  - I1: each idea that left, **alone** against the baseline. The I1
    comparisons of a model are one family (Holm).
  - I2: the same on DeepSeek (replication, reported per model; since
    30 Nov GLM is the workhorse and Mistral judges nothing)
    and on Luna (transfer; $6.7 for the control and for each candidate
    at three draws, so the $27 reserve covers three candidates).
  - I3: Ladon's ideas merged with each other, against the baseline and
    against each part.
- **Bar for a variant of the regular pipeline** (another reset trigger,
  another stop rule): kept only if it beats the hand-specified version.
- **Size.** At most 12 candidates through G0 and 6 live screens. The
  search ends there.
- **Out.** `ladon/KEPT.md`: one card per idea that left, with its switch
  and its figures; the step curve (`python -m ladon.v3 curve`).
- **Then.**
  - An idea supported or promising after I1 and I2 goes to X1, with its
    outcome word.
  - No idea left: reported as such, with the step curve. The regular
    pipeline's results stand without it.
- **What the design can and cannot see.** A live screen of 100 problems
  finds a cost difference of roughly 15 to 20%; the calibration replaces
  this figure. The old savings were 5 to 10%. Those are visible only by
  exact replay, or on T1 with four draws.

### X1 — Merge

Everything kept by W2 (regular pipeline and ACE) and by L1, together, on
Check, 80 × 3, with the control and each part in the same session. Read
against each part, not only the baseline. It runs last: after every part
was tested alone in its own line (W2 for the regular pipeline and ACE,
I1 to I3 for Ladon).

### T1 — Confirmation

- **Panel.** The 294 Confirmation problems, opened by Guille.
- **Configurations.** Baseline, the sequence from E2, the merge from X1.
  Two draws; four if a saving near 10% is to be supported.
- **Frozen before opening.** Programs, prompts, books, sequence, tariff and
  the analysis script, each with its hash, in the script's docstring.
- **Primary reading.** Cost against the baseline, paired over problems;
  proofs beside it. Margins as in round 4: 10% of cost, 5 points.
- **Then.** A saving supported here is the thesis result. A result inside
  the margins is reported as no supported saving. Failures on this panel
  are never mined for fixes.

### Dropped or changed from round 4

- M1 is E1's Luna row.
- L2 (harness fixes as an experiment) became the corrections of section 2.
- L1 is no longer a search over stop rules alone: the stop rule read
  from the traces runs in W2 (SR1), and L1 is Ladon over the ideas whose
  old records show no improvement.
- D3 was done at no cost and stands.

## 7. Open decisions (Guille)

1. Raising the KIT budget (about $85 in the first month, $55 to $80 in
   each of the next two, more with the extensions), the examiner's
   permission and the notice to KIT.
2. The name of the fixed baseline, since it differs from the recorded B0.
3. Whether `gpt-6-luna` replaces `gpt-5.6-luna` as the reference model
   after E1. The prompts were tuned on `gpt-5.6-luna`.
4. The cost unit for free models in E2: billed dollars first, as proposed,
   or a list price. For Ladon it is decided (25 Nov): tokens at Luna's
   KIT tariff with a simulated cache.
5. Counting the 88 once-run problems in T1.
6. Stdlib changes, if P7 cannot be done locally.
7. Proposed 7 Dec, for Guille to confirm: the V1 teacher is the sealed
   store of reference proofs (the open point of round 4). Open: whether G1 runs with W2, and whether its learner trains
   on trainX (40) or on trainX plus the adaptation pool (140). H1 runs
   as a plain drop; a drop with notes is an idea for Ladon.
8. Decided 25 Nov: how Ladon runs (L1, section 6). Decided 30 Nov: the
   workhorse is GLM at effort low. Open: the notice to KIT before L0's
   remaining batches (up to 39,040 requests), with two questions, whether
   cached tokens count against the limits and whether the limits are per
   model or per account.

## 8. Before launching anything

- [ ] Guille has authorized the experiment and its budget; the
      authorization is recorded.
- [ ] `make test` passes and `make bridge-parity` is at 100%.
- [ ] The run is launched through `experiments/fresh/campaign.py`, and
      `python -m experiments.fresh.recheck` has run before any result is
      read.
- [ ] Prices checked by hand and registered; Q0's billing check passed.
- [ ] The script's docstring registers the primary metric, the draws, the
      family of comparisons and the "then" list, before the run.
- [ ] The run uses `runtime/campaign_budget.py` with a ledger.
- [ ] No path, import or test touches testX or the challenge file.
- [ ] A run that uses reference proofs belongs to a campaign listed in
      `reference_proofs/EXPERIMENTS.txt` and got them through `release`
      (`RELEASES.jsonl`), for Fit problems and for its Reflector only.
- [ ] After the run, `reference_proofs scan <run folder>` passes. This
      holds for every run, with or without reference proofs.

## 9. Files

- Round 4 and its evidence: `report/experiment_proposal/` (`report.md`,
  `details.md`, generated tables).
- Recorded attempts used for planning:
  `obsolete/report/ace_independent_audit/writing_brief_v2/cells.csv`.
- Fresh runs: `experiments/fresh/` (`solver.py`, `panels.py`,
  `campaign.py`, `recheck.py`, `records.py`; the model table `models.py`;
  the registered campaigns `q0_qualification.py` and `e1_matrix.py`),
  `runtime/interaction.py`,
  `runtime/proof_blocks.py`. Tests: `tests/test_fresh_*.py`,
  `tests/test_proof_blocks.py`.
- Matrix and sequences: `tools/analysis/matrix.py`,
  `tools/analysis/cascade.py`. Tests: `tests/test_matrix_cascade.py`.
- Tests and replay: `tools/analysis/paired_evaluation.py`,
  `stop_rule_replay.py`, `budget_ablation.py`, `noise_floor.py`.
- Launcher: `experiments/common/omphalos_launch.py`. Ledger:
  `runtime/campaign_budget.py`.
- Ladon v3: `ladon/v3/` (`README.md`, `PROGRAM.md`), program variants
  in `experiments/fresh/programs.py`, the campaigns
  `experiments/fresh/l0_calibration.py`, `l1_search.py`,
  `l1_independent.py`, results in `ladon/KEPT.md`. Tests:
  `tests/test_ladon_v3.py`.
- Models, prices and surcharges: `runtime/model_registry.py`.
