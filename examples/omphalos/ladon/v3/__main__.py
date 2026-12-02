"""
Command line of Ladon v3. Every command reads files; none calls a model
or the prover, and none launches a run. Runs are launched by the
campaign scripts (`experiments/fresh/l0_calibration.py`, `l1_search.py`,
`l1_independent.py`), each after Guille's authorization.

    python -m ladon.v3 freeze <campaign>
        Record the hashes of everything that measures (ladon/v3/guard.py).
        Once per campaign, before its first gate.

    python -m ladon.v3 calibrate <model> <panel> [--looks 2,4,8]
        Run the judge on the baseline against itself and keep the bands
        (ladon/v3/calibrate.py). Needs the baseline's records.

    python -m ladon.v3 positive <model>
        The positive control: the baseline stopped at 16 requests, by
        replay of the records and live. The two must agree.

    python -m ladon.v3 drift <model>
        The baseline's late draws against its first ones.

    python -m ladon.v3 trace <campaign> <batch> <cell>
        One attempt, request by request, for the planner. Refuses every
        panel but fit_design.

    python -m ladon.v3 gate <candidate> --model <model>
        Gate G0: guard, twin run, firing count, and for a variant that
        only cuts attempts the exact replay on fit_design.

    python -m ladon.v3 replay <candidate> --model <model>
        The screen (G1) of a variant that only cuts attempts: the exact
        replay on the baseline's fit_screen records. No run.

    python -m ladon.v3 register <step> <model> <candidate> [--against <part>]
        Register a live comparison (G1, I1, I2, I3) before its launch.

    python -m ladon.v3 verdict <campaign> <comparison> --look <n> [--family]
        The judge's reading of a registered comparison at look n.
        --family reads every comparison of the same step and model at
        that look and applies Holm.

    python -m ladon.v3 curve
    python -m ladon.v3 kept [--write]
"""

# pyright: strict

import argparse
from collections.abc import Sequence
from dataclasses import replace

import tools.analysis.stop_rule_replay as sr
from experiments.fresh import models, panels as fresh_panels, programs
from experiments.fresh.campaign import campaign_dir
from ladon.v3 import (
    attempts as at,
    calibrate,
    gate,
    guard,
    kept,
    log,
    registry,
    verdict as vd,
)

RECORDS = ("baseline", "check")
"""Batches of `l0_calibration` that hold the baseline's records: the Fit
halves with the positive control, and the check panel."""
LATE = "late"
"""Its batch of late draws, for the drift reading."""
POSITIVE_REQUESTS = 16


def _looks(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split(","))


def _records(model: str, panel: str) -> tuple[list[at.Attempt], list[str]]:
    """The baseline's recorded attempts of `model` on `panel`."""
    batch = _baseline()
    problems = list(fresh_panels.panel(panel))
    return (
        [
            a
            for a in batch.attempts
            if a.configuration == model and a.panel == panel
        ],
        problems,
    )


def _baseline() -> at.Batch:
    """The batches of `l0_calibration` that hold baseline records, read
    as one. Raises when a cell is pending or a proof has no re-check."""
    runs = campaign_dir(calibrate.CAMPAIGN) / "runs"
    found = [
        at.read_run(runs / name) for name in RECORDS if (runs / name).is_dir()
    ]
    if not found:
        raise SystemExit(
            f"No baseline records yet: {calibrate.CAMPAIGN} has not run."
        )
    batch = at.merged(found)
    if not batch.readable:
        raise SystemExit(
            f"The baseline's records are not readable: {len(batch.pending)} "
            f"cells pending, {len(batch.unchecked)} proofs without a "
            "re-check (python -m experiments.fresh.recheck)."
        )
    return batch


def _calibrate(args: argparse.Namespace) -> None:
    guard.check(calibrate.CAMPAIGN)
    records, problems = _records(args.model, args.panel)
    calibration = calibrate.calibrate(
        records,
        args.model,
        args.panel,
        args.model,
        problems,
        _looks(args.looks),
        args.min_saving,
    )
    print(calibrate.render(calibration))
    print(f"\nKept in {calibrate.save(calibration)}")
    if calibrate.sound(calibration):
        raise SystemExit(1)


def _positive(args: argparse.Namespace) -> None:
    """Replay against live for the baseline stopped at 16 requests. The
    live arm is the configuration `<model>.cap16` of the baseline batch,
    whose prompt still announces 32 turns."""
    guard.check(calibrate.CAMPAIGN)
    panel = "fit_design"
    records, problems = _records(args.model, panel)
    batch = _baseline()
    live_name = f"{args.model}.cap{POSITIVE_REQUESTS}"
    live = [a for a in batch.attempts if a.configuration == live_name]
    draws = 1 + max((a.draw for a in live), default=-1)
    if draws < 1:
        raise SystemExit(f"No live attempts of {live_name}")
    control = [a for a in records if a.draw < draws]
    registration, replayed = gate.replay(
        f"cap{POSITIVE_REQUESTS}",
        sr.request_cap(POSITIVE_REQUESTS).stop,
        control,
        args.model,
        panel,
        problems,
        min_saving=registry.MIN_SAVING,
        tolerated_loss=1.0,
    )
    measured = vd.read(
        replace(registration, name="positive-live", treatment=live_name),
        [*control, *live],
        problems,
        draws,
    )
    print(vd.render(registration, replayed), "\n")
    print(vd.render(replace(registration, treatment=live_name), measured))
    low, high = measured.interval
    agree = low <= replayed.relative <= high
    print(
        f"\nReplay {replayed.relative:+.1%}; live {measured.relative:+.1%} "
        f"({low:+.1%} to {high:+.1%}). "
        + (
            "They agree: the replay predicts a live stop."
            if agree
            else "They DISAGREE: find out why before any candidate is judged."
        )
    )
    if not agree:
        raise SystemExit(1)


def _drift(args: argparse.Namespace) -> None:
    """The baseline's late draws against its first draws. Nothing
    changed between them but the days, so anything other than noise is
    drift at the provider, and runs of different weeks must not be
    pooled."""
    guard.check(calibrate.CAMPAIGN)
    panel = "fit_design"
    records, problems = _records(args.model, panel)
    late = at.read(calibrate.CAMPAIGN, LATE)
    name = f"{args.model}.late"
    drawn = [a for a in late.attempts if a.configuration == name]
    draws = 1 + max((a.draw for a in drawn), default=-1)
    if draws < 1 or not late.readable:
        raise SystemExit("The late draws are missing or not readable")
    band = calibrate.load(args.model, panel).look(draws).proof_band
    registration = vd.Registration(
        name="drift",
        panel=panel,
        control=args.model,
        treatment=name,
        looks=(draws,),
        min_saving=registry.MIN_SAVING,
        bands=(band,),
    )
    reading = vd.read(
        registration,
        [*(a for a in records if a.draw < draws), *drawn],
        problems,
        draws,
    )
    print(vd.render(registration, reading))
    if reading.outcome in ("supported", "harmful"):
        print("\nDRIFT: the unchanged baseline moved between the two dates.")
        raise SystemExit(1)
    print("\nNo drift shown beyond the noise.")


def _trace(args: argparse.Namespace) -> None:
    attempt = at.trace(args.campaign, args.batch, args.cell)
    print(
        f"{attempt.cell}: {len(attempt.steps)} requests, "
        f"{'proof' if attempt.proof else 'no proof'}, "
        f"${attempt.cost():.4f} at the reference tariff"
    )
    for number, (step, request) in enumerate(
        zip(attempt.steps, attempt.requests), 1
    ):
        print(
            f"\n[{number}] {request.input_tokens} in, "
            f"{request.output_tokens} out, ${request.price():.5f}; "
            f"verdict {step.verdict}; {step.tool_calls} tool call(s)"
        )
        if step.proposal:
            print(step.proposal)
        if step.view is not None:
            print(f"  rejected: {step.view}")


def _gate(args: argparse.Namespace) -> None:
    records, problems = _records(args.model, "fit_design")
    report = gate.g0(
        registry.SEARCH,
        args.candidate,
        records,
        args.model,
        "fit_design",
        problems,
        min_saving=args.min_saving,
    )
    print(gate.render(report))
    if not report.passed:
        log.append(
            log.gate_line(
                args.candidate, args.model, False, " ".join(report.problems)
            )
        )
        raise SystemExit(1)
    if report.replay is not None and report.registration is not None:
        log.append(
            log.line(
                args.candidate,
                "G0",
                args.model,
                report.registration,
                report.replay,
                "exact replay, fit_design",
            )
        )
    else:
        log.append(
            log.gate_line(
                args.candidate,
                args.model,
                True,
                f"fires in {report.firing.fired} of "
                f"{report.firing.attempts} attempts",
            )
        )


def _replay(args: argparse.Namespace) -> None:
    guard.check(registry.SEARCH)
    program = programs.resolve(args.candidate)
    if program.stop is None:
        raise SystemExit(
            f"{args.candidate} changes the conversation: its screen is a "
            "live comparison (register G1)."
        )
    records, problems = _records(args.model, "fit_screen")
    registration, reading = gate.replay(
        args.candidate,
        program.stop,
        records,
        args.model,
        "fit_screen",
        problems,
        min_saving=args.min_saving,
    )
    registration = replace(registration, name=f"g1-{args.candidate}-replay")
    print(vd.render(registration, reading))
    log.append(
        log.line(
            args.candidate,
            "G1",
            args.model,
            registration,
            reading,
            "exact replay, fit_screen",
        )
    )


def _register(args: argparse.Namespace) -> None:
    item = registry.entry(
        args.step,
        args.model,
        args.candidate,
        control_program=args.against,
        looks=_looks(args.looks),
        min_saving=args.min_saving,
    )
    guard.check(item.campaign)
    if not any(
        e.candidate == args.candidate and e.step == "G0" for e in log.read()
    ):
        print(
            "Note: the log has no G0 line for this candidate. Run "
            "python -m ladon.v3 gate first."
        )
    path = registry.save(item)
    reg = item.registration
    calibration = calibrate.load(args.model, reg.panel)
    print(f"Registered {reg.name} in {path}")
    for look, draws in enumerate(reg.looks):
        print(
            f"  look {look + 1}: {draws} draws per arm, batch "
            f"{item.batch(look)}, {len(item.cells(look))} new cells; "
            f"detects a cost difference of "
            f"{calibration.look(draws).detectable:.1%}, proof band "
            f"±{reg.bands[look] * 100:.1f} points"
        )
    print(
        f"Smallest saving of interest: {reg.min_saving:.0%}. Level of "
        f"each look: {reg.level:.3f}."
    )


def _read(item: registry.Entry, look: int) -> vd.Reading:
    batches = [at.read(item.campaign, item.batch(i)) for i in range(look + 1)]
    merged = at.merged(batches)
    reg = item.registration
    return vd.read(
        reg,
        merged.attempts,
        list(fresh_panels.panel(reg.panel)),
        reg.looks[look],
        unchecked=[*merged.unchecked, *merged.pending],
    )


def _verdict(args: argparse.Namespace) -> None:
    guard.check(args.campaign)
    item = registry.load(args.campaign, args.comparison)
    look = args.look - 1
    members: Sequence[registry.Entry] = (
        [
            other
            for other in registry.entries(args.campaign)
            if (other.step, other.model, other.control_program)
            == (item.step, item.model, item.control_program)
        ]
        if args.family
        else [item]
    )
    readings = {m.registration.name: _read(m, look) for m in members}
    if args.family:
        readings = vd.family(readings)
        print(
            f"Family: {len(members)} comparisons at {item.step} on "
            f"{item.model}; `supported` needs the Holm-adjusted test.\n"
        )
    for member in members:
        reading = readings[member.registration.name]
        print(vd.render(member.registration, reading), "\n")
        if reading.outcome != "unreadable":
            log.append(
                log.line(
                    member.program,
                    member.step,
                    member.model,
                    member.registration,
                    reading,
                    f"against {member.control_program}"
                    if member.control_program
                    else "",
                )
            )


def _freeze(args: argparse.Namespace) -> None:
    print(f"Frozen: {guard.freeze(args.campaign)}")


def _curve(args: argparse.Namespace) -> None:
    print(log.curve(log.read()))


def _kept(args: argparse.Namespace) -> None:
    if args.write:
        kept.write()
    print(kept.render())


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m ladon.v3",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    commands = parser.add_subparsers(dest="command", required=True)

    def saving(p: argparse.ArgumentParser) -> None:
        p.add_argument("--min-saving", type=float, default=registry.MIN_SAVING)

    p = commands.add_parser("freeze")
    p.add_argument("campaign")
    p.set_defaults(run=_freeze)

    p = commands.add_parser("calibrate")
    p.add_argument(
        "model", choices=[c.configuration for c in models.CANDIDATES]
    )
    p.add_argument("panel", choices=["fit_design", "fit_screen", "check"])
    p.add_argument("--looks", default=",".join(map(str, registry.LOOKS)))
    saving(p)
    p.set_defaults(run=_calibrate)

    p = commands.add_parser("positive")
    p.add_argument("model")
    p.set_defaults(run=_positive)

    p = commands.add_parser("drift")
    p.add_argument("model")
    p.set_defaults(run=_drift)

    p = commands.add_parser("trace")
    p.add_argument("campaign")
    p.add_argument("batch")
    p.add_argument("cell")
    p.set_defaults(run=_trace)

    for name, run in (("gate", _gate), ("replay", _replay)):
        p = commands.add_parser(name)
        p.add_argument("candidate")
        p.add_argument("--model", required=True)
        saving(p)
        p.set_defaults(run=run)

    p = commands.add_parser("register")
    p.add_argument("step", choices=list(registry.PLACE))
    p.add_argument("model")
    p.add_argument("candidate")
    p.add_argument("--against", default="")
    p.add_argument("--looks", default=",".join(map(str, registry.LOOKS)))
    saving(p)
    p.set_defaults(run=_register)

    p = commands.add_parser("verdict")
    p.add_argument("campaign", choices=[registry.SEARCH, registry.INDEPENDENT])
    p.add_argument("comparison")
    p.add_argument("--look", type=int, required=True)
    p.add_argument("--family", action="store_true")
    p.set_defaults(run=_verdict)

    p = commands.add_parser("curve")
    p.set_defaults(run=_curve)

    p = commands.add_parser("kept")
    p.add_argument("--write", action="store_true")
    p.set_defaults(run=_kept)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
