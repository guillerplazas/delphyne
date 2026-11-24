"""
Offline checks of the fresh campaign plumbing: panels, cells, ledger,
daily quota, and the matrix read back from a run's files
(`experiments/fresh/{panels,campaign,records}.py`). No model call.
"""

import hashlib
import json
import math
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import delphyne as dp
import pytest
import yaml

from experiments.fresh import (
    campaign as fc,
    e1_matrix,
    models,
    panels,
    q0_qualification,
    records,
)

Batches = dict[str, Callable[[], list[fc.Job]]]

TRAIN = panels.panel("trainX")
PROBLEM = next(iter(TRAIN))


@pytest.fixture
def campaign(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(fc, "CAMPAIGNS", tmp_path)
    for variable in (
        "OMPHALOS_CAMPAIGN_LEDGER",
        "OMPHALOS_CAMPAIGN_CELL",
        "OMPHALOS_CAMPAIGN_STAGE",
        "OMPHALOS_ADMISSION_EVENTS",
        "OMPHALOS_ESTIMATE_DOLLARS",
    ):
        monkeypatch.delenv(variable, raising=False)
    (tmp_path / "pilot").mkdir()
    return "pilot"


def _job(campaign: str, **changes: object) -> fc.Job:
    job = fc.Job(
        campaign=campaign,
        panel="trainX",
        configuration="luna",
        problem=PROBLEM,
        draw=0,
        model_name="kit:azure.gpt-5.6-luna",
    )
    return replace(job, **changes)  # type: ignore[arg-type]


#####
##### Panels
#####


def test_panels_have_the_planned_sizes_and_no_overlap() -> None:
    sizes = {name: len(panels.panel(name)) for name in panels.PANELS}
    assert sizes == dict(
        trainX=40, validationX=40, ladonX=40, fit=40, check=80, matrix=120
    )
    matrix = panels.panel("matrix")
    assert set(matrix) == set(panels.panel("fit")) | set(panels.panel("check"))
    assert not set(panels.panel("fit")) & set(panels.panel("check"))


def test_problems_know_their_category_and_upstream_split() -> None:
    problem = TRAIN[PROBLEM]
    assert problem.file.endswith(f"{PROBLEM}.v")
    assert problem.split in ("valid", "test")
    assert problem.category in (
        "imo",
        "aime",
        "amc",
        "induction",
        "algebra",
        "mathd/algebra",
        "mathd/numbertheory",
    )
    # The X partitions hold problems of the miniF2F test split too.
    assert {p.split for p in panels.panel("matrix").values()} == {
        "valid",
        "test",
    }


def test_the_closed_partition_cannot_be_named() -> None:
    assert not any("test" in name.lower() for name in panels.PANELS)
    assert not any("test" in path.lower() for path in panels.LISTS.values())
    for name in ("testX", "test", "confirmation"):
        with pytest.raises(ValueError, match="Unknown panel"):
            panels.panel(name)


#####
##### Cells
#####


def test_cell_names_and_panel_expansion(campaign: str) -> None:
    job = _job(campaign, draw=3)
    assert fc.name(job, None) == f"trainX__luna__{PROBLEM}__draw3"
    with pytest.raises(ValueError, match="Invalid cell name part"):
        fc.name(_job(campaign, configuration="a__b"), None)
    cells = fc.jobs(job, draws=2)
    assert len(cells) == 80
    assert {c.draw for c in cells} == {0, 1}
    assert len({fc.name(c, None) for c in cells}) == 80


def test_a_cell_becomes_the_fresh_solver_under_the_ledger_policy(
    campaign: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KIT_LLM_API_KEY", "not-a-key")
    args = _job(campaign).instantiate(None)
    assert args.strategy == "fresh_solver"
    assert args.policy == "fresh_solver_policy"
    assert args.args == dict(
        problem_file=TRAIN[PROBLEM].file,
        theorem_name=PROBLEM,
        assisted=False,
        playbook="",
        turn_budget=32,
    )
    assert args.budget == {dp.NUM_REQUESTS: 32.0}
    assert args.policy_args["model_name"] == "kit:azure.gpt-5.6-luna"
    assert args.policy_args["dollar_allowance"] is None
    assert str(args.policy_args["snapshots"]).endswith(
        f"pilot/transport/trainX__luna__{PROBLEM}__draw0"
    )
    paid = _job(campaign, assisted=True, dollar_allowance=0.1).instantiate(
        None
    )
    assert paid.args["assisted"] is True
    assert paid.budget == {dp.NUM_REQUESTS: 32.0, dp.DOLLAR_PRICE: 0.1}


def test_unknown_problems_and_panels_do_not_run(campaign: str) -> None:
    with pytest.raises(ValueError, match="not in panel"):
        _job(campaign, problem="no_such_theorem").instantiate(None)
    with pytest.raises(ValueError, match="Unknown panel"):
        _job(campaign, panel="testX").instantiate(None)
    with pytest.raises(ValueError, match="Invalid campaign name"):
        fc.campaign_dir("../elsewhere")


def test_a_changed_playbook_does_not_run(campaign: str) -> None:
    book = fc.campaign_dir(campaign) / "book.json"
    book.write_text(json.dumps({"text": "- rule one"}))
    sha = hashlib.sha256(book.read_bytes()).hexdigest()
    job = _job(campaign, book_file="book.json", book_sha=sha)
    assert job.instantiate(None).args["playbook"] == "- rule one"
    book.write_text(json.dumps({"text": "- rule two"}))
    with pytest.raises(ValueError, match="frozen playbook changed"):
        job.instantiate(None)


#####
##### Ledger and daily quota
#####


def test_no_launch_without_the_authorized_ledger(campaign: str) -> None:
    with pytest.raises(ValueError, match="no ledger"):
        fc.activate(campaign)
    fc.open_ledger(campaign, 5.0)
    fc.activate(campaign)
    assert fc.open_ledger(campaign, 5.0).summary()["ceiling"] == 5.0
    with pytest.raises(ValueError, match="different allocation"):
        fc.open_ledger(campaign, 50.0)
    with pytest.raises(ValueError, match="another campaign"):
        fc.experiment(campaign, "batch", [_job("elsewhere")])
    with pytest.raises(ValueError, match="Duplicate cells"):
        fc.experiment(campaign, "batch", [_job(campaign), _job(campaign)])


def test_a_rate_limited_model_stops_before_its_daily_quota(
    campaign: str,
) -> None:
    ledger = fc.open_ledger(campaign, 5.0)
    fc.activate(campaign)
    local = _job(
        campaign,
        configuration="deepseek",
        model_name="kit:kit.deepseek-v4-flash",
        daily_requests=40,
    )
    local.check_quota()
    for _ in range(9):
        key = ledger.reserve(fc.STAGE, "kit.deepseek-v4-flash", 1e-9, "cell")
        ledger.settle(key, 0.0, {})
    # 9 used + 32 a cell may need = 41 > 40.
    with pytest.raises(fc.DailyQuotaReached, match="9 requests today"):
        local.check_quota()
    with pytest.raises(fc.DailyQuotaReached):
        local.instantiate(None)
    # Another model's requests do not count, and no quota means no check.
    replace(local, model_name="kit:kit.glm-5.3-flash").check_quota()
    replace(local, daily_requests=None).check_quota()
    assert fc.requests_today(ledger.path, "kit.deepseek-v4-flash") == 9


#####
##### Reading a run back
#####


def _request(price: float, inp: int, out: int) -> dict[str, object]:
    return {
        "input": {"request": {"chat": []}},
        "output": {
            "outputs": [{"content": "```rocq\nlia.\n```", "tool_calls": []}],
            "budget": {
                "values": {
                    "price": price,
                    "input_tokens": inp,
                    "output_tokens": out,
                }
            },
        },
    }


def _write_cell(
    run: Path,
    name: str,
    *,
    success: bool | None,
    requests: list[dict[str, object]],
    verified: bool | None = None,
) -> None:
    directory = run / "configs" / name
    directory.mkdir(parents=True)
    (directory / "cache.yaml").write_text(yaml.safe_dump(requests))
    if success is None:
        (directory / "exception.txt").write_text("LLMBusyException")
    else:
        (directory / "result.yaml").write_text(
            yaml.safe_dump(
                {
                    "outcome": {
                        "result": {
                            "success": success,
                            "values": ["lia."] if success else [],
                        }
                    }
                }
            )
        )
    if verified is not None:
        (directory / "recheck.json").write_text(
            json.dumps({"passed": verified})
        )


def test_matrix_rows_come_from_the_run_files(campaign: str) -> None:
    ledger = fc.open_ledger(campaign, 5.0)
    run = fc.campaign_dir(campaign) / "runs" / "batch"
    solved = f"trainX__luna__{PROBLEM}__draw0"
    rejected = f"trainX__luna__{PROBLEM}__draw1"
    failed = f"trainX__glm__{PROBLEM}__draw0"
    unfinished = f"trainX__glm__{PROBLEM}__draw1"
    _write_cell(
        run,
        solved,
        success=True,
        requests=[_request(0.001, 1000, 50), _request(0.002, 2000, 60)],
        verified=True,
    )
    _write_cell(
        run,
        rejected,
        success=True,
        requests=[_request(0.003, 900, 40)],
        verified=False,
    )
    _write_cell(run, failed, success=None, requests=[_request(0.0, 500, 9)])
    (run / "configs" / unfinished).mkdir()
    (run / "experiment.yaml").write_text(
        yaml.safe_dump(
            {
                "configs": {
                    solved: {
                        "params": {"model_name": "kit:azure.gpt-5.6-luna"},
                        "start_time": datetime(2026, 12, 1, 10, 0, 0),
                        "end_time": datetime(2026, 12, 1, 10, 2, 30),
                    }
                }
            }
        )
    )
    key = ledger.reserve(fc.STAGE, "azure.gpt-5.6-luna", 0.01, solved)
    ledger.settle(
        key,
        0.001,
        {
            "input_tokens": 1000,
            "output_tokens": 50,
            "input_tokens_details": {
                "cached_tokens": 400,
                "cache_write_tokens": 600,
            },
        },
    )
    result = records.cells(run, ledger.path)
    assert result.pending == [unfinished] and result.tariff_exact
    by_name = {f"{c.configuration}/{c.draw}": c for c in result.cells}
    good = by_name["luna/0"]
    assert good.solved and good.verified is True and good.proved
    assert good.prices == (0.001, 0.002) and good.requests == 2
    assert (good.input_tokens, good.output_tokens) == (3000, 110)
    assert good.model == "kit:azure.gpt-5.6-luna"
    assert good.wall_seconds == 150.0
    # 400 cached at 0.022, 600 written at 0.275, 50 output at 1.32.
    assert good.tariff_cost is not None
    assert math.isclose(
        good.tariff_cost, (400 * 0.022 + 600 * 0.275 + 50 * 1.32) * 1e-6
    )
    bad = by_name["luna/1"]
    assert bad.solved and bad.verified is False and not bad.proved
    assert bad.tariff_cost is None and bad.wall_seconds is None
    crashed = by_name["glm/0"]
    assert crashed.platform_failed and not crashed.solved
    assert crashed.prices == (0.0,) and crashed.input_tokens == 500
    # A gateway that does not report cache writes gives a lower bound.
    key = ledger.reserve(fc.STAGE, "azure.gpt-5.6-luna", 0.01, rejected)
    ledger.settle(
        key,
        0.003,
        {
            "input_tokens": 900,
            "output_tokens": 40,
            "input_tokens_details": {"cached_tokens": 0},
        },
    )
    bounded = records.cells(run, ledger.path)
    assert not bounded.tariff_exact
    lower = {f"{c.configuration}/{c.draw}": c for c in bounded.cells}
    assert lower["luna/1"].tariff_cost is not None
    assert math.isclose(
        lower["luna/1"].tariff_cost, (900 * 0.22 + 40 * 1.32) * 1e-6
    )
    assert lower["glm/0"].tariff_cost is None
    # A request that cannot be priced leaves its cell without a tariff
    # cost instead of a wrong one.
    key = ledger.reserve(fc.STAGE, "unregistered-model", 0.01, failed)
    ledger.settle(key, 0.0, {"input_tokens": 5, "output_tokens": 1})
    unpriced = {
        f"{c.configuration}/{c.draw}": c
        for c in records.cells(run, ledger.path).cells
    }
    assert unpriced["glm/0"].tariff_cost is None
    assert unpriced["luna/0"].tariff_cost is not None


def test_a_folder_that_is_not_a_cell_is_refused(campaign: str) -> None:
    run = fc.campaign_dir(campaign) / "runs" / "batch"
    (run / "configs" / "stray").mkdir(parents=True)
    with pytest.raises(ValueError, match="Not a fresh cell name"):
        records.cells(run)


#####
##### The candidate models and the two registered campaigns
#####


def test_the_model_table_is_one_row_per_model() -> None:
    rows = models.CANDIDATES
    assert len({r.configuration for r in rows}) == len(rows) == 8
    assert len({r.model_name for r in rows}) == len(rows)
    assert all(r.model_name.startswith("kit:") for r in rows)
    reference = models.candidate(models.REFERENCE)
    assert reference.model_name == "kit:azure.gpt-5.6-luna"
    assert reference.effort == "medium" and not reference.efforts
    assert [r.configuration for r in rows if r.draws != 4] == ["terra"]
    assert models.candidate("terra").draws == 2
    with pytest.raises(ValueError, match="Unknown candidate"):
        models.candidate("no-such-model")


def test_rate_limited_models_carry_their_limits() -> None:
    limited = models.candidate("glm-flash").job("c", "trainX")
    assert limited.parallel_tool_calls is False
    assert limited.max_tool_calls == models.LOCAL_TOOL_CALLS
    assert limited.daily_requests == models.LOCAL_DAILY_REQUESTS
    plain = models.candidate(models.REFERENCE).job("c", "trainX")
    assert plain.parallel_tool_calls is None
    assert plain.max_tool_calls is None and plain.daily_requests is None
    assert plain.dollar_allowance is None and not plain.assisted


def test_the_qualification_cells_are_the_registered_ones() -> None:
    first = list(TRAIN)[:20]
    platform = q0_qualification.platform()
    assert len(platform) == 8 * 5
    assert {c.problem for c in platform} == set(first[:5])
    assert {c.draw for c in platform} == {0}
    effort = q0_qualification.effort()
    assert len(effort) == 3 * 2 * 20
    assert {c.problem for c in effort} == set(first)
    assert {c.configuration for c in effort} == {
        f"{model}-{level}"
        for model in ("gpt-5-nano", "gpt-6-luna", "terra")
        for level in ("low", "medium")
    }
    assert all(
        c.configuration.endswith(f"-{c.reasoning_effort}") for c in effort
    )
    for cells in (platform, effort):
        assert {c.panel for c in cells} == {"trainX"}
        assert {c.campaign for c in cells} == {q0_qualification.CAMPAIGN}
        assert len({fc.name(c, None) for c in cells}) == len(cells)


def test_the_matrix_cells_are_the_registered_ones() -> None:
    problems = list(panels.panel("matrix"))
    main, late = e1_matrix.main(), e1_matrix.late()
    assert len(main) == 6 * 480 + 240 + 240
    assert len(late) == 240
    assert {(c.configuration, c.draw) for c in late} == {
        (models.REFERENCE, 2),
        (models.REFERENCE, 3),
    }
    cells = main + late
    assert len({fc.name(c, None) for c in cells}) == len(cells) == 3600
    for row in models.CANDIDATES:
        mine = [c for c in cells if c.configuration == row.configuration]
        assert len(mine) == 120 * row.draws
        assert {c.draw for c in mine} == set(range(row.draws))
        assert {c.problem for c in mine} == set(problems)
        assert {c.reasoning_effort for c in mine} == {row.effort}
    # The models alternate: no model runs in a block of its own.
    assert len({c.configuration for c in main[:8]}) == 8
    assert {c.problem for c in main[:8]} == {problems[0]}
    assert {c.panel for c in cells} == {"matrix"}


def test_no_cell_of_either_campaign_names_the_closed_partition() -> None:
    cells = (
        q0_qualification.platform()
        + q0_qualification.effort()
        + e1_matrix.main()
        + e1_matrix.late()
    )
    known = set(panels.panel("matrix"))
    assert {c.problem for c in cells} <= known
    assert {c.panel for c in cells} <= {"trainX", "matrix"}


def test_a_batch_does_not_launch_without_prices_or_a_ledger(
    campaign: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    batches: Batches = {"main": lambda: fc.jobs(_job(campaign), draws=1)}
    unknown: Batches = {
        "main": lambda: [_job(campaign, model_name="kit:azure.unchecked")]
    }

    def cli(*words: str, of: Batches = batches) -> None:
        monkeypatch.setattr("sys.argv", ["script", *words])
        fc.run_cli(campaign, of)

    cli("cells")
    assert "main: 40 cells" in capsys.readouterr().out
    cli("cells", of=unknown)
    assert "Not launchable yet" in capsys.readouterr().out
    with pytest.raises(ValueError, match="No hand-checked price"):
        cli("main", "status", of=unknown)
    with pytest.raises(ValueError, match="no ledger"):
        cli("main", "status")
    with pytest.raises(SystemExit):
        cli("no-such-batch", "status")
    with pytest.raises(SystemExit):
        cli()
    cli("open", "8")
    assert "ceiling $8.00" in capsys.readouterr().out
    assert (fc.campaign_dir(campaign) / "ledger.sqlite3").exists()


def test_the_registered_models_without_a_price_are_named() -> None:
    names = [r.model_name for r in models.CANDIDATES]
    priced = {"azure.gpt-5.6-luna", "kit.glm-5.3-flash"}
    missing = fc.unpriced(names)
    assert not {f"kit:{m}" for m in priced} & set(missing)
    assert fc.unpriced(["gpt-5.6-luna"]) == ["gpt-5.6-luna"]
