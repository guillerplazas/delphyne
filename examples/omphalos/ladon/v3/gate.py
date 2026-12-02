"""
Gate G0: what is known about a candidate before any request is spent on
it.

Four checks, all on files, in this order:

1. **Nothing that measures has changed** (`ladon/v3/guard.py`).
2. **The twin run** (`ladon/v3/twin.py`): on scripted conversations the
   variant is the baseline wherever its mechanism does not act, and is
   not the baseline where it does.
3. **The firing count**: on how many recorded baseline attempts the
   mechanism would act (`Program.fires`). In September two candidates
   passed a paid screen with their mechanism at zero firings. Zero here
   stops the candidate: there is nothing to measure. This is the gate's
   one hard stop besides a failed check; a low count is reported, and
   the planner decides whether the idea is worth a screen.
4. **The exact replay**, for a variant that only ends attempts earlier
   (`kind="cut"`): everything before the cut is the baseline's own
   attempt, so the recorded attempts cut by the rule are what the
   variant would have produced, and the saving on them is exact, with
   the proofs lost counted. It is read by the judge like any comparison
   (`replay`), with the tolerated loss of proofs as its band.

The firing count and the replay read the baseline's records of both Fit
halves. That is allowed on the screen half too: they are totals, and no
attempt of it is shown (`ladon/v3/panels.py`).

A variant that changes what the model reads (`kind="conversation"`) has
no replay: once the conversation differs, the recorded continuation is
no longer what the model would have said. Only a live screen measures it.
"""

# pyright: strict

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

import tools.analysis.stop_rule_replay as sr
from experiments.fresh import programs
from ladon.v3 import guard, twin, verdict as vd
from ladon.v3.attempts import Attempt

TOLERATED_LOSS = 0.02
"""Proofs a cut may lose, as a share of the attempts, before the replay
reads it as losing proofs. The plan's bar for a saving by replay: at
most 2% of the proofs."""

REPLAY = "replay"
"""Suffix of the configuration name of a replayed arm."""


@dataclass(frozen=True)
class Firing:
    attempts: int
    fired: int
    """Attempts in which the mechanism acts at least once."""
    firings: int

    @property
    def share(self) -> float:
        return self.fired / self.attempts if self.attempts else 0.0


@dataclass(frozen=True)
class Report:
    program: str
    kind: programs.Kind
    problems: tuple[str, ...]
    """Why the candidate does not pass; empty if it passes."""
    firing: Firing
    replay: vd.Reading | None
    registration: vd.Registration | None

    @property
    def passed(self) -> bool:
        return not self.problems


def firing(program: programs.Program, attempts: Sequence[Attempt]) -> Firing:
    """How often the mechanism of `program` would act on `attempts`."""
    counts = [program.fires(a.steps) for a in attempts]
    if any(c < 0 for c in counts):
        raise ValueError(f"{program.name}: a negative firing count")
    return Firing(len(counts), sum(c > 0 for c in counts), sum(counts))


def issued(
    steps: Sequence[sr.Step], stop: Callable[[Sequence[sr.Step]], bool]
) -> int:
    """Requests an attempt issues under a stop rule, which is asked
    before each request with the requests so far."""
    for i in range(len(steps)):
        if stop(steps[:i]):
            return i
    return len(steps)


def replay(
    name: str,
    stop: Callable[[Sequence[sr.Step]], bool],
    attempts: Sequence[Attempt],
    configuration: str,
    panel: str,
    problems: Sequence[str],
    *,
    min_saving: float,
    tolerated_loss: float = TOLERATED_LOSS,
) -> tuple[vd.Registration, vd.Reading]:
    """The recorded attempts of `configuration` against themselves cut
    by `stop`, read by the judge at one look."""
    control = [a for a in attempts if a.configuration == configuration]
    draws = 1 + max((a.draw for a in control), default=-1)
    treatment = f"{configuration}.{name}.{REPLAY}"
    cut = [
        replace(a.cut(issued(a.steps, stop)), configuration=treatment)
        for a in control
    ]
    registration = vd.Registration(
        name=f"g0-{name}-{REPLAY}",
        panel=panel,
        control=configuration,
        treatment=treatment,
        looks=(draws,),
        min_saving=min_saving,
        bands=(tolerated_loss,),
    )
    return registration, vd.read(
        registration, [*control, *cut], problems, draws
    )


def g0(
    campaign: str,
    name: str,
    attempts: Sequence[Attempt],
    configuration: str,
    panel: str,
    problems: Sequence[str],
    *,
    min_saving: float,
) -> Report:
    """Gate G0 for the candidate `name`, on the baseline's recorded
    `attempts` of `configuration`."""
    found: list[str] = []
    moved = guard.changed(campaign)
    if moved:
        found.append("Frozen files changed: " + ", ".join(moved))
    program = programs.resolve(name)
    found += twin.check(program, twin.scripts_of(program))
    records = [a for a in attempts if a.configuration == configuration]
    if not records:
        raise ValueError(f"No recorded attempts of {configuration}")
    count = firing(program, records)
    if count.fired == 0:
        found.append(
            f"The mechanism acts in none of {count.attempts} recorded "
            "baseline attempts: there is nothing to measure."
        )
    registration, reading = None, None
    if program.stop is not None and count.fired:
        registration, reading = replay(
            name,
            program.stop,
            records,
            configuration,
            panel,
            problems,
            min_saving=min_saving,
        )
    return Report(
        program=name,
        kind=program.kind,
        problems=tuple(found),
        firing=count,
        replay=reading,
        registration=registration,
    )


def render(report: Report) -> str:
    f = report.firing
    lines = [
        f"G0 of {report.program} ({report.kind}): "
        + ("PASSES" if report.passed else "DOES NOT PASS"),
        f"The mechanism acts in {f.fired} of {f.attempts} recorded "
        f"baseline attempts ({f.share:.1%}), {f.firings} times in all.",
    ]
    lines += [f"  - {p}" for p in report.problems]
    if report.replay is not None and report.registration is not None:
        lines += ["", vd.render(report.registration, report.replay)]
    elif report.kind == "conversation":
        lines.append(
            "No replay: the variant changes what the model reads. Its "
            "effect is measured by a live screen (G1)."
        )
    return "\n".join(lines)
