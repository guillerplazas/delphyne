"""
Set up the thesis project: import the template, check the toolchain, and
install the Claude Code guard hook.

- `import ZIP` (`make thesis-import`) unpacks the KIT SDQ template into
  `latex-thesis/`. It only fills empty slots: an existing file is never replaced, so
  it cannot touch anything Guille has written.
- `doctor` (`make thesis-doctor`) checks the LaTeX tools and that every package
  the document loads is installed.
- `guard` (`make thesis-guard-setup`) adds the hook from `thesis_guard.py` to
  `~/.claude/settings.json`. Codex needs no install step beyond
  `make codex-setup`: its rule is part of the checked-in profile.

Makes no API calls.
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, cast

from tools.maintenance.thesis_guard import THESIS_ROOT, WRITABLE_DIRS

CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
GUARD_SCRIPT = Path(__file__).resolve().parent / "thesis_guard.py"
HOOK_MATCHER = "Edit|Write|MultiEdit|NotebookEdit|Bash"
PROVENANCE = "TEMPLATE_PROVENANCE.txt"

# Ours, not upstream's: if the template ships one, keep it beside ours.
OWN_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "latexmkrc",
    ".latexmkrc",
    ".gitignore",
}
TOOLS = ("pdflatex", "latexmk", "biber", "kpsewhich")


def hook_command(script: Path = GUARD_SCRIPT) -> str:
    """The hook line; a moved script must not turn into a blocked session.

    `python3 missing.py` exits 2, which Claude Code reads as "block this
    tool", so a missing script would stop every tool call. `agents_check`
    reports the missing script instead.
    """
    return f'[ ! -f "{script}" ] || exec python3 "{script}" --hook'


def hook_installed(settings_path: Path = CLAUDE_SETTINGS) -> bool:
    """Whether the settings file runs the guard on the right tools."""
    try:
        settings = json.loads(settings_path.read_text())
    except (OSError, ValueError):
        return False
    groups = settings.get("hooks", {}).get("PreToolUse", [])
    return any(
        group.get("matcher") == HOOK_MATCHER
        and any(h.get("command") == hook_command() for h in group["hooks"])
        for group in groups
        if "hooks" in group
    )


def install_guard(settings_path: Path = CLAUDE_SETTINGS) -> int:
    """Add the hook, keeping all other settings; backs up what it changes."""
    if hook_installed(settings_path):
        print(f"already installed: {settings_path}")
        return 0
    settings: dict[str, Any] = {}
    if settings_path.exists():
        try:
            settings = json.loads(settings_path.read_text())
        except ValueError as exc:
            print(f"refusing to edit unparsable {settings_path}: {exc}")
            return 1
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup = settings_path.with_name(f"settings.json.bak-{stamp}")
        shutil.copy2(settings_path, backup)
        print(f"backup: {backup}")
    hooks = cast(dict[str, Any], settings.setdefault("hooks", {}))
    groups = cast(list[dict[str, Any]], hooks.setdefault("PreToolUse", []))
    groups[:] = [g for g in groups if not _is_guard_group(g)]
    groups.append(
        {
            "matcher": HOOK_MATCHER,
            "hooks": [{"type": "command", "command": hook_command()}],
        }
    )
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps(settings, indent=2) + "\n")
    print(f"installed thesis guard hook in {settings_path}")
    print("running Claude Code sessions pick it up after a restart")
    return 0


def _is_guard_group(group: dict[str, Any]) -> bool:
    return any(
        "thesis_guard.py" in str(hook.get("command", ""))
        for hook in group.get("hooks", [])
    )


def _member_paths(names: list[str]) -> dict[str, PurePosixPath]:
    """Map each zip member to its path inside `latex-thesis/`.

    GitLab archives wrap everything in one `project-branch-sha/` directory,
    which is dropped. Refuses paths that would leave `latex-thesis/`.
    """
    parts = [PurePosixPath(n) for n in names]
    for part in parts:
        if part.is_absolute() or ".." in part.parts:
            raise ValueError(f"unsafe path in archive: {part}")
    tops = {p.parts[0] for p in parts if p.parts}
    has_files_at_top = any(
        len(p.parts) == 1 for p, n in zip(parts, names) if not n.endswith("/")
    )
    strip = len(tops) == 1 and not has_files_at_top
    return {
        name: PurePosixPath(*part.parts[1:]) if strip else part
        for name, part in zip(names, parts)
        if not name.endswith("/") and part.parts[(1 if strip else 0) :]
    }


def import_template(archive: Path, root: Path = THESIS_ROOT) -> int:
    """Unpack the template into `root` without replacing any file."""
    if not archive.is_file():
        print(f"no such file: {archive}")
        return 1
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive) as bundle:
        try:
            members = _member_paths(bundle.namelist())
        except ValueError as exc:
            print(f"refusing archive: {exc}")
            return 1
        targets: dict[str, Path] = {}
        for name, relative in members.items():
            if relative.parts[0] in (".git", ".github", ".gitlab-ci.yml"):
                continue
            target = root / relative
            if str(relative) in OWN_FILES:
                target = root / f"{relative}.upstream"
            targets[name] = target
        existing = [t for t in targets.values() if t.exists()]
        if existing:
            print("refusing to overwrite existing files, nothing imported:")
            for path in existing:
                print(f"  {path}")
            return 1
        for name, target in targets.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(bundle.read(name))
    (root / PROVENANCE).write_text(
        "Imported from the KIT SDQ thesis template by "
        "`make thesis-import`.\n"
        "Source: https://gitlab.kit.edu/kit/kastel/sdq/dokumentvorlagen/"
        "abschlussarbeiten\n"
        f"Archive: {archive.name}\n"
        f"SHA-256: {digest}\n"
        f"Imported: {time.strftime('%Y-%m-%d')}\n"
    )
    print(f"imported {len(targets)} files into {root}")
    for path in sorted(targets.values()):
        print(f"  {path.relative_to(root)}")
    print("next: make thesis-doctor && make thesis")
    return 0


_PACKAGE_RE = re.compile(
    r"^[^%\n]*\\(?:usepackage|RequirePackage)\s*(?:\[[^\]]*\]\s*)?\{([^}]*)\}",
    re.MULTILINE,
)


def required_packages(root: Path = THESIS_ROOT) -> set[str]:
    """Package names loaded by the document's own `.tex`, `.cls`, `.sty`."""
    names: set[str] = set()
    for pattern in ("*.tex", "*.cls", "*.sty", "sections/*.tex"):
        for path in root.glob(pattern):
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in _PACKAGE_RE.finditer(text):
                names.update(n.strip() for n in match.group(1).split(","))
    return {n for n in names if n and "#" not in n}


def doctor(root: Path = THESIS_ROOT) -> int:
    """Report the toolchain and any missing packages."""
    problems = 0
    for tool in TOOLS:
        path = shutil.which(tool)
        if path is None:
            print(f"FAIL {tool} is not on PATH")
            problems += 1
        else:
            print(f"ok   {tool}: {path}")
    if problems:
        return 1
    version = subprocess.run(
        ["pdflatex", "--version"], capture_output=True, text=True, check=False
    ).stdout.splitlines()[0]
    print(f"ok   {version}")
    if not (root / "thesis.tex").exists():
        print("note template not imported yet: run make thesis-import ZIP=…")
        return 0
    local = {p.stem for p in root.glob("*.sty")}
    for name in sorted(required_packages(root) - local):
        found = subprocess.run(
            ["kpsewhich", f"{name}.sty"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if not found:
            print(f"FAIL LaTeX package {name} is not installed")
            problems += 1
    if problems:
        print(f"\n{problems} package(s) missing; see latex-thesis/README.md.")
        return 1
    print("ok   every package the document loads is installed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    importer = commands.add_parser("import", help="unpack the template zip")
    importer.add_argument("zip", type=Path)
    commands.add_parser("doctor", help="check the LaTeX toolchain")
    commands.add_parser("guard", help="install the Claude Code hook")
    args = parser.parse_args()
    if args.command == "import":
        return import_template(args.zip)
    if args.command == "doctor":
        return doctor()
    return install_guard()


__all__ = ["WRITABLE_DIRS", "hook_command", "hook_installed", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
