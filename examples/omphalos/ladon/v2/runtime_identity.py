"""Record the trusted system boundary without inspecting datasets/history."""

from importlib.metadata import version
from pathlib import Path
import platform
import shutil
import sys

from .artifacts import file_sha


def identity() -> dict[str, str]:
    result = {"python_version": sys.version, "platform": platform.platform()}
    for name in ("python", "rocq", "coqchk", "pet-server", "bwrap", "prlimit"):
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
    ):
        result["package:" + name] = version(name)
    return result
