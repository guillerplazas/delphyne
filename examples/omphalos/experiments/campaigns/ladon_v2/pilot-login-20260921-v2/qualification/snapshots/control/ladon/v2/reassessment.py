"""Read-only lineage audit. Historical verdicts are never relabelled."""

from pathlib import Path
import re
from typing import Any

import yaml

from runtime.paths import OMPHALOS_ROOT

DISPOSITIONS: dict[int, tuple[int, str, str]] = {
    64: (
        64,
        "correctness_first",
        "Unknown goal queries must not fabricate closers. Reassess optimization only against the repaired baseline.",
    ),
    77: (
        64,
        "mechanism_review",
        "Saved state-threading patch is not generally probe-equivalent for shared evars. Test dependencies, tactic calls and controlled Rocq time.",
    ),
    17: (
        78,
        "retain_screen_evidence",
        "Four lost screen solves argue against that candidate; they do not prove a universal skill benefit. Audit before another ablation.",
    ),
    19: (
        72,
        "prototype_required",
        "No candidate artifact was produced; this was not an experimental rejection.",
    ),
    16: (
        115,
        "applicability_review",
        "Original panel did not adequately exercise the proposed mechanism. Preserve the merged successor.",
    ),
    58: (
        58,
        "applicability_review",
        "Refresh the affected-case census on permitted training data before inference.",
    ),
    69: (
        58,
        "merged",
        "Duplicate baseline refresh request; do not reopen separately.",
    ),
    68: (
        109,
        "merged",
        "Character truncation is distinct from probing limits.",
    ),
    44: (
        83,
        "offline_refresh",
        "Admission thresholds depend on backend and baseline; refresh offline.",
    ),
    80: (
        80,
        "offline_refresh",
        "Verify and promote prompt-tax analysis; token savings do not establish preserved solves.",
    ),
    84: (80, "merged", "Duplicate prompt-tax tooling request."),
    73: (81, "pipeline_repair", "Missing artifacts are not measured nulls."),
    81: (
        81,
        "pipeline_repair",
        "Status must be read-only and incompatible expected panels must fail closed.",
    ),
    74: (
        87,
        "partly_implemented",
        "flush=True exists; meaningful bridge-parity case selection still needs review.",
    ),
    70: (
        111,
        "merged",
        "Do not regenerate protected partitions to rescue a mechanism.",
    ),
    1: (
        14,
        "merged",
        "Assisted verification and toolset attribution require a matched control.",
    ),
    18: (
        111,
        "superseded",
        "A broad mixed/exposed sweep is not a clean generalization test.",
    ),
}


def entries(path: Path) -> dict[int, dict[str, Any]]:
    text = path.read_text()
    matches = list(re.finditer(r"^(\d+)\.\s+\*\*", text, re.M))
    result: dict[int, dict[str, Any]] = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[match.start() : end].split("\n## ")[0].strip()
        ident = int(match[1])
        if ident in result:
            raise ValueError("Duplicate hint ID in " + str(path))
        result[ident] = {
            "line": text[: match.start()].count("\n") + 1,
            "title": block.split("**", 2)[1],
            "text": block,
        }
    return result


def audit(root: Path = OMPHALOS_ROOT) -> dict[str, Any]:
    active = entries(root / "HINTS.md")
    closed = entries(root / "docs/CLOSED_HINTS.md")
    if set(active) & set(closed):
        raise ValueError("An ID exists in both active and closed hints")
    historical: dict[int, list[dict[str, Any]]] = {}
    human: dict[int, list[dict[str, Any]]] = {}
    for path in sorted((root / "ladon/nights").glob("*/night.yaml")):
        data = yaml.safe_load(path.read_text())
        if data.get("dry"):
            continue
        if data.get("state") not in ("done", "halted"):
            raise ValueError("A legacy night may be in flight")
        for row in data.get("hints", {}).values():
            historical.setdefault(int(row["n"]), []).append(
                {
                    "night": path.parent.name,
                    **{
                        k: row.get(k)
                        for k in (
                            "state",
                            "outcome",
                            "rule",
                            "reason",
                            "patch",
                            "notes",
                        )
                    },
                }
            )
        for row in data.get("human", []):
            human.setdefault(int(row["hint"]), []).append(
                {"night": path.parent.name, "reason": row["why"]}
            )
    rows: list[dict[str, Any]] = []
    for ident in sorted(set(historical) | set(human) | set(DISPOSITIONS)):
        successor, disposition, reason = DISPOSITIONS.get(
            ident,
            (
                ident,
                "blocker_review",
                "Verify the current blocker; HUMAN or skipped is not a failed experiment.",
            ),
        )
        entry = active.get(ident, closed.get(ident))
        rows.append(
            {
                "hint": ident,
                "location": "active"
                if ident in active
                else "closed"
                if ident in closed
                else "missing",
                "successor": successor,
                "successor_active": successor in active,
                "title": entry["title"] if entry else None,
                "historical": historical.get(ident, []),
                "human": human.get(ident, []),
                "disposition": disposition,
                "reason": reason,
                "fresh_run_authorized_by_status": False,
            }
        )
    return {
        "version": 1,
        "historical_verdicts_preserved": True,
        "fresh_inference": 0,
        "rows": rows,
    }
