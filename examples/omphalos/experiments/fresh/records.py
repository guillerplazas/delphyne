"""
The matrix of a fresh run: one row per cell, read from the run's files.

A fresh campaign writes one folder per cell under
`experiments/campaigns/<campaign>/runs/<batch>/configs/<cell>/`, named
`<panel>__<configuration>__<problem>__draw<n>` (`experiments/fresh/
campaign.py`). This module turns those folders into the rows of
`tools/analysis/matrix.py`, which the reports and the sequence tool read.

What each column rests on:

- **solved**: the run's own verdict (`result.yaml`).
- **verified**: the independent re-check's certificate (`recheck.json`,
  written by `experiments/fresh/recheck.py`); empty if it was not run. A
  row counts as a proof only if the re-check did not reject it.
- **platform_failed**: the cell ended on an exception, without a result.
  It stays in the matrix as an unsolved row with what it cost.
- **prices**: the recorded price of each billed request, in order, from
  the cell's request cache. This is the price the stopping rule saw.
- **tariff_cost**: what the provider charged, from the usage blocks the
  ledger kept and KIT's surcharges (`model_registry.kit_gateway_cost`).
  When the gateway did not report cache writes this is the lower bound
  and `tariff_exact` in the summary says so.
- **wall_seconds**: end minus start of the cell in the run's state file.

A cell that has not finished is not a row: `cells` returns it in
`pending`, and a matrix with pending cells is incomplete. A cell that
stopped on a daily quota before its first request (`campaign.deferred`)
is pending too: it made no attempt.

No model call, no prover call.

Usage:
    python -m experiments.fresh.records <campaign> <batch> --csv out.csv
"""

import argparse
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import yaml

import tools.analysis.matrix as mx
import tools.analysis.stop_rule_replay as sr
from experiments.common import omphalos_launch as ol
from experiments.fresh.campaign import campaign_dir, deferred
from experiments.fresh.recheck import CERTIFICATE
from runtime.campaign_budget import Ledger
from runtime.model_registry import kit_gateway_cost
from tools.analysis.cell_records import _result_head  # pyright: ignore[reportPrivateUsage]

_NAME = re.compile(
    r"^(?P<panel>.+?)__(?P<configuration>.+?)__(?P<problem>.+?)"
    r"__draw(?P<draw>\d+)$"
)


@dataclass(frozen=True)
class Run:
    cells: list[mx.Cell]
    pending: list[str]
    """Cells that have neither a result nor an exception yet."""
    tariff_exact: bool
    """Every tariff cost is exact: the gateway reported cache writes, or
    the model has no cache-write surcharge."""


def _succeeded(result: Path) -> bool:
    head = _result_head(result)
    match = re.search(r"(?m)^\s*success:\s*(\S+)\s*$", head)
    return match is not None and match.group(1).lower() == "true"


def cell_name(name: str) -> tuple[str, str, str, int]:
    """Panel, configuration, problem and draw of a cell folder's name."""
    match = _NAME.match(name)
    if match is None:
        raise ValueError(f"Not a fresh cell name: {name}")
    return (
        match["panel"],
        match["configuration"],
        match["problem"],
        int(match["draw"]),
    )


def succeeded(result: Path) -> bool:
    """Whether a cell's result file reports a proof."""
    return _succeeded(result)


def _tariff(ledger: Path) -> tuple[dict[str, float], bool]:
    """Tariff cost per cell, from its settled requests, and whether every
    figure is exact. A cell with a request that cannot be priced (a model
    without a KIT rate, a usage block without token counts) gets no
    tariff cost, and the figures are then not all exact."""
    costs: dict[str, float] = defaultdict(float)
    exact = True
    unpriced: set[str] = set()
    with Ledger(ledger).connect() as db:
        rows = db.execute(
            "SELECT cell, model, created, usage FROM receipts "
            "WHERE status='settled' AND usage IS NOT NULL"
        ).fetchall()
    for cell, model, created, usage in rows:
        on = datetime.fromtimestamp(float(created), timezone.utc).date()
        try:
            cost = kit_gateway_cost(str(model), json.loads(usage), on)
        except ValueError:
            unpriced.add(cell)
            continue
        costs[cell] += cost["price"]
        exact &= bool(cost["exact"])
    priced = {c: v for c, v in costs.items() if c not in unpriced}
    return priced, exact and not unpriced


def cells(run: Path, ledger: Path | None = None) -> Run:
    """The rows of `run`. `ledger` adds the tariff cost."""
    state_file = run / "experiment.yaml"
    raw = cast(
        dict[str, Any],
        (yaml.safe_load(state_file.read_text()) if state_file.exists() else {})
        or {},
    )
    state = cast(dict[str, dict[str, Any]], raw.get("configs", {}))
    tariff, exact = _tariff(ledger) if ledger is not None else ({}, True)
    rows: list[mx.Cell] = []
    pending: list[str] = []
    waiting = deferred(run)
    for directory in sorted((run / "configs").iterdir()):
        match = _NAME.match(directory.name)
        if match is None:
            raise ValueError(f"Not a fresh cell name: {directory.name}")
        truth = ol.ground_truth(directory)
        if truth == "todo" or directory.name in waiting:
            pending.append(directory.name)
            continue
        cache = directory / "cache.yaml"
        steps = sr.steps_of_cache(cache) if cache.exists() else ()
        info = state.get(directory.name, {})
        params = cast(dict[str, Any], info.get("params", {}))
        start, end = info.get("start_time"), info.get("end_time")
        certificate = directory / CERTIFICATE
        rows.append(
            mx.Cell(
                configuration=match["configuration"],
                problem=match["problem"],
                draw=int(match["draw"]),
                solved=truth == "done"
                and _succeeded(directory / "result.yaml"),
                prices=tuple(s.price for s in steps),
                platform_failed=truth == "failed",
                verified=bool(json.loads(certificate.read_text())["passed"])
                if certificate.exists()
                else None,
                model=str(params.get("model_name", "")),
                input_tokens=sum(s.input_tokens for s in steps),
                output_tokens=sum(s.output_tokens for s in steps),
                tariff_cost=tariff.get(directory.name),
                wall_seconds=(end - start).total_seconds()
                if isinstance(start, datetime) and isinstance(end, datetime)
                else None,
            )
        )
    return Run(rows, pending, exact)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign")
    parser.add_argument("batch")
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    directory = campaign_dir(args.campaign)
    ledger = directory / "ledger.sqlite3"
    run = cells(
        directory / "runs" / args.batch, ledger if ledger.exists() else None
    )
    matrix = mx.Matrix.of(run.cells)
    mx.write_csv(matrix, args.csv)
    print(mx.render(matrix))
    unverified = sum(c.solved and c.verified is None for c in run.cells)
    if not run.tariff_exact:
        print("Tariff costs are lower bounds: cache writes were not reported.")
    if run.pending:
        print(f"INCOMPLETE: {len(run.pending)} cells have not finished.")
    if unverified:
        print(
            f"INCOMPLETE: {unverified} reported proofs have no re-check. "
            "Run python -m experiments.fresh.recheck before reading proofs."
        )
    if run.pending or unverified:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
