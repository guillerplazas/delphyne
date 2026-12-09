"""
Check the invariants that let two agent harnesses share one project.

Since 2026-09-08 omphalos is worked on from both Claude Code and Codex
CLI. Neither harness reads the other's files, so the shared state is
held together by three symlinks and one config file:

1. `AGENTS.md` is the canonical instruction file in each of the four
   scopes (repository root, `examples/omphalos`, `examples/omphalos/
   ladon`, `examples/omphalos/latex-thesis`), and `CLAUDE.md` beside it is a symlink to it. Claude Code
   auto-loads `CLAUDE.md`, Codex auto-loads `AGENTS.md`, and both get
   the same bytes.
2. `memory/` holds the durable cross-session facts, and Claude Code's
   own memory directory is a symlink to it.
3. `.codex/config.toml` is the omphalos Codex profile, symlinked to
   `~/.codex/omphalos.config.toml` by `tools/maintenance/codex_setup.py`.

Every one of those is a symlink, and the failure mode is silent: a
`cp -r`, an `rsync` without `-l`, or an editor that "saves a copy"
turns a link into a regular file, the two names drift apart, and the
next session on the other harness reads stale instructions without any
error. Hence this guard, in `make test-unit`. It makes no API calls and
does not need either CLI installed.

It also confirms that both adapters of the thesis guard are in place (see
`thesis_guard.py`), since removing one would otherwise go unnoticed.

Three checks keep the instruction text from regrowing (2026-11-17, context
cuts step 3, `docs/context_cuts_discussion_20261116.md` §9):

- Scope bytes. Codex concatenates every `AGENTS.md` from the repository
  root down to the working directory and silently drops whatever exceeds
  `project_doc_max_bytes`. The omphalos profile and the base config set
  65,536; a session without either uses the 32,768 default. Above 32,768 a
  scope warns; above 60,000 it fails.
- Memory index. `memory/MEMORY.md` holds one short tagged line per memory,
  pointing at an existing file, plus section headings; nothing else.
- Stale labels. No "Current/Active authorization" or "Latest" heading and no
  "see above/below" in any `AGENTS.md`: such phrases once made closed
  campaigns read as live rules.
"""

from runtime.paths import OMPHALOS_ROOT
from tools.maintenance import reference_guard
from tools.maintenance.thesis_guard import THESIS_ROOT, WRITABLE_DIRS
from tools.maintenance.thesis_setup import GUARD_SCRIPT, hook_installed

import argparse
import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

OMPHALOS = OMPHALOS_ROOT
REPO = OMPHALOS.parent.parent
HOME = Path.home()

# The directories that carry an AGENTS.md / CLAUDE.md pair.
SCOPES: tuple[Path, ...] = (REPO, OMPHALOS, OMPHALOS / "ladon", THESIS_ROOT)

MEMORY = OMPHALOS / "memory"
CLAUDE_MEMORY = (
    HOME / ".claude" / "projects" / str(REPO).replace("/", "-") / "memory"
)
CODEX_PROFILE = OMPHALOS / ".codex" / "config.toml"
CODEX_PROFILE_LINK = HOME / ".codex" / "omphalos.config.toml"
GIT_EXCLUDE = REPO / ".git" / "info" / "exclude"

# A token-shaped literal: long, unbroken, not a filesystem path.
_SECRET_RE = re.compile(r"sk-[A-Za-z0-9]|[A-Za-z0-9_\-]{40,}")

# Codex's default `project_doc_max_bytes`, which still applies to a session
# started without the omphalos profile or the base-config override.
SCOPE_WARN_BYTES = 32_768
# Fail with a margin below the 65,536 set in `.codex/config.toml`.
SCOPE_FAIL_BYTES = 60_000

INDEX_LINE_MAX = 160
_INDEX_LINE_RE = re.compile(r"^- \[[^\]]+\]\(([^)\s]+\.md)\) — \[[^\]]+\] \S")
_STALE_HEADING_RE = re.compile(
    r"^#+ .*\b(current authori[sz]ation|active authori[sz]ation|latest)\b",
    re.IGNORECASE,
)
_STALE_REFERENCE_RE = re.compile(r"\bsee (above|below)\b", re.IGNORECASE)


@dataclass
class Report:
    """Accumulated outcome of the checks."""

    problems: list[str]
    notes: list[str]
    warnings: list[str] = field(default_factory=list[str])

    def fail(self, msg: str) -> None:
        self.problems.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def check_instruction_files(report: Report) -> None:
    """`AGENTS.md` real, `CLAUDE.md` a symlink pointing at it."""
    for scope in SCOPES:
        rel = scope.relative_to(REPO) if scope != REPO else Path(".")
        agents, claude = scope / "AGENTS.md", scope / "CLAUDE.md"
        if not agents.is_file() or agents.is_symlink():
            report.fail(f"{rel}: AGENTS.md is missing or is not a file")
            continue
        if not agents.read_text().strip():
            report.fail(f"{rel}: AGENTS.md is empty")
        if not claude.is_symlink():
            kind = "a regular file" if claude.exists() else "missing"
            report.fail(
                f"{rel}: CLAUDE.md is {kind}; it must be a symlink "
                f"(cd {scope} && rm -f CLAUDE.md && ln -s AGENTS.md "
                f"CLAUDE.md)"
            )
        elif claude.resolve() != agents.resolve():
            report.fail(
                f"{rel}: CLAUDE.md points at {claude.resolve()}, "
                f"not at its own AGENTS.md"
            )
        else:
            report.note(f"{rel}: AGENTS.md + CLAUDE.md symlink")


def check_memory(report: Report) -> None:
    """Memory lives in the tree; Claude Code reaches it by symlink."""
    index = MEMORY / "MEMORY.md"
    if not index.is_file() or not index.read_text().strip():
        report.fail(f"{index} is missing or empty")
        return
    skip = {"MEMORY.md", "README.md"}
    entries = len([f for f in MEMORY.glob("*.md") if f.name not in skip])
    report.note(f"memory/: index + {entries} entries")
    if not (HOME / ".claude").is_dir():
        report.note("~/.claude absent: Claude Code memory link not checked")
        return
    if not CLAUDE_MEMORY.is_symlink():
        kind = "a real directory" if CLAUDE_MEMORY.exists() else "missing"
        report.fail(
            f"Claude Code memory dir is {kind}; it must be a symlink "
            f"(rm -rf {CLAUDE_MEMORY} && ln -s {MEMORY} {CLAUDE_MEMORY})"
        )
    elif CLAUDE_MEMORY.resolve() != MEMORY.resolve():
        report.fail(
            f"Claude Code memory dir points at {CLAUDE_MEMORY.resolve()}, "
            f"not at {MEMORY}"
        )
    else:
        report.note("Claude Code memory dir -> memory/")


def check_codex_profile(report: Report) -> None:
    """The profile parses, holds no secret, and is installed."""
    if not CODEX_PROFILE.is_file():
        report.fail(f"{CODEX_PROFILE} is missing")
        return
    text = CODEX_PROFILE.read_text()
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        report.fail(f"{CODEX_PROFILE} does not parse as TOML: {exc}")
        return
    for lineno, line in enumerate(text.splitlines(), 1):
        value = line.split("=", 1)[1] if "=" in line else ""
        if "/" in value or line.lstrip().startswith("#"):
            continue
        if _SECRET_RE.search(value):
            report.fail(
                f".codex/config.toml:{lineno} looks like a credential; "
                f"keys are inherited from the shell, never stored"
            )
    report.note(".codex/config.toml: parses, no credential literal")
    if not (HOME / ".codex").is_dir():
        report.note("~/.codex absent: Codex profile link not checked")
        return
    if not CODEX_PROFILE_LINK.is_symlink():
        kind = "a real file" if CODEX_PROFILE_LINK.exists() else "missing"
        report.fail(f"{CODEX_PROFILE_LINK} is {kind}; run `make codex-setup`")
    elif CODEX_PROFILE_LINK.resolve() != CODEX_PROFILE.resolve():
        report.fail(
            f"{CODEX_PROFILE_LINK} points at "
            f"{CODEX_PROFILE_LINK.resolve()}, not at {CODEX_PROFILE}"
        )
    else:
        report.note("~/.codex/omphalos.config.toml -> .codex/config.toml")


def check_git_exclude(report: Report) -> None:
    """The local-only files stay out of `git status`."""
    if not GIT_EXCLUDE.is_file():
        report.note("no .git/info/exclude: exclusions not checked")
        return
    listed = {
        line.strip()
        for line in GIT_EXCLUDE.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }
    wanted = ("AGENTS.md", "examples/omphalos/memory/")
    missing = [entry for entry in wanted if entry not in listed]
    if missing:
        report.fail(
            f".git/info/exclude is missing {', '.join(missing)} "
            f"(local-only files would show up in git status)"
        )
    else:
        report.note(".git/info/exclude: local-only files excluded")


def check_reference_guard(report: Report) -> None:
    """Agent sessions stay away from the reference proofs. Claude Code
    only: Codex has no adapter (`reference_guard.py` says why)."""
    if not reference_guard.GUARD_SCRIPT.is_file():
        report.fail(f"{reference_guard.GUARD_SCRIPT} is missing")
    if (HOME / ".claude").is_dir():
        if reference_guard.hook_installed():
            report.note("Claude Code: reference guard hook installed")
        else:
            report.fail(
                "Claude Code reference guard hook is not installed; "
                "run `make reference-guard-setup`"
            )
    else:
        report.note("~/.claude absent: reference guard hook not checked")


def check_thesis_guard(report: Report) -> None:
    """Agents stay out of the thesis on both harnesses."""
    if not GUARD_SCRIPT.is_file():
        report.fail(f"{GUARD_SCRIPT} is missing")
    if (HOME / ".claude").is_dir():
        if hook_installed():
            report.note("Claude Code: thesis guard hook installed")
        else:
            report.fail(
                "Claude Code thesis guard hook is not installed; "
                "run `make thesis-guard-setup`"
            )
    else:
        report.note("~/.claude absent: thesis guard hook not checked")
    try:
        profile = tomllib.loads(CODEX_PROFILE.read_text())
    except (OSError, tomllib.TOMLDecodeError):
        return  # check_codex_profile has already reported this
    rules = (
        profile.get("permissions", {})
        .get("omphalos", {})
        .get("filesystem", {})
    )
    wanted = {str(THESIS_ROOT): "read"}
    wanted |= {str(THESIS_ROOT / name): "write" for name in WRITABLE_DIRS}
    active = profile.get("default_permissions") == "omphalos"
    if "sandbox_mode" in profile or not active:
        report.fail(
            ".codex/config.toml must set default_permissions and not "
            "sandbox_mode, or Codex ignores the thesis rule"
        )
    elif any(rules.get(path) != mode for path, mode in wanted.items()):
        report.fail(
            f".codex/config.toml: thesis rules must be exactly {wanted}"
        )
    else:
        report.note("Codex profile: thesis read-only outside working dirs")


def scope_chain(scope: Path, scopes: Sequence[Path]) -> list[Path]:
    """The `AGENTS.md` files Codex concatenates when working in `scope`."""
    return [
        s / "AGENTS.md"
        for s in sorted(scopes, key=lambda p: len(p.parts))
        if scope == s or scope.is_relative_to(s)
    ]


def check_scope_bytes(
    report: Report,
    scopes: Sequence[Path] = SCOPES,
    repo: Path = REPO,
    warn_at: int = SCOPE_WARN_BYTES,
    fail_at: int = SCOPE_FAIL_BYTES,
) -> None:
    """Each scope's concatenated `AGENTS.md` stays below the Codex limit."""
    for scope in scopes:
        if scope == repo:
            continue  # its chain is a prefix of every other chain
        chain = scope_chain(scope, scopes)
        size = sum(f.stat().st_size for f in chain if f.is_file())
        rel = scope.relative_to(repo)
        if size > fail_at:
            report.fail(
                f"{rel}: AGENTS.md chain is {size:,} B, over {fail_at:,}; "
                f"cut or move text (Codex truncates silently)"
            )
        elif size > warn_at:
            report.warn(
                f"{rel}: AGENTS.md chain is {size:,} B, over Codex's default "
                f"{warn_at:,}; a session without `-p omphalos` and without "
                f"the base-config override is truncated"
            )
        else:
            report.note(f"{rel}: AGENTS.md chain {size:,} B")


def check_memory_index(
    report: Report,
    memory: Path = MEMORY,
    max_len: int = INDEX_LINE_MAX,
) -> None:
    """One short tagged line per memory, each pointing at an existing file."""
    index = memory / "MEMORY.md"
    if not index.is_file():
        return  # check_memory has already reported this
    bad = 0
    for lineno, line in enumerate(index.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        match = _INDEX_LINE_RE.match(line)
        where = f"memory/MEMORY.md:{lineno}"
        if match is None:
            report.fail(
                f"{where}: not `- [Title](file.md) — [tag] hook`; "
                f"the index holds pointers only"
            )
            bad += 1
        elif not (memory / match.group(1)).is_file():
            report.fail(f"{where}: {match.group(1)} does not exist")
            bad += 1
        elif len(line) > max_len:
            report.fail(
                f"{where}: {len(line)} characters, over {max_len}; "
                f"move detail into the memory file"
            )
            bad += 1
    if not bad:
        report.note(f"memory/MEMORY.md: tagged lines <= {max_len} chars")


def check_stale_labels(
    report: Report, scopes: Sequence[Path] = SCOPES, repo: Path = REPO
) -> None:
    """No campaign label or positional reference that can go stale."""
    bad = 0
    for scope in scopes:
        agents = scope / "AGENTS.md"
        if not agents.is_file():
            continue
        rel = agents.relative_to(repo)
        for lineno, line in enumerate(agents.read_text().splitlines(), 1):
            if _STALE_HEADING_RE.match(line):
                report.fail(
                    f"{rel}:{lineno}: heading labels a campaign as current; "
                    f"keep one dated *In force* block, closed blocks in history"
                )
                bad += 1
            if _STALE_REFERENCE_RE.search(line):
                report.fail(
                    f"{rel}:{lineno}: 'see above/below' goes stale; name the "
                    f"section instead"
                )
                bad += 1
    if not bad:
        report.note("AGENTS.md files: no stale labels")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check the dual-harness invariants (AGENTS.md/CLAUDE.md "
            "symlinks, shared memory, Codex profile). No API calls."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="accepted for symmetry with the other guards; the tool "
        "never writes anything",
    )
    parser.parse_args()
    report = Report(problems=[], notes=[])
    check_instruction_files(report)
    check_memory(report)
    check_codex_profile(report)
    check_git_exclude(report)
    check_thesis_guard(report)
    check_reference_guard(report)
    check_scope_bytes(report)
    check_memory_index(report)
    check_stale_labels(report)
    for note in report.notes:
        print(f"ok   {note}")
    for warning in report.warnings:
        print(f"WARN {warning}")
    for problem in report.problems:
        print(f"FAIL {problem}")
    if report.problems:
        print(f"\n{len(report.problems)} dual-harness invariant(s) broken.")
        return 1
    print("\nDual-harness invariants hold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
