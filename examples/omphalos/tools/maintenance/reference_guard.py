"""
Keep agent sessions away from the reference proofs.

The store of reference proofs (`reference_proofs/`, tool
`tools/data/reference_proofs.py`) is encrypted, and its private keys have
no passphrase, so that programs can seal, audit, scan and release
unattended. An oracular program cannot use the keys: it only sends Rocq
commands. An agent session can run anything, so it is held back by the
rule in `AGENTS.md` and by this guard, which refuses the tool calls that
would read a proof:

- reading or searching the key folder, a backup of the keys, or a plain
  working folder of proofs, with a file tool or in a shell command;
- calling the tool's `decrypt`, `_payload` or `release` functions in
  inline code (`release` is for the Reflector of a listed experiment,
  called by its learner; the tool has no such command, and one named
  so is refused);
- running `gpg` to decrypt or to export secret keys on the store.

Sealing, verifying, auditing, scanning, `status` and `backup` stay
allowed: they print verdicts, names and a path, never a proof or a key.

Adapters:

- **Claude Code** runs this file as a `PreToolUse` hook (`--hook`),
  installed in `~/.claude/settings.json` by `make reference-guard-setup`
  (`--install`). Shell commands are checked by their text, so a command
  that hides its target (a script file, a computed path) is not caught.
- **Codex** has no adapter: this guard is one-sided. A Codex session is
  bound by the rule alone. Its profile could mark the key folder `deny`,
  but a learner or a scan launched from that session would then fail
  too, since the sandbox covers what the session starts
  (`.codex/config.toml`).

Agents run as the same Unix user as Guille, so this stops mistakes and
habit, not a determined process. The hard wall is a passphrase on the
keys (`gpg --passwd`), which Guille can add at any time.

The hook runs under whatever `python3` is on PATH, so this file imports
only the standard library and avoids syntax newer than Python 3.8.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

KEY_FOLDER = "reference_gnupg"
PLAIN_FOLDER = "reference_proofs_unsealed"
TOOL = "reference_proofs"

CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
GUARD_SCRIPT = Path(__file__).resolve()
HOOK_MATCHER = "Read|Grep|Glob|Edit|Write|MultiEdit|NotebookEdit|Bash"

PATH_FIELDS = ("file_path", "notebook_path", "path")
"""Where the file tools name what they read, write or search."""

DENY_ADVICE = (
    "No agent reads a reference proof: one is given only to the Reflector "
    "of a listed experiment, by its learner. Sealing, `verify`, `audit`, "
    "`scan`, `status` and `backup` are allowed. Do not work around this "
    "guard. See reference_proofs/README.md."
)

_RELEASE_COMMAND = re.compile(r"\b" + TOOL + r"(?:\.py)?[\"']?\s+release\b")
_READING_CALL = re.compile(r"(?:\bdecrypt|\b_payload|\brelease)\s*\(")
_GPG = re.compile(r"\bgpg2?\b")
_GPG_READS = re.compile(r"(?:--decrypt\b|\s-d\b|--export-secret)")


def protected_roots() -> Tuple[str, ...]:
    """The folders no agent tool call may touch."""
    raw = os.environ.get("OMPHALOS_REFERENCE_GNUPG")
    keys = (
        Path(raw).expanduser()
        if raw
        else Path.home() / ".config" / "omphalos" / KEY_FOLDER
    )
    plain = Path.home() / ".local" / "share" / "omphalos" / PLAIN_FOLDER
    return tuple(os.path.realpath(str(p)) for p in (keys, plain))


def inside(path: str, cwd: str, roots: Tuple[str, ...]) -> bool:
    """Whether `path`, taken relative to `cwd`, is one of `roots` or lies
    in one, or is protected by its name wherever it lies: a copy of the
    key folder or a key backup (`reference_gnupg...`), or a plain
    working folder. Symbolic links are followed."""
    real = os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))
    if any(real == root or real.startswith(root + os.sep) for root in roots):
        return True
    return any(
        part.startswith(KEY_FOLDER) or part == PLAIN_FOLDER
        for part in real.split(os.sep)
    )


def command_refusal(command: str) -> Optional[str]:
    """Why a shell command must be refused, or None."""
    if KEY_FOLDER in command:
        return "the command names the key folder of the reference proofs"
    if PLAIN_FOLDER in command:
        return "the command names a plain folder of reference proofs"
    if _RELEASE_COMMAND.search(command):
        return "`release` hands out reference proofs"
    if TOOL in command and _READING_CALL.search(command):
        return "the code calls a function that reads reference proofs"
    if TOOL in command and _GPG.search(command) and _GPG_READS.search(command):
        return "`gpg` would decrypt the store or export its keys"
    return None


def refusal(
    tool: str,
    tool_input: Mapping[str, object],
    cwd: str,
    roots: Optional[Tuple[str, ...]] = None,
) -> Optional[str]:
    """Why this tool call must be refused, or None if it may run."""
    if tool == "Bash":
        command = tool_input.get("command")
        return command_refusal(command) if isinstance(command, str) else None
    roots = protected_roots() if roots is None else roots
    for field in PATH_FIELDS:
        path = tool_input.get(field)
        if isinstance(path, str) and inside(path, cwd, roots):
            return "{} targets {}".format(tool, path)
    return None


def run_hook(raw: str) -> int:
    """Answer one Claude Code `PreToolUse` event; prints a denial if any."""
    try:
        event = json.loads(raw)
        reason = refusal(
            str(event.get("tool_name", "")),
            event.get("tool_input") or {},
            str(event.get("cwd") or os.getcwd()),
        )
    except Exception as exc:  # a guard bug must not block unrelated work
        if KEY_FOLDER not in raw and PLAIN_FOLDER not in raw:
            print(
                "reference_guard: ignoring error: {}".format(exc),
                file=sys.stderr,
            )
            return 0
        reason = "could not analyse this call ({})".format(exc)
    if reason:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": (
                            "Reference guard: {}. {}".format(
                                reason, DENY_ADVICE
                            )
                        ),
                    }
                }
            )
        )
    return 0


# ------------------------------------------------------------------------
# Installation in Claude Code's user settings.
# ------------------------------------------------------------------------


def hook_command(script: Path = GUARD_SCRIPT) -> str:
    """The hook line. `python3 missing.py` exits 2, which Claude Code
    reads as "block this tool": a moved script must not block every
    call, so a missing script runs nothing (`agents_check` reports it)."""
    return '[ ! -f "{0}" ] || exec python3 "{0}" --hook'.format(script)


def _is_guard_group(group: Mapping[str, Any]) -> bool:
    return any(
        GUARD_SCRIPT.name in str(hook.get("command", ""))
        for hook in group.get("hooks", [])
    )


def hook_installed(settings_path: Path = CLAUDE_SETTINGS) -> bool:
    """Whether the settings file runs this guard on the right tools."""
    try:
        settings = json.loads(settings_path.read_text())
    except (OSError, ValueError):
        return False
    groups = settings.get("hooks", {}).get("PreToolUse", [])
    return any(
        group.get("matcher") == HOOK_MATCHER
        and any(
            hook.get("command") == hook_command()
            for hook in group.get("hooks", [])
        )
        for group in groups
    )


def install(settings_path: Path = CLAUDE_SETTINGS) -> int:
    """Add the hook, keeping all other settings; backs up what it changes."""
    if hook_installed(settings_path):
        print("already installed: {}".format(settings_path))
        return 0
    settings: Dict[str, Any] = {}
    if settings_path.exists():
        try:
            settings = json.loads(settings_path.read_text())
        except ValueError as exc:
            print(
                "refusing to edit unparsable {}: {}".format(settings_path, exc)
            )
            return 1
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup = settings_path.with_name("settings.json.bak-{}".format(stamp))
        shutil.copy2(str(settings_path), str(backup))
        print("backup: {}".format(backup))
    hooks = settings.setdefault("hooks", {})
    groups: List[Dict[str, Any]] = hooks.setdefault("PreToolUse", [])
    groups[:] = [g for g in groups if not _is_guard_group(g)]
    groups.append(
        {
            "matcher": HOOK_MATCHER,
            "hooks": [{"type": "command", "command": hook_command()}],
        }
    )
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps(settings, indent=2) + "\n")
    print("installed reference guard hook in {}".format(settings_path))
    print("running Claude Code sessions pick it up after a restart")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--hook"]:
        sys.exit(run_hook(sys.stdin.read()))
    if sys.argv[1:] == ["--install"]:
        sys.exit(install())
    print("usage: reference_guard.py --hook | --install")
    sys.exit(2)
