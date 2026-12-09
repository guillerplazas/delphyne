"""
The sealed store of reference proofs (`reference_proofs/`).

Why this exists: the ACE paper (Zhang et al., arXiv 2510.04618) also
evaluates a setting in which the Reflector is shown a known-correct
answer ("GT labels"). In this project that answer is a checked Rocq
proof of a training problem the solver failed. The store holds one such
proof per open problem, so that the setting can be tested without a paid
teacher, and so that no oracular program can come by a proof outside a
logged release.

How it is kept:

- A proof enters the store only after the independent re-check accepts
  it (`experiments/fresh/recheck.py`: sandboxed `rocq compile`, the
  assumptions against the allow-list, `coqchk`). A statement that is
  false as written enters as a refutation, checked the same way
  (`refute`).
- It is stored encrypted with GnuPG to a public key
  (`reference_proofs/keys/<part>.pub.asc`). The solver and the ACE
  roles reach the disk only through Rocq commands, and those can
  neither decrypt nor load a sealed file. A plain proof file could be
  run by a model-issued `Load`: the Rocq tools pass commands unfiltered.
- The private keys lie outside the project (`secret_home`) and have no
  passphrase by default, so that sealing, auditing, scanning and the
  release to a listed experiment's learner run unattended. This stops
  programs, not an agent session that sets out to decrypt: those are
  bound by the
  rule in `AGENTS.md` and by the hook of
  `tools/maintenance/reference_guard.py`. Guille can add a passphrase
  (`gpg --passwd`) or move the keys away at any time; every command
  then asks for it.
- Two parts, two keys. **fit** (trainX, the adaptation pool, the
  original 60 problems: the 200 problems books are learned on) may be
  released. **check** (validationX and ladonX, 80 problems) is never
  released: it serves the provability audit and the scan. testX, the
  ACE challenge and the reserve are not in the store, and nothing here
  can name them.
- One reader: the Reflector of a listed experiment, as in the ACE
  paper, where the Reflector alone is shown the correct answer.
  `release` is a function, not a command. It works only for a run
  inside a campaign named in `EXPERIMENTS.txt`, returns the proofs in
  memory to the learner, and writes no file. The learner puts a proof
  into the Reflector's request next to `REFLECTOR_MARK` and gives it to
  no other role.
- `MANIFEST.jsonl` lists what is sealed, without any proof text.
  `RELEASES.jsonl` lists every release: date, experiment, run, role and
  problem names.
- `scan` is the proof that this held: a run records every request it
  sends (`cache.yaml`, the transport snapshots of what went to the
  gateway), and the scan looks for the proofs in those records. A proof
  written for the store may appear only in the run it was released to,
  and a released proof only in the Reflector's input.

Commands (run from `examples/omphalos`, either harness):

    python -m tools.maintenance.guarded -m tools.data.reference_proofs <cmd>

    keygen             Makes both key pairs (`--passphrase` protects
                       them; then only Guille can read the store).
    harvest <dir>      Collects re-checked proofs of open problems from
                       old runs into the plain working folder <dir>.
    verify <dir>       Re-checks every working file of <dir>; seals
                       nothing and needs no key.
    seal <dir>         Re-checks every working file of <dir> and
                       encrypts the accepted ones.
    status             Counts per part: proved, false as stated, open.
    audit              Decrypts in memory and re-checks everything.
    scan <root>        Looks for reference proofs in the records below
                       <root>; one outside a Reflector's input of the
                       run it was released to fails.
    backup <dir>       Exports the private keys to one file in <dir>,
                       outside the project, after trying that the copy
                       opens the store.
    seal-file <path>   Encrypts any file to the fit key (a transcript).

The working folder of `harvest`, `verify` and `seal` is plain text: keep
it out of the project tree (a session scratch folder) and delete it
after sealing. It holds, per problem, `<name>.proof` (the tactic body;
`Proof.`/`Qed.` optional), or `<name>.false` (a tactic body that proves
`False` from the problem's own statement), and optionally
`<name>.meta.json` (`source`, `origin`).

No model call. Shared by Claude Code and Codex CLI.
"""

# pyright: strict

import argparse
from collections.abc import Generator, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
import fcntl
import getpass
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Literal, cast

import yaml

from experiments.common import omphalos_launch as ol
from experiments.fresh import panels
from experiments.fresh.campaign import CAMPAIGNS
from experiments.fresh import recheck as rc
from ladon.v2 import verifier
from ladon.v2.artifacts import digest, file_sha
from ladon.v2.process import run
from ladon.v2.sandbox import command
from runtime.development_only import forbidden
from runtime.proof_safety import UnsafeProof, proof_body
from runtime.paths import OMPHALOS_ROOT
import runtime.pytanque_utils as pt

Part = Literal["fit", "check"]

PARTS: dict[Part, tuple[str, ...]] = {
    "fit": ("fit_design", "fit_screen"),
    "check": ("check",),
}
"""Part to the panels of `experiments/fresh/panels.py` it is made of."""

STORE = OMPHALOS_ROOT / "reference_proofs"
MANIFEST = "MANIFEST.jsonl"
RELEASES = "RELEASES.jsonl"
EXPERIMENTS = "EXPERIMENTS.txt"
"""The campaigns that may be given reference proofs, in the store. A
name is added when Guille authorizes the experiment; the file is
tracked, so every change to it shows in the history."""

REFLECTOR_MARK = "Reference proof (ground truth, for the Reflector only):"
"""The line the Reflector's prompt of a ground-truth run puts in the
same message as a released proof. Only that template may hold it. `scan`
accepts a released proof in a recorded string that also holds this line
and nowhere else."""

KEY_BACKUP = "reference_gnupg-backup"
"""Stem of a key backup's file name. It starts with the key folder's
name, which is what the guard of agent sessions looks for."""

HARVEST_ROOTS = (
    "experiments/output",
    "experiments/campaigns",
    "obsolete/experiments/output",
    "obsolete/experiments/campaigns",
    "obsolete/experiments/previous",
)
"""Where old runs keep `configs/<cell>/result.yaml`. A cell is read only
if one `__` segment of its name is an open problem, so cells of closed
problems are never opened."""

CANDIDATES = 6
"""Old proofs tried per problem by `harvest`, shortest first."""

SCAN_MIN_CHARS = 60
"""A sealed proof shorter than this (`lia.`) cannot be told from chance
in a scan and is skipped."""

SCAN_SUFFIXES = (".yaml", ".yml", ".json", ".jsonl", ".md", ".txt", ".jinja")
"""Records a scan reads, each also when compressed (`.gz`)."""
SCAN_MAX_BYTES = 64 * 1024 * 1024


class StoreError(RuntimeError):
    """The store refused an operation; nothing was written."""


#####
##### Problems
#####


def problems() -> dict[str, tuple[Part, panels.Problem]]:
    """Every open problem by name, with its part."""
    found: dict[str, tuple[Part, panels.Problem]] = {}
    for part, names in PARTS.items():
        for panel_name in names:
            for problem in panels.panel(panel_name).values():
                if problem.name in found:
                    raise StoreError(
                        f"{problem.name} is in two panels of the store"
                    )
                found[problem.name] = (part, problem)
    return found


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


#####
##### GnuPG
#####


def secret_home() -> Path:
    """The GnuPG folder with the private keys, outside the project."""
    raw = os.environ.get("OMPHALOS_REFERENCE_GNUPG")
    return (
        Path(raw).expanduser()
        if raw
        else Path.home() / ".config" / "omphalos" / "reference_gnupg"
    )


def key_uid(part: Part) -> str:
    return f"omphalos reference proofs ({part})"


def key_file(store: Path, part: Part) -> Path:
    return store / "keys" / f"{part}.pub.asc"


def sealed_file(store: Path, part: Part, name: str) -> Path:
    return store / "sealed" / part / f"{name}.gpg"


def _gpg(home: Path, args: Sequence[str], data: bytes) -> bytes:
    done = subprocess.run(
        ["gpg", "--homedir", str(home), "--batch", "--no-tty", *args],
        input=data,
        capture_output=True,
    )
    if done.returncode:
        raise StoreError(
            "gpg failed: " + done.stderr.decode(errors="replace").strip()
        )
    return done.stdout


def _stop_agent(home: Path) -> None:
    """No agent process, and no passphrase, outlives a command."""
    subprocess.run(
        ["gpgconf", "--homedir", str(home), "--kill", "gpg-agent"],
        capture_output=True,
    )


def encrypt(plain: bytes, public_key: Path) -> bytes:
    """`plain` encrypted to the key in `public_key`. Uses a throwaway
    GnuPG folder: no keyring of the user is read or written."""
    if not public_key.exists():
        raise StoreError(f"No public key at {public_key}: run `keygen` first.")
    with tempfile.TemporaryDirectory(prefix="omphalos-seal-") as home:
        try:
            return _gpg(
                Path(home),
                [
                    "--trust-model",
                    "always",
                    "--recipient-file",
                    str(public_key),
                    "--encrypt",
                ],
                plain,
            )
        finally:
            _stop_agent(Path(home))


def decrypt(sealed: Path, home: Path, passphrase: str | None = None) -> bytes:
    """The plain content of `sealed`, in memory only. `passphrase` is
    for a protected key; a key without one needs none."""
    try:
        return _gpg(
            home,
            [
                "--pinentry-mode",
                "loopback",
                "--passphrase-fd",
                "0",
                "--decrypt",
                str(sealed),
            ],
            ((passphrase or "") + "\n").encode(),
        )
    finally:
        _stop_agent(home)


def needs_passphrase(store: Path, part: Part, home: Path) -> bool:
    """Whether the private key of `part` is protected. Found by trying:
    a probe sealed to the public key is opened without a passphrase."""
    with tempfile.TemporaryDirectory(prefix="omphalos-probe-") as folder:
        probe = Path(folder) / "probe.gpg"
        probe.write_bytes(encrypt(b"probe", key_file(store, part)))
        try:
            decrypt(probe, home)
        except StoreError:
            return True
    return False


def keygen(
    store: Path, home: Path, passphrases: dict[Part, str] | None = None
) -> dict[Part, Path]:
    """One key pair per part in `home`; the public keys go to the store.
    Without `passphrases` the private keys are unprotected: programs can
    then read the store unattended (module docstring). Refuses to
    replace a key: proofs sealed to it would be orphaned."""
    for part in PARTS:
        if key_file(store, part).exists():
            raise StoreError(f"{key_file(store, part)} exists; not replaced.")
        if passphrases is not None and not passphrases[part]:
            raise StoreError("An empty passphrase protects nothing.")
    home.mkdir(parents=True, exist_ok=True)
    home.chmod(0o700)
    (home / "gpg-agent.conf").write_text(
        "default-cache-ttl 0\nmax-cache-ttl 0\n"
    )
    written: dict[Part, Path] = {}
    try:
        for part in PARTS:
            secret = passphrases[part] if passphrases is not None else ""
            _gpg(
                home,
                [
                    "--pinentry-mode",
                    "loopback",
                    "--passphrase-fd",
                    "0",
                    "--quick-generate-key",
                    key_uid(part),
                    "future-default",
                    "default",
                    "never",
                ],
                (secret + "\n").encode(),
            )
            public = _gpg(
                home, ["--armor", "--export", "=" + key_uid(part)], b""
            )
            if b"BEGIN PGP PUBLIC KEY BLOCK" not in public:
                raise StoreError(f"No public key exported for {part}.")
            target = key_file(store, part)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(public)
            written[part] = target
    finally:
        _stop_agent(home)
    return written


#####
##### Manifest and releases
#####


@dataclass(frozen=True)
class Entry:
    """One sealed problem. Holds no proof text."""

    name: str
    part: str
    status: str
    """`proved`, or `false`: the statement is false as written and the
    sealed record holds a checked refutation (`refute`)."""
    source: str
    """`old-run`: the proof was found in a run of this project and is
    not secret. `session`: written for the store and never stored plain."""
    file: str
    statement: str
    """sha256 of the statement file the proof was checked against."""
    sealed: str
    """sha256 of the encrypted file."""
    sealed_at: str
    verifier: str
    compiler: str
    checker: str


@contextmanager
def _locked(store: Path) -> Generator[None]:
    """Two sealing processes never interleave their manifest updates."""
    store.mkdir(parents=True, exist_ok=True)
    with (store / ".lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def read_manifest(store: Path) -> dict[str, Entry]:
    path = store / MANIFEST
    if not path.exists():
        return {}
    entries: dict[str, Entry] = {}
    for line in path.read_text().splitlines():
        if line.strip():
            entry = Entry(**cast(dict[str, Any], json.loads(line)))
            entries[entry.name] = entry
    return entries


def _write_lines(path: Path, lines: list[str]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text("".join(line + "\n" for line in lines))
    temporary.replace(path)


def _record(store: Path, entry: Entry) -> None:
    entries = read_manifest(store)
    entries[entry.name] = entry
    _write_lines(
        store / MANIFEST,
        [
            json.dumps(asdict(entries[name]), sort_keys=True)
            for name in sorted(entries)
        ],
    )


def read_releases(store: Path) -> list[dict[str, Any]]:
    path = store / RELEASES
    if not path.exists():
        return []
    return [
        cast(dict[str, Any], json.loads(line))
        for line in path.read_text().splitlines()
        if line.strip()
    ]


#####
##### Sealing
#####


def check(problem: panels.Problem, proof: str) -> dict[str, Any]:
    """The independent re-check's certificate for `proof`."""
    return rc.recheck(problem.file, problem.name, proof)


def refute(
    problem: panels.Problem, body: str, seconds: float = rc.SECONDS
) -> dict[str, Any]:
    """The certificate that a statement is false as written.

    The statement file is compiled unchanged, so the problem's admitted
    theorem is an assumption, and `body` must prove `False` after it.
    `passed` is true only if this compiles, the assumptions are the
    problem's own theorem plus allowed axioms, the theorem is among
    them (a proof of `False` that does not use it would refute the
    library, not the statement), and `coqchk` accepts the module. The
    statement is never parsed or restated: what is refuted is the
    benchmark's text."""
    source = (OMPHALOS_ROOT / problem.file).read_text()
    name = problem.name
    identity = dict(
        version=verifier.VERSION + "+refutation",
        source=digest(source),
        theorem=name,
        proof=digest(body),
        imports=pt.DEFAULT_EXTRA_IMPORTS,
    )
    result: dict[str, Any] = {"identity": identity, "passed": False}
    try:
        tactics = proof_body(body)
        compiler, checker = shutil.which("rocq"), shutil.which("coqchk")
        if compiler is None or checker is None:
            raise ValueError(
                "Independent Rocq compiler and coqchk are required"
            )
        result.update(
            compiler_sha=file_sha(Path(compiler).resolve()),
            checker_sha=file_sha(Path(checker).resolve()),
        )
        module = "LadonRefutation_" + digest(identity)[:24]
        generated = (
            "\n".join(pt.DEFAULT_EXTRA_IMPORTS)
            + "\n"
            + source
            + f"\nTheorem {name}_refuted : False.\nProof.\n"
            + tactics
            + f"\nQed.\nPrint Assumptions {name}_refuted.\n"
        )
        with tempfile.TemporaryDirectory(prefix="ladon-kernel-") as temp:
            root = Path(temp)
            source_dir, scratch = root / "source", root / "scratch"
            (source_dir / ".rocq_cache").mkdir(parents=True)
            (source_dir / "experiments/logs").mkdir(parents=True)
            scratch.mkdir()
            (scratch / f"{module}.v").write_text(generated)
            compiled = run(
                command(
                    source_dir,
                    scratch,
                    [compiler, "compile", "-q", f"{module}.v"],
                    cwd="/scratch",
                ),
                cwd=root,
                seconds=seconds,
            )
            result["compile"] = asdict(compiled)
            if (
                compiled.returncode
                or compiled.timed_out
                or compiled.output_limited
            ):
                return result
            used = verifier.assumptions(compiled.stdout)
            result["assumptions"] = sorted(used)
            if name not in used:
                raise ValueError("The refutation does not use the statement")
            extra = used - {name} - set(rc.allowed_axioms(source))
            if extra:
                raise ValueError(
                    "Unregistered assumptions: " + ", ".join(sorted(extra))
                )
            checked = run(
                command(
                    source_dir,
                    scratch,
                    [checker, "-silent", module],
                    cwd="/scratch",
                ),
                cwd=root,
                seconds=seconds - compiled.elapsed,
            )
            result["kernel"] = asdict(checked)
            result["passed"] = (
                checked.returncode == 0
                and not checked.timed_out
                and not checked.output_limited
            )
    except (ValueError, OSError, TimeoutError, UnsafeProof) as exc:
        result["error"] = str(exc)
    return result


def _put(
    store: Path,
    part: Part,
    problem: panels.Problem,
    payload: dict[str, Any],
    certificate: dict[str, Any] | None,
) -> Entry:
    plain = json.dumps(payload, indent=1, sort_keys=True).encode()
    cipher = encrypt(plain, key_file(store, part))
    target = sealed_file(store, part, problem.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(cipher)
    temporary.replace(target)
    statement = (OMPHALOS_ROOT / problem.file).read_bytes()
    entry = Entry(
        name=problem.name,
        part=part,
        status=str(payload["status"]),
        source=str(payload["source"]),
        file=problem.file,
        statement=_sha(statement),
        sealed=_sha(cipher),
        sealed_at=_now(),
        verifier=verifier.VERSION if certificate else "",
        compiler=str((certificate or {}).get("compiler_sha", "")),
        checker=str((certificate or {}).get("checker_sha", "")),
    )
    with _locked(store):
        _record(store, entry)
    return entry


def _meta(folder: Path, name: str) -> dict[str, str]:
    path = folder / f"{name}.meta.json"
    if not path.exists():
        return {"source": "session", "origin": ""}
    raw = cast(dict[str, Any], json.loads(path.read_text()))
    source = str(raw.get("source", "session"))
    if source not in ("session", "old-run"):
        raise StoreError(f"{path}: unknown source {source!r}")
    return {"source": source, "origin": str(raw.get("origin", ""))}


def _seal_one(job: tuple[str, str, str, bool]) -> tuple[str, str]:
    """Re-check one working file and, unless the job only verifies, seal
    it. Returns the name and a verdict: `sealed` (`accepted` when only
    verifying), or the reason it was refused."""
    store_text, folder_text, filename, only_verify = job
    store, folder = Path(store_text), Path(folder_text)
    name, _, kind = filename.rpartition(".")
    part, problem = problems()[name]
    text = (folder / filename).read_text()
    meta = _meta(folder, name)
    payload: dict[str, Any] = {
        "name": name,
        "part": part,
        "file": problem.file,
        "source": meta["source"],
        "origin": meta["origin"],
    }
    false = kind == "false"
    certificate = refute(problem, text) if false else check(problem, text)
    if not certificate.get("passed"):
        reason = certificate.get("error") or "the re-check did not pass"
        return name, f"refused: {reason}"
    if only_verify:
        return name, "accepted"
    payload.update(
        status="false" if false else "proved",
        proof=text,
        certificate=certificate,
    )
    _put(store, part, problem, payload, certificate)
    return name, "sealed"


def seal(
    folder: Path,
    *,
    store: Path = STORE,
    workers: int = 4,
    replace: bool = False,
    names: Sequence[str] | None = None,
    only_verify: bool = False,
) -> dict[str, str]:
    """Re-check and seal the working files of `folder`. A problem that is
    already sealed is skipped unless `replace`. Returns a verdict per
    problem; nothing is sealed for a refused one. With `only_verify`
    every file is re-checked and nothing is sealed: no key is needed."""
    known = problems()
    sealed = {} if only_verify else read_manifest(store)
    for part in PARTS:
        if not only_verify and not key_file(store, part).exists():
            raise StoreError(
                f"No public key at {key_file(store, part)}: "
                "run `keygen` first."
            )
    jobs: list[tuple[str, str, str, bool]] = []
    verdicts: dict[str, str] = {}
    seen: set[str] = set()
    for path in sorted(folder.iterdir()):
        if path.suffix not in (".proof", ".false"):
            continue
        name = path.stem
        if names is not None and name not in names:
            continue
        if name in seen:
            raise StoreError(f"{name} has both a proof and a refutation")
        seen.add(name)
        if name not in known:
            verdicts[name] = "refused: not an open problem"
        elif name in sealed and not replace:
            verdicts[name] = "kept: already sealed"
        else:
            jobs.append((str(store), str(folder), path.name, only_verify))
    if workers <= 1 or len(jobs) <= 1:
        verdicts.update(_seal_one(job) for job in jobs)
        return verdicts
    note = ol.lock_note(store, "reference-proofs-seal")
    with ol.stream_slots(
        workers, ol.default_max_streams(), wait=True, note=note
    ):
        with ProcessPoolExecutor(max_workers=workers) as pool:
            verdicts.update(pool.map(_seal_one, jobs))
    return verdicts


#####
##### Harvest of old runs
#####


def _cell_problem(cell: str, names: frozenset[str]) -> str | None:
    matches = [s for s in cell.split("__") if s in names]
    return matches[0] if len(matches) == 1 else None


def _old_proof(path: str) -> str | None:
    """The proof text a solved cell of an old run reports. Cells of
    other strategies (roles, repairs) report records, not proofs: only a
    text value is a candidate."""
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    try:
        with open(path) as handle:
            raw: Any = yaml.load(handle, Loader=loader)  # type: ignore[reportUnknownMemberType]
        outcome = cast(dict[str, Any], raw["outcome"]["result"])
        values = cast(list[Any], outcome.get("values") or [])
    except Exception:
        # Old runs hold results of many shapes and partial files.
        # Whatever is not a readable solved cell is no candidate.
        return None
    if not outcome.get("success") or not values:
        return None
    proof = values[0]
    if not isinstance(proof, str) or not proof.strip():
        return None
    return proof if len(proof) <= 20_000 else None


def candidates(
    roots: Sequence[Path], names: frozenset[str], workers: int
) -> dict[str, list[tuple[str, str]]]:
    """Per open problem, the distinct proofs old runs report for it, as
    (proof, result file), shortest first, at most `CANDIDATES`."""
    files: list[tuple[str, str]] = []
    for root in roots:
        if not root.exists():
            continue
        for result in root.rglob("configs/*/result.yaml"):
            text = str(result)
            if forbidden(text):
                continue
            name = _cell_problem(result.parent.name, names)
            if name is not None:
                files.append((name, text))
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        proofs = list(
            pool.map(_old_proof, [f for _, f in files], chunksize=64)
        )
    found: dict[str, dict[str, str]] = {}
    for (name, path), proof in zip(files, proofs):
        if proof is not None:
            found.setdefault(name, {}).setdefault(proof.strip(), path)
    return {
        name: sorted(by_text.items(), key=lambda item: len(item[0]))[
            :CANDIDATES
        ]
        for name, by_text in found.items()
    }


def _origin(result: str) -> str:
    """An old result file as the project names it."""
    path = Path(result)
    if path.is_relative_to(OMPHALOS_ROOT):
        return str(path.relative_to(OMPHALOS_ROOT))
    return result


def _first_accepted(
    job: tuple[str, list[tuple[str, str]]],
) -> tuple[str, str, str] | None:
    name, tries = job
    _, problem = problems()[name]
    for proof, origin in tries:
        if check(problem, proof).get("passed"):
            return name, proof, origin
    return None


def harvest(
    folder: Path,
    *,
    store: Path = STORE,
    roots: Sequence[Path] | None = None,
    workers: int = 4,
) -> dict[str, bool]:
    """Write to the working `folder` one re-checked old proof per open
    problem that has one and is not sealed yet. Returns, per problem with
    a candidate, whether one was accepted."""
    known, sealed = problems(), read_manifest(store)
    todo = frozenset(n for n in known if n not in sealed)
    scanned = candidates(
        roots
        if roots is not None
        else [OMPHALOS_ROOT / r for r in HARVEST_ROOTS],
        todo,
        workers,
    )
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [
        (name, tries)
        for name, tries in sorted(scanned.items())
        if not (folder / f"{name}.proof").exists()
    ]
    accepted: dict[str, bool] = {name: False for name, _ in jobs}
    note = ol.lock_note(store, "reference-proofs-harvest")
    with ol.stream_slots(
        workers, ol.default_max_streams(), wait=True, note=note
    ):
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for result in pool.map(_first_accepted, jobs):
                if result is None:
                    continue
                name, proof, origin = result
                (folder / f"{name}.proof").write_text(proof)
                (folder / f"{name}.meta.json").write_text(
                    json.dumps(
                        {
                            "source": "old-run",
                            "origin": _origin(origin),
                        }
                    )
                )
                accepted[name] = True
    return accepted


#####
##### Reading back
#####

Secrets = dict[Part, str | None]
"""Per part to read, the passphrase of its key, or `None` for a key
without one."""


def _payload(
    store: Path, entry: Entry, passphrase: str | None, home: Path
) -> dict[str, Any]:
    path = sealed_file(store, cast(Part, entry.part), entry.name)
    cipher = path.read_bytes()
    if _sha(cipher) != entry.sealed:
        raise StoreError(f"{path} differs from its manifest record")
    payload = cast(dict[str, Any], json.loads(decrypt(path, home, passphrase)))
    if payload.get("name") != entry.name or payload.get("part") != entry.part:
        raise StoreError(f"{path} holds another problem's record")
    return payload


def _all_parts() -> Secrets:
    return {part: None for part in PARTS}


def _judge(job: tuple[str, str, bool]) -> tuple[str, bool]:
    """Check one decrypted record again: a refutation or a proof."""
    name, text, false = job
    _, problem = problems()[name]
    certificate = refute(problem, text) if false else check(problem, text)
    return name, bool(certificate.get("passed"))


def audit(
    secrets: Secrets | None = None,
    *,
    store: Path = STORE,
    home: Path | None = None,
    workers: int = 1,
) -> dict[str, bool]:
    """Decrypt every sealed record in memory and check it again against
    the statement file as it is today: a proof by the re-check, a
    refutation by `refute`. Returns the verdict per problem."""
    secrets = _all_parts() if secrets is None else secrets
    jobs: list[tuple[str, str, bool]] = []
    for name, entry in sorted(read_manifest(store).items()):
        part = cast(Part, entry.part)
        if part not in secrets:
            continue
        payload = _payload(store, entry, secrets[part], home or secret_home())
        jobs.append((name, str(payload["proof"]), entry.status == "false"))
    if workers <= 1 or len(jobs) <= 1:
        return dict(_judge(job) for job in jobs)
    note = ol.lock_note(store, "reference-proofs-audit")
    with ol.stream_slots(
        workers, ol.default_max_streams(), wait=True, note=note
    ):
        with ProcessPoolExecutor(max_workers=workers) as pool:
            return dict(pool.map(_judge, jobs))


def experiments(store: Path = STORE) -> tuple[str, ...]:
    """The campaigns whose Reflector may be given reference proofs: the
    names in `EXPERIMENTS.txt`, one per line, `#` starts a comment."""
    path = store / EXPERIMENTS
    if not path.exists():
        return ()
    names = (
        line.split("#", 1)[0].strip() for line in path.read_text().splitlines()
    )
    return tuple(name for name in names if name)


def _experiment(run_folder: Path, store: Path, campaigns: Path) -> str:
    """The listed campaign that `run_folder` belongs to."""
    run = run_folder.resolve()
    for name in experiments(store):
        root = (campaigns / name).resolve()
        if run == root or root in run.parents:
            return name
    raise StoreError(
        f"{run_folder} is not inside a campaign listed in "
        f"{store / EXPERIMENTS}; nothing was released."
    )


def release(
    run_folder: Path,
    names: Sequence[str],
    passphrase: str | None = None,
    *,
    store: Path = STORE,
    home: Path | None = None,
    campaigns: Path = CAMPAIGNS,
) -> dict[str, str]:
    """The named fit proofs, for the Reflector of the run in
    `run_folder`, and a line in the release log.

    The proofs are returned in memory and written nowhere: the learner
    puts each into the Reflector's request, in the same message as
    `REFLECTOR_MARK`, and gives it to no other role. `scan` holds the
    run to that. Refuses the whole request if the run is not inside a
    listed campaign (`experiments`), or if a name is not a sealed,
    proved fit problem: check proofs are never released."""
    experiment = _experiment(run_folder, store, campaigns)
    entries = read_manifest(store)
    for name in names:
        entry = entries.get(name)
        if entry is None or entry.part != "fit" or entry.status != "proved":
            raise StoreError(
                f"{name} is not a sealed, proved fit problem; "
                "nothing was released."
            )
    proofs = {
        name: str(
            _payload(store, entries[name], passphrase, home or secret_home())[
                "proof"
            ]
        )
        for name in names
    }
    record = {
        "at": _now(),
        "experiment": experiment,
        "run": str(run_folder.resolve()),
        "role": "reflector",
        "names": sorted(names),
        "sealed": {name: entries[name].sealed for name in sorted(names)},
    }
    with _locked(store):
        with (store / RELEASES).open("a") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return proofs


def _flat(text: str) -> str:
    """Text as one line of words, so that a proof is found whatever its
    line breaks and indentation became on the way."""
    return " ".join(text.replace("\\n", " ").split())


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in cast(dict[Any, Any], value).values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in cast(list[Any], value):
            yield from _strings(item)


def recorded_strings(path: Path) -> list[str] | None:
    """Every string a record holds, each as one flat text, or `None` if
    `path` is no record a scan reads. A YAML or JSON file is parsed: a
    dumper breaks a long string over lines and escapes it, so the raw
    file may not contain a text it holds, and one string of a recorded
    request is one message or one request body, which is what tells the
    Reflector's input from another role's. A file that does not parse,
    or that is plain text, is one string."""
    suffixes = path.suffixes
    packed = bool(suffixes) and suffixes[-1] == ".gz"
    kind = suffixes[-2] if packed and len(suffixes) > 1 else path.suffix
    if kind not in SCAN_SUFFIXES or path.stat().st_size > SCAN_MAX_BYTES:
        return None
    data = path.read_bytes()
    raw = (gzip.decompress(data) if packed else data).decode(errors="replace")
    try:
        parsed: Any
        if kind in (".yaml", ".yml"):
            loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
            parsed = yaml.load(raw, Loader=loader)  # type: ignore[reportUnknownMemberType]
        elif kind == ".json":
            parsed = json.loads(raw)
        elif kind == ".jsonl":
            parsed = [json.loads(line) for line in raw.splitlines() if line]
        else:
            return [_flat(raw)]
    except (yaml.YAMLError, ValueError):
        return [_flat(raw)]
    return [_flat(text) for text in _strings(parsed)]


def scan(
    root: Path,
    secrets: Secrets | None = None,
    *,
    store: Path = STORE,
    home: Path | None = None,
) -> dict[str, list[str]]:
    """The records below `root` that hold a reference proof where none
    may be, per problem. Empty when nothing leaked.

    A run records every request it sends, with the tool results in it
    (`configs/<cell>/cache.yaml`, earlier attempts, the transport
    snapshots of what went to the gateway), so a scan of a run's folder
    covers all a model was shown. Two rules:

    - A proof written for the store (`session`) may appear nowhere but
      in the run it was released to.
    - Inside that run, a released proof, whatever its source, may appear
      only in a string that also holds `REFLECTOR_MARK`: the Reflector's
      input. In a Generator or Curator request, in a tool result, in a
      model's answer or in a book it is a hit.

    Outside a release an old-run proof is not looked for: it is not
    secret, and a solver may find it again. For the same reason a hit on
    a released old-run proof is examined before it is called a leak. A
    proof shorter than `SCAN_MIN_CHARS` cannot be told from chance."""
    secrets = _all_parts() if secrets is None else secrets
    vault = home or secret_home()
    released: dict[str, list[Path]] = {}
    for record in read_releases(store):
        for name in cast(list[str], record["names"]):
            released.setdefault(name, []).append(Path(str(record["run"])))
    needles: dict[str, str] = {}
    for name, entry in read_manifest(store).items():
        part = cast(Part, entry.part)
        wanted = entry.source == "session" or name in released
        if not wanted or entry.status != "proved" or part not in secrets:
            continue
        payload = _payload(store, entry, secrets[part], vault)
        proof = _flat(proof_body(str(payload["proof"])))
        if len(proof) >= SCAN_MIN_CHARS:
            needles[name] = proof
    everywhere = {
        name
        for name, entry in read_manifest(store).items()
        if entry.source == "session"
    }
    mark = _flat(REFLECTOR_MARK)
    hits: dict[str, list[str]] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or forbidden(str(path)):
            continue
        strings = recorded_strings(path)
        if strings is None:
            continue
        whole = " ".join(strings)
        inside = path.resolve()
        for name, proof in needles.items():
            if proof not in whole:
                continue
            in_release = any(
                run == inside or run in inside.parents
                for run in released.get(name, [])
            )
            if not in_release and name not in everywhere:
                continue
            if in_release and all(
                mark in text for text in strings if proof in text
            ):
                continue
            hits.setdefault(name, []).append(str(path))
    return hits


#####
##### Backup of the private keys
#####


def backup(
    folder: Path, *, store: Path = STORE, home: Path | None = None
) -> Path:
    """Export both private keys to one file in `folder` (mode 600) and
    return its path. Without the keys the sealed files cannot be read,
    and the proofs written for the store exist nowhere else.

    The copy is tried before it is reported: it is imported into a
    throwaway GnuPG folder, which must then open a probe sealed to each
    public key. `folder` must lie outside the project: a private key
    never enters this tree. To restore, import the file into an empty
    key folder (`reference_proofs/README.md`)."""
    home = home or secret_home()
    if OMPHALOS_ROOT.resolve() in (folder.resolve() / "x").parents:
        raise StoreError("A key backup never goes inside the project.")
    target = folder / f"{KEY_BACKUP}-{datetime.now():%Y%m%d}.asc"
    if target.exists():
        raise StoreError(f"{target} exists; not replaced.")
    try:
        keys = _gpg(
            home,
            [
                "--pinentry-mode",
                "loopback",
                "--passphrase-fd",
                "0",
                "--armor",
                "--export-secret-keys",
            ],
            b"\n",
        )
    finally:
        _stop_agent(home)
    with tempfile.TemporaryDirectory(prefix="omphalos-restore-") as trial:
        Path(trial).chmod(0o700)
        try:
            _gpg(Path(trial), ["--import"], keys)
            for part in PARTS:
                if needs_passphrase(store, part, Path(trial)):
                    raise StoreError(
                        f"The exported keys do not open the {part} part; "
                        "nothing was written."
                    )
        finally:
            _stop_agent(Path(trial))
    folder.mkdir(parents=True, exist_ok=True)
    handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(handle, "wb") as stream:
        stream.write(keys)
    return target


#####
##### Status
#####


def status(store: Path = STORE) -> dict[Part, dict[str, list[str]]]:
    """Per part, the problem names that are proved, false as stated, and
    open (not in the store)."""
    entries = read_manifest(store)
    table: dict[Part, dict[str, list[str]]] = {
        part: {"proved": [], "false": [], "open": []} for part in PARTS
    }
    for name, (part, _) in sorted(problems().items()):
        entry = entries.get(name)
        table[part][entry.status if entry else "open"].append(name)
    return table


def _print_status(store: Path, names: bool) -> None:
    entries = read_manifest(store)
    for part, rows in status(store).items():
        total = sum(len(v) for v in rows.values())
        old = sum(1 for n in rows["proved"] if entries[n].source == "old-run")
        print(
            f"{part}: {total} problems; {len(rows['proved'])} proved "
            f"({old} from old runs, {len(rows['proved']) - old} written "
            f"for the store), {len(rows['false'])} false as stated, "
            f"{len(rows['open'])} open."
        )
        if names:
            for kind in ("false", "open"):
                for name in rows[kind]:
                    print(f"  {kind:5} {name}")
    listed = experiments(store)
    print(
        "Experiments whose Reflector may be given fit proofs: "
        + (", ".join(listed) if listed else "none")
        + f". Releases so far: {len(read_releases(store))}."
    )


#####
##### Command line
#####


def _ask(part: Part, confirm: bool = False) -> str:
    first = getpass.getpass(f"Passphrase of the {part} key: ")
    if confirm and getpass.getpass("Again: ") != first:
        raise SystemExit("The two entries differ; nothing was done.")
    return first


def _secrets(parts: Sequence[Part]) -> Secrets:
    """What reading `parts` needs: nothing for a key without passphrase,
    else the passphrase, asked on the terminal."""
    secrets: Secrets = {}
    for part in parts:
        if not needs_passphrase(STORE, part, secret_home()):
            secrets[part] = None
        elif sys.stdin.isatty():
            secrets[part] = _ask(part)
        else:
            raise StoreError(
                f"The {part} key has a passphrase: run this in a terminal."
            )
    return secrets


def _report(verdicts: dict[str, str]) -> None:
    for name, verdict in sorted(verdicts.items()):
        if verdict != "sealed":
            print(f"{name}: {verdict}")
    done = sum(1 for v in verdicts.values() if v == "sealed")
    print(f"{done} sealed of {len(verdicts)} working files.")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="The sealed store of reference proofs."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("keygen")
    p.add_argument(
        "--passphrase",
        action="store_true",
        help="protect the private keys; every reading command then asks",
    )
    p = sub.add_parser("harvest")
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("seal")
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--replace", action="store_true")
    p.add_argument("--names", nargs="*")
    p = sub.add_parser("verify")
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("status")
    p.add_argument("--names", action="store_true")
    p = sub.add_parser("audit")
    p.add_argument("--part", choices=list(PARTS), action="append")
    p.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("scan")
    p.add_argument("root", type=Path)
    p.add_argument("--part", choices=list(PARTS), action="append")
    p = sub.add_parser("backup")
    p.add_argument("folder", type=Path)
    p = sub.add_parser("seal-file")
    p.add_argument("path", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "keygen":
            chosen: dict[Part, str] | None = (
                {part: _ask(part, confirm=True) for part in PARTS}
                if args.passphrase
                else None
            )
            written = keygen(STORE, secret_home(), chosen)
            for part, path in written.items():
                print(f"{part}: public key at {path}")
            print(
                f"Private keys in {secret_home()}, "
                + ("protected." if chosen else "without passphrase.")
            )
        elif args.command == "harvest":
            found = harvest(args.folder, workers=args.workers)
            print(
                f"{sum(found.values())} problems with an accepted old "
                f"proof, {len(found) - sum(found.values())} whose old "
                "proofs all failed the re-check."
            )
        elif args.command == "seal":
            _report(
                seal(
                    args.folder,
                    workers=args.workers,
                    replace=args.replace,
                    names=args.names,
                )
            )
        elif args.command == "verify":
            verdicts = seal(
                args.folder, workers=args.workers, only_verify=True
            )
            refused = {n: v for n, v in verdicts.items() if v != "accepted"}
            for name, verdict in sorted(refused.items()):
                print(f"{name}: {verdict}")
            print(
                f"{len(verdicts) - len(refused)} accepted of "
                f"{len(verdicts)} working files."
            )
            if refused:
                raise SystemExit(1)
        elif args.command == "status":
            _print_status(STORE, args.names)
        elif args.command == "audit":
            parts = cast(list[Part], args.part or list(PARTS))
            verdicts = audit(_secrets(parts), workers=args.workers)
            failed = sorted(n for n, ok in verdicts.items() if not ok)
            print(
                f"{len(verdicts)} sealed records read, "
                f"{len(verdicts) - len(failed)} pass the re-check."
            )
            for name in failed:
                print(f"REJECTED {name}")
            if failed:
                raise SystemExit(1)
        elif args.command == "scan":
            parts = cast(list[Part], args.part or list(PARTS))
            hits = scan(args.root, _secrets(parts))
            for name, paths in sorted(hits.items()):
                for path in paths:
                    print(f"LEAK {name} {path}")
            print(f"{len(hits)} reference proofs found where none may be.")
            if hits:
                raise SystemExit(1)
        elif args.command == "backup":
            print(backup(args.folder))
        else:
            cipher = encrypt(args.path.read_bytes(), key_file(STORE, "fit"))
            args.out.write_bytes(cipher)
            print(f"{args.out} ({_sha(cipher)[:16]})")
    except StoreError as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
