"""
Calibration: what the judge says when nothing changed.

Before a candidate is judged, the judge is run on the baseline against
itself. The baseline's draws of a panel are dealt at random into two
arms of equal size, many times, and each deal is read as a comparison
(`aa`). Nothing differs between the arms, so:

- the spread of the cost difference over the splits is the noise of one
  comparison at that number of draws. From it follow the *band* (the
  range that holds 90% of the differences of two unchanged arms) and
  the *detectable difference* (the true difference the comparison finds
  four times in five);
- the spread of the proof-rate difference gives the proof band the judge
  uses as its guard;
- the share of splits the judge calls `supported` or `harmful` must stay
  near its level. If it does not, the judge is wrong for this data and
  no candidate is judged with it.

Why this is needed: in September unchanged controls moved from 5 to 7
proofs of 8 and by 30% of cost between runs, and a candidate was kept on
a difference of that size.

How the draws are dealt. Each problem's draws are dealt on their own:
which of its draws go to which arm is decided problem by problem. A
real comparison runs its two arms through the same hours, alternating,
so a slow day at the provider touches both arms alike and is not part
of its noise; dealing whole draws to an arm would count it. It would
also leave only a few dozen distinct deals, all sharing the same draws,
and the share of false verdicts over them would say little: on the
first test data it read 13.5% for a judge whose rate over independent
data was 3.3%, its level. Whether the provider drifts between days is a
separate reading (`python -m ladon.v3 drift`).

What it does not measure. The deals reuse the same problems, so the
figures are the noise between draws on this panel, which is what a
paired comparison on this panel faces. They say nothing about other
problems; that is what the confirmation panel is for.

A look that needs more draws per arm than half the baseline's draws
cannot be split. Its bands are scaled from the largest look that can,
by the square root of the draws, and marked as not measured. That
scaling holds only if the noise is between draws of a problem; the
measured looks show whether it shrinks that way.
"""

# pyright: strict

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import NormalDist
from typing import Any, cast

import numpy as np

from experiments.fresh.campaign import campaign_dir
from ladon.v3 import verdict as vd
from ladon.v3.attempts import Attempt
from tools.analysis.paired_evaluation import sign_flip_p

SPLITS = 200
BOOTSTRAP = 2000
POWER = 0.80
SEED = 20261125

CAMPAIGN = "l0_calibration"
"""The campaign that holds the baseline's records."""


@dataclass(frozen=True)
class Look:
    draws: int
    """Draws per arm."""
    measured: bool
    cost_band: float
    """90% of the cost differences of two unchanged arms are smaller
    than this, as a share of the cost."""
    proof_band: float
    """The same for the difference in proof rate."""
    detectable: float
    """Cost difference found with power 0.8 at this look's level."""
    false_supported: float
    """Share of splits the judge called `supported`."""
    false_harmful: float
    level: float


@dataclass(frozen=True)
class Calibration:
    model: str
    panel: str
    configuration: str
    problems: int
    draws: int
    """Draws of the baseline per problem."""
    proof_rate: float
    cost_per_problem: float
    """At the reference tariff, mean over draws."""
    never_solved: int
    always_solved: int
    """Problems whose every draw failed, or succeeded: they cannot tell
    two programs apart by their proofs."""
    min_saving: float
    looks: tuple[Look, ...]

    def look(self, draws: int) -> Look:
        for look in self.looks:
            if look.draws == draws:
                return look
        raise ValueError(
            f"No calibrated look at {draws} draws for {self.model} on "
            f"{self.panel}"
        )


def _tables(
    attempts: Sequence[Attempt],
    configuration: str,
    problems: Sequence[str],
) -> tuple[Any, Any]:
    """Cost and proof of every problem and draw, as two arrays."""
    cells = {
        (a.problem, a.draw): a
        for a in attempts
        if a.configuration == configuration
    }
    draws = 1 + max((d for _, d in cells), default=-1)
    missing = [
        f"{p}:draw{d}"
        for p in problems
        for d in range(draws)
        if (p, d) not in cells
    ]
    if missing or draws < 2:
        raise ValueError(
            "The baseline's records are incomplete: "
            + (", ".join(missing[:10]) or "fewer than two draws")
        )
    cost = np.asarray(
        [[cells[(p, d)].cost() for d in range(draws)] for p in problems]
    )
    proof = np.asarray(
        [[int(cells[(p, d)].proof) for d in range(draws)] for p in problems]
    )
    return cost, proof


def aa(
    cost: Any, proof: Any, draws: int, level: float, min_saving: float
) -> Look:
    """The judge on `SPLITS` random deals of the baseline's draws into
    two arms of `draws` draws per problem."""
    available = int(cost.shape[1])
    if 2 * draws > available:
        raise ValueError("Not enough draws to split")
    deal = np.random.default_rng(SEED + draws)
    boot = np.random.default_rng(SEED + 1000 + draws)
    problems = int(cost.shape[0])
    cells = problems * draws
    costs: list[float] = []
    proofs: list[float] = []
    outcomes: list[vd.Outcome] = []
    for _ in range(SPLITS):
        # For each problem, a random order of its draws: the first
        # `draws` of them are arm A, the next `draws` arm B.
        order = deal.permuted(
            np.tile(np.arange(available), (problems, 1)), axis=1
        )
        first, second = order[:, :draws], order[:, draws : 2 * draws]
        a = np.take_along_axis(cost, first, axis=1).sum(axis=1)
        b = np.take_along_axis(cost, second, axis=1).sum(axis=1)
        relative = float(b.sum() / a.sum() - 1)
        difference = (
            float(
                np.take_along_axis(proof, second, axis=1).sum()
                - np.take_along_axis(proof, first, axis=1).sum()
            )
            / cells
        )
        costs.append(relative)
        proofs.append(difference)
        picks = boot.integers(0, len(a), size=(BOOTSTRAP, len(a)))
        ratios = b[picks].sum(axis=1) / a[picks].sum(axis=1) - 1
        interval = (
            float(cast(Any, np.quantile(ratios, level / 2))),
            float(cast(Any, np.quantile(ratios, 1 - level / 2))),
        )
        outcomes.append(
            vd.classify(
                relative,
                interval,
                sign_flip_p(list(b - a), samples=20_000),
                level,
                # The proof guard is what this function measures: it is
                # left out of the false-verdict count.
                proof_loss=0.0,
                band=0.0,
                min_saving=min_saving,
            )
        )
    spread = float(np.std(costs, ddof=1))
    z = NormalDist().inv_cdf(1 - level / 2) + NormalDist().inv_cdf(POWER)
    return Look(
        draws=draws,
        measured=True,
        cost_band=float(np.quantile(np.abs(costs), 0.90)),
        proof_band=float(np.quantile(np.abs(proofs), 0.90)),
        detectable=z * spread,
        false_supported=outcomes.count("supported") / SPLITS,
        false_harmful=outcomes.count("harmful") / SPLITS,
        level=level,
    )


def calibrate(
    attempts: Sequence[Attempt],
    model: str,
    panel: str,
    configuration: str,
    problems: Sequence[str],
    looks: Sequence[int],
    min_saving: float,
) -> Calibration:
    """The calibration of comparisons on `panel` read at `looks`."""
    cost, proof = _tables(attempts, configuration, problems)
    level = vd.ALPHA / len(looks)
    measured = [
        aa(cost, proof, d, level, min_saving)
        for d in looks
        if 2 * d <= cost.shape[1]
    ]
    if not measured:
        raise ValueError(
            f"The first look needs {2 * min(looks)} baseline draws; "
            f"there are {cost.shape[1]}"
        )
    last = measured[-1]
    scaled = [
        Look(
            draws=d,
            measured=False,
            cost_band=last.cost_band * (last.draws / d) ** 0.5,
            proof_band=last.proof_band * (last.draws / d) ** 0.5,
            detectable=last.detectable * (last.draws / d) ** 0.5,
            false_supported=float("nan"),
            false_harmful=float("nan"),
            level=level,
        )
        for d in looks
        if 2 * d > cost.shape[1]
    ]
    solved = proof.sum(axis=1)
    return Calibration(
        model=model,
        panel=panel,
        configuration=configuration,
        problems=len(problems),
        draws=int(cost.shape[1]),
        proof_rate=float(proof.mean()),
        cost_per_problem=float(cost.mean()),
        never_solved=int((solved == 0).sum()),
        always_solved=int((solved == proof.shape[1]).sum()),
        min_saving=min_saving,
        looks=(*measured, *scaled),
    )


def sound(calibration: Calibration) -> list[str]:
    """Why the judge is not fit for this data; empty if it is. The share
    of false verdicts over `SPLITS` deals is itself an estimate, so the
    bound is the level plus three standard errors of a share at that
    level."""
    problems: list[str] = []
    for look in calibration.looks:
        if not look.measured:
            continue
        bound = (
            look.level + 3 * (look.level * (1 - look.level) / SPLITS) ** 0.5
        )
        false = look.false_supported + look.false_harmful
        if false > bound:
            problems.append(
                f"At {look.draws} draws the judge called {false:.1%} of "
                f"unchanged comparisons supported or harmful; its level "
                f"is {look.level:.1%}."
            )
    return problems


#####
##### Files and text
#####


def path(model: str, panel: str) -> Path:
    return (
        campaign_dir(CAMPAIGN) / "ladon" / f"calibration-{model}-{panel}.json"
    )


def save(calibration: Calibration) -> Path:
    """Write the calibration once. A second calibration of the same
    model and panel raises: the bands of registered comparisons come
    from this file."""
    target = path(calibration.model, calibration.panel)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x") as stream:
        json.dump(asdict(calibration), stream, indent=1)
    return target


def load(model: str, panel: str) -> Calibration:
    source = path(model, panel)
    if not source.exists():
        raise ValueError(
            f"No calibration of {model} on {panel}. Run python -m ladon.v3 "
            f"calibrate {model} {panel} after the baseline's records exist."
        )
    raw: dict[str, Any] = json.loads(source.read_text())
    looks = tuple(Look(**look) for look in raw.pop("looks"))
    return Calibration(**raw, looks=looks)


def render(calibration: Calibration) -> str:
    c = calibration
    informative = c.problems - c.never_solved - c.always_solved
    lines = [
        f"Calibration of {c.model} on {c.panel}: {c.problems} problems, "
        f"{c.draws} baseline draws.",
        f"Proofs: {c.proof_rate:.1%} of attempts. {c.always_solved} problems "
        f"solved in every draw, {c.never_solved} in none, {informative} in "
        "some: only those tell two programs apart by their proofs.",
        f"Cost at the reference tariff: ${c.cost_per_problem:.4f} per "
        "attempt.",
        "",
        "| Draws per arm | Cost band | Proof band | Detectable saving | "
        "False supported | False harmful | Measured |",
        "|---|---|---|---|---|---|---|",
    ]
    for look in c.looks:
        false = (
            (f"{look.false_supported:.1%}", f"{look.false_harmful:.1%}")
            if look.measured
            else ("-", "-")
        )
        lines.append(
            f"| {look.draws} | ±{look.cost_band:.1%} | "
            f"±{look.proof_band * 100:.1f} points | {look.detectable:.1%} | "
            f"{false[0]} | {false[1]} | "
            f"{'yes' if look.measured else 'scaled'} |"
        )
    problems = sound(c)
    lines += [
        "",
        *(problems or ["The judge keeps its level on unchanged arms."]),
    ]
    return "\n".join(lines)
