"""
Is a playbook rule used more when the playbook is shown?

A rule of a playbook recommends a lemma or a tactic idiom. If the solver
writes that lemma or idiom just as often without the book, the rule
restates what the solver already does; if it never appears on validationX,
the rule had no occasion to apply; only a rule that appears more often with
the book can have changed anything. This module counts, for each rule that
names something distinctive, the attempts whose submitted proofs contain
it, with the book and without, on the same problems. A book is always
compared with its parent, the same agent without the book
(`tools/analysis/arm_names.py`).

Two books are read. The adaptive book on the agent with automatic
completion (O1 against A0), with the signatures chosen by hand below. And
the book learned from completions on the baseline (B2 against B0), with
signatures extracted automatically
(`automatic_signatures`): every name in a code span of the rule that
contains `_` or `.`. The automatic rule is coarser; applying it to O1 as
well shows how far the two methods agree.

The signatures were chosen by the coding assistant from the rule texts
(2026-11-17). Each must occur literally in its rule, which the loader
checks, so a signature cannot drift from the rule it stands for. Rules
whose advice has no distinctive string are listed without counts. A count
shows use, not benefit: whether the use changed an outcome is read from
the individual attempts.

No model call, no prover call. trainX and validationX only.

Usage:
    python -m tools.analysis.rule_use
    python -m tools.analysis.rule_use --markdown out.md --json out.json
"""

from runtime.paths import OBSOLETE_ROOT

# pyright: strict

import argparse
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import tools.analysis.arm_names as arm_names  # noqa: E402
import tools.analysis.stop_rule_replay as sr  # noqa: E402
from tools.analysis.noise_floor import table  # noqa: E402

BOOKS = OBSOLETE_ROOT / "experiments/campaigns/ace_independent_audit/books"
BOOK = BOOKS / "O1_adaptive_frozen.json"
BASELINE_BOOK = BOOKS / "B2_frozen.json"
MARGIN = 3
"""Attempts by which use must differ on validationX to count as more or
less; smaller gaps are within what two draws of one arm show."""

SIGNATURES: dict[int, tuple[str, ...]] = {
    1: ("Rpower_mult",),
    2: ("Nat.mod_mul_r",),
    3: ("Nat.mod_upper_bound",),
    4: ("Rle_0_sqr",),
    10: ("sqrt_def",),
    14: ("Zplus_mod",),
    15: ("instantiate (1 :=",),
    16: ("Add_inv",),
    17: ("Nat.add_mod",),
    18: ("nra",),
    19: ("pow_mul_r", "pow_add_r"),
    20: ("Nat.pow_inj_r",),
    26: ("Zeven_ex", "prime_divisors"),
    27: ("Zodd_mult_Zodd", "Zodd_plus_Zodd"),
    28: ("ln_mult", "ln_pow"),
    29: ("sin_plus", "sin_minus"),
    30: ("sin_gt_0",),
    33: ("Extensionality_Ensembles",),
    35: ("pow2_ge_0",),
    37: ("Nat.Div0.mod_eq",),
    41: ("Rmult_integral",),
    44: ("Nat.pow_2_r",),
    49: ("Rinv_pos", "Rmult_lt_0_compat"),
    51: ("lt_wf_ind",),
    53: ("vm_compute",),
}
"""Rule number -> strings, any of which marks the rule's advice in a
proof. Only identifiers that the rule text itself names."""


def _pattern(signatures: Sequence[str]) -> re.Pattern[str]:
    return re.compile(
        "|".join(
            (r"\b" if s[0].isalnum() else "") + re.escape(s)
            for s in signatures
        )
    )


_SPAN = re.compile(r"`([^`]+)`")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.']*")
MIN_NAME = 6


def automatic_signatures(text: str) -> tuple[str, ...]:
    """Names in the rule's code spans that contain `_` or `.`: lemma names
    and compound tactics, not single words or scope names."""
    names: dict[str, None] = {}
    for span in _SPAN.findall(text):
        for name in _NAME.findall(span):
            name = name.rstrip(".")
            if (
                len(name) >= MIN_NAME
                and ("_" in name or "." in name)
                and not name.endswith("_scope")
            ):
                names[name] = None
    return tuple(names)


def number_of(rule: Mapping[str, Any]) -> int:
    return int(str(rule["id"]).rsplit("-", 1)[1])


def automatic(
    rules: Sequence[Mapping[str, Any]],
) -> dict[int, tuple[str, ...]]:
    found = {
        number_of(r): automatic_signatures(str(r["content"])) for r in rules
    }
    return {number: names for number, names in found.items() if names}


def load_rules(
    book: Path = BOOK,
    signatures: Mapping[int, tuple[str, ...]] | None = SIGNATURES,
) -> list[Mapping[str, Any]]:
    """The book's rules; `signatures`, when given, must be named by them."""
    data: Any = json.loads(book.read_text())
    rules = cast(Sequence[Mapping[str, Any]], data["playbook"]["bullets"])
    by_number = {number_of(r): r for r in rules}
    for number, names in (signatures or {}).items():
        text = " ".join(str(by_number[number]["content"]).split())
        missing = [s for s in names if s not in text]
        assert not missing, f"rule {number} does not name {missing}"
    return list(rules)


def _uses(attempts: Sequence[sr.Attempt], pattern: re.Pattern[str]) -> int:
    return sum(
        any(pattern.search(s.proposal) for s in a.steps if s.proposal)
        for a in attempts
    )


def analyse(
    with_book: Sequence[sr.Attempt],
    without: Sequence[sr.Attempt],
    rules: Sequence[Mapping[str, Any]],
    signatures: Mapping[int, tuple[str, ...]] = SIGNATURES,
    book: Path = BOOK,
    method: str = "chosen by hand",
) -> dict[str, Any]:
    stages = ("validation", "train")
    split = {
        (name, stage): [a for a in attempts if a.stage == stage]
        for name, attempts in (("with", with_book), ("without", without))
        for stage in stages
    }
    rows: list[dict[str, Any]] = []
    for rule in rules:
        names = signatures.get(number_of(rule))
        row: dict[str, Any] = dict(rule=str(rule["id"]), signature=None)
        if names is not None:
            pattern = _pattern(names)
            counts = {
                key: _uses(attempts, pattern)
                for key, attempts in split.items()
            }
            used, base = (
                counts[("with", "validation")],
                counts[("without", "validation")],
            )
            row.update(
                signature=" / ".join(names),
                validation_with_book=used,
                validation_without=base,
                train_with_book=counts[("with", "train")],
                train_without=counts[("without", "train")],
                reading="never on validationX"
                if used == 0
                else "more with the book"
                if used - base >= MARGIN
                else "less with the book"
                if base - used >= MARGIN
                else "about as often without the book",
            )
        rows.append(row)
    readings: dict[str, int] = {}
    for row in rows:
        key = str(row.get("reading", "no distinctive signature"))
        readings[key] = readings.get(key, 0) + 1
    return dict(
        book=str(book.relative_to(OBSOLETE_ROOT)),
        with_book=with_book[0].arm,
        without=without[0].arm,
        signatures=method,
        attempts_per_cell=len(split[("with", "validation")]),
        train_attempts=len(split[("with", "train")]),
        margin=MARGIN,
        summary=readings,
        rules=rows,
    )


def render(result: Mapping[str, Any], level: str = "#") -> str:
    counted = [r for r in result["rules"] if r["signature"] is not None]
    summary = cast(Mapping[str, int], result["summary"])
    ordered = sorted(summary.items(), key=lambda kv: -kv[1])
    book, parent = str(result["with_book"]), str(result["without"])
    train = bool(result["train_attempts"])
    return "\n".join(
        [
            f"{level} Use of playbook rules: {arm_names.name(book)}",
            "",
            f"Book: `{result['book']}`. Each cell is the number of attempts "
            f"(of {result['attempts_per_cell']}) whose submitted proofs "
            f"contain the rule's signature, with the book ({book}) and "
            f"without it ({parent}: {arm_names.name(parent)}). Signatures "
            f"{result['signatures']}."
            + ("" if train else " This book was run on validationX only."),
            "",
            table(
                ("Reading on validationX", "Rules"),
                ordered,
            ),
            "",
            table(
                (
                    "Rule",
                    "Signature",
                    f"validationX {book}",
                    f"validationX {parent}",
                    *((f"trainX {book}", f"trainX {parent}") if train else ()),
                    "Reading",
                ),
                [
                    (
                        r["rule"],
                        f"`{r['signature']}`",
                        r["validation_with_book"],
                        r["validation_without"],
                        *(
                            (r["train_with_book"], r["train_without"])
                            if train
                            else ()
                        ),
                        r["reading"],
                    )
                    for r in counted
                ],
            ),
            "",
        ]
    )


def study(
    attempts: Mapping[str, Sequence[sr.Attempt]],
) -> dict[str, Any]:
    """Both books, and the automatic signatures applied to the first as a
    check of that method. `attempts` holds O1, A0, B2 and B0."""
    rules = load_rules()
    baseline_rules = load_rules(BASELINE_BOOK, signatures=None)
    cross = analyse(
        attempts["O1"],
        attempts["A0"],
        rules,
        signatures=automatic(rules),
        method="extracted automatically",
    )
    return dict(
        on_completion=analyse(attempts["O1"], attempts["A0"], rules),
        on_baseline=analyse(
            attempts["B2"],
            attempts["B0"],
            baseline_rules,
            signatures=automatic(baseline_rules),
            book=BASELINE_BOOK,
            method="extracted automatically",
        ),
        automatic_on_completion=cross["summary"],
    )


def render_study(result: Mapping[str, Any]) -> str:
    check = cast(Mapping[str, int], result["automatic_on_completion"])
    ordered = sorted(check.items(), key=lambda kv: -kv[1])
    return "\n".join(
        [
            "# Use of playbook rules with and without the playbook",
            "",
            "A book is compared with the same agent without it. A count "
            "shows use, not benefit.",
            "",
            render(result["on_completion"], level="##"),
            render(result["on_baseline"], level="##"),
            "## Check of the automatic signatures",
            "",
            "The automatic extraction applied to the first book, to compare "
            "with the hand-chosen signatures above:",
            "",
            table(
                ("Reading on validationX", "Rules"),
                ordered,
            ),
            "",
        ]
    )


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Use of playbook rules with and without the playbook."
    )
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    result = study(
        {
            arm: sr.load_attempts(arm, workers=args.workers)
            for arm in ("O1", "A0", "B2", "B0")
        }
    )
    text = json.dumps(result, indent=2) + "\n"
    if args.json:
        args.json.write_text(text)
    if args.markdown:
        args.markdown.write_text(render_study(result))
    if not args.json and not args.markdown:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
