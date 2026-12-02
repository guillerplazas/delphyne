"""
What a Ladon campaign freezes, and the check that it stayed frozen.

The planner writes program variants. It does not touch what measures
them: the baseline program, the prompts, the checker, the ledger, the
panels, the tariff, the judge. Karpathy's autoresearch draws the same
line between `train.py` and `prepare.py`. Here the line is a list of
files and a hash of each, taken when a campaign starts (`freeze`) and
compared before every gate, launch and verdict (`check`).

A variant lives in its own folder under `ladon/v3/candidates/`, which is
not frozen. A change to a frozen file is not forbidden for ever: a fix
to the baseline goes to every configuration and starts a new campaign
(`AGENTS.md`), with a new freeze. What the check prevents is a measuring
rule that moves between the control and its treatment.

The prompt templates are frozen too. A change to what the model reads as
guidance is ACE's line, not Ladon's (`ladon/AGENTS.md`, *Scope*).
"""

# pyright: strict

import hashlib
import json
from pathlib import Path

from experiments.fresh.campaign import campaign_dir
from experiments.fresh.solver import PROMPT_DIRS
from runtime.paths import OMPHALOS_ROOT

FILES = (
    # The baseline program and what runs it.
    "experiments/fresh/solver.py",
    "experiments/fresh/campaign.py",
    "experiments/fresh/models.py",
    "experiments/fresh/panels.py",
    "experiments/fresh/programs.py",
    "experiments/fresh/records.py",
    "experiments/fresh/recheck.py",
    "runtime/interaction.py",
    "runtime/proof_blocks.py",
    "runtime/proof_safety.py",
    "runtime/pytanque_utils.py",
    "runtime/campaign_budget.py",
    "runtime/replay_admission.py",
    "runtime/model_registry.py",
    "prove_agentic.py",
    "prove_ace.py",
    "prove_standard.py",
    # What reads and judges the attempts.
    "tools/analysis/stop_rule_replay.py",
    "tools/analysis/paired_evaluation.py",
    "ladon/v3/tariff.py",
    "ladon/v3/attempts.py",
    "ladon/v3/verdict.py",
    "ladon/v3/calibrate.py",
    "ladon/v3/gate.py",
    "ladon/v3/twin.py",
    "ladon/v3/registry.py",
    "ladon/v3/panels.py",
    # The problems.
    "ladon/v3/panels/fit_design.txt",
    "ladon/v3/panels/fit_screen.txt",
    "benchmarks/trainX.txt",
    "benchmarks/validationX.txt",
    "ladon/ladonX.txt",
)
"""Frozen files, relative to the project."""

MANIFEST = "ladon/frozen.json"
"""Where a campaign keeps its hashes, relative to its folder."""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest() -> dict[str, str]:
    """The hash of every frozen file and of every prompt template, now."""
    hashes = {name: _sha(OMPHALOS_ROOT / name) for name in FILES}
    for folder in PROMPT_DIRS:
        for path in sorted((OMPHALOS_ROOT / folder).rglob("*")):
            if path.is_file():
                hashes[str(path.relative_to(OMPHALOS_ROOT))] = _sha(path)
    return hashes


def freeze(campaign: str) -> Path:
    """Record the hashes for `campaign`. Raises if it has them already:
    a campaign is frozen once."""
    path = campaign_dir(campaign) / MANIFEST
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(manifest(), stream, indent=1, sort_keys=True)
    return path


def changed(campaign: str) -> list[str]:
    """Frozen files that differ from the campaign's record, or that
    appeared or disappeared since."""
    path = campaign_dir(campaign) / MANIFEST
    if not path.exists():
        raise ValueError(
            f"{campaign} is not frozen. Run python -m ladon.v3 freeze "
            f"{campaign} before the first gate."
        )
    recorded: dict[str, str] = json.loads(path.read_text())
    now = manifest()
    return sorted(
        name
        for name in recorded.keys() | now.keys()
        if recorded.get(name) != now.get(name)
    )


def check(campaign: str) -> None:
    """Raise if a frozen file changed since the campaign was frozen."""
    moved = changed(campaign)
    if moved:
        raise ValueError(
            f"{campaign}: frozen files changed since the freeze: "
            + ", ".join(moved)
            + ". A change to what measures the candidates starts a new "
            "campaign (ladon/v3/guard.py)."
        )
