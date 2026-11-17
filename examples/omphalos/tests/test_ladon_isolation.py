"""Ladon keeps its own instruction scope and never reaches testX.

Part of `make ladon-test`. Shared by both harnesses; no Codex process, no
network, no model call. Each assertion pins one isolation property that
the instructions in `ladon/AGENTS.md` rely on:

- the v2 model never sees any `AGENTS.md` (`project_doc_max_bytes=0`);
- `python -m ladon.v2` installs the data-access guard before importing
  anything else;
- the candidate sandbox allow-list carries no benchmark partition file;
- `make ladon-status` / `ladon-report` run under the guard, and the legacy
  `ladon.cli` imports cleanly with the guard installed.
"""

# pyright: strict

import ast
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest

from runtime.paths import OMPHALOS_ROOT as ROOT


class _Captured(Exception):
    def __init__(self, argv: list[str]) -> None:
        super().__init__("captured")
        self.argv = argv


def _guarded_python(code: str) -> subprocess.CompletedProcess[str]:
    """Run `code` in a fresh interpreter after installing the guard."""
    script = "from runtime.development_only import install\ninstall()\n" + code
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )


def test_v2_model_never_reads_agents_md(tmp_path: Path) -> None:
    from ladon.v2 import codex

    def version(*args: Any, **kwargs: Any) -> SimpleNamespace:
        return SimpleNamespace(stdout=f"codex-cli {codex.CLIENT_VERSION}\n")

    def popen(argv: list[str], **kwargs: Any) -> None:
        raise _Captured(argv)

    with (
        patch.dict("os.environ", {"CODEX_HOME": str(tmp_path)}),
        patch.object(codex.subprocess, "run", new=version),
        patch.object(codex.subprocess, "Popen", new=popen),
        pytest.raises(_Captured) as caught,
    ):
        codex.AppServer().__enter__()
    argv = caught.value.argv
    overrides = {argv[i + 1] for i, arg in enumerate(argv[:-1]) if arg == "-c"}
    assert "project_doc_max_bytes=0" in overrides, overrides
    assert 'sandbox_mode="read-only"' in overrides, overrides


def test_v2_entry_point_installs_guard_before_other_imports() -> None:
    source = (ROOT / "ladon/v2/__main__.py").read_text()
    body = ast.parse(source).body
    install_at = next(
        i
        for i, node in enumerate(body)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "install"
    )
    allowed_before = {"runtime.paths", "runtime.development_only"}
    for node in body[:install_at]:
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0, "relative import before the guard"
            module = node.module or ""
            assert module in allowed_before or "." not in module, (
                f"{module} imported before the guard"
            )
            assert not module.startswith(
                ("ladon", "experiments", "tools", "ace")
            ), f"{module} imported before the guard"
        elif isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(
                    ("ladon", "experiments", "tools", "ace", "runtime")
                ), f"{alias.name} imported before the guard"
    # Behaviour, not only source order: importing the entry point arms
    # the guard, which then refuses the eager X loader.
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            "import ladon.v2.__main__\n"
            "try:\n"
            "    import experiments.common.minif2f_x\n"
            "except PermissionError:\n"
            "    print('guarded')\n",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert probe.returncode == 0, probe.stderr
    assert probe.stdout.strip() == "guarded", probe.stdout


def test_sandbox_allow_list_has_no_benchmark_partition() -> None:
    from ladon.v2.sandbox import source_paths

    paths = source_paths()
    assert paths
    assert not [p for p in paths if p.startswith("benchmarks/")]
    assert not [p for p in paths if "testX" in p]


def test_status_and_report_targets_run_under_the_guard() -> None:
    lines = (ROOT / "ladon/ladon.mk").read_text().splitlines()
    for target in ("ladon-status:", "ladon-report:"):
        recipe = lines[lines.index(target) + 1]
        assert "tools.maintenance.guarded -m" in recipe, recipe


def test_legacy_cli_imports_under_the_guard() -> None:
    result = _guarded_python("import ladon.cli\nprint('imported')\n")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "imported"
