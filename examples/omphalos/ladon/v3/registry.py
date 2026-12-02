"""
Registrations: what a comparison fixes before its first request, and the
cells it runs.

A comparison of Ladon's line is registered once, as a file in its
campaign's folder (`ladon/registrations/<name>.json`), before anything
is launched. The file names the step, the model, the two programs, the
panel, the looks, the smallest saving of interest and the proof band of
each look. The judge reads the comparison from this file and from
nothing else (`ladon/v3/verdict.py`), so a rule cannot move after the
runs are seen. Registering the same name twice raises.

**Steps**, in the order an idea passes them:

| Step | What | Campaign | Panel |
|---|---|---|---|
| G1 | the live screen inside the search | `l1_search` | fit_screen |
| I1 | the idea alone against the baseline, outside the search | `l1_independent` | check |
| I2 | the same on another model: replication, or transfer to the paid model | `l1_independent` | check |
| I3 | a merge of ideas, against the baseline and against each part | `l1_independent` | check |

**One baseline.** The control of every comparison is the baseline cell
of its model, built by `experiments/fresh/models.py`
(`candidate(<model>).job`), which every other experiment of the plan
uses too. The treatment is that same cell with `program` set. In I3 a
merge is also compared with one of its parts: the control is then the
cell with that part's program.

**Cells of a look.** A look adds draws to both arms. Its batch holds the
new draws only, control and treatment alternating problem by problem, so
that the two arms run through the same hours. The reading at a look
merges the batches up to it.
"""

# pyright: strict

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any, Literal

from experiments.fresh import models, panels, programs
from experiments.fresh.campaign import Job, campaign_dir
from ladon.v3 import calibrate
from ladon.v3.verdict import Registration

Step = Literal["G1", "I1", "I2", "I3"]

SEARCH = "l1_search"
INDEPENDENT = "l1_independent"

PLACE: dict[Step, tuple[str, str]] = {
    "G1": (SEARCH, "fit_screen"),
    "I1": (INDEPENDENT, "check"),
    "I2": (INDEPENDENT, "check"),
    "I3": (INDEPENDENT, "check"),
}
"""Campaign and panel of each step."""

MIN_SAVING = 0.05
"""Smallest saving of interest, as a share of the control's cost, unless
a registration says otherwise. The thesis looks for savings of 5 to 10%
(`docs/experiment_plan.md`, section 5)."""

LOOKS = (2, 4, 8)
"""Draws per arm at each look, unless a registration says otherwise."""


@dataclass(frozen=True)
class Entry:
    step: Step
    model: str
    """Row of `experiments/fresh/models.py`."""
    program: str
    """The treatment's program variant."""
    control_program: str
    """Empty for the baseline; a part's program when a merge is compared
    with that part (I3)."""
    registration: Registration
    created: str

    @property
    def campaign(self) -> str:
        return PLACE[self.step][0]

    def batch(self, look: int) -> str:
        return f"{self.registration.name}-look{look + 1}"

    def cells(self, look: int) -> list[Job]:
        """The cells look `look` (from 0) adds: its new draws of both
        arms, alternating."""
        reg = self.registration
        first = reg.looks[look - 1] if look else 0
        row = models.candidate(self.model)
        cells: list[Job] = []
        for draw in range(first, reg.looks[look]):
            for problem in panels.panel(reg.panel):
                for configuration, program in (
                    (reg.control, self.control_program),
                    (reg.treatment, self.program),
                ):
                    cells.append(
                        replace(
                            row.job(
                                self.campaign,
                                reg.panel,
                                configuration=configuration,
                            ),
                            problem=problem,
                            draw=draw,
                            program=program,
                        )
                    )
        return cells


def configuration(model: str, program: str) -> str:
    """Name of the configuration that runs `program` on `model`; the
    model's own row name for the baseline."""
    return f"{model}.{program}" if program else model


def entry(
    step: Step,
    model: str,
    program: str,
    *,
    control_program: str = "",
    looks: tuple[int, ...] = LOOKS,
    min_saving: float = MIN_SAVING,
    today: date | None = None,
) -> Entry:
    """A registration of `program` on `model` at `step`, with the proof
    bands of the model's calibration on the step's panel. Raises without
    that calibration: a comparison is not registered before the noise of
    its panel is known."""
    models.candidate(model)
    programs.resolve(program)
    if control_program:
        programs.resolve(control_program)
    if control_program and step != "I3":
        raise ValueError("Only a merge (I3) is compared with a part")
    if control_program == program:
        raise ValueError("A program is not compared with itself")
    _, panel = PLACE[step]
    calibration = calibrate.load(model, panel)
    suffix = f"-vs-{control_program}" if control_program else ""
    return Entry(
        step=step,
        model=model,
        program=program,
        control_program=control_program,
        registration=Registration(
            name=f"{step.lower()}-{model}-{program}{suffix}",
            panel=panel,
            control=configuration(model, control_program),
            treatment=configuration(model, program),
            looks=looks,
            min_saving=min_saving,
            bands=tuple(calibration.look(d).proof_band for d in looks),
        ),
        created=(today or date.today()).isoformat(),
    )


def _folder(campaign: str) -> Path:
    return campaign_dir(campaign) / "ladon" / "registrations"


def save(item: Entry) -> Path:
    """Write the registration once; a second one of the same name
    raises."""
    path = _folder(item.campaign) / f"{item.registration.name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(asdict(item), stream, indent=1)
    return path


def _entry(raw: dict[str, Any]) -> Entry:
    reg: dict[str, Any] = raw["registration"]
    return Entry(
        step=raw["step"],
        model=raw["model"],
        program=raw["program"],
        control_program=raw["control_program"],
        registration=Registration(
            name=reg["name"],
            panel=reg["panel"],
            control=reg["control"],
            treatment=reg["treatment"],
            looks=tuple(reg["looks"]),
            min_saving=reg["min_saving"],
            bands=tuple(reg["bands"]),
        ),
        created=raw["created"],
    )


def load(campaign: str, name: str) -> Entry:
    path = _folder(campaign) / f"{name}.json"
    if not path.exists():
        raise ValueError(f"{campaign}: no registration called {name!r}")
    return _entry(json.loads(path.read_text()))


def entries(campaign: str) -> list[Entry]:
    """Every registration of `campaign`, by name."""
    folder = _folder(campaign)
    if not folder.is_dir():
        return []
    return [
        _entry(json.loads(path.read_text()))
        for path in sorted(folder.glob("*.json"))
    ]


def batches(campaign: str) -> dict[str, Callable[[], list[Job]]]:
    """The batches of a campaign script: one per registered look, each a
    function that builds its cells (`experiments/fresh/campaign.run_cli`).
    """
    built: dict[str, Callable[[], list[Job]]] = {}
    for item in entries(campaign):
        for look in range(len(item.registration.looks)):
            built[item.batch(look)] = lambda item=item, look=look: item.cells(
                look
            )
    return built
