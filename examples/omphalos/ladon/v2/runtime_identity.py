"""Record the trusted system boundary without inspecting datasets/history."""

from importlib.metadata import version
from pathlib import Path
import platform
import shutil
import sys

from .artifacts import file_sha
from .contracts import (
    LOGIN_READINESS_ATTEMPTS,
    LOGIN_READINESS_SECONDS,
    TIME_ADMISSION_RESERVE_SECONDS,
)
from .readiness import BACKOFF_SECONDS, POLICY, TOTAL_SECONDS


def identity() -> dict[str, str]:
    result = {
        "python_version": sys.version,
        "platform": platform.platform(),
        "time_admission_reserve_seconds": str(TIME_ADMISSION_RESERVE_SECONDS),
        "login_readiness_seconds": str(LOGIN_READINESS_SECONDS),
        "login_readiness_attempts": str(LOGIN_READINESS_ATTEMPTS),
        "login_readiness_policy": POLICY,
        "login_readiness_total_seconds": str(TOTAL_SECONDS),
        "login_readiness_backoff_seconds": str(BACKOFF_SECONDS),
    }
    for name in (
        "python",
        "rocq",
        "coqchk",
        "pet-server",
        "bwrap",
        "prlimit",
        "codex",
    ):
        executable = sys.executable if name == "python" else shutil.which(name)
        if executable is None:
            raise RuntimeError("Missing runtime executable: " + name)
        result[name] = file_sha(Path(executable).resolve())
    for name in (
        "pydantic",
        "pytanque",
        "openai",
        "numpy",
        "jinja2",
        "PyYAML",
        "jsonschema",
    ):
        result["package:" + name] = version(name)
    return result
