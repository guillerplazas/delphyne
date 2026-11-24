"""
Evidence pack for the experiment discussion: numbers only, no model calls.

Guille writes the proposal document himself. This exporter supplies the
tables behind `report/experiment_proposal/report.md`, all computed from
data already on disk:

- `noise_floor.{md,json}`: run-to-run noise and the power table
  (`tools/analysis/noise_floor.py`);
- `trace_facts.{md,json}`: behaviour counted in the recorded conversations
  (`tools/analysis/trace_facts.py`);
- `rule_use.{md,json}`: use of each playbook rule with and without the
  playbook (`tools/analysis/rule_use.py`);
- `family_coverage.{md,json}`: library families in training and validation
  problems (`tools/analysis/family_coverage.py`);
- `name_origin.{md,json}`: whether the names Rocq did not find are Lean
  names (`tools/analysis/name_origin.py`), from the lookups recorded in
  `name_reference.json`, which is an input here and is rebuilt only by
  that module's `--build-reference` (it needs Lean and Rocq);
- `stop_rules_A0.{md,json}` and `stop_rules_B0.{md,json}`: stop rules
  replayed on the recorded attempts of the agent with automatic completion
  and of the baseline (`tools/analysis/stop_rule_replay.py`);
- `rule_audit.csv`: the 58 rules of the frozen O1 book with their source
  problem and measured use, ready to be classified by hand (the `class`,
  `probe` and `notes` columns are deliberately empty);
- `savings.{md,json}`: every recorded configuration against the baseline,
  cost first, with playbook pay-back and stop-rule savings
  (`tools/analysis/savings.py`);
- `budget.md`: cost of each proposed experiment, as attempts times the
  measured cost per attempt, with unmeasured items marked as estimates.

`report.md` and `failure_anatomy.md` in the same directory are written by
hand and never touched here.

Names: the baseline is B0, the simplest agent run on these partitions; A0
is the baseline plus automatic completion (`tools/analysis/arm_names.py`).
Design (Guille, 2026-11-18): savings first, proofs beside them; every
modification is tested alone on the baseline, the one control, and only
then merged. M1 is the baseline's noise floor; C1 (automatic completion),
D1, D2, V1 (a playbook), H1 (history resets) and L1 (stop rules) each
modify the baseline alone; F1 is the 2x2 of playbook and completion with
one recipe; X1 merges what saved money; T1 is testX, once.

Reads trainX, validationX and adaptation-pool records only, under the
development guard. Sizes of protected pools are counts recorded in
`tools/data/ace_review_benchmark.py`; no protected list is opened.

Usage (both harnesses):
    python -m tools.reports.experiment_proposal           # write the pack
    python -m tools.reports.experiment_proposal --check   # verify it
"""

from runtime.paths import OBSOLETE_ROOT, OMPHALOS_ROOT

# pyright: strict

import argparse
import csv
import io
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, cast

from runtime.model_registry import pricing_for  # noqa: E402
import tools.analysis.audit_cells as audit_cells  # noqa: E402
import tools.analysis.family_coverage as family_coverage  # noqa: E402
import tools.analysis.name_origin as name_origin  # noqa: E402
import tools.analysis.noise_floor as noise_floor  # noqa: E402
import tools.analysis.rule_use as rule_use  # noqa: E402
import tools.analysis.savings as savings  # noqa: E402
import tools.analysis.stop_rule_replay as stop_rule_replay  # noqa: E402
import tools.analysis.trace_facts as trace_facts  # noqa: E402

OUT = OMPHALOS_ROOT / "report/experiment_proposal"
AUDIT = OBSOLETE_ROOT / "report/ace_independent_audit"
BOOK = (
    OBSOLETE_ROOT
    / "experiments/campaigns/ace_independent_audit/books"
    / "O1_adaptive_frozen.json"
)

UNEXPOSED_NON_MATHD = 88
UNEXPOSED_MATHD = 166
"""Never-exposed pool sizes frozen on 2026-09-08 by
`tools/data/ace_review_benchmark.py` (challenge problems and reserved
Mathd problems). Counts only: the manifest itself stays closed."""

PRICED_ON = date(2026, 9, 19)
"""Tariff date of the audit, used for the learner price ratio."""
RESEARCHER_PROPOSAL = 0.62
"""Normalized cost of one Astra proposal, measured in the Ladon cycles
(`docs/ladon_cycles.md`)."""
TEACHER_PER_PROBLEM = 0.55
"""Cost of one stronger-model attempt on a problem Luna fails: Terra at a
$2 allowance spent $4.380 on eight such problems
(`writing_brief_v2/report.md`, Appendix D.2)."""
TRAIN_PROBLEMS = 40
POOL_PROBLEMS = 100
"""`benchmarks/trainX.txt` and `benchmarks/adapt_pool.txt`."""


#####
##### Rule audit scaffold
#####

RULE_COLUMNS = (
    "id",
    "section",
    "source_theorem",
    "learned_at_step",
    "edited_later",
    "reflector_helpful",
    "reflector_harmful",
    "source_solved_A0_of_2",
    "source_solved_O1_of_2",
    "signature",
    "validation_attempts_with_book",
    "validation_attempts_without",
    "train_attempts_with_book",
    "train_attempts_without",
    "class",
    "probe",
    "notes",
    "text",
)


HAND_COLUMNS = ("class", "probe", "notes")


def rule_audit(use: Mapping[str, Mapping[str, Any]]) -> str:
    """`use[rule id]` is that rule's row from `rule_use.analyse`."""
    diagnosis: Any = json.loads((AUDIT / "final_diagnosis.json").read_text())
    rules = cast(
        Sequence[Mapping[str, Any]],
        diagnosis["O1_rule_provenance"]["rules"],
    )
    book: Any = json.loads(BOOK.read_text())
    ids = [str(b["id"]) for b in book["playbook"]["bullets"]]
    assert ids == [str(r["id"]) for r in rules], (
        "provenance and frozen book list different rules"
    )
    panels = noise_floor.load_panels()

    def solved(arm: str, theorem: str) -> int:
        a, b = panels[("train", arm)][theorem]
        return int(a.solved) + int(b.solved)

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(RULE_COLUMNS)
    for rule in rules:
        origin = cast(Mapping[str, Any], rule["origin"])
        theorem = str(origin["source_theorem"])
        writer.writerow(
            (
                rule["id"],
                rule["section"],
                theorem,
                origin["step"],
                len(origin["subsequent_content_changes"]),
                rule["helpful"],
                rule["harmful"],
                solved("A0", theorem),
                solved("O1", theorem),
                *(
                    use[str(rule["id"])].get(key, "")
                    for key in (
                        "signature",
                        "validation_with_book",
                        "validation_without",
                        "train_with_book",
                        "train_without",
                    )
                ),
                "",
                "",
                "",
                " ".join(str(rule["content"]).split()),
            )
        )
    return buffer.getvalue()


#####
##### Budget
#####


@dataclass(frozen=True)
class Line:
    experiment: str
    item: str
    arithmetic: str
    dollars: float
    basis: str
    """`measured` or `estimate`."""
    optional: bool = False


def _mean_costs() -> dict[tuple[str, str], float]:
    """Mean cost per attempt by (arm, category group), paid runs at the
    original allowance, trainX and validationX pooled."""
    total: dict[tuple[str, str], list[float]] = {}
    with noise_floor.CELLS.open() as f:
        for row in csv.DictReader(f):
            if (
                row["evidence"] != noise_floor.PAID
                or row["allowance"] != noise_floor.ALLOWANCE
            ):
                continue
            group = "Mathd" if row["category_group"] == "Mathd" else "other"
            for key in ((row["arm"], group), (row["arm"], row["stage"])):
                total.setdefault(key, []).append(float(row["cost"]))
    return {k: sum(v) / len(v) for k, v in total.items()}


def hard_validation_problems() -> list[str]:
    """validationX problems not solved in every recorded attempt of every
    configuration: the ones where advice could change an outcome."""
    panels = noise_floor.load_panels()
    stage = [p for (s, _), p in panels.items() if s == "validation"]
    return sorted(
        t
        for t in stage[0]
        if not all(a.solved and b.solved for a, b in (p[t] for p in stage))
    )


def budget_lines() -> list[Line]:
    mean = _mean_costs()
    panels = noise_floor.load_panels()
    extension = dict(Mathd=UNEXPOSED_MATHD, other=UNEXPOSED_NON_MATHD)

    def extension_draw(arm: str) -> float:
        return sum(n * mean[(arm, g)] for g, n in extension.items())

    luna, sol = (
        pricing_for("gpt-5.6-luna", PRICED_ON),
        pricing_for("gpt-5.6-sol", PRICED_ON),
    )
    ratio = max(
        luna.dollars_per_input_token / sol.dollars_per_input_token,
        luna.dollars_per_output_token / sol.dollars_per_output_token,
    )
    preparation: Any = json.loads(
        (AUDIT / "adaptive_frozen_results.json").read_text()
    )["preparation"]
    source = float(preparation["source"]["cost"]) / TRAIN_PROBLEMS
    learning = ratio * float(preparation["authors"]["cost"]) / TRAIN_PROBLEMS
    a0_val, a0_train = mean[("A0", "validation")], mean[("A0", "train")]
    b0_val = mean[("B0", "validation")]
    b0_train = mean[("B0", "train")]
    a0 = (a0_val + a0_train) / 2
    hard = hard_validation_problems()
    b0 = (b0_val + b0_train) / 2
    control = panels[("validation", "B0")]
    hard_cost = sum(control[t][0].cost + control[t][1].cost for t in hard) / (
        2 * len(hard)
    )
    unsolved = sum(
        not (a.solved and b.solved)
        for a, b in panels[("train", "B0")].values()
    )
    taught = round(
        unsolved * (TRAIN_PROBLEMS + POOL_PROBLEMS) / TRAIN_PROBLEMS
    )
    larger = TRAIN_PROBLEMS + POOL_PROBLEMS
    single = "4 validationX and 2 trainX draws"
    return [
        Line(
            "M1",
            "Baseline, 8 more validationX and 4 more trainX draws",
            f"320 x ${b0_val:.4f} + 160 x ${b0_train:.4f}",
            320 * b0_val + 160 * b0_train,
            "measured",
        ),
        Line(
            "C1",
            f"Automatic completion alone, {single}",
            f"160 x ${a0_val:.4f} + 80 x ${a0_train:.4f}",
            160 * a0_val + 80 * a0_train,
            "measured",
        ),
        Line(
            "F1",
            "Two Luna-written books, one learned on each agent",
            f"2 x {TRAIN_PROBLEMS} x (${source:.4f} solving + "
            f"${learning:.4f} learning)",
            2 * TRAIN_PROBLEMS * (source + learning),
            "estimate",
        ),
        Line(
            "F1",
            f"Book on the baseline and book with completion, {single} each",
            f"240 x ${b0:.4f} + 240 x ${a0:.4f}",
            240 * (b0 + a0),
            "estimate",
        ),
        Line(
            "D1",
            f"Ceiling notes on the {len(hard)} hard validationX problems, "
            "4 draws",
            f"{4 * len(hard)} attempts x ${hard_cost:.4f}",
            4 * len(hard) * hard_cost,
            "measured",
        ),
        Line(
            "D2",
            f"Baseline with the short note, {single}",
            f"240 attempts x ${b0:.4f}",
            240 * b0,
            "estimate",
        ),
        Line(
            "V1",
            f"Rebuilt book: trainX plus adaptation pool ({larger} problems)",
            f"{larger} x (${source:.4f} + ${learning:.4f})",
            larger * (source + learning),
            "estimate",
        ),
        Line(
            "V1",
            f"Teacher proofs for about {taught} failed training problems",
            f"{taught} x ${TEACHER_PER_PROBLEM:.2f}",
            taught * TEACHER_PER_PROBLEM,
            "estimate",
        ),
        Line(
            "V1",
            f"Rebuilt book on the baseline, {single}",
            f"240 attempts x ${b0:.4f}",
            240 * b0,
            "estimate",
        ),
        Line(
            "V1",
            "Three ablation books, learning and the same draws",
            f"3 x ({larger} x ${learning:.4f} + 240 x ${b0:.4f})",
            3 * (larger * learning + 240 * b0),
            "estimate",
            optional=True,
        ),
        Line(
            "H1",
            f"History resets, plain drop and drop with notes, {single} each",
            f"2 x 240 attempts x ${b0:.4f}",
            480 * b0,
            "estimate",
        ),
        Line(
            "L1",
            "20 Researcher proposals, replay scoring",
            f"20 x ${RESEARCHER_PROPOSAL:.2f}",
            20 * RESEARCHER_PROPOSAL,
            "measured",
        ),
        Line(
            "L2",
            "Six harness fixes, 2 draws on trainX and validationX",
            f"6 x 160 x ${b0:.4f}",
            6 * 160 * b0,
            "estimate",
            optional=True,
        ),
        Line(
            "X1",
            "Merge of what saved money, 4 validationX draws",
            f"160 attempts x ${a0_val:.4f}",
            160 * a0_val,
            "estimate",
        ),
        Line(
            "T1",
            "testX, 8 draws: baseline, completion alone, book alone, merge",
            f"320 x 2 x (${b0_val:.4f} + ${a0_val:.4f})",
            640 * (b0_val + a0_val),
            "estimate",
        ),
        Line(
            "T1",
            "testX, 8 draws: two further kept modifications",
            f"2 x 320 x ${b0_val:.4f}",
            640 * b0_val,
            "estimate",
            optional=True,
        ),
        Line(
            "T1",
            f"Extension: {sum(extension.values())} never-exposed problems, "
            "4 draws, baseline and two modifications",
            f"4 x (${extension_draw('B0'):.2f} + 2 x "
            f"${extension_draw('A0'):.2f})",
            4 * (extension_draw("B0") + 2 * extension_draw("A0")),
            "estimate",
            optional=True,
        ),
    ]


def budget() -> str:
    lines = budget_lines()
    rows = [
        (
            line.experiment,
            line.item + (" (optional)" if line.optional else ""),
            line.arithmetic,
            f"{line.dollars:.2f}",
            line.basis,
        )
        for line in lines
    ]
    experiments = list(dict.fromkeys(line.experiment for line in lines))
    totals = [
        (
            e,
            f"{sum(x.dollars for x in lines if x.experiment == e and not x.optional):.2f}",
            f"{sum(x.dollars for x in lines if x.experiment == e):.2f}",
        )
        for e in experiments
    ]
    totals.append(
        (
            "All",
            f"{sum(x.dollars for x in lines if not x.optional):.2f}",
            f"{sum(x.dollars for x in lines):.2f}",
        )
    )
    return "\n".join(
        [
            "# Budget of the proposed experiments",
            "",
            "Inference dollars at the audit tariff. A measured line is "
            "attempts times the recorded mean cost per attempt of that "
            "configuration (`writing_brief_v2/cells.csv`, original "
            "allowance). An estimate has no recorded run of that "
            "configuration yet. Every modification is run alone on the "
            "baseline (B0), with the same draws; F1 and X1 are the merges.",
            "",
            noise_floor.table(
                ("Experiment", "Item", "Arithmetic", "$", "Basis"), rows
            ),
            "",
            "## Totals",
            "",
            noise_floor.table(
                ("Experiment", "Without optional ($)", "With optional ($)"),
                totals,
            ),
            "",
            "D3 (family coverage) and the rule audit by hand cost nothing.",
            "",
        ]
    )


#####
##### Pack
#####


def build(workers: int) -> dict[str, str]:
    attempts = trace_facts.load(workers)
    noise = noise_floor.analyse(noise_floor.load_panels())
    stops = {
        arm: stop_rule_replay.analyse(attempts[arm]) for arm in ("A0", "B0")
    }
    saved = savings.analyse(
        noise_floor.load_panels(),
        noise["band90"],
        {arm: stops[arm] for arm in ("B0", "A0")},
        json.loads(savings.ECONOMICS.read_text()),
        {arm: attempts[arm] for arm in savings.LADDER},
        frozenset(audit_cells.inexact_panels()),
    )
    facts = trace_facts.analyse(attempts)
    use = rule_use.study(attempts)
    families = family_coverage.analyse(*family_coverage.load())
    occurrences, panel, stages = name_origin.load(workers)
    names = name_origin.analyse(
        occurrences,
        panel,
        json.loads(name_origin.REFERENCE.read_text()),
        stages,
    )

    def dump(value: Any) -> str:
        return json.dumps(value, indent=2) + "\n"

    return {
        "noise_floor.json": dump(noise),
        "noise_floor.md": noise_floor.render(noise),
        "trace_facts.json": dump(facts),
        "trace_facts.md": trace_facts.render(facts),
        "rule_use.json": dump(use),
        "rule_use.md": rule_use.render_study(use),
        "family_coverage.json": dump(families),
        "family_coverage.md": family_coverage.render(families),
        "name_origin.json": dump(names),
        "name_origin.md": name_origin.render(names),
        **{
            f"stop_rules_{arm}.{kind}": text
            for arm, result in stops.items()
            for kind, text in (
                ("json", dump(result)),
                ("md", stop_rule_replay.render(result)),
            )
        },
        "savings.json": dump(saved),
        "savings.md": savings.render(saved),
        "rule_audit.csv": rule_audit(
            {r["rule"]: r for r in use["on_completion"]["rules"]}
        ),
        "budget.md": budget(),
    }


def hand_filled(target: Path) -> bool:
    """Whether Guille has started classifying rules in the audit sheet."""
    if not target.exists():
        return False
    with target.open() as f:
        return any(
            row.get(column)
            for row in csv.DictReader(f)
            for column in HAND_COLUMNS
        )


def main() -> int:
    from runtime.development_only import install

    install()
    parser = argparse.ArgumentParser(
        description="Evidence pack for the experiment discussion."
    )
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    files = build(args.workers)
    sheet = OUT / "rule_audit.csv"
    if hand_filled(sheet):
        # Holds Guille's hand classification: never regenerated.
        del files["rule_audit.csv"]
    if args.check:
        stale = [
            name
            for name, text in files.items()
            if not (OUT / name).exists() or (OUT / name).read_text() != text
        ]
        if stale:
            print("stale: " + ", ".join(stale))
            return 1
        print(f"{len(files)} generated files are current")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text)
    print(f"wrote {len(files)} files to {OUT.relative_to(OMPHALOS_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
