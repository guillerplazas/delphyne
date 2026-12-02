"""
L0, the calibration of Ladon v3 (`ladon/v3/README.md`).

**Run so far, each authorized by Guille:** `platform`, `spread`,
`spread_others` (2026-11-25) and `second_draw` (2026-11-26); outcomes in
`PROGRESS.md`. `baseline`, `check` and `late` are not authorized; they
were registered again on 2026-12-01 with another workhorse and a smaller
`baseline` (below). Guille authorizes each launch; this docstring is the
registration. Every model here is hosted at KIT and free, so the
campaign spends request quota and days, not money. KIT asks to be told
before automated projects with thousands of calls (`docs/usage.md`); the
probes made 4,372 and the three batches still to run make up to 39,040.

**Questions.**

1. Do the three free models run the baseline program through the
   gateway (`platform`)?
2. How far do two unchanged runs of the baseline differ on Ladon's
   panels, and does the judge keep its level on them (`baseline`,
   `check`)? The answer gives every later comparison its proof band and
   its detectable difference (`ladon/v3/calibrate.py`).
3. Does a live stop cost what the replay of the records says
   (`baseline`, the positive control)?
4. Did the hosted model drift during the campaign (`late`)?

**Program.** The baseline of the plan, from its one source
(`experiments/fresh/models.py`, `candidate(<model>).job`): `fresh_solver`,
proofs checked as written, 32 requests, no playbook, no dollar allowance.

**Batches and their cells.**

- `platform`: the three free models on the first five fit_design
  problems, one draw. 15 cells, at most 480 requests.
- `spread` (added 2026-11-25, after `platform`): Mistral, the workhorse
  at the time, on 40 fit_design problems, one draw. The five problems of `platform` were all
  from the AIME folder, and Mistral proved none of them, so they do not
  say whether it proves anything. The 40 are taken from every category
  in proportion to its share of fit_design, in list order, leaving out
  the five already run (`spread_problems`). 40 cells, at most 1,280
  requests.
- `spread_others` (added 2026-11-25, after `spread`): DeepSeek and GLM
  on the same 40 problems, one draw, alternating problem by problem. 80
  cells, at most 2,560 requests. With `spread` it gives the three models
  on the same problems. Mistral proved 6 of the 40, each within 8
  requests, which makes it a weak panel for ranking changes; the other
  two had only been seen on five AIME problems. DeepSeek stops starting
  cells at 600 requests a day and GLM at 1,000
  (`experiments/fresh/models.py`); a cell stopped by its quota is
  deferred and queued again the next day (`spread_others
  retry-deferred`).
- `second_draw` (added 2026-11-26, after `spread_others`): the same 40
  problems, three arms dealt problem by problem. GLM with reasoning
  effort low (configuration `glm-flash.low`, draw 0); GLM unchanged
  (draw 1); DeepSeek unchanged (draw 1). 120 cells, at most 3,840
  requests; the daily quotas stop it at 1,000 GLM and 600 DeepSeek
  requests a day. Two questions. Does an effort setting stop GLM's
  reasoning that is cut off at the output limit (121 of 650 replies in
  `spread_others`, with 73% of its output tokens)? How far do two
  unchanged draws of GLM and of DeepSeek differ? The unchanged GLM arm
  is the second draw and the same-day control of the effort arm.
  Deferred cells are queued once more the next day; nothing else follows
  without Guille. The batch is stopped, to wait for him, if a cell fails
  on a rate-limit answer after its retries, if more than ten cells fail
  on platform errors other than a refused effort setting, or if the
  ledger halts or records a charge.
- `baseline`: the workhorse model on fit_design, two draws (200 cells),
  and on fit_screen, four draws (400 cells). With the fit_design cells,
  alternating problem by problem, the positive control: the same model
  stopped at 16 requests under a prompt that still announces 32, two
  draws: 200 cells (configuration `<model>.cap16`). 800 cells, at most
  22,400 requests; about 13,000 at the 18 requests an attempt of the
  probe. Until 2026-12-01 it had four draws on fit_design too (1,000
  cells). Two are what the positive control and the drift reading use;
  the judge's bands are read on fit_screen, which keeps its four.
- `check`: the workhorse model on the check panel, four draws. 320
  cells, at most 10,240 requests. Only totals of this panel are read
  (`ladon/v3/panels.py`).
- `late`: the workhorse model on fit_design, two more draws, launched
  when the search ends (configuration `<model>.late`). 200 cells, at
  most 6,400 requests.

The workhorse is GLM-5.3 Flash at reasoning effort low (`WORKHORSE`
below; decided by Guille on 2026-11-30, effort confirmed by the reading
of `second_draw`). Changing it is a new registration. Until then it was
Mistral Small 4, which proved 6 of 40 problems and each within 8
requests: a stop rule saves 70% there whatever it does. GLM's row in
`experiments/fresh/models.py` carries the effort since 2026-12-01, so
**the configuration `glm-flash` means no effort setting in the four
probe batches and effort low from `baseline` on**. The probes keep
producing the cells that ran (`probe`, `SPREAD_MODEL`); `python -m
ladon.v3` reads `baseline`, `check` and `late`, never a probe.

**Order.** `platform` first. A model that fails it is fixed (its limits
in `experiments/fresh/models.py`) and retried once, then left out. If
the workhorse fails, nothing else is launched and the choice of model
goes back to Guille.

**Readings and what follows** (`python -m ladon.v3 ...`, no model call):

- *Platform.* A model passes if its five cells end without a platform
  error and each request records its token use.
- *Spread.* Proofs by category, requests per attempt, and any
  rate-limit answer. A description, not a test: 40 attempts and one draw
  rank nothing. It is read for one thing, whether the model's proof rate
  is far enough from zero and from one for a panel of 100 to tell two
  programs apart. The choice of workhorse stays with Guille. For
  `spread_others` the same figures per model, and beside them: tokens
  per attempt against KIT's daily and monthly token limits, and how many
  attempts a day each model allows. `spread_others` runs with the
  correction for replies cut off while reasoning; `spread` and
  `platform` ran before it. No Mistral reply was cut off that way
  (1,111 of 1,111 completed), so Mistral's figures are unaffected.
- *Second draw.* Descriptions again, no test. *Effort:* the low arm
  beside the unchanged GLM arm of the same day: replies cut off while
  reasoning, output tokens, minutes and reference cost per attempt,
  proofs. If the gateway refuses the setting (HTTP 400), the low arm's
  cells stay failed and are not retried; the other arms go on. If it
  ignores the setting (same reasoning tokens), the arm is reported as a
  third unchanged draw. *Noise:* per model, draw 0 (`spread_others`)
  against draw 1: problems proved in one draw and not the other, and the
  difference in cost per attempt, beside the line of 20 problems in 100
  below. Both readings go to Guille with the choice of workhorse. A
  change of GLM's baseline effort is an amendment to
  `experiments/fresh/models.py` and his to decide.
- *Calibration* (`calibrate <model> <panel>`, for fit_screen and check;
  fit_design for the drift reading). Printed and kept: the proof rate,
  how many problems are solved in every draw or in none, the cost band,
  the proof band and the detectable saving at 2, 4 and 8 draws per arm,
  and the share of unchanged comparisons the judge calls supported or
  harmful. If that share is above the judge's level, no candidate is
  judged until the judge is corrected; the correction starts a new
  campaign.
- *Positive control* (`positive <model>`). The saving of a stop at 16
  requests by replay of the first two baseline draws, and the same
  measured live. The replay figure must lie inside the live interval.
  If it does not, replay results are not used until the cause is found.
- *Drift* (`drift <model>`). The late draws against the first two. A
  supported difference means runs of different weeks are not pooled.
- *Too few problems that tell programs apart.* If fewer than 20 of the
  100 fit_screen problems are solved in some draws but not all, the
  model cannot rank changes by proofs and the choice of workhorse goes
  back to Guille. This is a judgment to report, not a gate in code.

**Before the `baseline` batch.** `python -m ladon.v3 freeze
l0_calibration`. The `platform` batch runs before the freeze: it exists
to find platform faults, whose fixes touch frozen files, and no reading
of the judge uses its cells.
**After each batch.** `python -m experiments.fresh.recheck
l0_calibration <batch>`.

Usage (`campaign.USAGE`):
    python -m experiments.fresh.l0_calibration cells
    python -m experiments.fresh.l0_calibration open 1
    python -m experiments.fresh.l0_calibration platform run --wait

`open 1` creates the ledger with a ceiling of one dollar. No model here
costs anything; the ledger is what records every request and its tokens.
"""

# pyright: strict

from dataclasses import replace

from experiments.fresh import campaign as fc, models, panels

CAMPAIGN = "l0_calibration"
FREE = ("mistral-small", "deepseek-flash", "glm-flash")
WORKHORSE = "glm-flash"
SPREAD_MODEL = "mistral-small"
"""The model of `spread`, the workhorse when that batch ran."""

PLATFORM_PROBLEMS = 5
SPREAD_PROBLEMS = 40
DRAWS = 4
"""Draws on fit_screen and on check."""
DESIGN_DRAWS = 2
"""Draws on fit_design in `baseline`."""
POSITIVE_REQUESTS = 16
POSITIVE_DRAWS = 2
LATE_DRAWS = 2
EFFORT_MODEL = "glm-flash"
EFFORT = "low"


def probe(name: str) -> fc.Job:
    """A cell of the probe batches on fit_design: the model's row with no
    reasoning effort, which is how every free model ran until GLM's row
    was given one on 2026-12-01."""
    cell = models.candidate(name).job(CAMPAIGN, "fit_design")
    return replace(cell, reasoning_effort=None)


def platform() -> list[fc.Job]:
    """Each free model on the first fit_design problems, once."""
    first = list(panels.panel("fit_design"))[:PLATFORM_PROBLEMS]
    return [
        replace(probe(name), problem=problem)
        for problem in first
        for name in FREE
    ]


def spread_problems() -> list[str]:
    """`SPREAD_PROBLEMS` fit_design problems the platform batch did not
    run, from every category in proportion to its size. Each category
    gives its first problems in list order; the rounding goes to the
    categories with the largest remainders, by name on a tie."""
    design = panels.panel("fit_design")
    done = set(list(design)[:PLATFORM_PROBLEMS])
    groups: dict[str, list[str]] = {}
    for name, problem in design.items():
        if name not in done:
            groups.setdefault(problem.category, []).append(name)
    total = sum(len(names) for names in groups.values())
    share = {c: len(n) * SPREAD_PROBLEMS / total for c, n in groups.items()}
    take = {c: int(s) for c, s in share.items()}
    left = SPREAD_PROBLEMS - sum(take.values())
    for category in sorted(share, key=lambda c: (take[c] - share[c], c))[
        :left
    ]:
        take[category] += 1
    return [name for c in sorted(groups) for name in groups[c][: take[c]]]


def spread() -> list[fc.Job]:
    """Mistral on the spread of fit_design problems, once."""
    return [replace(probe(SPREAD_MODEL), problem=p) for p in spread_problems()]


def spread_others() -> list[fc.Job]:
    """The two rate-limited models on the spread of problems, once,
    alternating problem by problem."""
    return [
        replace(probe(name), problem=p)
        for p in spread_problems()
        for name in FREE
        if name != SPREAD_MODEL
    ]


def second_draw() -> list[fc.Job]:
    """On the spread of problems: GLM at a low reasoning effort, and a
    second unchanged draw of GLM and of DeepSeek, dealt problem by
    problem."""
    arms = [
        replace(
            probe(EFFORT_MODEL),
            configuration=f"{EFFORT_MODEL}.{EFFORT}",
            reasoning_effort=EFFORT,
        ),
        replace(probe(EFFORT_MODEL), draw=1),
        replace(probe("deepseek-flash"), draw=1),
    ]
    return [replace(arm, problem=p) for p in spread_problems() for arm in arms]


def baseline() -> list[fc.Job]:
    """The workhorse on both Fit halves, `DESIGN_DRAWS` draws on
    fit_design and `DRAWS` on fit_screen, with the positive control
    beside it on fit_design."""
    row = models.candidate(WORKHORSE)
    capped = replace(
        row.job(
            CAMPAIGN,
            "fit_design",
            configuration=f"{WORKHORSE}.cap{POSITIVE_REQUESTS}",
        ),
        num_requests=POSITIVE_REQUESTS,
        announced_requests=fc.NUM_REQUESTS,
    )
    cells: list[fc.Job] = []
    for draw in range(DRAWS):
        for panel in ("fit_design", "fit_screen"):
            if panel == "fit_design" and draw >= DESIGN_DRAWS:
                continue
            for problem in panels.panel(panel):
                cells.append(
                    replace(
                        row.job(CAMPAIGN, panel), problem=problem, draw=draw
                    )
                )
                if panel == "fit_design" and draw < POSITIVE_DRAWS:
                    cells.append(replace(capped, problem=problem, draw=draw))
    return cells


def check() -> list[fc.Job]:
    """The workhorse on the check panel."""
    return fc.jobs(models.candidate(WORKHORSE).job(CAMPAIGN, "check"), DRAWS)


def late() -> list[fc.Job]:
    """Two more draws of the workhorse on fit_design, at the end."""
    template = models.candidate(WORKHORSE).job(
        CAMPAIGN, "fit_design", configuration=f"{WORKHORSE}.late"
    )
    return fc.jobs(template, LATE_DRAWS)


BATCHES = {
    "platform": platform,
    "spread": spread,
    "spread_others": spread_others,
    "second_draw": second_draw,
    "baseline": baseline,
    "check": check,
    "late": late,
}

if __name__ == "__main__":
    fc.run_cli(CAMPAIGN, BATCHES)
