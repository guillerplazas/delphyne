"""Transactional admission and immutable receipts; no implicit retries.

An interrupted request is unresolved until explicitly reconciled. Restarting
the program never dispatches the same admitted request a second time.
"""

from contextlib import contextmanager
from collections.abc import Generator
from dataclasses import asdict
import json
import math
from pathlib import Path
import sqlite3
import time
from typing import Any
from threading import RLock

from .artifacts import canonical
from .contracts import Cell, StudyTrialSpec, TrialSpec, Usage, decode_spec


class Halt(RuntimeError):
    pass


# Local and shared writes use one lock in a coordinator process. SQLite and
# login.lock provide the cross-process boundary; this lock closes live races
# between the two journals without claiming they are one crash transaction.
ACCOUNTING_LOCK = RLock()


class Journal:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection]:
        with ACCOUNTING_LOCK:
            with self._transaction() as db:
                yield db

    @contextmanager
    def _transaction(self) -> Generator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def create(self, spec: TrialSpec) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            for sql in (
                "CREATE TABLE IF NOT EXISTS registration (id INTEGER PRIMARY KEY CHECK(id=1), spec TEXT NOT NULL)",
                "CREATE TABLE IF NOT EXISTS cells (id TEXT PRIMARY KEY, value TEXT NOT NULL)",
                "CREATE TABLE IF NOT EXISTS attempts (id TEXT PRIMARY KEY, cell TEXT NOT NULL, state TEXT NOT NULL, deadline REAL NOT NULL, result TEXT)",
                "CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, attempt TEXT NOT NULL, payload TEXT NOT NULL, reservation REAL NOT NULL, receipt TEXT, cost REAL)",
                "CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, value TEXT NOT NULL)",
            ):
                db.execute(sql)
            encoded = canonical(asdict(spec))
            old = db.execute(
                "SELECT spec FROM registration WHERE id=1"
            ).fetchone()
            if old is not None and old[0] != encoded:
                raise Halt("Campaign identity differs; use a new campaign")
            db.execute(
                "INSERT OR IGNORE INTO registration VALUES (1, ?)", (encoded,)
            )
            for cell in spec.cells:
                db.execute(
                    "INSERT OR IGNORE INTO cells VALUES (?, ?)",
                    (cell.key, canonical(asdict(cell))),
                )

    @staticmethod
    def _identity(db: sqlite3.Connection, spec: TrialSpec) -> None:
        row = db.execute("SELECT spec FROM registration WHERE id=1").fetchone()
        if row is None or row[0] != canonical(asdict(spec)):
            raise Halt("Registration mismatch")

    @staticmethod
    def _event(db: sqlite3.Connection, key: str, value: Any) -> None:
        encoded = canonical(value)
        old = db.execute(
            "SELECT value FROM events WHERE id=?", (key,)
        ).fetchone()
        if old is not None and old[0] != encoded:
            raise Halt("Conflicting event replay")
        db.execute(
            "INSERT OR IGNORE INTO events VALUES (?, ?)", (key, encoded)
        )

    def begin(self, cell: Cell, spec: TrialSpec) -> str:
        with self.transaction() as db:
            self._identity(db, spec)
            self._check_usage(db, spec)
            if not db.execute(
                "SELECT 1 FROM cells WHERE id=?", (cell.key,)
            ).fetchone():
                raise Halt("Unregistered cell")
            rows = db.execute(
                "SELECT state,id FROM attempts WHERE cell=?", (cell.key,)
            ).fetchall()
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                closed = set(for_spec(spec).closed_solver(spec).values())
                if any(r[1] in closed for r in rows):
                    raise Halt("Closed opportunity cannot be retried")
            if any(
                r[0] in ("running", "complete", "usage_unknown") for r in rows
            ):
                raise Halt(
                    "Cell already complete, active, or requires reconciliation"
                )
            if len(rows) >= spec.max_attempts:
                raise Halt("Attempt allowance exhausted")
            key = f"{cell.key}:{len(rows)}"
            from .contracts import ConcurrentTrialSpec

            if isinstance(spec, ConcurrentTrialSpec):
                from .concurrent import coordinator

                coordinator(spec).claim(spec, self.path.parent, key)
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                for_spec(spec).begin(spec, cell, key)
            deadline = time.time() + spec.cell_seconds
            db.execute(
                "INSERT INTO attempts VALUES (?, ?, 'running', ?, NULL)",
                (key, cell.key, deadline),
            )
            self._event(
                db,
                "begin:" + key,
                {"cell": asdict(cell), "deadline": deadline},
            )
            return key

    @staticmethod
    def _check_usage(db: sqlite3.Connection, spec: TrialSpec) -> None:
        unknown = {
            r[0]
            for r in db.execute("SELECT id FROM requests WHERE cost IS NULL")
        }
        closed: set[str] = set()
        if unknown and isinstance(spec, StudyTrialSpec):
            from .study_budget import for_spec

            closed = set(for_spec(spec).closed_solver(spec))
            from .contracts import ConcurrentTrialSpec

            if isinstance(spec, ConcurrentTrialSpec):
                from .concurrent import coordinator

                closed.update(coordinator(spec).pending(spec))
        if unknown - closed:
            raise Halt("Campaign has unresolved usage")

    def admit(
        self,
        attempt: str,
        payload: Any,
        spec: TrialSpec,
        *,
        reservation: float = 0,
    ) -> str:
        if not math.isfinite(reservation) or reservation < 0:
            raise ValueError("Invalid reservation")
        with self.transaction() as db:
            self._identity(db, spec)
            self._check_usage(db, spec)
            row = db.execute(
                "SELECT state, deadline FROM attempts WHERE id=?", (attempt,)
            ).fetchone()
            if row is None or row[0] != "running" or time.time() >= row[1]:
                raise Halt("Attempt not running or expired")
            requests = db.execute(
                "SELECT receipt, cost FROM requests WHERE attempt=?",
                (attempt,),
            ).fetchall()
            if any(r[0] is None or r[1] is None for r in requests):
                raise Halt("Unresolved inference usage")
            if len(requests) >= spec.max_decisions:
                raise Halt("Decision allowance exhausted")
            if sum(r[1] for r in requests) >= spec.normalized_stop:
                raise Halt("Normalized stopping budget reached")
            if spec.backend == "responses_api":
                if reservation <= 0:
                    raise Halt(
                        "API requests require a positive upper-bound reservation"
                    )
                liability = db.execute(
                    "SELECT COALESCE(SUM(COALESCE(cost, reservation)), 0) FROM requests"
                ).fetchone()[0]
                if liability + reservation > spec.api_ceiling + 1e-12:
                    raise Halt("API campaign ceiling")
            key = f"{attempt}:{len(requests)}"
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                for_spec(spec).admit(spec, key)
            db.execute(
                "INSERT INTO requests VALUES (?, ?, ?, ?, NULL, NULL)",
                (key, attempt, canonical(payload), reservation),
            )
            self._event(db, "admit:" + key, {"reservation": reservation})
            return key

    def resume(
        self, spec: StudyTrialSpec, attempt: str, remaining: float
    ) -> None:
        """Continue one recorded pre-admission stop, preserving its charges."""
        if not 0 < remaining <= spec.cell_seconds:
            raise Halt("Invalid continuation time allowance")
        with self.transaction() as db:
            self._identity(db, spec)
            row = db.execute(
                "SELECT state,result,deadline FROM attempts WHERE id=?",
                (attempt,),
            ).fetchone()
            if row is None or row[0] != "censored":
                raise Halt("No censored attempt to continue")
            if db.execute(
                "SELECT 1 FROM events WHERE id=?", ("resume:" + attempt,)
            ).fetchone():
                raise Halt("This registered continuation was already consumed")
            self._check_usage(db, spec)
            from .study_budget import for_spec

            from .contracts import ConcurrentTrialSpec

            if isinstance(spec, ConcurrentTrialSpec):
                from .concurrent import coordinator

                coordinator(spec).claim(spec, self.path.parent, attempt)
            for_spec(spec).resume(spec, attempt)
            deadline = time.time() + remaining
            self._event(
                db,
                "resume:" + attempt,
                {
                    "previous_state": row[0],
                    "previous_result": json.loads(row[1]),
                    "previous_deadline": row[2],
                    "deadline": deadline,
                    "remaining_seconds": remaining,
                    "new_attempt_reserved": False,
                },
            )
            db.execute(
                "UPDATE attempts SET state='running',result=NULL,deadline=? WHERE id=?",
                (deadline, attempt),
            )

    def settle(
        self, request: str, usage: Usage | None, spec: TrialSpec, metadata: Any
    ) -> None:
        receipt = canonical(
            {
                "usage": asdict(usage) if usage else None,
                "metadata": metadata,
                "basis": "normalized_api_tariff"
                if spec.backend == "codex_chatgpt"
                else "api_tariff_liability",
            }
        )
        cost = spec.tariff.price(usage) if usage else None
        overrun = False
        with self.transaction() as db:
            self._identity(db, spec)
            row = db.execute(
                "SELECT receipt, reservation, attempt FROM requests WHERE id=?",
                (request,),
            ).fetchone()
            if row is None:
                raise Halt("Receipt without an admitted request")
            if row[0] is not None:
                if row[0] != receipt:
                    raise Halt("Conflicting receipt replay")
                return
            db.execute(
                "UPDATE requests SET receipt=?, cost=? WHERE id=?",
                (receipt, cost, request),
            )
            self._event(db, "receipt:" + request, json.loads(receipt))
            overrun = (
                spec.backend == "responses_api"
                and cost is not None
                and cost > row[1] + 1e-12
            )
            if usage is None or overrun:
                db.execute(
                    "UPDATE attempts SET state='usage_unknown' WHERE id=?",
                    (row[2],),
                )
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                for_spec(spec).settle(spec, request, usage)
        if overrun:
            raise Halt(
                "Actual API charge exceeded its reservation; retained and halted"
            )

    def finish(
        self, attempt: str, result: dict[str, Any], *, state: str = "complete"
    ) -> None:
        if state not in ("complete", "failed", "censored"):
            raise ValueError("Invalid terminal state")
        with self.transaction() as db:
            row = db.execute(
                "SELECT state, result FROM attempts WHERE id=?", (attempt,)
            ).fetchone()
            if row is None:
                raise Halt("Unknown attempt")
            encoded = canonical(result)
            if row[1] is not None:
                if row[0] != state or row[1] != encoded:
                    raise Halt("Conflicting terminal result")
                return
            unknown = db.execute(
                "SELECT 1 FROM requests WHERE attempt=? AND cost IS NULL",
                (attempt,),
            ).fetchone()
            if unknown or row[0] == "usage_unknown":
                raise Halt("Cannot finish an attempt with unresolved usage")
            db.execute(
                "UPDATE attempts SET state=?, result=? WHERE id=?",
                (state, encoded, attempt),
            )
            resumed = db.execute(
                "SELECT 1 FROM events WHERE id=?", ("resume:" + attempt,)
            ).fetchone()
            self._event(
                db,
                ("finish-resume:" if resumed else "finish:") + attempt,
                {"state": state, "result": result},
            )
            spec = decode_spec(
                json.loads(
                    db.execute(
                        "SELECT spec FROM registration WHERE id=1"
                    ).fetchone()[0]
                )
            )
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                for_spec(spec).finish(spec, attempt, state)

    def read(self) -> dict[str, Any]:
        """Read-only status: never creates a database or registers cells."""
        if not self.path.exists():
            return {"exists": False}
        db = sqlite3.connect(
            self.path.resolve().as_uri() + "?mode=ro", uri=True
        )
        db.row_factory = sqlite3.Row
        try:
            tables = {
                name: [
                    dict(r)
                    for r in db.execute(
                        "SELECT * FROM " + name + " ORDER BY rowid"
                    )
                ]
                for name in (
                    "registration",
                    "cells",
                    "attempts",
                    "requests",
                    "events",
                )
            }
            return {"exists": True, **tables}
        finally:
            db.close()

    def reconcile(
        self, request: str, usage: Usage, spec: TrialSpec, *, evidence_sha: str
    ) -> None:
        """Append a correction backed by a saved final provider receipt.

        Keep the original unknown receipt and its event. Corrections never
        authorize redispatch, clear censorship, or turn failures into solves.
        """
        with self.transaction() as db:
            self._identity(db, spec)
            row = db.execute(
                "SELECT cost, attempt FROM requests WHERE id=?", (request,)
            ).fetchone()
            if row is None:
                raise Halt("Unknown request")
            cost = spec.tariff.price(usage)
            if row[0] is not None:
                if row[0] != cost:
                    raise Halt("Cannot overwrite known usage")
                return
            self._event(
                db,
                "reconcile:" + request,
                {
                    "usage": asdict(usage),
                    "evidence_sha": evidence_sha,
                    "cost": cost,
                },
            )
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                for_spec(spec).reconcile(
                    spec, request, usage, evidence_sha, row[1]
                )
            db.execute(
                "UPDATE requests SET cost=? WHERE id=?", (cost, request)
            )
            db.execute(
                "UPDATE attempts SET state='censored', result=? WHERE id=?",
                (
                    canonical(
                        {
                            "solved": False,
                            "reason": "interrupted; final usage recovered",
                        }
                    ),
                    row[1],
                ),
            )

    def abandon(self, attempt: str, *, reason: str) -> None:
        """Seal an interrupted attempt without assuming zero missing usage."""
        if not reason.strip():
            raise ValueError("A recovery reason is required")
        with self.transaction() as db:
            row = db.execute(
                "SELECT state FROM attempts WHERE id=?", (attempt,)
            ).fetchone()
            if row is None or row[0] not in (
                "running",
                "usage_unknown",
                "censored",
            ):
                raise Halt("Only interrupted attempts can be sealed")
            self._event(
                db,
                "abandon:" + attempt,
                {"reason": reason, "redispatch": False},
            )
            db.execute(
                "UPDATE attempts SET state='censored', result=? WHERE id=?",
                (canonical({"solved": False, "reason": reason}), attempt),
            )
            spec = decode_spec(
                json.loads(
                    db.execute(
                        "SELECT spec FROM registration WHERE id=1"
                    ).fetchone()[0]
                )
            )
            if isinstance(spec, StudyTrialSpec):
                from .study_budget import for_spec

                for_spec(spec).finish(spec, attempt, "censored")

    def censor_solver(
        self,
        spec: StudyTrialSpec,
        attempt: str,
        closure: dict[str, Any],
        result: dict[str, Any],
    ) -> None:
        """Record a verified closure; shared admission remains blocked here.

        The accounting amendment must finish its separate shared-ledger
        write before another cell can start. Receipts are never modified.
        """
        with self.transaction() as db:
            self._identity(db, spec)
            old = db.execute(
                "SELECT state,result FROM attempts WHERE id=?", (attempt,)
            ).fetchone()
            if (
                old is None
                or old[0] not in ("usage_unknown", "censored")
                or old[1] not in (None, canonical(result))
                or result.get("solved") is not False
                or result.get("cost") is not None
            ):
                raise Halt("Censoring would replace an existing result")
            self._event(db, "censor:" + attempt, closure)
            db.execute(
                "UPDATE attempts SET state='censored',result=? WHERE id=?",
                (canonical(result), attempt),
            )
