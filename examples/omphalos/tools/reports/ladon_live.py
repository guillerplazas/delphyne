"""Read-only shared-study progress with process evidence and pending usage.

Both harnesses: python -m tools.reports.ladon_live CAMPAIGN --session TMUX
No experiment imports, protected benchmark reads, inference or state changes.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import subprocess
import time
from typing import Any

from runtime.paths import OMPHALOS_ROOT

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def processes(session: str | None, campaign: str) -> list[int]:
    """Confirm a study driver beneath the named pane; never scan other jobs."""
    if session is None:
        return []
    proc = subprocess.run(
        ["tmux", "list-panes", "-t", session, "-F", "#{pane_pid}"],
        text=True,
        capture_output=True,
        timeout=5,
    )
    if proc.returncode:
        return []
    pending = [int(p) for p in proc.stdout.split() if p.isdecimal()]
    visited: set[int] = set()
    found: list[int] = []
    commands = {
        "run-study",
        "resume-study",
        "resume-research",
        "resume-solver",
        "continue-study",
        "output-study",
        "run-cycles",
        "resume-validation",
    }
    while pending:
        pid = pending.pop()
        if pid in visited:
            continue
        visited.add(pid)
        root = Path("/proc") / str(pid)
        try:
            argv = (root / "cmdline").read_bytes().decode().split("\0")
            cwd = (root / "cwd").resolve(strict=True)
            children = (root / "task" / str(pid) / "children").read_text()
        except (OSError, UnicodeError):
            continue
        pending.extend(int(p) for p in children.split())
        if cwd == OMPHALOS_ROOT and any(
            argv[i : i + 4] == ["-m", "ladon.v2", command, campaign]
            for command in commands
            for i in range(len(argv) - 3)
        ):
            found.append(pid)
    return sorted(found)


def progress(folder: Path, *, driver_pids: list[int]) -> dict[str, Any]:
    record = read_json(folder / "study.json")
    if record.get("protocol") not in (
        "ladon-study-1",
        "ladon-study-2",
        "ladon-cycles-1",
        "ladon-validation-1",
    ):
        raise ValueError(
            "Live status requires a registered shared Ladon study"
        )
    status: dict[str, Any] = {
        "campaign": folder.name,
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "driver_pids": driver_pids,
        "process_evidence": "confirmed" if driver_pids else "not_confirmed",
        "closed_research_receipts": len(
            record.get("closed_research_receipts", [])
        ),
    }
    with sqlite3.connect(
        f"file:{folder}/allowance.sqlite3?mode=ro", uri=True
    ) as db:
        rows = db.execute(
            "SELECT role,COUNT(*),SUM(cost),SUM(receipt IS NULL),SUM(receipt IS NOT NULL AND cost IS NULL) FROM requests GROUP BY role"
        ).fetchall()
        status["usage"] = {
            role: {
                "admitted": n,
                "known_cost_lower_bound": cost or 0.0,
                "pending_receipts": pending,
                "terminal_unknown_receipts": unknown,
            }
            for role, n, cost, pending, unknown in rows
        }
        active = db.execute(
            "SELECT role,stage,COUNT(*) FROM attempts WHERE state='running' GROUP BY role,stage"
        ).fetchall()
    status["active_reservations"] = [
        dict(role=r, stage=s, count=n) for r, s, n in active
    ]
    for terminal in ("stopped", "finished"):
        if (folder / (terminal + ".json")).exists():
            status["status"] = terminal
            status[terminal] = read_json(folder / (terminal + ".json"))
            break
    else:
        status["status"] = (
            "running" if driver_pids else "execution_not_confirmed"
        )
    heartbeat = folder / "heartbeat.json"
    if heartbeat.exists():
        value = read_json(heartbeat)
        age = max(0, time.time() - value["at"])
        status["heartbeat"] = {**value, "age_seconds": age, "fresh": age <= 45}
        # A fresh durable heartbeat remains useful inside a PID namespace;
        # stale files never establish that an inference process is alive.
        if (
            status["status"] == "execution_not_confirmed"
            and age <= 45
            and value["state"] == "running"
        ):
            status["status"] = "running_heartbeat_confirmed"
        status["cooldown_seconds"] = max(
            0, value["cooldown_until"] - time.time()
        )
    cycle_summary = (
        OMPHALOS_ROOT / "report/ladon_v2" / folder.name / "summary.json"
    )
    if record.get("protocol") == "ladon-cycles-1" and cycle_summary.exists():
        summary = read_json(cycle_summary)
        status["last_report"] = {
            k: summary.get(k)
            for k in (
                "generated_utc",
                "complete_pairs",
                "complete_pairs_per_hour",
                "solver_attempts",
                "receipt_completeness",
            )
        }
    panels: list[dict[str, Any]] = []
    phases = (
        ("qualification", "train", "validation")
        if record.get("protocol") != "ladon-cycles-1"
        else (
            "qualification-w1",
            "qualification-w4",
            *(
                f"cycle-{i}/{stage}"
                for i in range(1, 4)
                for stage in ("train", "validation")
            ),
        )
    )
    for phase in phases:
        path = folder / phase / "journal.sqlite3"
        if not path.exists():
            continue
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as db:
            states = dict(
                db.execute(
                    "SELECT state,COUNT(*) FROM attempts GROUP BY state"
                ).fetchall()
            )
            proofs = db.execute(
                "SELECT COUNT(*) FROM attempts WHERE state='complete' AND json_extract(result,'$.certificate.passed')=1"
            ).fetchone()[0]
            registered = db.execute("SELECT COUNT(*) FROM cells").fetchone()[0]
            current = db.execute(
                "SELECT a.id,a.deadline,c.value FROM attempts a JOIN cells c ON c.id=a.cell WHERE a.state='running' ORDER BY a.rowid DESC LIMIT 1"
            ).fetchone()
            latest = None
            if current is not None:
                attempt, deadline, cell = current
                requests = db.execute(
                    "SELECT COUNT(*) FROM requests WHERE attempt=?", (attempt,)
                ).fetchone()[0]
                latest = {
                    **json.loads(cell),
                    "admitted_requests": requests,
                    "work_seconds_remaining": round(
                        max(0, deadline - time.time())
                    ),
                }
        panels.append(
            dict(
                stage=phase,
                registered=registered,
                states=states,
                kernel_certified_proofs=proofs,
                active_cell=latest,
            )
        )
    status["panels"] = panels
    status["cost_note"] = (
        "API-equivalent subscription usage; lower bounds exclude pending and terminal-unknown receipts. Proof counts here precede the normalized-cost scoring cutoff."
    )
    return status


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign")
    parser.add_argument(
        "--session", help="Named tmux session for process confirmation"
    )
    args = parser.parse_args()
    folder = (BASE / args.campaign).resolve()
    if folder.parent != BASE.resolve():
        raise ValueError("Expected one Ladon campaign name")
    value = progress(
        folder, driver_pids=processes(args.session, args.campaign)
    )
    print(json.dumps(value, indent=2))


if __name__ == "__main__":
    main()
