"""The rules that keep agents from editing the thesis directly."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.maintenance import thesis_guard as guard


@pytest.fixture
def layout(tmp_path: Path) -> Path:
    """A throwaway repo root holding `omphalos/latex-thesis`; returns the thesis."""
    root = tmp_path / "omphalos" / "latex-thesis"
    for child in ("sections", "generated", "review", "build"):
        (root / child).mkdir(parents=True)
    (root / "thesis.tex").write_text("text\n")
    return root


@pytest.mark.parametrize(
    "relative, expected",
    [
        ("thesis.tex", guard.PROTECTED),
        ("sections/intro.tex", guard.PROTECTED),
        ("new_file.tex", guard.PROTECTED),
        ("README.md", guard.PROTECTED),
        ("AGENTS.md", guard.PROTECTED),
        (".", guard.PROTECTED),
        ("generated/fig.pdf", guard.WRITABLE),
        ("review/fix.patch", guard.WRITABLE),
        ("build/thesis.pdf", guard.WRITABLE),
        ("generated/../thesis.tex", guard.PROTECTED),
        ("generated_extra/x", guard.PROTECTED),
        ("..", guard.ANCESTOR),
        ("../../other", guard.OUTSIDE),
        ("../thesis_decisions.md", guard.OUTSIDE),
    ],
)
def test_classify(layout: Path, relative: str, expected: str) -> None:
    assert guard.classify(relative, str(layout), layout) == expected


def test_classify_sees_through_symlinks(layout: Path) -> None:
    link = layout.parent / "innocent"
    link.symlink_to(layout / "thesis.tex")
    assert guard.classify(str(link), "/", layout) == guard.PROTECTED
    outward = layout / "generated" / "escape"
    outward.symlink_to(layout / "sections")
    assert (
        guard.classify("generated/escape/a.tex", str(layout), layout)
        == guard.PROTECTED
    )


@pytest.mark.parametrize("tool", ["Edit", "Write", "MultiEdit"])
def test_file_tools(layout: Path, tool: str) -> None:
    def call(path: str) -> object:
        return guard.refusal(
            tool, {"file_path": path}, str(layout.parent), layout
        )

    assert call(str(layout / "thesis.tex"))
    assert call("latex-thesis/sections/a.tex")
    assert call(str(layout / "generated/fig.pdf")) is None
    assert call("latex-thesis/review/a.patch") is None
    assert call("tools/x.py") is None


def test_notebook_tool(layout: Path) -> None:
    args = {"notebook_path": "latex-thesis/a.ipynb"}
    assert guard.refusal("NotebookEdit", args, str(layout.parent), layout)


@pytest.mark.parametrize(
    "command",
    [
        "echo hi > latex-thesis/thesis.tex",
        "echo hi >> latex-thesis/sections/a.tex",
        "echo hi 2> latex-thesis/log",
        "echo hi &> latex-thesis/log",
        "ls && echo hi > latex-thesis/thesis.tex",
        "cd latex-thesis && echo hi > thesis.tex",
        "cd latex-thesis/generated && echo hi > ../thesis.tex",
        "tee latex-thesis/thesis.tex < a.txt",
        "echo hi | tee -a latex-thesis/sections/a.tex",
        "sed -i 's/a/b/' latex-thesis/thesis.tex",
        "sed -i.bak 's/a/b/' latex-thesis/thesis.tex",
        "sed --in-place 's/a/b/' latex-thesis/thesis.tex",
        "perl -pi -e 's/a/b/' latex-thesis/thesis.tex",
        "awk -i inplace '{print}' latex-thesis/thesis.tex",
        "mv a.tex latex-thesis/thesis.tex",
        "mv latex-thesis/thesis.tex /tmp/x",
        "mv latex-thesis /tmp/x",
        "cp a.tex latex-thesis/thesis.tex",
        "cp -t latex-thesis/sections a.tex",
        "rsync -a src/ latex-thesis/sections/",
        "rm latex-thesis/thesis.tex",
        "rm -rf latex-thesis",
        "rm -rf latex-thesis/*",
        "rm -rf .",
        "touch latex-thesis/new.tex",
        "truncate -s 0 latex-thesis/thesis.tex",
        "chmod 600 latex-thesis/thesis.tex",
        "chmod -R u+w latex-thesis",
        "dd if=/dev/zero of=latex-thesis/thesis.tex",
        "ln -sf x latex-thesis/thesis.tex",
        "tar -xf a.tar -C latex-thesis",
        "unzip a.zip -d latex-thesis",
        "find latex-thesis -name '*.tex' -delete",
        "find latex-thesis -name '*.tex' -exec sed -i s/a/b/ {} +",
        "find latex-thesis -name '*.tex' | xargs rm",
        "sudo tee latex-thesis/a.tex",
        "env FOO=bar rm latex-thesis/thesis.tex",
        "FOO=bar rm latex-thesis/thesis.tex",
        "timeout 5 rm latex-thesis/thesis.tex",
        "bash -c 'echo hi > latex-thesis/thesis.tex'",
        "sh -c 'rm latex-thesis/thesis.tex'",
        "echo $(rm latex-thesis/thesis.tex)",
        "python -c \"open('latex-thesis/a.tex', 'w').write('x')\"",
        'python3 -c "from pathlib import Path; '
        "Path('latex-thesis/a.tex').write_text('x')\"",
        "python -c \"import pathlib; pathlib.Path('latex-thesis/a.tex').open('w')\"",
        "python - <<'EOF'\nopen('latex-thesis/a.tex', 'w').write('x')\nEOF",
        "cat > latex-thesis/a.tex <<'EOF'\nsome prose, isn't it\nEOF",
        "git checkout -- latex-thesis/thesis.tex",
        "git restore latex-thesis/thesis.tex",
        "git rm latex-thesis/thesis.tex",
        "git mv latex-thesis/thesis.tex latex-thesis/b.tex",
        "git clean -fd latex-thesis",
    ],
)
def test_bash_writes_are_refused(layout: Path, command: str) -> None:
    assert guard.Checker(layout).check(command, str(layout.parent)), command


@pytest.mark.parametrize(
    "command",
    [
        "cat latex-thesis/thesis.tex",
        "grep -rn cite latex-thesis/sections",
        "sed -n 1,5p latex-thesis/thesis.tex",
        "wc -l latex-thesis/sections/*.tex",
        "git diff latex-thesis/",
        "git log -- latex-thesis/thesis.tex",
        "git status",
        "make latex-thesis",
        "latexmk -cd latex-thesis/thesis.tex",
        "echo hi > latex-thesis/review/note.md",
        "cat latex-thesis/thesis.tex > latex-thesis/review/copy.tex",
        "cp latex-thesis/thesis.tex /tmp/copy.tex",
        "cp out.pdf latex-thesis/generated/out.pdf",
        "rm latex-thesis/build/thesis.pdf",
        "rm -rf latex-thesis/generated/*",
        "tee latex-thesis/review/note.md",
        "find latex-thesis -name '*.tex'",
        "find latex-thesis -name '*.tex' -exec grep -n cite {} +",
        "echo hi > /tmp/x 2>&1",
        "sed -i s/a/b/ docs/thesis_decisions.md",
        "rm docs/thesis_decisions.md",
        "python -c \"print(open('latex-thesis/thesis.tex').read())\"",
        "python -c \"open('docs/thesis_decisions.md', 'w').write('x')\"",
        "python -c \"open('latex-thesis/review/a.md', 'w').write('x')\"",
        "echo 'rm latex-thesis/thesis.tex'",
        "git apply --check latex-thesis/review/fix.patch",
        "rm other/thesis/old.tex",
    ],
)
def test_bash_harmless_commands_pass(layout: Path, command: str) -> None:
    assert guard.Checker(layout).check(command, str(layout.parent)) is None, (
        command
    )


def test_patches_are_judged_by_their_targets(layout: Path) -> None:
    cwd = str(layout.parent)
    review = layout / "review"
    (review / "prose.patch").write_text(
        "--- a/latex-thesis/thesis.tex\n+++ b/latex-thesis/thesis.tex\n"
    )
    (review / "fig.patch").write_text(
        "--- /dev/null\n+++ b/latex-thesis/generated/fig.tex\n"
    )
    checker = guard.Checker(layout)
    assert checker.check("git apply latex-thesis/review/prose.patch", cwd)
    assert checker.check("patch -p1 -i latex-thesis/review/prose.patch", cwd)
    assert checker.check("git apply < latex-thesis/review/prose.patch", cwd)
    assert (
        checker.check("git apply latex-thesis/review/fig.patch", cwd) is None
    )
    assert (
        checker.check(
            "patch --dry-run -i latex-thesis/review/prose.patch", cwd
        )
        is None
    )


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            *args,
        ],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


@pytest.mark.parametrize(
    "command",
    [
        "git reset --hard",
        "git stash",
        "git stash -u",
        "git checkout -f",
        "git checkout -- .",
        "git restore .",
    ],
)
def test_wide_git_commands_protect_unsaved_work(
    layout: Path, command: str
) -> None:
    repo = layout.parent
    checker = guard.Checker(layout)
    _git(repo, "init", "-q")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "base")
    assert checker.check(command, str(repo)) is None
    (layout / "thesis.tex").write_text("unsaved prose\n")
    assert checker.check(command, str(repo))


def test_git_clean_respects_scope_and_ignored_files(layout: Path) -> None:
    repo = layout.parent
    checker = guard.Checker(layout)
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text("latex-thesis/\n")
    _git(repo, "add", ".gitignore")
    _git(repo, "commit", "-qm", "base")
    assert checker.check("git clean -fd", str(repo)) is None
    assert checker.check("git clean -fdx", str(repo))
    assert checker.check("git clean -fdx other", str(repo)) is None


def test_generated_output_does_not_count_as_unsaved_work(layout: Path) -> None:
    repo = layout.parent
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text(
        "latex-thesis/generated/\nthesis/review/\n"
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "base")
    (layout / "review" / "a.md").write_text("note\n")
    assert guard.Checker(layout).check("git reset --hard", str(repo)) is None


def _run_hook(event: dict[str, object]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", guard.__file__, "--hook"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=False,
    )


def test_hook_denies_with_claude_code_protocol() -> None:
    result = _run_hook(
        {
            "tool_name": "Write",
            "tool_input": {"file_path": str(guard.THESIS_ROOT / "thesis.tex")},
            "cwd": str(guard.THESIS_ROOT.parent),
        }
    )
    assert result.returncode == 0
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["hookEventName"] == "PreToolUse"
    assert output["permissionDecision"] == "deny"
    assert "latex-thesis/review/" in output["permissionDecisionReason"]


def test_hook_allows_by_staying_silent() -> None:
    result = _run_hook(
        {
            "tool_name": "Bash",
            "tool_input": {"command": "ls"},
            "cwd": str(guard.THESIS_ROOT.parent),
        }
    )
    assert (result.returncode, result.stdout) == (0, "")


def test_hook_bad_input_only_blocks_thesis_calls() -> None:
    run = guard.run_hook
    assert run("not json") == 0
    assert run("not json about latex-thesis") == 0
