"""The guarded runner behind the testX-free `make test`.

Part of `make test-unit`. Pure Python, no Rocq, no API.
"""

# pyright: strict

import subprocess
import sys

import pytest

from runtime.paths import OMPHALOS_ROOT as ROOT
from tools.maintenance.guarded import parse


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tools.maintenance.guarded", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )


def test_parse_splits_module_and_arguments() -> None:
    assert parse(["-m", "pytest", "-q", "x.py"]) == ("pytest", ["-q", "x.py"])
    assert parse(["-m", "tests.test_stall"]) == ("tests.test_stall", [])


@pytest.mark.parametrize("argv", [[], ["pytest"], ["-m"], ["-m", ""]])
def test_parse_rejects_malformed_invocations(argv: list[str]) -> None:
    with pytest.raises(SystemExit):
        parse(argv)


def test_eager_x_loader_is_refused() -> None:
    result = _run("-m", "experiments.common.minif2f_x")
    assert result.returncode != 0
    assert "Eager X-partition import is forbidden" in result.stderr


def test_closed_partition_file_is_refused() -> None:
    # `json.tool` opens its argument. The probe path does not exist, so a
    # FileNotFoundError would mean the guard let the open through; the
    # audit hook must refuse it first, by path. No real testX file is
    # ever touched.
    result = _run("-m", "json.tool", "benchmarks/testX.guard_probe.json")
    assert result.returncode != 0
    assert "protected data access denied" in result.stderr


def test_target_runs_as_main_with_its_arguments() -> None:
    result = _run("-m", "json.tool", "--help")
    assert result.returncode == 0, result.stderr
    assert "json.tool" in result.stdout or "usage" in result.stdout.lower()
