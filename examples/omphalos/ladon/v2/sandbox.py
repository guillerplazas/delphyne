"""Positive-list snapshots and Linux namespaces for untrusted candidates.

Never bind the entire conda prefix: this repository lives inside it.
Neither the host home nor the parent repository/git history is exposed.
"""

from collections.abc import Iterable, Sequence
from pathlib import Path
import shutil
import sys

from runtime.paths import OMPHALOS_ROOT
from runtime.skills import SKILL_WHITELIST

from .artifacts import manifest, save
from .process import run

EDITABLE = (
    "prove_agentic.py",
    "runtime/pytanque_utils.py",
    "prompts/baselines/agentic/ProposeProofScriptAgentic.system.jinja",
    "prompts/baselines/agentic/ProposeProofScriptAgentic.instance.jinja",
)


def source_paths(root: Path = OMPHALOS_ROOT) -> list[str]:
    paths = {"prove_agentic.py", "prove_standard.py"}
    for folder, pattern in (
        ("runtime", "*.py"),
        ("ladon/v2", "*.py"),
        ("prompts/shared", "*.jinja"),
        ("prompts/baselines/agentic", "*.jinja"),
        ("prompts/baselines/standard", "*.jinja"),
    ):
        paths.update(
            str(p.relative_to(root)) for p in (root / folder).rglob(pattern)
        )
    paths.update(
        (
            "ladon/__init__.py",
            "ladon/v2/requirements.txt",
            "demos/agentic.demo.yaml",
            "demos/standard.demo.yaml",
        )
    )
    paths.update(
        (
            "tools/analysis/paired_evaluation.py",
            "obsolete/experiments/ace_sanitized/scope.py",
            "obsolete/experiments/ace_independent_audit/families.py",
        )
    )
    paths.update(
        "rocq_skills_data/plugins/rocq/skills/rocq/references/" + name + ".md"
        for name in SKILL_WHITELIST
    )
    return sorted(paths)


def snapshot(
    destination: Path, *, root: Path = OMPHALOS_ROOT, extra: Iterable[str] = ()
) -> dict[str, str]:
    if destination.exists():
        raise ValueError("A snapshot must have a new destination")
    files = manifest(root, [*source_paths(root), *extra])
    destination.mkdir(parents=True)
    for name in files:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, target)
    # Editable installs must not resolve the live framework from the host.
    # Freeze framework code/resources along with the Omphalos source.
    framework = OMPHALOS_ROOT.parents[1] / "src/delphyne"
    for item in sorted(framework.rglob("*")):
        if not item.is_file() or "__pycache__" in item.parts:
            continue
        name = ".framework/delphyne/" + str(item.relative_to(framework))
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(item, target)
    files.update(
        manifest(
            destination,
            [
                str(p.relative_to(destination))
                for p in (destination / ".framework").rglob("*")
                if p.is_file()
            ],
        )
    )
    (destination / ".rocq_cache").mkdir()
    (destination / "experiments/logs").mkdir(parents=True)
    save(destination / "snapshot.json", files)
    return files


def validate_changes(
    baseline: dict[str, str], candidate: Path
) -> dict[str, str]:
    # Enumerate the isolated snapshot, never the live repository/datasets.
    files = [
        str(p.relative_to(candidate))
        for p in candidate.rglob("*")
        if p.is_file() or p.is_symlink()
    ]
    files = [
        p for p in files if p != "snapshot.json" and not p.startswith(".git/")
    ]
    current = manifest(candidate, files)
    if set(current) != set(baseline):
        raise ValueError("Candidate created or deleted an unregistered file")
    changes = {p: sha for p, sha in current.items() if baseline[p] != sha}
    if not changes or any(p not in EDITABLE for p in changes):
        raise ValueError(
            "Empty candidate or change outside the editable surface"
        )
    return changes


def command(
    snapshot_dir: Path,
    scratch: Path,
    argv: Sequence[str],
    *,
    cwd: str = "/workspace",
) -> list[str]:
    bwrap = shutil.which("bwrap")
    if bwrap is None:
        raise RuntimeError(
            "bubblewrap is required; refusing unsandboxed execution"
        )
    snapshot_dir, scratch = snapshot_dir.resolve(), scratch.resolve()
    if snapshot_dir == scratch or scratch.is_relative_to(snapshot_dir):
        raise ValueError("Scratch must be outside the immutable snapshot")
    scratch.mkdir(parents=True, exist_ok=True)
    for name in ("home", "rocq", "logs"):
        (scratch / name).mkdir(exist_ok=True)
    cmd = [
        bwrap,
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--clearenv",
    ]
    mounts = [
        Path("/usr"),
        Path("/lib"),
        Path("/lib64"),
        Path(sys.prefix) / "lib",
        Path(sys.prefix) / "bin",
    ]
    pet = shutil.which("pet-server")
    if pet:
        switch = Path(pet).resolve().parent.parent
        mounts.extend(switch / name for name in ("bin", "lib", "share"))
        cmd += [
            "--setenv",
            "OCAMLFIND_CONF",
            str(switch / "lib/findlib.conf"),
            "--setenv",
            "OCAMLPATH",
            str(switch / "lib"),
            "--setenv",
            "OPAM_SWITCH_PREFIX",
            str(switch),
            "--setenv",
            "CAML_LD_LIBRARY_PATH",
            ":".join(
                str(switch / "lib" / name)
                for name in ("stublibs", "ocaml/stublibs", "ocaml")
            ),
        ]
    for path in dict.fromkeys(mounts):
        if path.exists():
            if OMPHALOS_ROOT.is_relative_to(path.resolve()):
                raise ValueError("Runtime mount would expose the repository")
            cmd += ["--ro-bind", str(path), str(path)]
    framework = snapshot_dir / ".framework"
    if framework.exists():
        cmd += ["--ro-bind", str(framework), "/framework"]
    cmd += [
        "--ro-bind",
        str(snapshot_dir),
        "/workspace",
        "--bind",
        str(scratch),
        "/scratch",
        "--bind",
        str(scratch / "rocq"),
        "/workspace/.rocq_cache",
        "--bind",
        str(scratch / "logs"),
        "/workspace/experiments/logs",
        "--tmpfs",
        "/tmp",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--chdir",
        cwd,
    ]
    safe_path = (
        ":".join(str(p) for p in mounts if p.name == "bin") + ":/usr/bin:/bin"
    )
    for key, value in {
        "PATH": safe_path,
        "HOME": "/scratch/home",
        "PYTHONPATH": "/workspace:/framework",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "LANG": "C.UTF-8",
        "OMPHALOS_MAX_STREAMS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
    }.items():
        cmd += ["--setenv", key, value]
    # Limits apply to the complete process tree. PID/user/network namespaces
    # prevent escape; file and address-space limits bound individual children.
    # No preexec_fn in this multithreaded parent.
    limiter = shutil.which("prlimit")
    if limiter is None:
        raise RuntimeError("prlimit is required for candidate resource limits")
    return [
        limiter,
        "--as=4294967296",
        "--fsize=67108864",
        "--nofile=256",
        "--cpu=660",
        "--",
        *cmd,
        "--",
        *argv,
    ]


def probe(snapshot_dir: Path, scratch: Path) -> dict[str, object]:
    source = (
        "import json,os,pathlib,socket; "
        "s=socket.socket(); s.settimeout(.1); "
        "print(json.dumps({'root_hidden': not pathlib.Path("
        + repr(str(OMPHALOS_ROOT))
        + ").exists(), "
        "'secret_absent': not any(k.endswith('API_KEY') for k in os.environ), "
        "'host_net_denied': s.connect_ex(('1.1.1.1',443)) != 0}))"
    )
    result = run(
        command(snapshot_dir, scratch, [sys.executable, "-c", source]),
        cwd=snapshot_dir,
        seconds=15,
    )
    import json

    if result.returncode:
        raise RuntimeError("Sandbox probe failed: " + result.stderr)
    checks: dict[str, object] = json.loads(result.stdout)
    if not all(v is True for v in checks.values()):
        raise RuntimeError("Sandbox isolation check failed")
    return checks
