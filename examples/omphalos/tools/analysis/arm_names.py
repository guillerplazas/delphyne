"""
Plain names of the recorded configurations, in one place.

The audit's codes (B0, A0, O1, ...) say nothing to a reader, and a wrong
plain name bends the story: for a while the agent with automatic
completion was called "the baseline", which hid the project's clearest
gain inside the starting point. Guille fixed the reading on 2026-11-18:

- the *baseline* is the simplest agent that was run on the X partitions
  (B0: tools, proofs checked exactly as written, no playbook);
- every other configuration is the baseline plus named modifications. Its
  *parent* is the configuration it adds one thing to. New modifications
  are tested alone on the baseline and merged only afterwards; a stacked
  configuration is compared with the baseline and with its parent.

Every generated table takes its wording from here, so the names cannot
drift apart again. Definitions of the codes themselves: the independent
ACE audit, `obsolete/report/ace_independent_audit/long_report.md`.
"""

# pyright: strict

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Arm:
    code: str
    name: str
    parent: str | None
    """The configuration this one adds a single modification to."""
    adds: str
    """What it adds to its parent (for the baseline: what it is)."""


BASELINE = "B0"
COMPLETION = "A0"

ARMS: dict[str, Arm] = {
    arm.code: arm
    for arm in (
        Arm(
            "B0",
            "baseline agent",
            None,
            "Luna with skill guides and library search; a proof is checked "
            "exactly as written; no playbook",
        ),
        Arm(
            "A0",
            "agent with automatic completion",
            "B0",
            "the checker closes leftover routine goals with a fixed list "
            "of tactics, and the prompt says so",
        ),
        Arm(
            "B1",
            "baseline with an ACE book",
            "B0",
            "a playbook learned from 40 recorded baseline attempts and "
            "reviewed by an Auditor",
        ),
        Arm(
            "B2",
            "baseline with an ACE book learned from completions",
            "B0",
            "as B1, where the learner also saw checked automatic "
            "completions of the recorded attempts",
        ),
        Arm(
            "O1",
            "completion agent with the adaptive ACE book",
            "A0",
            "a playbook learned online over the 40 training problems, then "
            "frozen; no Auditor",
        ),
        Arm(
            "A2",
            "completion agent with the fixed-source book",
            "A0",
            "a playbook learned from 40 recorded attempts and reviewed by "
            "an Auditor",
        ),
        Arm(
            "S1",
            "completion agent with the Luna-authored book",
            "A0",
            "the fixed-source recipe with the solver's own model as learner",
        ),
        Arm(
            "P1",
            "completion agent with the short book",
            "A0",
            "eleven rules from eight attempts; no Auditor",
        ),
        Arm(
            "A1",
            "completion agent with an earlier book",
            "A0",
            "a book from an earlier campaign, evaluated again",
        ),
        Arm(
            "R1",
            "completion agent with the hand-corrected book",
            "A0",
            "the fixed-source book with three rules corrected by hand",
        ),
    )
}


def name(code: str) -> str:
    return ARMS[code].name


def parent(code: str) -> str | None:
    return ARMS[code].parent


def lineage(code: str) -> list[str]:
    """Codes from the baseline up to `code`."""
    chain = [code]
    while (up := ARMS[chain[0]].parent) is not None:
        chain.insert(0, up)
    return chain


def legend(codes: Iterable[str]) -> str:
    """One sentence that expands each code, in the order given."""
    return " ".join(f"{code}: {ARMS[code].name}." for code in codes)
