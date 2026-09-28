"""Deadline-bound subprocesses; no shell and no orphaned descendants."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import os
from pathlib import Path
import signal
import subprocess
import threading
import time
from typing import TextIO


@dataclass(frozen=True)
class ProcessResult:
    returncode: int
    stdout: str
    stderr: str
    elapsed: float
    timed_out: bool
    output_limited: bool = False


def kill_group(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass
    # The leader can exit while a descendant ignores SIGTERM.
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run(
    argv: Sequence[str],
    *,
    cwd: Path,
    seconds: float,
    env: Mapping[str, str] | None = None,
    stdin: str | None = None,
) -> ProcessResult:
    if seconds <= 0:
        raise TimeoutError("Deadline already exhausted")
    start = time.monotonic()
    proc = subprocess.Popen(
        list(argv),
        cwd=cwd,
        env=env,
        text=True,
        start_new_session=True,
        stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    timed_out = False
    output_limited = threading.Event()
    outputs: list[list[str]] = [[], []]

    def drain(stream: TextIO, index: int) -> None:
        count = 0
        while block := stream.read(4096):
            room = max(0, 1024 * 1024 - count)
            if room:
                outputs[index].append(block[:room])
            count += len(block)
            if count > 1024 * 1024:
                output_limited.set()
        stream.close()

    assert proc.stdout and proc.stderr
    readers = [
        threading.Thread(target=drain, args=(stream, i), daemon=True)
        for i, stream in enumerate((proc.stdout, proc.stderr))
    ]
    for reader in readers:
        reader.start()
    try:
        if stdin is not None:
            assert proc.stdin
            proc.stdin.write(stdin)
            proc.stdin.close()
        proc.wait(timeout=seconds)
    except subprocess.TimeoutExpired:
        timed_out = True
        kill_group(proc)
    except BaseException:
        kill_group(proc)
        raise
    finally:
        kill_group(proc)
        for reader in readers:
            reader.join(timeout=3)
    return ProcessResult(
        proc.returncode,
        "".join(outputs[0]),
        "".join(outputs[1]),
        time.monotonic() - start,
        timed_out,
        output_limited.is_set(),
    )
