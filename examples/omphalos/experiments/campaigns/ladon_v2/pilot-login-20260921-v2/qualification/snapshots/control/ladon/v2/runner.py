"""Trusted trial supervision; only this process can settle usage or solves."""

from collections.abc import Generator
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
from typing import Any

from runtime.pytanque_utils import DEFAULT_EXTRA_IMPORTS

from .artifacts import canonical, file_sha, manifest, save
from .contracts import Cell, TrialSpec
from .inference import Broker
from .journal import Halt, Journal
from .process import kill_group
from .sandbox import command
from .verifier import verify
from .runtime_identity import identity


@contextmanager
def exclusive(path: Path) -> Generator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Halt("Another Ladon process owns this campaign") from exc
        yield


def execute_worker(
    snapshot: Path,
    scratch: Path,
    job: dict[str, Any],
    broker: Broker,
    *,
    seconds: float,
) -> dict[str, Any]:
    argv = command(
        snapshot, scratch, [sys.executable, "-m", "ladon.v2.worker"]
    )
    proc = subprocess.Popen(
        argv,
        cwd=snapshot,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    deadline = time.monotonic() + seconds
    messages: queue.Queue[dict[str, Any] | Exception | None] = queue.Queue()
    stopped = threading.Event()

    def resource_watch() -> None:
        # No delegated cgroup is available on the thesis host. These sampled
        # aggregate bounds complement prlimit's hard per-process limits.
        while not stopped.wait(0.25):
            try:
                pending, seen, resident = [proc.pid], set[int](), 0
                while pending:
                    pid = pending.pop()
                    if pid in seen:
                        continue
                    seen.add(pid)
                    try:
                        root = Path("/proc") / str(pid)
                        resident += int(
                            (root / "statm").read_text().split()[1]
                        ) * os.sysconf("SC_PAGE_SIZE")
                        for task in (root / "task").iterdir():
                            pending.extend(
                                int(p)
                                for p in (task / "children")
                                .read_text()
                                .split()
                            )
                    except (FileNotFoundError, ProcessLookupError):
                        pass
                    if len(seen) > 32 or resident > 4 * 1024**3:
                        raise Halt(
                            "Candidate process/memory envelope exceeded"
                        )
                count, size = 0, 0
                for directory, folders, files in os.walk(
                    scratch, followlinks=False
                ):
                    count += len(folders) + len(files)
                    if count > 4096:
                        raise Halt("Candidate scratch file-count limit")
                    for name in files:
                        try:
                            size += (Path(directory) / name).lstat().st_size
                        except FileNotFoundError:
                            pass
                    if size > 256 * 1024**2:
                        raise Halt("Candidate scratch byte limit")
            except Exception as exc:
                messages.put(exc)
                kill_group(proc)
                return

    def read_stdout() -> None:
        assert proc.stdout
        try:
            while line := proc.stdout.readline(8 * 1024 * 1024 + 1):
                if len(line) > 8 * 1024 * 1024:
                    raise Halt("Worker message exceeds evidence limit")
                messages.put(json.loads(line))
            messages.put(None)
        except Exception as exc:
            messages.put(exc)

    def read_stderr() -> None:
        assert proc.stderr
        count = 0
        with (scratch / "worker.stderr").open("w") as stream:
            while block := proc.stderr.read(4096):
                if count < 1024 * 1024:
                    stream.write(block[: 1024 * 1024 - count])
                count += len(block)

    readers = [
        threading.Thread(target=f, daemon=True)
        for f in (read_stdout, read_stderr, resource_watch)
    ]
    for reader in readers:
        reader.start()
    assert proc.stdin
    proc.stdin.write(canonical(job) + "\n")
    proc.stdin.flush()
    try:
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError("Worker deadline")
            try:
                message = messages.get(timeout=left)
            except queue.Empty as exc:
                raise TimeoutError("Worker deadline") from exc
            if message is None:
                raise Halt(
                    "Worker exited without a result; inspect worker.stderr"
                )
            if isinstance(message, Exception):
                raise message
            if message.get("kind") == "inference":
                response = broker.request(message["request"])
                proc.stdin.write(canonical({"response": response}) + "\n")
                proc.stdin.flush()
            elif message.get("kind") == "result":
                if broker.replay is not None and broker.index != len(
                    broker.replay
                ):
                    raise Halt("Replay left recorded inference unused")
                return message["response"]
            else:
                raise Halt("Unknown worker message")
    finally:
        stopped.set()
        kill_group(proc)
        for reader in readers:
            reader.join(timeout=3)
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe:
                pipe.close()


def run_cell(
    folder: Path,
    snapshot: Path,
    spec: TrialSpec,
    cell: Cell,
    problem_file: str,
) -> dict[str, Any]:
    # Parent identity check precedes candidate import/execution.
    expected = spec.arm_manifests.get(cell.arm, spec.source_manifest)
    files = [
        str(p.relative_to(snapshot))
        for p in snapshot.rglob("*")
        if (p.is_file() or p.is_symlink())
        and ".git" not in p.relative_to(snapshot).parts
        and p.name != "snapshot.json"
    ]
    if manifest(snapshot, files) != expected:
        raise Halt("Snapshot differs from its registered identity")
    if spec.runtime_identity and spec.runtime_identity != identity():
        raise Halt("Runtime changed; use a new registration and requalify")
    problem = snapshot / problem_file
    if (
        problem_file not in spec.source_manifest
        or file_sha(problem) != spec.source_manifest[problem_file]
    ):
        raise Halt("Statement differs from the registered source")
    source = problem.read_text()
    journal = Journal(folder / "journal.sqlite3")
    attempt = journal.begin(cell, spec)
    evidence = folder / "attempts" / attempt
    scratch = evidence / "scratch"
    evidence.mkdir(parents=True)
    started = time.monotonic()
    deadline = started + spec.cell_seconds
    job = dict(
        identity=f"{spec.backend}:{spec.model}:{spec.identity}:{cell.key}",
        backend=spec.backend,
        problem_file=problem_file,
        theorem=cell.problem,
        max_decisions=spec.max_decisions,
        normalized_stop=spec.normalized_stop,
    )
    save(evidence / "job.json", job)
    broker = Broker(journal, spec, attempt, evidence, deadline)
    try:
        output = execute_worker(
            snapshot, scratch, job, broker, seconds=spec.cell_seconds
        )
        save(evidence / "worker.json", output)
        values = output.get("values", [])
        proof = (
            values[0]
            if isinstance(values, list)
            and values
            and isinstance(values[0], str)
            else None
        )
        certificate = (
            verify(
                source,
                cell.problem,
                proof,
                imports=DEFAULT_EXTRA_IMPORTS,
                seconds=max(0.01, deadline - time.monotonic()),
            )
            if proof
            else None
        )
        if certificate:
            save(evidence / "certificate.json", certificate)
        result = {
            "solved": bool(certificate and certificate["passed"]),
            "certificate": certificate,
            "proof": proof,
            "worker_success": output.get("success", False),
            "elapsed_seconds": time.monotonic() - started,
        }
        journal.finish(attempt, result)
        save(evidence / "result.json", result)
        return result
    except BaseException as exc:
        save(
            evidence / "failure.json",
            {"type": type(exc).__name__, "message": str(exc)},
        )
        try:
            journal.finish(
                attempt,
                {"solved": False, "error_type": type(exc).__name__},
                state="censored"
                if isinstance(exc, (Halt, KeyboardInterrupt, TimeoutError))
                else "failed",
            )
        except Halt:
            pass  # The authoritative unresolved receipt remains untouched.
        raise


def replay_cell(
    folder: Path, snapshot: Path, spec: TrialSpec, attempt: str
) -> dict[str, Any]:
    from .candidates import source_manifest

    cell = next(c for c in spec.cells if attempt.startswith(c.key + ":"))
    if source_manifest(snapshot) != spec.arm_manifests.get(
        cell.arm, spec.source_manifest
    ):
        raise Halt("Replay source differs from its registration")
    evidence = folder / "attempts" / attempt
    calls = [
        json.loads(p.read_text()) for p in sorted(evidence.glob("call-*.json"))
    ]
    if not calls:
        raise Halt("No complete recorded calls to replay")
    job = json.loads((evidence / "job.json").read_text())
    broker = Broker(
        Journal(folder / "journal.sqlite3"),
        spec,
        attempt,
        evidence,
        time.monotonic() + spec.cell_seconds,
        replay=calls,
    )
    import tempfile

    with tempfile.TemporaryDirectory(prefix="ladon-replay-") as tmp:
        output = execute_worker(
            snapshot, Path(tmp), job, broker, seconds=spec.cell_seconds
        )
    prior = json.loads((evidence / "worker.json").read_text())
    matched = all(
        output[k] == prior[k] for k in ("success", "values", "spent_budget")
    )
    result = {"passed": matched, "calls": len(calls), "fresh_inference": 0}
    save(evidence / "replay.json", result)
    if not matched:
        raise Halt("Exact strategy replay mismatch")
    return result
