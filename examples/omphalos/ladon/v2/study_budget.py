"""Shared, conservative reservations across all roles and study stages.

Reserve before writing the local journal. A crash between the two writes
consumes its reservation and blocks continuation; it never replenishes an
opportunity or authorizes redispatch. All live work also holds login.lock.
"""

from dataclasses import asdict
from contextlib import contextmanager
from collections.abc import Generator
import json
from pathlib import Path
import sqlite3
from typing import Any, cast

from .artifacts import canonical, digest, manifest
from .contracts import Cell, StudyTrialSpec, Tariff, Usage
from .journal import ACCOUNTING_LOCK, Halt

MAX_CEILINGS = {
    "qualification": 12,
    "train": 264,
    "validation": 240,
    "solver_attempts": 516,
    "research_requests": 8,
    "all_requests": 16520,
}
OUTPUT_CEILINGS = {
    **MAX_CEILINGS,
    "diagnostic_requests": 12,
    "all_requests": 16532,
}


class StudyBudget:
    def __init__(self, root: Path, identity: str) -> None:
        self.root, self.identity = root, identity
        self.path = root / "allowance.sqlite3"

    def limits(self) -> dict[str, int]:
        value = json.loads((self.root / "study.json").read_text())
        if digest(value) != self.identity:
            raise Halt("Study manifest changed")
        maxima = (
            OUTPUT_CEILINGS
            if value.get("protocol") == "ladon-study-2"
            else MAX_CEILINGS
        )
        limits = value.get("ceilings", maxima)
        if not isinstance(limits, dict):
            raise Halt("Invalid study ceilings")
        limits = cast(dict[str, Any], limits)
        if set(limits) != set(maxima):
            raise Halt("Invalid study ceilings")
        for name, maximum in maxima.items():
            if (
                type(limits[name]) is not int
                or not 0 <= limits[name] <= maximum
            ):
                raise Halt("Study ceiling exceeds supported bounds")
        return {name: limits[name] for name in maxima}

    def admit_diagnostic(self, key: str) -> None:
        limits = self.limits()
        record = json.loads((self.root / "study.json").read_text())
        prior_cost = (
            record.get("prior_diagnostics", {})
            .get("usage", {})
            .get("recorded_cost_lower_bound", 0.0)
        )
        self.check()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._check_usage(db)
            count, cost = db.execute(
                "SELECT COUNT(*), COALESCE(SUM(cost), 0) FROM requests WHERE role='diagnostic'"
            ).fetchone()
            total = db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
            if (
                count >= limits.get("diagnostic_requests", 0)
                or cost + prior_cost >= 2.0
                or total >= limits["all_requests"]
            ):
                raise Halt("Diagnostic stopping allowance exhausted")
            try:
                db.execute(
                    "INSERT INTO requests VALUES (?, 'diagnostic', NULL, NULL)",
                    (key,),
                )
            except sqlite3.IntegrityError as exc:
                raise Halt("Diagnostic opportunity already consumed") from exc

    def settle_diagnostic(
        self, key: str, usage: Usage | None, tariff: Tariff
    ) -> None:
        receipt = canonical(asdict(usage)) if usage is not None else "null"
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT receipt FROM requests WHERE id=? AND role='diagnostic'",
                (key,),
            ).fetchone()
            if row is None or (row[0] is not None and row[0] != receipt):
                raise Halt("Conflicting diagnostic receipt")
            db.execute(
                "UPDATE requests SET receipt=?, cost=? WHERE id=?",
                (receipt, tariff.price(usage) if usage else None, key),
            )

    @contextmanager
    def connect(self) -> Generator[sqlite3.Connection]:
        with ACCOUNTING_LOCK:
            with self._connect() as db:
                yield db

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection]:
        value = json.loads((self.root / "study.json").read_text())
        if digest(value) != self.identity:
            raise Halt("Study manifest changed")
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA synchronous=FULL")
        try:
            with db:
                yield db
        finally:
            db.close()

    def create(self) -> None:
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS attempts (id TEXT PRIMARY KEY, role TEXT NOT NULL, stage TEXT NOT NULL, state TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, role TEXT NOT NULL, receipt TEXT, cost REAL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS corrections (id TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS solver_censoring (id TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )

    def _closed_solver(self, db: sqlite3.Connection) -> dict[str, str]:
        from .solver_censoring import enabled, verify_files, POLICY

        record = json.loads((self.root / "study.json").read_text())
        if not enabled(record):
            return {}
        closed: dict[str, str] = {}
        for row in db.execute("SELECT id,value FROM solver_censoring"):
            index = json.loads(row[1])
            files = {index["path"]: index["sha256"]}
            if manifest(self.root, files) != files:
                raise Halt("Censored solver closure changed")
            value = json.loads((self.root / index["path"]).read_text())
            owner = value["spec_identity"] + ":" + value["attempt"]
            receipt = db.execute(
                "SELECT role,receipt,cost FROM requests WHERE id=?", (row[0],)
            ).fetchone()
            attempt = db.execute(
                "SELECT role,stage,state FROM attempts WHERE id=?", (owner,)
            ).fetchone()
            if (
                value["policy"] != POLICY
                or value["phase"] not in ("train", "validation")
                or value["cost"] is not None
                or value["redispatch"] is not False
                or index["attempt"] != owner
                or row[0] != value["spec_identity"] + ":" + value["request"]
                or not value["request"].startswith(value["attempt"] + ":")
                or receipt is None
                or tuple(receipt) != ("solver", "null", None)
                or attempt is None
                or tuple(attempt) != ("solver", value["phase"], "censored")
            ):
                raise Halt("Censored solver reservation changed")
            verify_files(self.root, value)
            closed[row[0]] = owner
        return closed

    def closed_solver(self, spec: StudyTrialSpec) -> dict[str, str]:
        """Verified local request-to-attempt identities; no implied retry."""
        prefix = spec.identity + ":"
        with self.connect() as db:
            return {
                q[len(prefix) :]: a[len(prefix) :]
                for q, a in self._closed_solver(db).items()
                if q.startswith(prefix) and a.startswith(prefix)
            }

    def _check_usage(self, db: sqlite3.Connection) -> set[str]:
        """Allow only explicitly closed historical research liabilities.

        This does not recover a receipt, forgive a request, or permit retry.
        A separate opt-in solver amendment requires hashed terminal evidence.
        Every unlisted unknown still blocks admission.
        """
        record = json.loads((self.root / "study.json").read_text())
        closed = record.get("closed_research_receipts", [])
        if not isinstance(closed, list) or len(cast(list[Any], closed)) > 1:
            raise Halt("Invalid closed research accounting amendment")
        requests: set[str] = set()
        attempts: set[str] = set()
        for raw in cast(list[Any], closed):
            if not isinstance(raw, dict):
                raise Halt("Invalid closed research accounting amendment")
            item = cast(dict[str, Any], raw)
            if set(item) != {
                "request",
                "attempt",
                "parent_archive_sha256",
                "evidence_sha256",
            }:
                raise Halt("Invalid closed research accounting amendment")
            if any(not isinstance(v, str) or not v for v in item.values()):
                raise Halt("Invalid closed research accounting identity")
            request, attempt = item["request"], item["attempt"]
            row = db.execute(
                "SELECT role, receipt, cost FROM requests WHERE id=?",
                (request,),
            ).fetchone()
            owner = db.execute(
                "SELECT role, state FROM attempts WHERE id=?", (attempt,)
            ).fetchone()
            if (
                request != attempt + ":0"
                or row is None
                or tuple(row) != ("researcher", "null", None)
                or owner is None
                or tuple(owner) != ("researcher", "censored")
            ):
                raise Halt("Closed research exception does not match evidence")
            requests.add(request)
            attempts.add(attempt)
        solver = self._closed_solver(db)
        requests.update(solver)
        attempts.update(solver.values())
        requests.update(self._pending_requests(db))
        if any(
            row[0] not in requests
            for row in db.execute("SELECT id FROM requests WHERE cost IS NULL")
        ):
            raise Halt("Study has unresolved usage; no further inference")
        return attempts

    def _check_attempts(
        self,
        db: sqlite3.Connection,
        closed: set[str],
        active: str | None = None,
    ) -> None:
        closed = closed | self._owned_attempts()
        if any(
            row[0] not in closed and row[0] != active
            for row in db.execute(
                "SELECT id FROM attempts WHERE state NOT IN ('complete', 'failed')"
            )
        ):
            raise Halt("Study has an interrupted or censored attempt")

    def _pending_requests(self, db: sqlite3.Connection) -> set[str]:
        return set()

    def _owned_attempts(self) -> set[str]:
        return set()

    def check(self) -> None:
        with self.connect() as db:
            self._check_attempts(db, self._check_usage(db))

    def begin(self, spec: StudyTrialSpec, cell: Cell, attempt: str) -> None:
        limits = self.limits()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._check_attempts(db, self._check_usage(db))
            count = db.execute(
                "SELECT COUNT(*) FROM attempts WHERE role=?", (spec.role,)
            ).fetchone()[0]
            if (
                count
                >= limits[
                    "solver_attempts"
                    if spec.role == "solver"
                    else "research_requests"
                ]
            ):
                raise Halt("Study attempt allowance exhausted")
            if spec.role == "solver":
                limit = limits.get(cell.partition, 0)
                count = db.execute(
                    "SELECT COUNT(*) FROM attempts WHERE role='solver' AND stage=?",
                    (cell.partition,),
                ).fetchone()[0]
                if count >= limit:
                    raise Halt("Study stage allowance exhausted")
            try:
                db.execute(
                    "INSERT INTO attempts VALUES (?, ?, ?, 'running')",
                    (spec.identity + ":" + attempt, spec.role, cell.partition),
                )
            except sqlite3.IntegrityError as exc:
                raise Halt(
                    "Study attempt already reserved; never redispatch"
                ) from exc

    def admit(self, spec: StudyTrialSpec, request: str) -> None:
        limits = self.limits()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            closed = self._check_usage(db)
            key = spec.identity + ":" + request
            if any(key.startswith(attempt + ":") for attempt in closed):
                raise Halt("Closed opportunity cannot be retried")
            count = db.execute(
                "SELECT COUNT(*) FROM requests WHERE role=?", (spec.role,)
            ).fetchone()[0]
            role_limit = (
                min(16512, limits["solver_attempts"] * 32)
                if spec.role == "solver"
                else limits["research_requests"]
            )
            total = db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
            if count >= role_limit or total >= limits["all_requests"]:
                raise Halt("Study request allowance exhausted")
            try:
                db.execute(
                    "INSERT INTO requests VALUES (?, ?, NULL, NULL)",
                    (spec.identity + ":" + request, spec.role),
                )
            except sqlite3.IntegrityError as exc:
                raise Halt("Study admission already reserved") from exc

    def resume(self, spec: StudyTrialSpec, attempt: str) -> None:
        """Reactivate an existing, fully accounted reservation; never add one."""
        key = spec.identity + ":" + attempt
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT state FROM attempts WHERE id=?", (key,)
            ).fetchone()
            if row is None or row[0] != "censored":
                raise Halt("No censored study reservation to continue")
            closed = self._check_usage(db)
            if key in closed:
                raise Halt("Closed opportunity cannot be retried")
            self._check_attempts(db, closed, active=key)
            db.execute(
                "UPDATE attempts SET state='running' WHERE id=?", (key,)
            )

    def settle(
        self, spec: StudyTrialSpec, request: str, usage: Usage | None
    ) -> None:
        key = spec.identity + ":" + request
        receipt = canonical(asdict(usage)) if usage is not None else "null"
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT receipt FROM requests WHERE id=?", (key,)
            ).fetchone()
            if row is None or (row[0] is not None and row[0] != receipt):
                raise Halt("Conflicting or absent study admission")
            db.execute(
                "UPDATE requests SET receipt=?, cost=? WHERE id=?",
                (receipt, spec.tariff.price(usage) if usage else None, key),
            )

    def finish(self, spec: StudyTrialSpec, attempt: str, state: str) -> None:
        with self.connect() as db:
            db.execute(
                "UPDATE attempts SET state=? WHERE id=?",
                (state, spec.identity + ":" + attempt),
            )

    def reconcile(
        self,
        spec: StudyTrialSpec,
        request: str,
        usage: Usage,
        evidence_sha: str,
        attempt: str,
    ) -> None:
        """Recover accounting without changing the original receipt or result."""
        key = spec.identity + ":" + request
        correction = canonical(
            {"usage": asdict(usage), "evidence_sha": evidence_sha}
        )
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT cost FROM requests WHERE id=?", (key,)
            ).fetchone()
            if row is None:
                raise Halt("Absent study admission")
            previous = db.execute(
                "SELECT value FROM corrections WHERE id=?", (key,)
            ).fetchone()
            if previous is not None:
                if previous[0] != correction:
                    raise Halt("Conflicting study correction")
                return
            if row[0] is not None:
                raise Halt("Cannot correct known study usage")
            db.execute(
                "INSERT INTO corrections VALUES (?, ?)", (key, correction)
            )
            db.execute(
                "UPDATE requests SET cost=? WHERE id=?",
                (spec.tariff.price(usage), key),
            )
            db.execute(
                "UPDATE attempts SET state='censored' WHERE id=?",
                (spec.identity + ":" + attempt,),
            )

    def read(self) -> dict[str, Any]:
        # Reporting does not create a missing SQLite file.
        if not self.path.exists():
            return {"attempts": [], "requests": [], "corrections": []}
        with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
            db.row_factory = sqlite3.Row
            return {
                table: [
                    dict(r)
                    for r in db.execute(f"SELECT * FROM {table} ORDER BY id")
                ]
                for table in ("attempts", "requests", "corrections")
            }


def for_spec(spec: StudyTrialSpec) -> StudyBudget:
    from .contracts import ConcurrentTrialSpec

    if isinstance(spec, ConcurrentTrialSpec):
        from .concurrent import ConcurrentBudget

        return ConcurrentBudget(Path(spec.study_root), spec.study_identity)
    return StudyBudget(Path(spec.study_root), spec.study_identity)
