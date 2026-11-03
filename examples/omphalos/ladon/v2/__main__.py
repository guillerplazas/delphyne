"""Shared CLI for both harnesses. No eager benchmark or legacy imports."""
# ruff: noqa: E402 -- install the data-access guard before experiment imports

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import signal
from typing import Any

from runtime.paths import OMPHALOS_ROOT
from runtime.development_only import install

install()

from .artifacts import digest, save
from .candidates import candidate_sources, propose, retain, source_manifest
from .codex import AppServer
from .evaluation import evaluate
from .journal import Halt, Journal
from .registration import load, register
from .reassessment import audit
from .runner import exclusive, replay_cell
from .sandbox import probe, snapshot
from .recovery import recover
from .study import execute, pilot, prepare, qualify, results
from .summary import export, summarize

BASE = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"


def campaign_path(name: str) -> Path:
    path = (BASE / name).resolve()
    if not path.is_relative_to(BASE.resolve()) or path == BASE.resolve():
        raise ValueError(
            "Campaign must be below the Ladon v2 campaign directory"
        )
    return path


def main() -> None:
    def interrupted(_signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt("Campaign interrupted")

    signal.signal(signal.SIGTERM, interrupted)
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("preflight")
    p = sub.add_parser("reassess")
    p.add_argument("--write", action="store_true")
    for name in (
        "register",
        "run",
        "status",
        "report",
        "replay",
        "recover",
        "research",
        "retain",
        "prepare",
        "pilot",
        "qualify",
        "summarize",
        "diagnose-login",
        "check-login",
        "qualify-login",
        "prepare-study",
        "run-study",
        "summarize-study",
        "output-study",
        "continue-study",
        "resume-study",
        "resume-research",
        "resume-solver",
        "prepare-cycles",
        "check-cycles",
        "run-cycles",
        "summarize-cycles",
        "resume-validation",
        "repair-cycles",
        "prepare-night",
        "check-night",
        "run-night",
        "report-night",
        "repair-night",
    ):
        p = sub.add_parser(name)
        p.add_argument("campaign")
        if name == "prepare-cycles":
            p.add_argument(
                "--action-contract",
                choices=("typed-actions-2", "typed-actions-3"),
                help="Optional provider envelope version for a new registration",
            )
        if name == "resume-validation":
            p.add_argument("--cycles", required=True)
        if name in ("repair-cycles", "repair-night"):
            p.add_argument("--evidence", required=True, type=Path)
            p.add_argument("--reason", required=True)
        if name == "report-night":
            p.add_argument("--audit", action="store_true")
        if name in ("register", "prepare"):
            p.add_argument(
                "--backend",
                choices=("codex_chatgpt", "responses_api"),
                default="codex_chatgpt",
            )
        if name == "prepare":
            p.add_argument("--hints", type=int, nargs=2, default=[64, 79])
            p.add_argument(
                "--reuse-candidate",
                action="append",
                default=[],
                metavar="HINT=CAMPAIGN_PATH",
            )
        if name in ("summarize", "summarize-study"):
            p.add_argument(
                "--output",
                type=Path,
                help="Export JSON, Markdown, CSV and figures below this directory",
            )
        if name in ("pilot", "run-study"):
            p.add_argument(
                "--through",
                choices=("qualification", "research", "train", "validation"),
                default="qualification",
            )
        if name == "run":
            p.add_argument("--limit", type=int)
        if name == "register":
            p.add_argument(
                "--stage",
                choices=("qualification", "smoke", "train", "validation"),
                default="qualification",
            )
            p.add_argument("--arms", nargs="+", default=["control"])
            p.add_argument(
                "--candidate",
                action="append",
                default=[],
                metavar="ARM=FOLDER",
            )
        if name == "report":
            p.add_argument("--arm")
            p.add_argument("--write", action="store_true")
        if name == "recover":
            p.add_argument("--attempt", required=True)
            p.add_argument("--reason", required=True)
        if name in ("research", "retain"):
            p.add_argument(
                "--source", required=True, help="Registered control campaign"
            )
        if name == "research":
            p.add_argument("--hint", type=int, required=True)
            p.add_argument("--model", default="gpt-6-astra")
            p.add_argument("--effort", default="high")
        if name == "retain":
            p.add_argument("--proposal", type=Path, required=True)
    args = ap.parse_args()
    if args.command == "preflight":
        with tempfile.TemporaryDirectory(prefix="ladon-preflight-") as tmp:
            root = Path(tmp)
            snapshot(root / "source")
            isolation = probe(root / "source", root / "scratch")
        with AppServer(seconds=30) as driver:
            identity = driver.preflight("gpt-5.6-luna", "medium")
            researcher = driver.preflight("gpt-6-astra", "high")
        print(
            json.dumps(
                {
                    "isolation": isolation,
                    "login": identity,
                    "research_login": researcher,
                    "inference_calls": 0,
                },
                indent=2,
            )
        )
        return
    if args.command == "reassess":
        value = audit()
        if args.write:
            save(
                BASE
                / ("reassessment-20260921-" + digest(value)[:12] + ".json"),
                value,
            )
        print(json.dumps(value, indent=2))
        return
    folder = campaign_path(args.campaign)
    if args.command in (
        "prepare-night",
        "check-night",
        "run-night",
        "report-night",
    ):
        from . import night, night_report
        from experiments.common.omphalos_launch import (
            stream_slots,
            default_max_streams,
        )

        if args.command == "report-night":
            if args.audit:
                if not any(
                    (folder / name).exists()
                    for name in ("finished.json", "stopped.json")
                ):
                    raise Halt("Audit requires settled live execution")
                with (
                    exclusive(folder / "campaign.lock"),
                    stream_slots(
                        4,
                        default_max_streams(),
                        wait=True,
                        note="Ladon night audit",
                    ),
                ):
                    night_report.audit(folder)
            value = night_report.export(folder)
        elif args.command == "run-night":
            with (
                exclusive(folder / "campaign.lock"),
                exclusive(BASE / "login.lock"),
                stream_slots(
                    4,
                    default_max_streams(),
                    wait=True,
                    note="Ladon " + folder.name,
                ),
            ):
                value = night.run(folder)
        else:
            with exclusive(folder / "campaign.lock"):
                value = (
                    night.prepare(folder)
                    if args.command == "prepare-night"
                    else night.check(folder)
                )
        print(json.dumps(value, indent=2))
        return
    if args.command == "summarize-study":
        from .study_report import (
            summarize as study_summary,
            export as study_export,
        )

        value = study_summary(folder)
        destination = study_export(value, args.output) if args.output else None
        print(
            json.dumps(
                {
                    **value,
                    "export_directory": str(destination)
                    if destination
                    else None,
                },
                indent=2,
            )
        )
        return
    if args.command in ("repair-cycles", "repair-night"):
        from .cycle_repairs import repair

        with (
            exclusive(folder / "campaign.lock"),
            exclusive(BASE / "login.lock"),
        ):
            value = repair(folder, args.evidence, args.reason)
        print(json.dumps(value, indent=2))
        return
    if args.command == "resume-validation":
        from .validation_continuation import run as run_validation
        from experiments.common.omphalos_launch import (
            stream_slots,
            default_max_streams,
        )

        with (
            exclusive(folder / "campaign.lock"),
            exclusive(BASE / "login.lock"),
            stream_slots(
                4,
                default_max_streams(),
                wait=True,
                note="Ladon " + folder.name,
            ),
        ):
            value = run_validation(folder, campaign_path(args.cycles))
        print(json.dumps(value, indent=2))
        return
    if args.command in (
        "check-login",
        "qualify-login",
        "diagnose-login",
        "prepare-study",
        "run-study",
        "output-study",
        "continue-study",
        "resume-study",
        "resume-research",
        "resume-solver",
    ):
        from .login_diagnostics import diagnose
        from .study_runner import prepare as prepare_study, run as run_study

        with (
            exclusive(folder / "campaign.lock"),
            exclusive(BASE / "login.lock"),
        ):
            if args.command == "resume-solver":
                from .solver_resume import run as resume_solver

                value = resume_solver(folder)
            elif args.command == "resume-research":
                from .research_resume import run as resume_research

                value = resume_research(folder)
            elif args.command == "resume-study":
                from .operational_resume import run as resume_study

                value = resume_study(folder)
            elif args.command in ("output-study", "continue-study"):
                from .output_diagnostics import run as output_study

                value = output_study(
                    folder, continuation=args.command == "continue-study"
                )
            elif args.command == "check-login":
                from .readiness_smoke import run as smoke

                value = smoke(folder / "readiness-smoke")
                value = {k: v for k, v in value.items() if k != "checks"}
            elif args.command == "qualify-login":
                from .readiness_qualification import run as qualify_login

                value = qualify_login(folder)
            elif args.command == "diagnose-login":
                value = diagnose(folder / "login-diagnostics")
                value = {k: v for k, v in value.items() if k != "checks"}
            elif args.command == "prepare-study":
                value = prepare_study(folder)
            else:
                value = run_study(folder, args.through)
        print(json.dumps(value, indent=2))
        return
    if args.command in (
        "prepare-cycles",
        "check-cycles",
        "run-cycles",
        "summarize-cycles",
    ):
        from . import cycles
        from .cycle_report import export as export_cycles
        from experiments.common.omphalos_launch import (
            stream_slots,
            default_max_streams,
        )

        with (
            exclusive(folder / "campaign.lock"),
            exclusive(BASE / "login.lock"),
        ):
            if args.command == "summarize-cycles":
                value = export_cycles(folder)
            elif args.command == "prepare-cycles":
                value = cycles.prepare(
                    folder, action_contract=args.action_contract
                )
            else:
                with stream_slots(
                    4,
                    default_max_streams(),
                    wait=True,
                    note="Ladon " + folder.name,
                ):
                    value = (
                        cycles.offline(folder)
                        if args.command == "check-cycles"
                        else cycles.run(folder)
                    )
        print(json.dumps(value, indent=2))
        return
    if args.command == "summarize":
        report = summarize(folder)
        exported = export(report, args.output) if args.output else None
        print(
            json.dumps(
                {
                    **report,
                    "export_directory": str(exported) if exported else None,
                },
                indent=2,
            )
        )
        return
    if args.command in ("prepare", "pilot"):
        reused: dict[int, Path] = {}
        if args.command == "prepare":
            for entry in args.reuse_candidate:
                hint, path = entry.split("=", 1)
                if int(hint) in reused:
                    raise ValueError("Duplicate reused hint")
                reused[int(hint)] = campaign_path(path)
        with (
            exclusive(folder / "campaign.lock"),
            exclusive(BASE / "login.lock"),
        ):
            value = (
                prepare(
                    folder,
                    backend=args.backend,
                    hints=tuple(args.hints),
                    reuse_candidates=reused,
                )
                if args.command == "prepare"
                else pilot(folder, through=args.through)
            )
        print(json.dumps(value, indent=2))
        return
    if args.command in ("research", "retain"):
        origin = campaign_path(args.source)
        baseline = load(origin)
        source = origin / "snapshots/control"
        if source_manifest(source) != baseline.source_manifest:
            raise Halt("Control snapshot differs from its registration")
        with exclusive(BASE / "login.lock"):
            record = (
                propose(
                    source,
                    folder,
                    baseline,
                    args.hint,
                    model=args.model,
                    effort=args.effort,
                )
                if args.command == "research"
                else retain(
                    source, folder, json.loads(args.proposal.read_text())
                )
            )
        print(
            json.dumps(
                {
                    "candidate": str(folder),
                    "branch": record["branch"],
                    "promoted": False,
                },
                indent=2,
            )
        )
        return
    if args.command == "status":
        state = Journal(folder / "journal.sqlite3").read()
        print(
            json.dumps(
                {
                    "exists": state["exists"],
                    "expected": len(state.get("cells", [])),
                    "attempts": [
                        {k: a[k] for k in ("id", "state")}
                        for a in state.get("attempts", [])
                    ],
                    "unknown_usage": sum(
                        q["cost"] is None for q in state.get("requests", [])
                    ),
                    "recorded_cost": sum(
                        q["cost"] or 0 for q in state.get("requests", [])
                    ),
                },
                indent=2,
            )
        )
        return
    if args.command == "register":
        with exclusive(folder / "campaign.lock"):
            spec = register(
                folder,
                backend=args.backend,
                stage=args.stage,
                arms=tuple(args.arms),
                candidates=candidate_sources(args.candidate),
            )
        print(
            json.dumps(
                {
                    "identity": spec.identity,
                    "cells": len(spec.cells),
                    "backend": spec.backend,
                }
            )
        )
        return
    spec = load(folder)
    if args.command == "recover":
        with exclusive(folder / "campaign.lock"):
            print(
                json.dumps(
                    recover(folder, spec, args.attempt, args.reason), indent=2
                )
            )
        return
    if args.command == "report":
        if args.arm:
            report = evaluate(spec, results(folder), "control", args.arm)
        else:
            rows = results(folder)
            report: dict[str, Any] = {
                "protocol": spec.protocol,
                "backend": spec.backend,
                "expected": len(spec.cells),
                "recorded": len(rows),
                "complete": len(rows) == len(spec.cells)
                and all(
                    r.state in ("complete", "failed") and r.cost is not None
                    for r in rows
                ),
                "rows": [asdict(r) for r in rows],
            }
        if args.write:
            save(
                folder / ("report-" + (args.arm or "panel") + ".json"), report
            )
        print(json.dumps(report, indent=2))
        return
    with exclusive(folder / "campaign.lock"):
        state = Journal(folder / "journal.sqlite3").read()
        if args.command == "replay":
            for attempt in state["attempts"]:
                if attempt["state"] != "complete":
                    continue
                cell = next(c for c in spec.cells if c.key == attempt["cell"])
                print(
                    json.dumps(
                        replay_cell(
                            folder,
                            folder / "snapshots" / cell.arm,
                            spec,
                            attempt["id"],
                        )
                    )
                )
            return
        if args.command == "qualify":
            print(json.dumps(qualify(folder, spec), indent=2))
            return
        with exclusive(BASE / "login.lock"):
            execute(folder, spec, limit=args.limit)


if __name__ == "__main__":
    main()
