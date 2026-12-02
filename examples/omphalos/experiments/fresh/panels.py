"""
The problem panels of the experiment plan, by role.

`docs/experiment_plan.md` (section 4) groups the problems by what they
were already used for:

- **fit** problems were tuned on: trainX here. The adaptation pool and
  the original 60 problems also belong to this role. Ladon's search runs
  on all 200, dealt once into **fit_design** and **fit_screen**
  (`ladon/v3/panels.py` says who may read which).
- **check** problems compare finished configurations: validationX and
  ladonX, 80 problems.
- **matrix** is the panel of the models-by-problems matrix: trainX,
  validationX and ladonX, 120 problems.

The confirmation panel (testX and the protected challenge problems) is
deliberately absent. Guille alone opens it; a script that needs it takes
the list as a path he supplies, and nothing in this module can name it.

Each panel is read from the partition lists, which hold one statement
path per line (`miniF2F/<split>/<category...>/<name>.v`).
"""

# pyright: strict

from dataclasses import dataclass
from pathlib import Path

from runtime.paths import OMPHALOS_ROOT

LISTS: dict[str, str] = {
    "trainX": "benchmarks/trainX.txt",
    "validationX": "benchmarks/validationX.txt",
    "ladonX": "ladon/ladonX.txt",
    "fit_design": "ladon/v3/panels/fit_design.txt",
    "fit_screen": "ladon/v3/panels/fit_screen.txt",
}
"""Partition name to its list, relative to the project."""

PANELS: dict[str, tuple[str, ...]] = {
    "trainX": ("trainX",),
    "validationX": ("validationX",),
    "ladonX": ("ladonX",),
    "fit": ("trainX",),
    "fit_design": ("fit_design",),
    "fit_screen": ("fit_screen",),
    "check": ("validationX", "ladonX"),
    "matrix": ("trainX", "validationX", "ladonX"),
}
"""Panel name to the partitions it is made of, in order."""


@dataclass(frozen=True)
class Problem:
    name: str
    """The theorem's name, which is also the file's stem."""
    file: str
    """Statement path relative to the project."""
    partition: str

    @property
    def category(self) -> str:
        """`imo`, `mathd/algebra`, ...: the folders below the split."""
        return "/".join(Path(self.file).parts[2:-1])

    @property
    def split(self) -> str:
        """The upstream miniF2F split the statement comes from, `valid`
        or `test`. Unrelated to this project's own partitions."""
        return Path(self.file).parts[1]


def _read(partition: str) -> list[Problem]:
    problems: list[Problem] = []
    for line in (OMPHALOS_ROOT / LISTS[partition]).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = Path(line).parts
        if (
            len(parts) < 4
            or parts[0] != "miniF2F"
            or parts[1] not in ("valid", "test")
            or not line.endswith(".v")
            or ".." in parts
        ):
            raise ValueError(f"{partition}: invalid statement path {line!r}")
        problems.append(Problem(Path(line).stem, line, partition))
    return problems


def panel(name: str) -> dict[str, Problem]:
    """The problems of a panel by name, in list order."""
    if name not in PANELS:
        raise ValueError(
            f"Unknown panel {name!r}. Known panels: {', '.join(PANELS)}."
        )
    problems: dict[str, Problem] = {}
    for partition in PANELS[name]:
        for problem in _read(partition):
            if problem.name in problems:
                raise ValueError(f"{name}: {problem.name} listed twice")
            problems[problem.name] = problem
    return problems
