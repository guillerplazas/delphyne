"""
Checks of the guard that keeps agent sessions away from the reference
proofs (`tools/maintenance/reference_guard.py`). Pure Python: no Rocq,
no key, no model call.
"""

import json
from pathlib import Path

import pytest

from tools.maintenance import reference_guard as rg


def test_file_tools_cannot_touch_the_protected_folders(tmp_path: Path) -> None:
    keys, plain = tmp_path / "reference_gnupg", tmp_path / "plain"
    keys.mkdir()
    plain.mkdir()
    link = tmp_path / "link"
    link.symlink_to(keys)
    roots = (str(keys.resolve()), str(plain.resolve()))
    cwd = str(tmp_path)
    for tool, field, path in (
        ("Read", "file_path", str(keys / "pubring.kbx")),
        ("Read", "file_path", "reference_gnupg/private-keys-v1.d/a.key"),
        ("Read", "file_path", str(link / "a.key")),
        ("Grep", "path", str(keys)),
        ("Glob", "path", str(plain)),
        ("Write", "file_path", str(plain / "x.proof")),
        ("NotebookEdit", "notebook_path", str(plain / "n.ipynb")),
        # A copy of the keys is protected by its name, wherever it lies.
        ("Read", "file_path", "/backups/reference_gnupg-backup-20261209.asc"),
        ("Grep", "path", "/mnt/usb/reference_gnupg/private-keys-v1.d"),
        ("Read", "file_path", "/x/reference_proofs_unsealed/a.proof"),
    ):
        assert rg.refusal(tool, {field: path}, cwd, roots), (tool, path)
    for tool, field, path in (
        ("Read", "file_path", str(tmp_path / "reference_proofs/README.md")),
        ("Read", "file_path", str(tmp_path / "sealed/fit/x.gpg")),
        ("Grep", "path", str(tmp_path)),
    ):
        assert rg.refusal(tool, {field: path}, cwd, roots) is None, path


@pytest.mark.parametrize(
    "command",
    [
        "ls ~/.config/omphalos/reference_gnupg",
        "cat ~/.local/share/omphalos/reference_proofs_unsealed/x.proof",
        "python -m tools.data.reference_proofs release --run r --names x",
        "python -m tools.maintenance.guarded -m tools.data.reference_proofs"
        " release --run r --names x",
        "python tools/data/reference_proofs.py release --run r --names x",
        "python -c 'from tools.data import reference_proofs as rp;"
        " print(rp.decrypt(p, h))'",
        "python - <<'EOF'\nfrom tools.data import reference_proofs as rp\n"
        "rp._payload(store, entry, None, home)\nEOF",
        "python -c 'import tools.data.reference_proofs as rp;"
        " rp.release(run, names)'",
        "gpg --homedir h --decrypt reference_proofs/sealed/fit/x.gpg",
        "gpg -d reference_proofs/sealed/check/x.gpg",
    ],
)
def test_commands_that_would_read_a_proof_are_refused(command: str) -> None:
    assert rg.command_refusal(command), command


@pytest.mark.parametrize(
    "command",
    [
        "python -m tools.maintenance.guarded -m tools.data.reference_proofs"
        " status --names",
        "python -m tools.data.reference_proofs seal /tmp/work --workers 4",
        "python -m tools.data.reference_proofs audit",
        "python -m tools.data.reference_proofs scan experiments/campaigns/x",
        "python -m tools.maintenance.guarded -m pytest -q"
        " tests/test_reference_proofs.py",
        "grep -n release tools/data/reference_proofs.py",
        "ls reference_proofs/sealed/fit | wc -l",
        "gpg --verify something.sig",
        "git release notes",
    ],
)
def test_the_other_commands_run(command: str) -> None:
    assert rg.command_refusal(command) is None, command


def test_the_hook_answers_claude_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": "ls ~/.config/omphalos/reference_gnupg"},
        "cwd": "/tmp",
    }
    assert rg.run_hook(json.dumps(event)) == 0
    answer = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert answer["permissionDecision"] == "deny"
    assert answer["hookEventName"] == "PreToolUse"
    assert "Reference guard" in answer["permissionDecisionReason"]

    event["tool_input"] = {"command": "ls"}
    assert rg.run_hook(json.dumps(event)) == 0
    assert capsys.readouterr().out == ""
    # An event the guard cannot parse does not block unrelated work.
    assert rg.run_hook("not json") == 0
    assert capsys.readouterr().out == ""


def test_install_adds_one_hook_and_keeps_the_rest(tmp_path: Path) -> None:
    settings = tmp_path / "settings.json"
    other = {"matcher": "Edit", "hooks": [{"type": "command", "command": "x"}]}
    settings.write_text(
        json.dumps({"hooks": {"PreToolUse": [other]}, "effortLevel": "high"})
    )
    assert not rg.hook_installed(settings)
    assert rg.install(settings) == 0 and rg.hook_installed(settings)
    assert rg.install(settings) == 0
    written = json.loads(settings.read_text())
    groups = written["hooks"]["PreToolUse"]
    assert groups[0] == other and len(groups) == 2
    assert groups[1]["matcher"] == rg.HOOK_MATCHER
    assert written["effortLevel"] == "high"
    assert len(list(tmp_path.glob("settings.json.bak-*"))) == 1
