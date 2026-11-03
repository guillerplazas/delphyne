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
from .contracts import (
    Cell,
    ControlledStop,
    StudyTrialSpec,
    TimeBudgetExhausted,
    TrialSpec,
)
from .inference import Broker
from .journal import Halt, Journal
from .process import kill_group
from .sandbox import command
from .verifier import verify
from .runtime_identity import identity


class CandidateFailure(RuntimeError):
    """A deterministic exception reported by the sandboxed candidate."""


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
    resource_stop: dict[str, Any] = {}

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
                resource_stop.update(
                    at=time.time(),
                    reason=str(exc),
                    error_type=type(exc).__name__,
                )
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
        stop = getattr(broker, "replay_stop", None)
        if (
            stop
            and stop.get("boundary") == "worker_wait"
            and stop["progress_count"] == 0
        ):
            raise TimeBudgetExhausted("Replay of initial worker stop")
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeBudgetExhausted("Worker reached its time budget")
            try:
                message = messages.get(timeout=left)
            except queue.Empty as exc:
                raise TimeBudgetExhausted(
                    "Worker reached its time budget"
                ) from exc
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
            elif message.get("kind") == "progress":
                broker.progress(message)
            elif message.get("kind") == "candidate_error":
                raise CandidateFailure(message["error_type"])
            elif message.get("kind") == "result":
                if broker.resume_request is not None:
                    raise Halt("Continuation ended before its pending request")
                if broker.replay is not None and broker.index != len(
                    broker.replay
                ):
                    raise Halt("Replay left recorded inference unused")
                return message["response"]
            else:
                raise Halt("Unknown worker message")
    finally:
        stopped.set()
        observed_exit = proc.poll()
        kill_group(proc)
        for reader in readers:
            reader.join(timeout=3)
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe:
                pipe.close()
        save(
            scratch / "worker-exit.json",
            {
                "pid": proc.pid,
                "observed_exit_before_cleanup": observed_exit,
                "cleanup_sent_kill": observed_exit is None,
                "resource_watch_stop": resource_stop or None,
                "exit_after_cleanup": proc.poll(),
            },
            immutable=False,
        )


def run_cell(
    folder: Path,
    snapshot: Path,
    spec: TrialSpec,
    cell: Cell,
    problem_file: str,
    *,
    resume: dict[str, Any] | None = None,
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
    previous_seconds = float(resume["elapsed_seconds"]) if resume else 0.0
    remaining_seconds = spec.cell_seconds - previous_seconds
    if resume:
        if not isinstance(spec, StudyTrialSpec) or remaining_seconds <= 0:
            raise Halt("Invalid continuation contract")
        attempt = str(resume["attempt"])
        if attempt != cell.key + ":0":
            raise Halt("Continuation identifies another cell")
        journal.resume(spec, attempt, remaining_seconds)
    else:
        attempt = journal.begin(cell, spec)
    evidence = folder / "attempts" / attempt
    scratch = evidence / "scratch"
    evidence.mkdir(parents=True, exist_ok=bool(resume))
    started = time.monotonic()
    deadline = started + remaining_seconds
    job = dict(
        identity=f"{spec.backend}:{spec.model}:{spec.identity}:{cell.key}",
        backend=spec.backend,
        problem_file=problem_file,
        theorem=cell.problem,
        max_decisions=spec.max_decisions,
        normalized_stop=spec.normalized_stop,
        stream_progress=isinstance(spec, StudyTrialSpec),
    )
    if resume:
        job = json.loads((evidence / "job.json").read_text())
    else:
        save(evidence / "job.json", job)
    broker = Broker(
        journal,
        spec,
        attempt,
        evidence,
        deadline,
        replay=[
            json.loads(p.read_text())
            for p in sorted(evidence.glob("call-*.json"))
        ]
        if resume
        else None,
        resume_request=resume["request"] if resume else None,
    )
    try:
        output = execute_worker(
            snapshot, scratch, job, broker, seconds=remaining_seconds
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
            "elapsed_seconds": previous_seconds + time.monotonic() - started,
        }
        if isinstance(spec, StudyTrialSpec):
            result.update(
                prover_seconds=broker.prover_seconds,
                prover_calls=broker.prover_calls,
                prover_timing_complete=not broker.operation_starts,
            )
        journal.finish(attempt, result)
        save(evidence / "result.json", result)
        return result
    except TimeBudgetExhausted as exc:
        if (
            isinstance(spec, StudyTrialSpec)
            and not isinstance(exc, ControlledStop)
            and not (evidence / "time-budget.json").exists()
        ):
            save(
                evidence / "time-budget.json",
                {
                    "reason": str(exc),
                    "boundary": "worker_wait",
                    "request_index": broker.index,
                    "progress_count": broker.progress_count,
                    "admitted": False,
                },
            )
        result = {
            "solved": False,
            "certificate": None,
            "proof": None,
            "worker_success": False,
            "elapsed_seconds": previous_seconds + time.monotonic() - started,
            "termination": "controlled_stop"
            if isinstance(exc, ControlledStop)
            else "time_budget",
            "message": str(exc),
        }
        if isinstance(spec, StudyTrialSpec):
            result.update(
                prover_seconds=broker.prover_seconds,
                prover_calls=broker.prover_calls,
                prover_timing_complete=not broker.operation_starts,
            )
        # This succeeds only if every admitted request is accounted for.
        # An unknown receipt remains blocking, never a zero-cost timeout.
        journal.finish(attempt, result)
        save(evidence / "result.json", result)
        return result
    except BaseException as exc:
        save(
            evidence / ("resume-failure.json" if resume else "failure.json"),
            {
                "type": type(exc).__name__,
                "message": str(exc),
                "elapsed_seconds": previous_seconds
                + time.monotonic()
                - started,
            },
        )
        try:
            journal.finish(
                attempt,
                {
                    "solved": False,
                    "error_type": type(exc).__name__,
                    "elapsed_seconds": previous_seconds
                    + time.monotonic()
                    - started,
                },
                state="censored"
                if isinstance(exc, (Halt, KeyboardInterrupt, TimeoutError))
                else "failed",
            )
        except Halt:
            pass  # The authoritative unresolved receipt remains untouched.
        raise
    finally:
        broker.close()


def preserve_replay_diagnostics(scratch: Path, target: Path) -> None:
    """Preserve bounded log tails and full-file hashes before scratch dies."""
    paths = [scratch / "worker.stderr", scratch / "worker-exit.json"]
    paths.extend(sorted((scratch / "rocq/logs").glob("*")))
    remaining = 32 * 1024**2
    rows: list[dict[str, Any]] = []
    for path in paths:
        if not path.is_file() or path.is_symlink():
            continue
        size = path.stat().st_size
        count = min(size, remaining, 8 * 1024**2)
        name = str(path.relative_to(scratch))
        dest = target / "logs" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with path.open("rb") as stream:
            stream.seek(size - count)
            dest.write_bytes(stream.read(count))
        remaining -= count
        rows.append(
            {
                "path": name,
                "original_bytes": size,
                "retained_bytes": count,
                "truncated_to_tail": count < size,
                "original_sha256": file_sha(path),
                "retained_sha256": file_sha(dest),
            }
        )
    save(target / "logs.json", {"files": rows, "fresh_inference": 0})


def replay_cell(
    folder: Path,
    snapshot: Path,
    spec: TrialSpec,
    attempt: str,
    *,
    diagnostics: Path | None = None,
) -> dict[str, Any]:
    from .candidates import source_manifest

    cell = next(c for c in spec.cells if attempt.startswith(c.key + ":"))
    if source_manifest(snapshot) != spec.arm_manifests.get(
        cell.arm, spec.source_manifest
    ):
        raise Halt("Replay source differs from its registration")
    evidence = folder / "attempts" / attempt
    result_path = evidence / "result.json"
    if (
        not isinstance(spec, StudyTrialSpec)
        and result_path.exists()
        and json.loads(result_path.read_text()).get("termination")
        == "time_budget"
    ):
        raise Halt(
            "Time-budget stops retain decisions but do not support full "
            "strategy replay; qualification cannot accept this cell"
        )
    calls = [
        json.loads(p.read_text()) for p in sorted(evidence.glob("call-*.json"))
    ]
    stop_path = evidence / "time-budget.json"
    if (evidence / "control-stop.json").exists():
        if stop_path.exists():
            raise Halt("Conflicting replay termination boundaries")
        stop_path = evidence / "control-stop.json"
    stop = json.loads(stop_path.read_text()) if stop_path.exists() else None
    if not calls and not stop:
        raise Halt("No complete recorded calls to replay")
    job = json.loads((evidence / "job.json").read_text())
    broker = Broker(
        Journal(folder / "journal.sqlite3"),
        spec,
        attempt,
        evidence,
        time.monotonic() + spec.cell_seconds,
        replay=calls,
        replay_stop=stop,
    )
    broker.replay_diagnostics = diagnostics
    import tempfile

    try:
        with tempfile.TemporaryDirectory(prefix="ladon-replay-") as tmp:
            try:
                output = execute_worker(
                    snapshot, Path(tmp), job, broker, seconds=spec.cell_seconds
                )
            finally:
                if diagnostics is not None:
                    preserve_replay_diagnostics(Path(tmp), diagnostics)
        matched = False
        if stop is None:
            prior = json.loads((evidence / "worker.json").read_text())
            matched = all(
                output[k] == prior[k]
                for k in ("success", "values", "spent_budget")
            )
    except TimeBudgetExhausted:
        matched = stop is not None and broker.index == len(calls)
    finally:
        broker.close()
    if broker.replay_progress is not None:
        matched = matched and broker.progress_count == len(
            broker.replay_progress
        )
    result = {"passed": matched, "calls": len(calls), "fresh_inference": 0}
    if stop is not None:
        result["termination_replayed"] = True
    save(evidence / "replay.json", result)
    if not matched:
        raise Halt("Exact strategy replay mismatch")
    return result
