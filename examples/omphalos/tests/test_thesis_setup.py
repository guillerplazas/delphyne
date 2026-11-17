"""Importing the thesis template and installing the guard hook."""

import json
import zipfile
from pathlib import Path

from tools.maintenance import thesis_setup as setup


def _zip(path: Path, members: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as bundle:
        for name, content in members.items():
            bundle.writestr(name, content)
    return path


def test_import_strips_wrapper_and_records_provenance(tmp_path: Path) -> None:
    root = tmp_path / "thesis"
    archive = _zip(
        tmp_path / "t.zip",
        {
            "abschlussarbeiten-main-abc/thesis.tex": "tex",
            "abschlussarbeiten-main-abc/sections/a.tex": "a",
            "abschlussarbeiten-main-abc/README.md": "upstream readme",
            "abschlussarbeiten-main-abc/.gitlab-ci.yml": "ci",
        },
    )
    assert setup.import_template(archive, root) == 0
    assert (root / "thesis.tex").read_text() == "tex"
    assert (root / "sections/a.tex").read_text() == "a"
    assert (root / "README.md.upstream").read_text() == "upstream readme"
    assert not (root / ".gitlab-ci.yml").exists()
    assert "SHA-256" in (root / setup.PROVENANCE).read_text()


def test_import_handles_a_flat_archive(tmp_path: Path) -> None:
    root = tmp_path / "thesis"
    archive = _zip(tmp_path / "t.zip", {"thesis.tex": "t", "sections/a": "a"})
    assert setup.import_template(archive, root) == 0
    assert (root / "thesis.tex").exists() and (root / "sections/a").exists()


def test_import_never_overwrites_and_is_all_or_nothing(tmp_path: Path) -> None:
    root = tmp_path / "thesis"
    root.mkdir()
    (root / "thesis.tex").write_text("Guille's prose")
    archive = _zip(tmp_path / "t.zip", {"thesis.tex": "new", "other.tex": "o"})
    assert setup.import_template(archive, root) == 1
    assert (root / "thesis.tex").read_text() == "Guille's prose"
    assert not (root / "other.tex").exists()


def test_import_refuses_paths_leaving_the_thesis(tmp_path: Path) -> None:
    root = tmp_path / "thesis"
    archive = _zip(tmp_path / "t.zip", {"../evil.tex": "x", "a.tex": "a"})
    assert setup.import_template(archive, root) == 1
    assert not (tmp_path / "evil.tex").exists()


def test_required_packages_ignores_comments(tmp_path: Path) -> None:
    (tmp_path / "thesis.tex").write_text(
        "\\usepackage[a=b]{alpha, beta}\n% \\usepackage{commented}\n"
        "\\RequirePackage{gamma}\n"
    )
    assert setup.required_packages(tmp_path) == {"alpha", "beta", "gamma"}


def test_hook_install_is_idempotent_and_keeps_settings(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    other = {"matcher": "Read", "hooks": [{"type": "command", "command": "x"}]}
    settings.write_text(
        json.dumps({"model": "opus", "hooks": {"PreToolUse": [other]}})
    )
    assert setup.install_guard(settings) == 0
    assert setup.hook_installed(settings)
    assert setup.install_guard(settings) == 0
    data = json.loads(settings.read_text())
    assert data["model"] == "opus"
    assert len(data["hooks"]["PreToolUse"]) == 2
    assert data["hooks"]["PreToolUse"][0] == other
    assert len(list(tmp_path.glob("settings.json.bak-*"))) == 1


def test_hook_install_refuses_broken_settings(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text("{broken")
    assert setup.install_guard(settings) == 1
    assert settings.read_text() == "{broken"
