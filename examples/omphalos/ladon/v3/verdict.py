"""
The judge: how one comparison of a program variant with the baseline is
read.

The same code reads every comparison of Ladon's line: the live screen
inside the search (G1), the independent test of each idea alone (I1),
its replications, and the merges. It is deterministic, and it is frozen
before the first candidate (`ladon/v3/guard.py`): the planner proposes,
this module decides.

**What is compared.** Control and treatment on the same problems, the
same number of draws each, in the same batch. The primary number is the
cost of the panel at the reference tariff (`ladon/v3/tariff.py`), every
attempt included, failed ones too. Proofs are the guard beside it. A
proof is a reported proof that passed the independent re-check.

**Four outcomes, and one more that only asks for runs.** Past campaigns
judged each candidate once, at a fixed threshold, on panels whose
identical runs differed by more than the effects looked for; ideas were
dropped inside the noise. Here an idea inside the noise gets more runs:

- `supported`: the interval of the cost difference lies on the saving
  side, the paired test agrees, and proofs are inside the band.
- `promising`: the estimate saves, the interval still includes zero.
- `unclear`: the estimate does not save, but a saving of interest is
  still inside the interval. Too noisy to say anything.
- `no effect shown`: the interval excludes the smallest saving of
  interest (`min_saving`).
- `harmful`: dearer with support, or proofs below the band.

`follows` gives the consequence. A promising or unclear idea gets the
next registered look. At the last look a promising idea moves on as
promising, an unclear one is parked. Only `harmful` closes an idea.

**Looks.** A comparison registers its looks before launch: the draws per
arm after which it is read, for example 2, 4 and 8. The test level
(two-sided 0.10) is divided equally among the looks, so reading at each
look and stopping early does not raise the chance of a false "supported"
above 0.10. Adding the next look is the registered plan; adding a look
that was not registered is not allowed (`Registration.level`).

**The band.** How far the proofs of two unchanged arms differ on this
panel at this number of draws, from the A/A calibration
(`ladon/v3/calibrate.py`). A treatment whose proof rate falls further
below the control's than the band is read as losing proofs.

**Units.** The unit of inference is the problem: the draws of a problem
are summed before anything is tested. `families` groups problems that
are variants of one another into one unit, as `AGENTS.md` asks; no such
grouping exists yet for the fresh panels, so by default each problem is
its own unit.

**Incomplete data gives no verdict.** A missing cell, or a reported
proof without a re-check, returns `unreadable`.

Statistics reused from `tools/analysis/paired_evaluation.py`:
`sign_flip_p` for the cost, `exact_cluster_p` for the proofs.
"""

# pyright: strict

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Literal, cast

import numpy as np

from ladon.v3 import tariff as tf
from ladon.v3.attempts import Attempt
from tools.analysis.paired_evaluation import exact_cluster_p, sign_flip_p

Outcome = Literal[
    "supported",
    "promising",
    "unclear",
    "no effect shown",
    "harmful",
    "unreadable",
]
Next = Literal[
    "leaves Ladon",
    "next look",
    "leaves Ladon as promising",
    "parked",
    "closed",
    "complete the data",
]

ALPHA = 0.10
"""Two-sided level of the project (`AGENTS.md`, *In force*)."""
BOOTSTRAP = 10_000
SEED = 20261125


@dataclass(frozen=True)
class Registration:
    """What a comparison fixes before its first request."""

    name: str
    panel: str
    control: str
    """Configuration name of the baseline cells."""
    treatment: str
    looks: tuple[int, ...]
    """Draws per arm at each look, increasing."""
    min_saving: float
    """Smallest saving worth having, as a share of the control's cost."""
    bands: tuple[float, ...]
    """Proof-rate band at each look, from the calibration."""

    def __post_init__(self) -> None:
        if not self.looks or list(self.looks) != sorted(set(self.looks)):
            raise ValueError("Looks must be increasing numbers of draws")
        if self.looks[0] < 1:
            raise ValueError("A look needs at least one draw")
        if len(self.bands) != len(self.looks):
            raise ValueError("One band per look")
        if not 0 < self.min_saving < 1:
            raise ValueError("min_saving is a share between 0 and 1")
        if any(b < 0 for b in self.bands):
            raise ValueError("A band is not negative")

    @property
    def level(self) -> float:
        """Test level of one look."""
        return ALPHA / len(self.looks)

    def look(self, draws: int) -> int:
        """Index of the look with `draws` draws per arm. Raises for a
        number of draws that was not registered."""
        if draws not in self.looks:
            raise ValueError(
                f"{self.name}: {draws} draws is not a registered look "
                f"({', '.join(map(str, self.looks))})"
            )
        return self.looks.index(draws)


@dataclass(frozen=True)
class Reading:
    outcome: Outcome
    follows: Next
    draws: int = 0
    problems: int = 0
    units: int = 0
    level: float = ALPHA
    cost_control: float = 0.0
    cost_treatment: float = 0.0
    relative: float = 0.0
    """Treatment cost over control cost, minus one. Negative saves."""
    interval: tuple[float, float] = (0.0, 0.0)
    p_cost: float = 1.0
    proofs_control: int = 0
    proofs_treatment: int = 0
    proof_rate_difference: float = 0.0
    p_proofs: float = 1.0
    band: float = 0.0
    failures_control: int = 0
    failures_treatment: int = 0
    beside: dict[str, float] = field(default_factory=dict[str, float])
    """Secondary figures, treatment relative to control unless named
    otherwise."""
    missing: tuple[str, ...] = ()

    def with_outcome(self, outcome: Outcome, follows: Next) -> "Reading":
        return replace(self, outcome=outcome, follows=follows)


def follows(outcome: Outcome, look: int, looks: int) -> Next:
    """What an outcome at look `look` (from 0) of `looks` leads to."""
    if outcome == "unreadable":
        return "complete the data"
    if outcome == "supported":
        return "leaves Ladon"
    if outcome == "harmful":
        return "closed"
    if outcome == "no effect shown":
        return "parked"
    if look + 1 < looks:
        return "next look"
    return "leaves Ladon as promising" if outcome == "promising" else "parked"


def _index(
    attempts: Sequence[Attempt], configuration: str, draws: int
) -> dict[tuple[str, int], Attempt]:
    cells: dict[tuple[str, int], Attempt] = {}
    for a in attempts:
        if a.configuration != configuration or a.draw >= draws:
            continue
        if (a.problem, a.draw) in cells:
            raise ValueError(f"{a.cell}: the cell appears twice")
        cells[(a.problem, a.draw)] = a
    return cells


def _ratio(values: Any, control: int, treatment: int) -> float:
    return float(values[:, treatment].sum() / values[:, control].sum() - 1)


def classify(
    relative: float,
    interval: tuple[float, float],
    p_cost: float,
    level: float,
    proof_loss: float,
    band: float,
    min_saving: float,
) -> Outcome:
    """The outcome word, from the figures of one look."""
    low, high = interval
    if proof_loss > band + 1e-12:
        return "harmful"
    if low > 0 and p_cost < level:
        return "harmful"
    if high < 0 and p_cost < level:
        return "supported"
    if low > -min_saving:
        return "no effect shown"
    return "promising" if relative < 0 else "unclear"


def read(
    registration: Registration,
    attempts: Sequence[Attempt],
    problems: Sequence[str],
    draws: int,
    *,
    families: Mapping[str, str] | None = None,
    unchecked: Sequence[str] = (),
    tariff: tf.Tariff = tf.REFERENCE,
) -> Reading:
    """The reading of `registration` at the look with `draws` draws.

    `attempts` may hold more than the comparison needs; `problems` is the
    panel. `unchecked` are the batch's reported proofs without a
    re-check (`attempts.Batch.unchecked`)."""
    look = registration.look(draws)
    looks = len(registration.looks)
    level = registration.level
    band = registration.bands[look]
    control = _index(attempts, registration.control, draws)
    treatment = _index(attempts, registration.treatment, draws)
    expected = [(p, d) for p in problems for d in range(draws)]
    missing = [
        f"{arm}:{p}:draw{d}"
        for arm, cells in (
            (registration.control, control),
            (registration.treatment, treatment),
        )
        for p, d in expected
        if (p, d) not in cells
    ]
    used = {a.cell for cells in (control, treatment) for a in cells.values()}
    missing += [f"no re-check: {c}" for c in unchecked if c in used]
    if missing:
        return Reading(
            "unreadable",
            follows("unreadable", look, looks),
            draws=draws,
            problems=len(problems),
            level=level,
            band=band,
            missing=tuple(missing),
        )
    if not expected:
        raise ValueError("Empty comparison")

    groups: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for cell in expected:
        groups[(families or {}).get(cell[0], cell[0])].append(cell)

    def total(
        cells: Mapping[tuple[str, int], Attempt], cache: tf.Cache
    ) -> list[float]:
        return [
            sum(cells[c].cost(tariff, cache) for c in members)
            for members in groups.values()
        ]

    columns = np.asarray(
        [
            total(control, "simulated"),
            total(treatment, "simulated"),
            total(control, "none"),
            total(treatment, "none"),
            total(control, "reported"),
            total(treatment, "reported"),
        ],
        dtype=float,
    ).T
    if columns[:, 0].sum() <= 0:
        raise ValueError("The control cost nothing: no tokens were recorded")
    relative = _ratio(columns, 0, 1)
    rng = np.random.default_rng(SEED)
    picks = rng.integers(0, len(columns), size=(BOOTSTRAP, len(columns)))
    sums = columns[picks].sum(axis=1)
    ratios = sums[:, 1] / sums[:, 0] - 1
    tail = level / 2
    interval = (
        float(cast(Any, np.quantile(ratios, tail))),
        float(cast(Any, np.quantile(ratios, 1 - tail))),
    )
    p_cost = sign_flip_p(list(columns[:, 1] - columns[:, 0]))

    deltas = [
        sum(int(treatment[c].proof) - int(control[c].proof) for c in members)
        for members in groups.values()
    ]
    proofs_control = sum(a.proof for a in control.values())
    proofs_treatment = sum(a.proof for a in treatment.values())
    difference = (proofs_treatment - proofs_control) / len(expected)

    outcome = classify(
        relative,
        interval,
        p_cost,
        level,
        -difference,
        band,
        registration.min_saving,
    )

    def count(cells: Mapping[tuple[str, int], Attempt], what: str) -> float:
        if what == "requests":
            return float(sum(len(a.requests) for a in cells.values()))
        if what == "input":
            return float(
                sum(r.input_tokens for a in cells.values() for r in a.requests)
            )
        if what == "output":
            return float(
                sum(
                    r.output_tokens for a in cells.values() for r in a.requests
                )
            )
        return float(
            sum(a.cost(tariff) for a in cells.values() if not a.proof)
        )

    def over(what: str) -> float:
        base = count(control, what)
        return count(treatment, what) / base - 1 if base else 0.0

    beside = {
        "cost without cache": _ratio(columns, 2, 3),
        "cost with the provider's reported cache": _ratio(columns, 4, 5),
        "requests": over("requests"),
        "input tokens": over("input"),
        "output tokens": over("output"),
        "control: cost per proof": float(columns[:, 0].sum()) / proofs_control
        if proofs_control
        else float("inf"),
        "treatment: cost per proof": float(columns[:, 1].sum())
        / proofs_treatment
        if proofs_treatment
        else float("inf"),
        "control: share of cost in attempts without a proof": count(
            control, "failed"
        )
        / float(columns[:, 0].sum()),
        "treatment: share of cost in attempts without a proof": count(
            treatment, "failed"
        )
        / float(columns[:, 1].sum()),
    }
    return Reading(
        outcome=outcome,
        follows=follows(outcome, look, looks),
        draws=draws,
        problems=len(problems),
        units=len(groups),
        level=level,
        cost_control=float(columns[:, 0].sum()),
        cost_treatment=float(columns[:, 1].sum()),
        relative=relative,
        interval=interval,
        p_cost=p_cost,
        proofs_control=proofs_control,
        proofs_treatment=proofs_treatment,
        proof_rate_difference=difference,
        p_proofs=exact_cluster_p(deltas),
        band=band,
        failures_control=sum(a.platform_failed for a in control.values()),
        failures_treatment=sum(a.platform_failed for a in treatment.values()),
        beside=beside,
    )


#####
##### A family of comparisons
#####


def holm(p: Mapping[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values of a declared family."""
    adjusted: dict[str, float] = {}
    running = 0.0
    ordered = sorted(p, key=lambda name: p[name])
    for rank, name in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p[name]))
        adjusted[name] = running
    return adjusted


def family(readings: Mapping[str, Reading]) -> dict[str, Reading]:
    """The readings of a declared family of comparisons, each against
    its own control, with `supported` kept only where the Holm-adjusted
    test still passes. A reading that loses the word becomes
    `promising`, at the consequence it had: it still moves on."""
    readable = {
        name: r for name, r in readings.items() if r.outcome != "unreadable"
    }
    adjusted = holm({name: r.p_cost for name, r in readable.items()})
    result = dict(readings)
    for name, r in readable.items():
        if r.outcome == "supported" and adjusted[name] >= r.level:
            result[name] = r.with_outcome(
                "promising", "leaves Ladon as promising"
            )
    return result


#####
##### Text
#####


def render(registration: Registration, reading: Reading) -> str:
    """The reading in a few lines: the number first, its noise beside
    it."""
    title = f"{registration.name}: {registration.treatment} against {registration.control}"
    if reading.outcome == "unreadable":
        shown = "\n".join(f"  {m}" for m in reading.missing[:20])
        more = len(reading.missing) - 20
        return (
            f"{title}\nUNREADABLE, no verdict. Missing "
            f"({len(reading.missing)}):\n{shown}"
            + (f"\n  ... and {more} more" if more > 0 else "")
        )
    confidence = round((1 - reading.level) * 100, 1)
    cells = reading.problems * reading.draws
    lines = [
        title,
        f"Panel {registration.panel}: {reading.problems} problems, "
        f"{reading.draws} draws per arm "
        f"(look {registration.look(reading.draws) + 1} of "
        f"{len(registration.looks)}).",
        f"Cost at the reference tariff: {reading.relative:+.1%} "
        f"({confidence}% interval {reading.interval[0]:+.1%} to "
        f"{reading.interval[1]:+.1%}; paired test p = {reading.p_cost:.3f}). "
        f"${reading.cost_control:.4f} against ${reading.cost_treatment:.4f}.",
        f"Proofs: {reading.proofs_control} against "
        f"{reading.proofs_treatment} of {cells} "
        f"({reading.proof_rate_difference * 100:+.1f} points; band "
        f"±{reading.band * 100:.1f}; p = {reading.p_proofs:.3f}).",
        f"Outcome: {reading.outcome.upper()}. Then: {reading.follows}.",
    ]
    if reading.failures_control or reading.failures_treatment:
        lines.append(
            f"Platform failures, counted as attempts without a proof: "
            f"{reading.failures_control} control, "
            f"{reading.failures_treatment} treatment."
        )
    lines.append("Beside it:")
    for name, value in reading.beside.items():
        shown = (
            f"${value:.4f}"
            if "cost per proof" in name
            else f"{value:.1%}"
            if "share" in name
            else f"{value:+.1%}"
        )
        lines.append(f"  {name}: {shown}")
    return "\n".join(lines)
