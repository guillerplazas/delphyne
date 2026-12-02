# PROGRAM.md: instructions for the planner of Ladon v3

You are the planner: an agent session (Claude Code or Codex; the steps
are the same in both). You look for one change at a time to the solver's
**program** that lowers its cost without losing proofs. You write the
change. You do not judge it: `python -m ladon.v3` does, with code you do
not edit.

Read first: `README.md` here, `../AGENTS.md`, and
`../../experiments/fresh/programs.py`.

## Before anything else

- **Nothing is launched without Guille's word.** You prepare; he
  authorizes each batch. In the first campaign, stop after every gate
  and report in a few lines: the number, its interval, the outcome word.
- **You change the program, never the prompt.** No edit to a template
  under `prompts/` or `experiments/fresh/templates/`, no playbook. A
  message that a rule of your code sends to the model is program. If an
  idea needs both, split it and say so.
- **You do not touch what measures.** The files in `guard.py`, `FILES`,
  and every prompt template are frozen for the campaign. If one of them
  is wrong, stop and tell Guille: a fix goes to every configuration and
  starts a new campaign.
- **You read attempts of fit_design only**, through
  `python -m ladon.v3 trace`. From fit_screen and check you get totals
  and verdicts. Do not open their run folders by another way. The guard
  is a convention the code helps you keep, not a wall.
- **testX and the protected challenge are closed** (`../../AGENTS.md`).

## One candidate, step by step

1. **Choose an idea.** `ideas.tsv` lists the ideas routed to Ladon, each
   with its old record; `../KEPT.md` shows which already have a
   candidate. Your own ideas are welcome: add a line to `ideas.tsv`
   first. Design from attempts, not from totals: read failed fit_design
   attempts request by request and find where money is spent for
   nothing.

2. **Count before you build.** Write `fires` first: on a recorded
   baseline attempt, how many times would the mechanism act? If it acts
   in few attempts, the largest saving it can produce is small. Say what
   saving you expect and why.

3. **Write the variant** in `candidates/<name>/`:
   - `program.py`: the strategy, the policy, `fires`, and `PROGRAM`.
     Build on `fs.solve` (hooks `halt` and `sent`) and `fs.fresh_policy`.
     A variant that only ends attempts earlier is `kind="cut"`: its rule
     is one function `stop(steps)`, used live through `steps_of_prefix`
     and in the replay. Anything that changes what the model reads is
     `kind="conversation"`.
   - `scripts.py`: at least one scripted conversation in which the
     mechanism acts and one in which it does not (`twin.py`).
   - `README.md`, ten lines: the idea and its id, what the mechanism
     does, the saving you expect, what result would show you wrong.
   Copy the form from `tests/ladon_v3_examples/`. One change per
   candidate. Simpler is better: at equal result, less code wins.

4. **Gate G0.** `python -m ladon.v3 gate <name> --model <model>`. It
   checks the freeze, runs the twin, counts firings on the baseline's
   fit_design records and, for a cut, gives the exact replay. A
   mechanism that never acts stops here. Fix a bug in your variant and
   run the gate again; do not change the idea to pass.

5. **The screen, G1.**
   - A cut: `python -m ladon.v3 replay <name> --model <model>`. The
     replay on fit_screen records is its screen. No run.
   - A conversation change: `python -m ladon.v3 register G1 <model>
     <name>`. This writes the rule of the comparison to a file, once.
     Ask Guille, then launch look 1
     (`python -m experiments.fresh.l1_search <comparison>-look1 run
     --wait`), re-check the proofs, and read
     `python -m ladon.v3 verdict l1_search <comparison> --look 1`.

6. **Follow the outcome.** *Next look*: launch the next registered
   look. *Leaves Ladon* (supported, or still promising at the last
   look): go to step 7. *Parked* or *closed*: the folder stays as it is;
   move on. Never add a look that was not registered, and never rerun a
   look.

7. **After it leaves.** Run `python -m ladon.v3 kept --write`. The
   idea is then tested alone, outside the search:
   `python -m ladon.v3 register I1 <model> <name>` and
   `experiments/fresh/l1_independent.py`. Merges come after every part
   has its own I1.

## What you report

For each candidate, in this order: the cost difference with its
interval; the proofs of both arms; the outcome word and what follows;
how often the mechanism acted. Then one sentence on what you learned. No
account of the steps you took.

A screen figure is not a result. Neither is an I1 figure: the check
panel was used before. Say "kept", "promising", "supported on check";
the thesis result is the confirmation panel, which Guille opens.

## Limits of the search

At most 12 candidates through G0 and 6 live screens
(`experiments/fresh/l1_search.py`). When they are used, the search ends:
write the curve (`python -m ladon.v3 curve`) and stop. "Nothing left
Ladon" is a result.

## When something breaks

A crash of your variant is yours to fix. A platform failure (a timeout,
a rate limit, a daily quota) is not a result: a deferred cell is queued
again with `<batch> retry-deferred`; a failed one stays in the
comparison as an attempt without a proof. If a reading is `unreadable`,
complete the data; do not work around it. Anything about budget, scope,
closed data or a frozen file goes to Guille.
