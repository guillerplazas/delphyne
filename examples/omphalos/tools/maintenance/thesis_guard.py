"""
Keep agents from editing the thesis directly: Guille writes it personally.

This module is the single source of truth for which paths under `latex-thesis/`
are protected. Agents may read and compile the document, and may write to
`generated/` (script-made figures and tables), `review/` (notes and patch
proposals) and `build/` (compile output). Everything else is Guille's.

Adapters:

- **Claude Code** runs this file as a `PreToolUse` hook (`--hook`), installed
  by `make thesis-guard-setup`. File tools are checked by exact path. Shell
  commands are parsed and checked *heuristically*: a command that hides its
  target (a script file, a computed variable) is not caught.
- **Codex** does not use this file. `.codex/config.toml` marks the same paths
  read-only in its permission profile, enforced by the OS sandbox for
  `codex -p omphalos` sessions. `agents_check` verifies both adapters.

Agents run as the same Unix user as Guille, so this stops mistakes and habit,
not a determined process. `git diff` is the audit trail.

The hook runs under whatever `python3` is on PATH, so this file imports only
the standard library and avoids syntax newer than Python 3.8.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Mapping, Optional, Sequence, Tuple

THESIS_ROOT = Path(__file__).resolve().parents[2] / "latex-thesis"
WRITABLE_DIRS: Tuple[str, ...] = ("generated", "review", "build")

PROTECTED = "protected"  # Guille's files, or latex-thesis/ itself
WRITABLE = "writable"  # inside one of WRITABLE_DIRS
ANCESTOR = "ancestor"  # a directory that contains latex-thesis/
OUTSIDE = "outside"

DENY_ADVICE = (
    "Guille writes the thesis personally, so agents never edit it directly. "
    "Put the proposal in latex-thesis/review/ as a note or a .patch file for Guille "
    "to apply; figures and tables made by scripts go in latex-thesis/generated/. "
    "Do not work around this guard. See latex-thesis/AGENTS.md."
)


def classify(path: str, cwd: str, root: Path = THESIS_ROOT) -> str:
    """Say how `path`, taken relative to `cwd`, relates to the thesis."""
    expanded = os.path.expanduser(path)
    real = os.path.realpath(os.path.join(cwd, expanded))
    thesis = os.path.realpath(str(root))
    if real == thesis:
        return PROTECTED
    if real.startswith(thesis + os.sep):
        first = real[len(thesis) + 1 :].split(os.sep, 1)[0]
        return WRITABLE if first in WRITABLE_DIRS else PROTECTED
    if thesis.startswith(real.rstrip(os.sep) + os.sep):
        return ANCESTOR
    return OUTSIDE


# ------------------------------------------------------------------------
# A small shell lexer. It only has to find words, operators, heredoc bodies
# and command substitutions; it never raises on malformed input.
# ------------------------------------------------------------------------

OPERATORS = (
    "&>>",
    "<<<",
    "&&",
    "||",
    ">>",
    ">|",
    "&>",
    "<<",
    ";",
    "|",
    "&",
    ">",
    "<",
    "(",
    ")",
)
SEPARATORS = {"&&", "||", ";", "|", "&", "(", ")", "\n"}
WRITE_REDIRECTS = {">", ">>", ">|", "&>", "&>>"}


class Lexed:
    """The tokens of a command, plus what was nested inside it."""

    def __init__(self) -> None:
        self.tokens: List[Tuple[str, bool]] = []  # (text, is_operator)
        self.substitutions: List[str] = []
        self.heredocs: List[str] = []


def _substitution_end(text: str, start: int) -> int:
    """Index just past the `)` closing the `$(` whose body begins at start."""
    depth = 1
    i = start
    while i < len(text) and depth:
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
        i += 1
    return i


def lex(text: str) -> Lexed:
    out = Lexed()
    word: List[str] = []
    in_word = False
    pending_heredocs: List[str] = []
    i = 0

    def flush() -> None:
        nonlocal in_word
        if in_word:
            out.tokens.append(("".join(word), False))
            word.clear()
            in_word = False

    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            if text[i + 1] != "\n":
                word.append(text[i + 1])
                in_word = True
            i += 2
        elif ch == "'":
            end = text.find("'", i + 1)
            end = len(text) if end < 0 else end
            word.append(text[i + 1 : end])
            in_word = True
            i = end + 1
        elif ch == '"':
            i += 1
            in_word = True
            while i < len(text) and text[i] != '"':
                if text[i] == "\\" and i + 1 < len(text):
                    word.append(text[i + 1])
                    i += 2
                elif text.startswith("$(", i):
                    end = _substitution_end(text, i + 2)
                    out.substitutions.append(text[i + 2 : end - 1])
                    i = end
                else:
                    word.append(text[i])
                    i += 1
            i += 1
        elif text.startswith("$(", i):
            end = _substitution_end(text, i + 2)
            out.substitutions.append(text[i + 2 : end - 1])
            in_word = True
            i = end
        elif ch == "`":
            end = text.find("`", i + 1)
            end = len(text) if end < 0 else end
            out.substitutions.append(text[i + 1 : end])
            in_word = True
            i = end + 1
        elif ch == "\n":
            flush()
            out.tokens.append(("\n", True))
            i += 1
            for delimiter in pending_heredocs:
                body: List[str] = []
                while i < len(text):
                    newline = text.find("\n", i)
                    newline = len(text) if newline < 0 else newline
                    line = text[i:newline]
                    i = newline + 1
                    if line.strip() == delimiter:
                        break
                    body.append(line)
                out.heredocs.append("\n".join(body))
            pending_heredocs = []
        elif ch.isspace():
            flush()
            i += 1
        elif ch == "#" and not in_word:
            newline = text.find("\n", i)
            i = len(text) if newline < 0 else newline
        else:
            operator = next(
                (op for op in OPERATORS if text.startswith(op, i)), None
            )
            if operator is None:
                word.append(ch)
                in_word = True
                i += 1
                continue
            # `2>file`: the 2 is a file descriptor, not an argument.
            if operator[0] in "<>" and in_word and "".join(word).isdigit():
                word.clear()
                in_word = False
            flush()
            out.tokens.append((operator, True))
            i += len(operator)
            if operator == "<<":
                pending_heredocs.append(_heredoc_delimiter(text, i))
    flush()
    return out


def _heredoc_delimiter(text: str, start: int) -> str:
    """Read the delimiter word that follows `<<` (or `<<-`)."""
    match = re.match(r"-?\s*(\S+)", text[start:])
    return match.group(1).strip("'\"\\") if match else ""


# ------------------------------------------------------------------------
# Inline scripts.
# ------------------------------------------------------------------------

_THESIS_MENTION = re.compile(
    r"(?:^|[\s\"'(=/])latex-thesis"
    r"(?:/(?!(?:generated|review|build)(?:/|[\"'\s]|$))|[\"'\s),]|$)",
    re.MULTILINE,
)
_SCRIPT_WRITE = re.compile(
    r"open\([^,)]*,\s*(?:mode\s*=\s*)?[\"'][^\"']*[wax+]"
    r"|\.open\(\s*(?:mode\s*=\s*)?[\"'][^\"']*[wax+]"
    r"|write_text|write_bytes|\.write\(|writeFile|appendFile"
    r"|shutil\.|os\.(?:remove|unlink|rename|replace|rmdir)"
    r"|\.unlink\(|\.rename\(|\.rmdir\("
)
SHELLS = {"sh", "bash", "zsh", "dash"}
INTERPRETERS = {"python", "python3", "perl", "ruby", "node"}


def script_targets_thesis(text: str) -> bool:
    """Whether inline code both writes files and mentions the thesis."""
    return bool(_THESIS_MENTION.search(text) and _SCRIPT_WRITE.search(text))


# ------------------------------------------------------------------------
# Command rules.
# ------------------------------------------------------------------------

WRAPPERS = {
    "sudo",
    "env",
    "nohup",
    "time",
    "timeout",
    "nice",
    "ionice",
    "command",
    "exec",
    "stdbuf",
    "xargs",
}
EVERY_ARG_WRITTEN = {
    "rm",
    "rmdir",
    "unlink",
    "shred",
    "touch",
    "truncate",
    "mkdir",
    "chmod",
    "chown",
    "chgrp",
    "mv",
    "tee",
}
LAST_ARG_WRITTEN = {"cp", "install", "ln", "rsync", "scp"}
WRITING_COMMANDS = EVERY_ARG_WRITTEN | LAST_ARG_WRITTEN
ANCESTOR_DESTROYED = {"rm", "rmdir", "mv", "shred", "chmod", "chown", "chgrp"}


def _operands(args: Sequence[str]) -> List[str]:
    """Positional arguments that could be paths."""
    return [a for a in args if a and not a.startswith("-")]


def _path_part(word: str) -> Optional[str]:
    """The checkable prefix of a path word, or None if it is opaque."""
    word = word.replace("${HOME}", "~").replace("$HOME", "~")
    word = word.replace("${PWD}", ".").replace("$PWD", ".")
    match = re.search(r"[*?\[{]", word)
    if match:
        word = word[: match.start()]
        if not word:
            return "."
        if not word.endswith("/"):
            word = os.path.dirname(word) or "."
    if not word or "$" in word:
        return None
    return word


class Checker:
    """Walks a shell command and records the first thesis write it finds."""

    def __init__(self, root: Path = THESIS_ROOT) -> None:
        self.root = root
        self.cwd = "."
        self.mentions_thesis = False

    def kind(self, word: str) -> str:
        path = _path_part(word)
        return OUTSIDE if path is None else classify(path, self.cwd, self.root)

    def writes(self, word: str) -> bool:
        return self.kind(word) == PROTECTED

    def destroys(self, word: str) -> bool:
        return self.kind(word) in (PROTECTED, ANCESTOR)

    def check(self, command: str, cwd: str) -> Optional[str]:
        """Return why `command` must be refused, or None if it may run."""
        self.cwd = cwd
        return self._walk(command)

    def _walk(self, command: str) -> Optional[str]:
        lexed = lex(command)
        for inner in lexed.substitutions:
            reason = self._walk(inner)
            if reason:
                return reason
        words = [t for t, is_op in lexed.tokens if not is_op]
        self.mentions_thesis = any(self.destroys(w) for w in words)

        segment: List[str] = []
        stdin_file: Optional[str] = None
        tokens = lexed.tokens + [("\n", True)]
        index = 0
        while index < len(tokens):
            text, is_op = tokens[index]
            if is_op and text in WRITE_REDIRECTS:
                index += 1
                target = tokens[index][0] if index < len(tokens) else ""
                if not target.startswith("&") and self.writes(target):
                    return f"redirects output into {target}"
            elif is_op and text == "<":
                index += 1
                stdin_file = tokens[index][0] if index < len(tokens) else None
            elif is_op and text in ("<<", "<<<"):
                index += 1
            elif is_op:
                if text in SEPARATORS:
                    reason = self._segment(segment, stdin_file, lexed)
                    if reason:
                        return reason
                    segment, stdin_file = [], None
            else:
                segment.append(text)
            index += 1
        return None

    def _segment(
        self, words: List[str], stdin_file: Optional[str], lexed: Lexed
    ) -> Optional[str]:
        words = _strip_wrappers(words)
        if not words:
            return None
        name, args = os.path.basename(words[0]), words[1:]
        if name == "cd":
            operands = _operands(args)
            if operands:
                self.cwd = os.path.join(self.cwd, operands[0])
            return None
        if name in SHELLS:
            return self._shell(args, lexed)
        if name in INTERPRETERS and (
            name != "perl" or not _perl_in_place(args)
        ):
            return self._interpreter(args, lexed)
        if name == "git":
            return self._git(args, stdin_file)
        if name == "patch":
            return self._patch(args, stdin_file)
        if name == "find":
            return self._find(args)
        if name in ("tar", "unzip"):
            return self._extract(name, args)
        if name == "dd":
            for arg in args:
                if arg.startswith("of=") and self.writes(arg[3:]):
                    return f"dd writes {arg[3:]}"
            return None
        if name == "sed" or name == "perl" or name in ("awk", "gawk"):
            return self._in_place(name, args)
        return self._writer(name, args, words)

    def _writer(
        self, name: str, args: List[str], words: List[str]
    ) -> Optional[str]:
        if name not in WRITING_COMMANDS:
            return None
        operands = _operands(args)
        if name in EVERY_ARG_WRITTEN:
            if name in ("chmod", "chown", "chgrp"):
                operands = operands[1:]
            for operand in operands:
                if self.writes(operand) or (
                    name in ANCESTOR_DESTROYED and self.destroys(operand)
                ):
                    return f"{name} changes {operand}"
            if not operands and self.mentions_thesis:
                return f"{name} is fed thesis paths by xargs"
            return None
        for flag_index, arg in enumerate(args):
            if arg in ("-t", "--target-directory"):
                if flag_index + 1 < len(args) and self.writes(
                    args[flag_index + 1]
                ):
                    return f"{name} writes into {args[flag_index + 1]}"
        if operands and self.writes(operands[-1]):
            return f"{name} writes {operands[-1]}"
        return None

    def _in_place(self, name: str, args: List[str]) -> Optional[str]:
        if name == "sed":
            in_place = any(
                a == "--in-place"
                or a.startswith("--in-place=")
                or re.match(r"-[nrEsz]*i", a)
                for a in args
            )
        elif name == "perl":
            in_place = _perl_in_place(args)
        else:
            in_place = any(
                a == "inplace" or a == "-iinplace" for a in args
            ) or any(
                a == "-i" and i + 1 < len(args) and args[i + 1] == "inplace"
                for i, a in enumerate(args)
            )
        if not in_place:
            return None
        for operand in _operands(args):
            if self.writes(operand):
                return f"{name} edits {operand} in place"
        return None

    def _shell(self, args: List[str], lexed: Lexed) -> Optional[str]:
        for index, arg in enumerate(args):
            if re.fullmatch(r"-[a-z]*c[a-z]*", arg) and index + 1 < len(args):
                return self._nested(args[index + 1])
        for body in lexed.heredocs:
            reason = self._nested(body)
            if reason:
                return reason
        return None

    def _nested(self, command: str) -> Optional[str]:
        saved = self.mentions_thesis
        reason = self._walk(command)
        self.mentions_thesis = saved
        return reason

    def _interpreter(self, args: List[str], lexed: Lexed) -> Optional[str]:
        sources = list(lexed.heredocs)
        for index, arg in enumerate(args):
            if arg in ("-c", "-e", "-E") and index + 1 < len(args):
                sources.append(args[index + 1])
        for source in sources:
            if script_targets_thesis(source):
                return "inline script writes to the thesis"
        return None

    def _find(self, args: List[str]) -> Optional[str]:
        roots: List[str] = []
        for arg in args:
            if arg.startswith("-") or arg in ("(", "!"):
                break
            roots.append(arg)
        roots = roots or ["."]
        if not any(self.destroys(r) for r in roots):
            return None
        if "-delete" in args:
            return f"find -delete under {roots[0]}"
        for index, arg in enumerate(args):
            if arg in ("-exec", "-execdir", "-ok", "-okdir"):
                inner = os.path.basename(args[index + 1])
                rest = args[index + 2 :]
                if inner in WRITING_COMMANDS or (
                    inner in ("sed", "perl")
                    and any(re.match(r"-[a-zA-Z]*i", a) for a in rest)
                ):
                    return f"find -exec {inner} under {roots[0]}"
        return None

    def _extract(self, name: str, args: List[str]) -> Optional[str]:
        destination = self.cwd
        for index, arg in enumerate(args):
            if arg in ("-C", "--directory", "-d") and index + 1 < len(args):
                destination = args[index + 1]
            elif arg.startswith("--directory="):
                destination = arg.split("=", 1)[1]
        if name == "tar":
            flags = next((a for a in args if not a.startswith("--")), "")
            extracting = "--extract" in args or "x" in flags.lstrip("-")
            if not extracting:
                return None
        return (
            f"{name} extracts into {destination}"
            if self.writes(destination)
            else None
        )

    def _patch(
        self, args: List[str], stdin_file: Optional[str]
    ) -> Optional[str]:
        if "--dry-run" in args:
            return None
        source = stdin_file
        for index, arg in enumerate(args):
            if arg in ("-i", "--input") and index + 1 < len(args):
                source = args[index + 1]
            elif arg.startswith("--input="):
                source = arg.split("=", 1)[1]
        for operand in _operands(args):
            if self.writes(operand):
                return f"patch writes {operand}"
        return self._patch_file(source, "patch")

    def _patch_file(self, source: Optional[str], tool: str) -> Optional[str]:
        """Refuse a patch that touches protected files, or can't be read."""
        if source is None:
            return (
                f"{tool} reads a patch from stdin here"
                if self.writes(".") or self.mentions_thesis
                else None
            )
        try:
            with open(os.path.join(self.cwd, source), encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            return (
                f"{tool} would apply unreadable {source}"
                if self.destroys(source)
                else None
            )
        top = _git_toplevel(self.cwd) or self.cwd
        for match in re.finditer(
            r"^(?:(?:---|\+\+\+) (?:[ab]/)?|rename to |copy to )(\S+)",
            text,
            re.MULTILINE,
        ):
            target = match.group(1)
            if target == "/dev/null":
                continue
            if (
                classify(os.path.join(top, target), self.cwd, self.root)
                == PROTECTED
                or classify(target, self.cwd, self.root) == PROTECTED
            ):
                return f"{tool} would change {target}"
        return None

    def _git(
        self, args: List[str], stdin_file: Optional[str]
    ) -> Optional[str]:
        args = list(args)
        saved_cwd = self.cwd
        while args and args[0].startswith("-"):
            flag = args.pop(0)
            if flag == "-C" and args:
                self.cwd = os.path.join(self.cwd, args.pop(0))
            elif flag in ("-c", "--git-dir", "--work-tree") and args:
                args.pop(0)
        try:
            if not args:
                return None
            return self._git_subcommand(args[0], args[1:], stdin_file)
        finally:
            self.cwd = saved_cwd

    def _git_subcommand(
        self, sub: str, args: List[str], stdin_file: Optional[str]
    ) -> Optional[str]:
        if sub == "apply" or sub == "am":
            if any(a in ("--check", "--stat", "--numstat") for a in args):
                return None
            operands = _operands(args)
            source = operands[0] if operands else stdin_file
            return self._patch_file(source, f"git {sub}")
        if sub not in ("checkout", "restore", "reset", "rm", "mv", "stash"):
            if sub == "clean":
                return self._git_clean(args)
            return None
        if (
            sub == "stash"
            and args[:1]
            and args[0]
            in (
                "list",
                "show",
                "branch",
                "drop",
                "clear",
            )
        ):
            return None
        operands = _operands(args)
        for operand in operands:
            if sub in ("rm", "mv"):
                if self.destroys(operand):
                    return f"git {sub} changes {operand}"
            elif self.kind(operand) == PROTECTED:
                return f"git {sub} would overwrite {operand}"
        wide = (
            sub == "stash"
            or "--hard" in args
            or (sub in ("checkout", "restore") and "-f" in args)
            or (
                sub in ("checkout", "restore")
                and any(self.kind(o) == ANCESTOR for o in operands)
            )
        )
        if wide and _authored_changes(self.root, False):
            return f"git {sub} would discard uncommitted thesis changes"
        return None

    def _git_clean(self, args: List[str]) -> Optional[str]:
        operands = _operands(args)
        if any(self.kind(o) == PROTECTED for o in operands):
            return "git clean under the thesis"
        scope_covers_thesis = not operands or any(
            self.kind(o) == ANCESTOR for o in operands
        )
        removes_ignored = any(
            re.fullmatch(r"-[a-zA-Z]*[xX][a-zA-Z]*", a) for a in args
        )
        if scope_covers_thesis and _authored_changes(
            self.root, removes_ignored
        ):
            return "git clean would delete thesis files"
        return None


def _perl_in_place(args: Iterable[str]) -> bool:
    return any(re.match(r"-[a-zA-Z]*i", a) for a in args)


def _strip_wrappers(words: List[str]) -> List[str]:
    """Drop `FOO=bar`, `sudo`, `env -i`, `timeout 5` and so on."""
    index = 0
    while index < len(words):
        word = words[index]
        if re.match(r"[A-Za-z_][A-Za-z0-9_]*=", word):
            index += 1
        elif os.path.basename(word) in WRAPPERS:
            index += 1
            while index < len(words) and (
                words[index].startswith("-")
                or re.fullmatch(r"[0-9.]+[smhd]?", words[index])
            ):
                index += 1
        else:
            break
    return words[index:]


def _git_toplevel(cwd: str) -> Optional[str]:
    current = os.path.realpath(cwd)
    while True:
        if os.path.exists(os.path.join(current, ".git")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent


def _authored_changes(root: Path, include_ignored: bool) -> bool:
    """Whether git holds thesis work that a wide command could destroy."""
    if not root.is_dir():
        return False
    argv = ["git", "-C", str(root), "status", "--porcelain", "--no-renames"]
    if include_ignored:
        argv.append("--ignored")
    try:
        output = subprocess.run(
            argv + ["--", "."],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return True  # cannot tell, so assume there is work to protect
    for line in output.splitlines():
        path = line[3:].strip().strip('"')
        relative = re.sub(r"^.*?latex-thesis/", "", path)
        if relative.split("/", 1)[0] not in WRITABLE_DIRS:
            return True
    return False


# ------------------------------------------------------------------------
# Hook entry point.
# ------------------------------------------------------------------------

FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def refusal(
    tool: str,
    tool_input: Mapping[str, object],
    cwd: str,
    root: Path = THESIS_ROOT,
) -> Optional[str]:
    """Why this tool call must be refused, or None if it may run."""
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path")
        if isinstance(path, str) and classify(path, cwd, root) == PROTECTED:
            return f"{tool} targets {path}"
        return None
    if tool == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str):
            return Checker(root).check(command, cwd)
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
        if "thesis" not in raw:
            print(f"thesis_guard: ignoring error: {exc}", file=sys.stderr)
            return 0
        reason = f"could not analyse this call ({exc})"
    if reason:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": (
                            f"Thesis guard: {reason}. {DENY_ADVICE}"
                        ),
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--hook"]:
        print("usage: thesis_guard.py --hook  (JSON event on stdin)")
        raise SystemExit(2)
    raise SystemExit(run_hook(sys.stdin.read()))
