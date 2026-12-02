"""
Offline checks of the fresh campaign plumbing: panels, cells, ledger,
daily quota, and the matrix read back from a run's files
(`experiments/fresh/{panels,campaign,records}.py`). No model call.
"""

import hashlib
import json
import math
import os
import subprocess
import sys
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
        trainX=40,
        validationX=40,
        ladonX=40,
        fit=40,
        fit_design=100,
        fit_screen=100,
        check=80,
        matrix=120,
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
        _job(campaign, problem="no_such_theorem").arguments()
    with pytest.raises(ValueError, match="Unknown panel"):
        _job(campaign, panel="testX").arguments()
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
        job.arguments()


def test_a_cell_that_cannot_be_set_up_is_refused_inside_the_run(
    campaign: str,
) -> None:
    """The launcher asks for a cell's arguments outside the block that
    records a run's exception, so `instantiate` must not raise: it hands
    the error to a policy that raises it inside the run."""
    from experiments.fresh import refusal

    args = _job(campaign, problem="no_such_theorem").instantiate(None)
    assert (args.strategy, args.policy) == ("no_attempt", "refuse")
    reason = str(args.policy_args["reason"])
    assert "ValueError" in reason and "not in panel" in reason
    with pytest.raises(refusal.CellRefused, match="not in panel"):
        refusal.refuse(reason)
    # The launcher finds both names in the campaign's context.
    assert "experiments.fresh.refusal" in fc.context().modules
    assert _job(campaign).instantiate(None).strategy == "fresh_solver"


QUOTA_LAUNCH = """
import sys
from dataclasses import replace
from pathlib import Path

import experiments.common.omphalos_launch as ol
from experiments.fresh import campaign as fc, models, panels

root = Path(sys.argv[1])
fc.CAMPAIGNS = root
ol.LOG_DIR = root / "logs"
fc.open_ledger("c", 1.0)
fc.activate("c")
template = replace(
    models.candidate("glm-flash").job("c", "trainX"), daily_requests=1
)
cells = [
    replace(template, problem=p) for p in list(panels.panel("trainX"))[:3]
]
run = root / "c" / "runs" / "b"
launcher = ol.OmphalosExperiment(
    config_class=fc.Job,
    configs=cells,
    context=fc.context(),
    output_dir=str(run),
    config_naming=fc.name,
    attempts=1,
    needs_rocq=False,
)
launcher.load()
launcher.resume(max_workers=2, log_progress=False)
print("deferred", len(fc.deferred(run)))
"""


def test_a_launch_ends_when_the_daily_quota_stops_its_cells(
    tmp_path: Path,
) -> None:
    """A real launch, with its pool of workers, whose cells all stop on
    the daily quota: it ends, and every cell is deferred. On 2026-11-26
    the first real quota stop escaped the worker and the launch waited
    for two hours, until it was interrupted by hand. No model is called:
    the quota stops each cell before its first request."""
    done = subprocess.run(
        [sys.executable, "-c", QUOTA_LAUNCH, str(tmp_path)],
        cwd=fc.ROOT,
        env={
            **os.environ,
            "PYTHONPATH": str(fc.ROOT),
            "OMPHALOS_SLOT_DIR": str(tmp_path / "slots"),
        },
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    assert "deferred 3" in done.stdout


def test_a_server_error_is_busy_only_where_nothing_is_charged() -> None:
    """KIT's gateway answers HTTP 500 now and then. For a model without
    a price the request is sent again like a timeout; for a paid model
    it is not, because the first request may have run and been charged.
    """
    import httpx
    import openai

    from runtime.campaign_budget import busy

    request = httpx.Request("POST", "https://example.invalid/responses")

    def status(code: int) -> httpx.Response:
        return httpx.Response(code, request=request)

    server = openai.InternalServerError("x", response=status(500), body=None)
    limit = openai.RateLimitError("x", response=status(429), body=None)
    refused = openai.BadRequestError("x", response=status(400), body=None)
    assert busy(server, free=True) and not busy(server, free=False)
    for free in (True, False):
        assert busy(limit, free=free)
        assert busy(openai.APITimeoutError(request), free=free)
        assert not busy(refused, free=free)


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
        local.arguments()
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
    assert limited.busy_retries == models.LOCAL_BUSY_RETRIES
    plain = models.candidate(models.REFERENCE).job("c", "trainX")
    assert plain.parallel_tool_calls is None
    assert plain.max_tool_calls is None and plain.daily_requests is None
    assert plain.dollar_allowance is None and not plain.assisted
    # A paid request that timed out may have been charged: no repeat.
    assert plain.busy_retries == 0
    # Mistral is hosted at KIT without a stated rate limit: it repeats a
    # busy request but carries no quota.
    mistral = models.candidate("mistral-small").job("c", "trainX")
    assert mistral.busy_retries == models.LOCAL_BUSY_RETRIES
    assert mistral.daily_requests is None and mistral.program == ""


def test_the_three_free_models_can_be_launched() -> None:
    free = [r.model_name for r in models.CANDIDATES if r.hosted_at_kit]
    assert len(free) == 3
    assert fc.unpriced(free) == []


def test_a_free_request_reserves_nothing_and_never_stops_the_campaign(
    campaign: str,
) -> None:
    """The three models hosted at KIT cost nothing. Before 2026-11-25 a
    zero price made the ledger refuse their first request, and one
    timeout stopped every later request of the campaign."""
    ledger = fc.open_ledger(campaign, 5.0)
    with pytest.raises(ValueError, match="must be positive"):
        ledger.reserve(fc.STAGE, "kit.glm-5.3-flash", 0.0, "cell")
    with pytest.raises(ValueError, match="reserves nothing"):
        ledger.reserve(fc.STAGE, "kit.glm-5.3-flash", 0.01, "cell", free=True)
    # A timeout: the charge is unknown, and for a free model it is zero.
    key = ledger.reserve(
        fc.STAGE,
        "kit.glm-5.3-flash",
        0.0,
        "cell",
        free=True,
        halt_on_billing_issue=True,
    )
    ledger.settle(key, None, {"exception": "APITimeoutError"})
    # A rate-limit answer.
    key = ledger.reserve(
        fc.STAGE,
        "kit.glm-5.3-flash",
        0.0,
        "cell",
        free=True,
        halt_on_billing_issue=True,
    )
    ledger.settle(key, 0.0, {"exception": "RateLimitError"})
    # Free and paid requests are still admitted.
    key = ledger.reserve(
        fc.STAGE,
        "kit.glm-5.3-flash",
        0.0,
        "cell",
        free=True,
        halt_on_billing_issue=True,
    )
    ledger.settle(key, 0.0, {"input_tokens": 10, "output_tokens": 1})
    paid = ledger.reserve(
        fc.STAGE,
        "azure.gpt-5.6-luna",
        0.01,
        "cell",
        halt_on_billing_issue=True,
    )
    assert math.isclose(ledger.summary()["liability"], 0.01)
    # Every try counts against the daily quota, whatever its outcome.
    assert fc.requests_today(ledger.path, "kit.glm-5.3-flash") == 3
    # A paid request whose charge is unknown still stops the campaign.
    ledger.settle(paid, None, {"exception": "APITimeoutError"})
    with pytest.raises(Exception, match="requires reconciliation"):
        ledger.reserve(
            fc.STAGE,
            "kit.glm-5.3-flash",
            0.0,
            "cell",
            free=True,
            halt_on_billing_issue=True,
        )


def test_a_cell_stopped_by_the_quota_is_deferred_not_failed(
    campaign: str,
) -> None:
    run = fc.campaign_dir(campaign) / "runs" / "batch"
    stopped = f"trainX__glm__{PROBLEM}__draw0"
    failed = f"trainX__glm__{PROBLEM}__draw1"
    for name, text in (
        (stopped, "experiments.fresh.campaign.DailyQuotaReached: glm: 990"),
        (failed, "LLMBusyException"),
    ):
        (run / "configs" / name).mkdir(parents=True)
        (run / "configs" / name / "exception.txt").write_text(text)
    assert fc.deferred(run) == {stopped}
    assert fc.deferred(run / "missing") == set()
    read = records.cells(run)
    # The stopped cell made no attempt: it is pending, not a failed row.
    assert read.pending == [stopped]
    assert [c.platform_failed for c in read.cells] == [True]


def test_a_variant_cell_announces_and_limits_as_registered(
    campaign: str,
) -> None:
    fc.open_ledger(campaign, 5.0)
    fc.activate(campaign)
    capped = _job(campaign, num_requests=16, announced_requests=32)
    args = capped.instantiate(None)
    assert args.args["turn_budget"] == 32
    assert args.policy_args["num_requests"] == 16
    assert args.budget == {dp.NUM_REQUESTS: 16.0}
    plain = _job(campaign).instantiate(None)
    assert plain.args["turn_budget"] == 32
    assert plain.policy_args["busy_retries"] == 0


def test_a_proof_counts_as_certified_only_after_its_re_check() -> None:
    from tools.analysis.matrix import Cell

    def cell(verified: bool | None) -> Cell:
        return Cell("c", "p", 0, True, (0.01,), verified=verified)

    assert cell(True).certified and cell(True).proved
    # The recorded attempts have no re-check: `proved` reads them.
    assert cell(None).proved and not cell(None).certified
    assert not cell(False).proved and not cell(False).certified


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


def test_the_second_draw_deals_three_arms_over_the_same_problems() -> None:
    """The second probe of the two rate-limited models: every problem of
    the spread has its three cells next to each other, so a batch
    stopped halfway is still paired; the effort arm is GLM's baseline
    cell with another effort and nothing else."""
    from experiments.fresh import l0_calibration as l0

    cells = l0.second_draw()
    problems = l0.spread_problems()
    assert len(cells) == 3 * len(problems) == 120
    for i, problem in enumerate(problems):
        trio = cells[3 * i : 3 * i + 3]
        assert [c.problem for c in trio] == [problem] * 3
        assert [(c.configuration, c.draw) for c in trio] == [
            ("glm-flash.low", 0),
            ("glm-flash", 1),
            ("deepseek-flash", 1),
        ]
    low, unchanged = cells[0], cells[1]
    assert low.reasoning_effort == "low"
    assert unchanged.reasoning_effort is None
    assert (
        replace(low, configuration="glm-flash", reasoning_effort=None, draw=1)
        == unchanged
    )
    # No cell of an earlier batch is run again.
    earlier = {fc.name(c, None) for c in l0.spread() + l0.spread_others()}
    assert not earlier & {fc.name(c, None) for c in cells}


def test_the_probes_keep_the_cells_that_ran_when_a_row_gets_an_effort() -> (
    None
):
    """GLM's row carries reasoning effort low since 2026-12-01. The four
    probe batches ran before with no setting, and their scripts must go
    on producing those cells: a status or a resumed launch reads them."""
    from experiments.fresh import l0_calibration as l0

    assert models.candidate("glm-flash").effort == "low"
    ran = l0.platform() + l0.spread() + l0.spread_others() + l0.second_draw()
    assert len(ran) == 15 + 40 + 80 + 120
    for cell in ran:
        low = cell.configuration == "glm-flash.low"
        assert cell.reasoning_effort == ("low" if low else None)
    assert {c.configuration for c in l0.spread()} == {"mistral-small"}
    assert {c.configuration for c in l0.spread_others()} == {
        "deepseek-flash",
        "glm-flash",
    }


def test_the_calibration_runs_the_workhorse_at_its_registered_size() -> None:
    """Registered on 2026-12-01: GLM at effort low; two draws on
    fit_design with the positive control dealt beside each cell, four on
    fit_screen."""
    from experiments.fresh import l0_calibration as l0

    cells = l0.baseline()
    template = models.candidate("glm-flash").job(l0.CAMPAIGN, "fit_design")
    assert template.reasoning_effort == "low"
    count: dict[tuple[str, str], set[int]] = {}
    for cell in cells:
        assert cell.model_name == template.model_name
        assert cell.reasoning_effort == "low"
        assert cell.daily_requests == models.LOCAL_DAILY_REQUESTS
        count.setdefault((cell.panel, cell.configuration), set()).add(
            cell.draw
        )
    assert count == {
        ("fit_design", "glm-flash"): {0, 1},
        ("fit_design", "glm-flash.cap16"): {0, 1},
        ("fit_screen", "glm-flash"): {0, 1, 2, 3},
    }
    assert len(cells) == 200 + 200 + 400
    design = [c for c in cells if c.panel == "fit_design"]
    for plain, capped in zip(design[::2], design[1::2]):
        assert (plain.problem, plain.draw) == (capped.problem, capped.draw)
        assert (
            replace(
                plain,
                configuration="glm-flash.cap16",
                num_requests=16,
                announced_requests=fc.NUM_REQUESTS,
            )
            == capped
        )
    assert {c.configuration for c in l0.check()} == {"glm-flash"}
    assert {c.configuration for c in l0.late()} == {"glm-flash.late"}


def test_every_registered_campaign_takes_its_control_from_the_one_baseline() -> (
    None
):
    """Ladon, ACE and the plan's other experiments compare against the
    same agentic baseline: the cell `models.candidate(<model>).job`
    builds. A registered cell may differ from it in what its experiment
    varies, and in nothing else. Both earlier Ladons ran the completion
    agent while the other experiments ran other programs."""
    from experiments.fresh import l0_calibration

    varied = {
        "problem",
        "draw",
        "configuration",
        "reasoning_effort",  # the effort comparison of the qualification
        "num_requests",  # the positive control of the calibration
        "announced_requests",
    }
    by_model = {row.model_name: row for row in models.CANDIDATES}
    scripts = (q0_qualification, e1_matrix, l0_calibration)
    cells = [
        c for s in scripts for build in s.BATCHES.values() for c in build()
    ]
    assert len(cells) > 5000
    for cell in cells:
        baseline = by_model[cell.model_name].job(cell.campaign, cell.panel)
        differing = {
            name
            for name in baseline.__dataclass_fields__
            if getattr(baseline, name) != getattr(cell, name)
        }
        assert differing <= varied, (fc.name(cell, None), differing)
        assert not cell.assisted and not cell.book_file and not cell.program
    # An ACE cell is the baseline cell with a frozen book; a Ladon cell
    # is the baseline cell with a program. Neither changes anything else.
    baseline = models.candidate(models.REFERENCE).job("c", "check")
    for changes in (
        {"book_file": "b.json", "book_sha": "0"},
        {"program": "x"},
    ):
        changed = replace(baseline, **changes)  # type: ignore[arg-type]
        assert {
            name
            for name in baseline.__dataclass_fields__
            if getattr(baseline, name) != getattr(changed, name)
        } == set(changes)
