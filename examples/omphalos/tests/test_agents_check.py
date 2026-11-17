"""
Unit tests for the regrowth checks in `tools/maintenance/agents_check.py`
(scope bytes, memory index, stale labels).

Pure Python on temporary trees — no API, no harness — part of the
testX-free `make test-unit`.
"""

from tools.maintenance.agents_check import (
    Report,
    check_memory_index,
    check_scope_bytes,
    check_stale_labels,
    scope_chain,
)

from pathlib import Path


def _report() -> Report:
    return Report(problems=[], notes=[])


def _tree(tmp_path: Path, sizes: dict[str, int]) -> list[Path]:
    scopes: list[Path] = []
    for rel, size in sizes.items():
        scope = tmp_path / rel if rel else tmp_path
        scope.mkdir(parents=True, exist_ok=True)
        (scope / "AGENTS.md").write_text("x" * size)
        scopes.append(scope)
    return scopes


def test_scope_chain_runs_from_root_down(tmp_path: Path) -> None:
    scopes = _tree(tmp_path, {"": 1, "a": 1, "a/b": 1, "a/c": 1})
    chain = scope_chain(tmp_path / "a" / "b", scopes)
    assert chain == [
        tmp_path / "AGENTS.md",
        tmp_path / "a" / "AGENTS.md",
        tmp_path / "a" / "b" / "AGENTS.md",
    ]


def test_scope_bytes_ok_warn_fail(tmp_path: Path) -> None:
    scopes = _tree(tmp_path, {"": 10, "a": 10, "a/ok": 5, "a/big": 60})
    scopes.append(tmp_path / "a" / "huge")
    (tmp_path / "a" / "huge").mkdir()
    (tmp_path / "a" / "huge" / "AGENTS.md").write_text("x" * 200)
    report = _report()
    check_scope_bytes(report, scopes, tmp_path, warn_at=50, fail_at=100)
    assert any("a/ok" in n and "25 B" in n for n in report.notes)
    assert len(report.warnings) == 1 and "a/big" in report.warnings[0]
    assert len(report.problems) == 1 and "a/huge" in report.problems[0]


def _memory(tmp_path: Path, index: str, files: tuple[str, ...]) -> Path:
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "MEMORY.md").write_text(index)
    for name in files:
        (memory / name).write_text("body\n")
    return memory


def test_memory_index_accepts_headings_and_tagged_lines(
    tmp_path: Path,
) -> None:
    index = (
        "## Rules and guidance\n"
        "- [Fact](fact.md) — [guidance] short hook\n"
        "\n"
        "## Ladon (chronological)\n"
        "- [Run](run.md) — [verified] 2026-09-28: closed\n"
    )
    memory = _memory(tmp_path, index, ("fact.md", "run.md"))
    report = _report()
    check_memory_index(report, memory, max_len=160)
    assert report.problems == []


def test_memory_index_rejects_untagged_long_and_dangling(
    tmp_path: Path,
) -> None:
    index = (
        "- [Fact](fact.md) — no tag here\n"
        f"- [Long](long.md) — [verified] {'y' * 200}\n"
        "- [Gone](gone.md) — [guidance] file was deleted\n"
        "free-form content line\n"
    )
    memory = _memory(tmp_path, index, ("fact.md", "long.md"))
    report = _report()
    check_memory_index(report, memory, max_len=160)
    text = "\n".join(report.problems)
    assert len(report.problems) == 4
    assert ":1:" in text and ":4:" in text
    assert "over 160" in text and "gone.md does not exist" in text


def test_stale_labels(tmp_path: Path) -> None:
    scopes = _tree(tmp_path, {"": 0, "a": 0})
    (tmp_path / "AGENTS.md").write_text(
        "# Rules\n\n## In force (as of 2026-11-16)\n- the latest data\n"
    )
    (tmp_path / "a" / "AGENTS.md").write_text(
        "## Current authorization (Guille)\nRules, see below.\n"
    )
    report = _report()
    check_stale_labels(report, scopes, tmp_path)
    assert len(report.problems) == 2
    assert all(p.startswith("a/AGENTS.md:") for p in report.problems)
