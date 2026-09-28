"""Canonical, durable artifacts and positive-list file identities."""

from collections.abc import Iterable
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any


def canonical(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def file_sha(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular, non-symlink file: {path}")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def save(path: Path, value: Any, *, immutable: bool = True) -> None:
    data = canonical(value) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if immutable and path.exists():
        if path.read_text() != data:
            raise ValueError(f"Immutable artifact mismatch: {path}")
        return
    fd, temp = tempfile.mkstemp(prefix=".write-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if immutable:
            try:
                os.link(temp, path)
            except FileExistsError:
                if path.read_text() != data:
                    raise ValueError(f"Concurrent artifact mismatch: {path}")
        else:
            os.replace(temp, path)
        parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
    finally:
        Path(temp).unlink(missing_ok=True)


def manifest(root: Path, paths: Iterable[str]) -> dict[str, str]:
    root = root.resolve()
    result: dict[str, str] = {}
    for name in sorted(paths):
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or name in result:
            raise ValueError("Invalid or duplicate manifest path")
        path = root / rel
        if any(p.is_symlink() for p in (path, *path.parents) if p != root):
            raise ValueError("Symlink in manifest path")
        if not path.resolve().is_relative_to(root):
            raise ValueError("Manifest escaped its root")
        result[name] = file_sha(path)
    return result
