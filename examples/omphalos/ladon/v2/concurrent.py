"""Owned, isolated attempts sharing conservative study admission.

Only this process's live worker leases excuse pending reservations. Leases
are deliberately not restored from disk: a crash consumes reservations and
requires reconciliation, never redispatch. login.lock is held by the CLI.
"""

from collections.abc import Callable, Generator
from concurrent.futures import (
    Future,
    ThreadPoolExecutor,
    wait,
    FIRST_COMPLETED,
)
from contextlib import contextmanager
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any

from .artifacts import canonical, digest, file_sha, manifest, save
from .contracts import Cell, ConcurrentTrialSpec, StudyTrialSpec, Usage
from .failure_evidence import POLICY, terminal_failure
from .journal import ACCOUNTING_LOCK, Halt, Journal
from .study_budget import StudyBudget

CEILINGS = {
    "qualification": 24,
    "train": 48,
    "validation": 48,
    "solver_attempts": 120,
    "research_requests": 3,
    "all_requests": 3843,
}
LAUNCH_RESERVE = 720.0


class LaunchDeferred(Exception):
    """No attempt was reserved; launch awaits cooldown or the next window."""


@dataclass(frozen=True)
class Owner:
    spec: ConcurrentTrialSpec
    folder: Path
    attempt: str
    thread: int

    @property
    def key(self) -> str:
        return self.spec.identity + ":" + self.attempt


_ACTIVE: dict[str, "Coordinator"] = {}


def execution_window(root: Path, record: dict[str, Any]) -> dict[str, Any]:
    """Read an explicit time/concurrency amendment without rebasing budgets."""
    path = root / "execution-extension.json"
    if not path.exists():
        return {
            "max_workers": record["max_workers"],
            "deadline": record["deadline"],
            "report_deadline": record["report_deadline"],
        }
    value = json.loads(path.read_text())
    times = [
        value.get(k) for k in ("authorized_at", "deadline", "report_deadline")
    ]
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in times):
        raise Halt("Invalid execution amendment timestamps")
    stopped = root / "operational-revisions/04/stopped.json"
    if not stopped.exists():
        stopped = root / "stopped.json"
    if (
        record.get("protocol") != "ladon-night-1"
        or value.get("protocol") != "ladon-night-execution-extension-1"
        or value.get("study_identity") != digest(record)
        or value.get("authorized_by") != "Guille"
        or not isinstance(value.get("authorization"), str)
        or not value["authorization"].strip()
        or value.get("original_deadline") != record["deadline"]
        or not value["authorized_at"]
        < value["deadline"]
        <= value["authorized_at"] + 10800
        or value["deadline"] <= record["deadline"]
        or value["report_deadline"] != value["deadline"] + 3600
        or type(value.get("max_workers")) is not int
        or value["max_workers"] not in (4, 8, 16)
        or value.get("allowances_replenished") is not False
        or value.get("fresh_proposals") != 0
        or value.get("ceilings_sha256") != digest(record["ceilings"])
        or value.get("quota_policy_sha256") != digest(record["quota_policy"])
        or value.get("previous_revision_sha256")
        != file_sha(root / "operational-revisions/03/revision.json")
        or not stopped.exists()
        or value.get("stopped_sha256") != file_sha(stopped)
        or value.get("validation_registration_sha256")
        != file_sha(root / "validation/registration.json")
    ):
        raise Halt("Execution amendment changed its authorized scope")
    return value


def coordinator(spec: StudyTrialSpec) -> "Coordinator":
    root = str(Path(spec.study_root).resolve())
    active = _ACTIVE.get(root)
    if active is None or active.identity != spec.study_identity:
        raise Halt("Concurrent admission requires the owning coordinator")
    return active


class Coordinator:
    def __init__(
        self, root: Path, identity: str, *, workers: int, deadline: float
    ) -> None:
        record = json.loads((root / "study.json").read_text())
        if workers not in (1, 4):
            if (
                record.get("protocol") != "ladon-night-1"
                or not (root / "execution-extension.json").exists()
                or workers not in (8, 16)
            ):
                raise ValueError(
                    "Worker count requires a registered amendment"
                )
            window = execution_window(root, record)
            if (
                workers > window["max_workers"]
                or deadline > window["deadline"]
            ):
                raise Halt(
                    "Workers or deadline exceed the execution amendment"
                )
        self.root, self.identity = root.resolve(), identity
        self.workers, self.deadline = workers, deadline
        self.owners: dict[str, Owner] = {}
        self.fault: str | None = None
        self.phase = "starting"
        self.stop_heartbeat = threading.Event()
        self.events_path = self.root / "capacity-events.json"
        self.capacity_events: list[dict[str, Any]] = (
            json.loads(self.events_path.read_text())
            if self.events_path.exists()
            else []
        )
        self.cooldown_until = max(
            (e["cooldown_until"] for e in self.capacity_events), default=0.0
        )
        from .night_quota import QuotaGuard

        self.quota = (
            QuotaGuard(self.root, record["quota_policy"])
            if record.get("protocol") == "ladon-night-1"
            else None
        )
        self.expected_host: dict[str, str] | None = record.get("code_manifest")
        if (
            record.get("protocol") in ("ladon-cycles-1", "ladon-night-1")
            and self.expected_host is not None
        ):
            from .cycle_repairs import current_manifest

            self.expected_host = current_manifest(self.root, record)

    def block(self, reason: str) -> None:
        self.fault = self.fault or reason

    def admissible(self) -> None:
        if self.fault:
            raise Halt(self.fault)
        if time.time() >= self.deadline:
            raise Halt("Registered batch deadline reached")
        if self.expected_host is not None:
            from .study_runner import code_identity

            if code_identity() != self.expected_host:
                self.block("Registered host sources changed during execution")
                raise Halt(self.fault)

    def claim(
        self, spec: ConcurrentTrialSpec, folder: Path, attempt: str
    ) -> None:
        self.admissible()
        if (
            time.time() < self.cooldown_until
            or time.time() + spec.cell_seconds + 60 > self.deadline
        ):
            raise LaunchDeferred("Launch is outside the admission window")
        if coordinator(
            spec
        ) is not self or not folder.resolve().is_relative_to(self.root):
            raise Halt("Worker registration escaped its coordinator")
        owner = Owner(spec, folder.resolve(), attempt, threading.get_ident())
        if owner.key in self.owners or any(
            o.thread == owner.thread for o in self.owners.values()
        ):
            raise Halt("Worker already owns an attempt")
        if len(self.owners) >= self.workers:
            raise Halt("Concurrent worker allowance exhausted")
        self.owners[owner.key] = owner

    def require_owner(self, spec: StudyTrialSpec, attempt: str) -> Owner:
        self.admissible()
        owner = self.owners.get(spec.identity + ":" + attempt)
        if owner is None or owner.thread != threading.get_ident():
            raise Halt("Admission has no live owner")
        if spec.role == "solver":
            cell = next(
                c for c in spec.cells if attempt.startswith(c.key + ":")
            )
            source = owner.folder / "snapshots" / cell.arm
            expected = spec.arm_manifests.get(cell.arm, spec.source_manifest)
            if expected and manifest(source, expected) != expected:
                self.block(
                    "Registered worker snapshot changed during execution"
                )
                raise Halt(self.fault)
        return owner

    def pending(self, spec: StudyTrialSpec) -> set[str]:
        budget = ConcurrentBudget(self.root, self.identity)
        with budget.connect() as db:
            prefix = spec.identity + ":"
            return {
                k[len(prefix) :]
                for k in budget.pending_requests(db)
                if k.startswith(prefix)
            }

    def capacity_failure(
        self, request: str, *, known_settlements: int = 0
    ) -> None:
        now = time.time()
        if any(e["request"] == request for e in self.capacity_events):
            return
        recent = [e for e in self.capacity_events if now - e["at"] <= 900]
        previous = self.capacity_events[-1] if self.capacity_events else None
        streak = (
            previous.get("streak", 1) + 1
            if previous
            and previous.get("known_settlements") == known_settlements
            else 1
        )
        self.cooldown_until = now + min(240, 60 * 2 ** min(2, streak - 1))
        self.capacity_events.append(
            {
                "request": request,
                "at": now,
                "cooldown_until": self.cooldown_until,
                "known_settlements": known_settlements,
                "streak": streak,
            }
        )
        save(self.events_path, self.capacity_events, immutable=False)
        if len(recent) >= 2:
            self.block(
                "Three provider capacity failures within fifteen minutes"
            )

    def heartbeat(self, state: str = "running") -> None:
        with ACCOUNTING_LOCK:
            save(
                self.root / "heartbeat.json",
                {
                    "state": state,
                    "at": time.time(),
                    "pid": os.getpid(),
                    "study_identity": self.identity,
                    "phase": self.phase,
                    "deadline": self.deadline,
                    "max_workers": self.workers,
                    "fault": self.fault,
                    "cooldown_until": self.cooldown_until,
                    "quota": self.quota.status() if self.quota else None,
                    "workers": [
                        {
                            "attempt": o.key,
                            "stage": str(o.folder.relative_to(self.root)),
                        }
                        for o in self.owners.values()
                    ],
                },
                immutable=False,
            )

    def pulse(self) -> None:
        while not self.stop_heartbeat.wait(15):
            self.heartbeat()

    @contextmanager
    def running(self) -> Generator["Coordinator"]:
        key = str(self.root)
        with ACCOUNTING_LOCK:
            if key in _ACTIVE:
                raise Halt("Coordinator already running")
            _ACTIVE[key] = self
        thread = threading.Thread(target=self.pulse, daemon=True)
        try:
            # No owned leases exist yet; this rejects every orphan from a crash.
            ConcurrentBudget(self.root, self.identity).check()
            self.heartbeat()
            thread.start()
            yield self
        finally:
            self.stop_heartbeat.set()
            if thread.is_alive():
                thread.join(timeout=20)
            self.heartbeat("stopped" if self.fault else "idle")
            with ACCOUNTING_LOCK:
                _ACTIVE.pop(key, None)

    def work(self, function: Callable[[], Any]) -> Any:
        """Release process-local ownership only after durable settlement."""
        try:
            return function()
        except LaunchDeferred:
            raise
        except BaseException as exc:
            with ACCOUNTING_LOCK:
                self.block(f"{type(exc).__name__}: {exc}")
            raise
        finally:
            with ACCOUNTING_LOCK:
                for key, owner in list(self.owners.items()):
                    if owner.thread == threading.get_ident():
                        del self.owners[key]


class ConcurrentBudget(StudyBudget):
    def _check_attempts(
        self,
        db: sqlite3.Connection,
        closed: set[str],
        active: str | None = None,
    ) -> None:
        from .cycle_recovery import pending

        super()._check_attempts(db, closed | pending(self.root).keys(), active)

    def resume(self, spec: StudyTrialSpec, attempt: str) -> None:
        from .cycle_recovery import pending

        if spec.identity + ":" + attempt not in pending(self.root):
            raise Halt("Concurrent continuation lacks pre-admission evidence")
        self._coordinator().require_owner(spec, attempt)
        super().resume(spec, attempt)

    def check(self) -> None:
        super().check()
        record = json.loads((self.root / "study.json").read_text())
        if record.get("protocol") not in ("ladon-cycles-1", "ladon-night-1"):
            return
        names = [
            "qualification-w1",
            "qualification-w4",
            *[
                f"cycle-{i}/{stage}"
                for i in range(1, 4)
                for stage in ("candidate", "train", "validation")
            ],
        ]
        if record.get("protocol") == "ladon-night-1":
            names = record["stages"]
        # Test fixtures and standalone owned-ledger consumers have no frozen
        # cycle schedule. The concrete campaign audits every registered slot.
        if "cycles" not in record and "stages" not in record:
            return
        attempts: dict[str, tuple[str, str, str]] = {}
        requests: dict[str, tuple[str, str | None, float | None]] = {}
        for name in names:
            state = Journal(self.root / name / "journal.sqlite3").read()
            if not state["exists"]:
                continue
            from .contracts import decode_spec

            spec = decode_spec(json.loads(state["registration"][0]["spec"]))
            if (
                not isinstance(spec, ConcurrentTrialSpec)
                or spec.study_identity != self.identity
            ):
                raise Halt("Foreign local registration in cycle ledger")
            cells = {c.key: c for c in spec.cells}
            for row in state["attempts"]:
                key = spec.identity + ":" + row["id"]
                if key in attempts:
                    raise Halt("Duplicate attempt identity across cycle slots")
                attempts[key] = (
                    spec.role,
                    cells[row["cell"]].partition,
                    row["state"],
                )
            for row in state["requests"]:
                key = spec.identity + ":" + row["id"]
                if key in requests:
                    raise Halt(
                        "Duplicate admission identity across cycle slots"
                    )
                receipt = (
                    canonical(json.loads(row["receipt"])["usage"])
                    if row["receipt"] is not None
                    else None
                )
                requests[key] = spec.role, receipt, row["cost"]
        with self.connect() as db:
            shared_attempts = {
                r[0]: tuple(r[1:])
                for r in db.execute("SELECT id,role,stage,state FROM attempts")
            }
            shared_requests = {
                r[0]: tuple(r[1:])
                for r in db.execute(
                    "SELECT id,role,receipt,cost FROM requests"
                )
            }
        if attempts != shared_attempts or requests != shared_requests:
            raise Halt("Cycle local and shared accounting disagree")

    def pending_requests(self, db: sqlite3.Connection) -> set[str]:
        return self._pending_requests(db)

    def limits(self) -> dict[str, int]:
        value = json.loads((self.root / "study.json").read_text())
        if digest(value) != self.identity or value.get("protocol") not in (
            "ladon-cycles-1",
            "ladon-validation-1",
            "ladon-night-1",
        ):
            raise Halt("Concurrent study identity changed")
        maxima = (
            CEILINGS
            if value["protocol"] == "ladon-cycles-1"
            else {
                "qualification": 12,
                "train": 264,
                "validation": 240,
                "solver_attempts": 516,
                "research_requests": 8,
                "diagnostic_requests": 4,
                "all_requests": 16524,
            }
        )
        if value["protocol"] == "ladon-night-1":
            from .night_quota import CEILINGS as NIGHT_CEILINGS

            maxima = NIGHT_CEILINGS
        limits = value.get("ceilings", {})
        if set(limits) != set(maxima) or any(
            type(limits[k]) is not int or not 0 <= limits[k] <= v
            for k, v in maxima.items()
        ):
            raise Halt("Unregistered concurrent study limits")
        return limits

    def create(self) -> None:
        super().create()
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS terminal_failures (id TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )

    def _coordinator(self) -> Coordinator:
        active = _ACTIVE.get(str(self.root.resolve()))
        if active is None or active.identity != self.identity:
            raise Halt("Study has no owning coordinator")
        return active

    def _owned_attempts(self) -> set[str]:
        owners = self._coordinator().owners
        with self.connect() as db:
            for owner in owners.values():
                shared = db.execute(
                    "SELECT state FROM attempts WHERE id=?", (owner.key,)
                ).fetchone()
                if shared is None:
                    continue
                with sqlite3.connect(
                    f"file:{owner.folder / 'journal.sqlite3'}?mode=ro",
                    uri=True,
                ) as local:
                    attempt = local.execute(
                        "SELECT state FROM attempts WHERE id=?",
                        (owner.attempt,),
                    ).fetchone()
                    rows = local.execute(
                        "SELECT id,receipt,cost FROM requests WHERE attempt=?",
                        (owner.attempt,),
                    ).fetchall()
                calls = {
                    owner.spec.identity + ":" + r[0]: (
                        canonical(json.loads(r[1])["usage"]) if r[1] else None,
                        r[2],
                    )
                    for r in rows
                }
                global_calls = {
                    r[0]: (r[1], r[2])
                    for r in db.execute(
                        "SELECT id,receipt,cost FROM requests WHERE id LIKE ?",
                        (owner.key + ":%",),
                    )
                }
                states = (
                    ("usage_unknown", "censored")
                    if shared[0] == "censored"
                    else (shared[0],)
                )
                if (
                    attempt is None
                    or attempt[0] not in states
                    or calls != global_calls
                ):
                    raise Halt("Local/shared owned attempt disagrees")
        return set(owners)

    def _pending_requests(self, db: sqlite3.Connection) -> set[str]:
        owners = self._coordinator().owners
        pending: set[str] = set()
        for row in db.execute("SELECT id FROM requests WHERE receipt IS NULL"):
            key = row[0]
            owner = owners.get(key.rsplit(":", 1)[0])
            if owner is None:
                raise Halt("Orphaned request reservation; never redispatch")
            with sqlite3.connect(
                f"file:{owner.folder / 'journal.sqlite3'}?mode=ro", uri=True
            ) as local:
                receipt = local.execute(
                    "SELECT receipt,cost FROM requests WHERE id=?",
                    (key[len(owner.spec.identity) + 1 :],),
                ).fetchone()
                attempt = local.execute(
                    "SELECT state FROM attempts WHERE id=?", (owner.attempt,)
                ).fetchone()
            shared = db.execute(
                "SELECT state FROM attempts WHERE id=?", (owner.key,)
            ).fetchone()
            if (
                receipt != (None, None)
                or attempt != ("running",)
                or shared is None
                or shared[0] != "running"
            ):
                raise Halt("Local/shared pending reservation disagrees")
            pending.add(key)
        return pending

    def _closed_solver(self, db: sqlite3.Connection) -> dict[str, str]:
        closed = super()._closed_solver(db)
        for row in db.execute("SELECT id,value FROM terminal_failures"):
            index = json.loads(row[1])
            path = self.root / index["path"]
            if file_sha(path) != index["sha256"]:
                raise Halt("Terminal closure changed")
            value = json.loads(path.read_text())
            if manifest(self.root, value["files"]) != value["files"]:
                raise Halt("Terminal native evidence changed")
            request, owner = (
                value["spec_identity"] + ":" + value["request"],
                value["spec_identity"] + ":" + value["attempt"],
            )
            receipt = db.execute(
                "SELECT receipt,cost FROM requests WHERE id=?", (request,)
            ).fetchone()
            attempt = db.execute(
                "SELECT state FROM attempts WHERE id=?", (owner,)
            ).fetchone()
            if (
                request != row[0]
                or value["policy"] != POLICY
                or value["cost"] is not None
                or value["redispatch"] is not False
                or receipt is None
                or tuple(receipt) != ("null", None)
                or attempt is None
                or attempt[0] != "censored"
            ):
                raise Halt("Terminal closure contradicts shared reservations")
            closed[request] = owner
        return closed

    def begin(self, spec: StudyTrialSpec, cell: Cell, attempt: str) -> None:
        self._coordinator().require_owner(spec, attempt)
        super().begin(spec, cell, attempt)

    def admit(self, spec: StudyTrialSpec, request: str) -> None:
        active = self._coordinator()
        owner = active.require_owner(spec, request.rsplit(":", 1)[0])
        if active.quota:
            active.quota.require(owner.key)
        super().admit(spec, request)

    def settle(
        self, spec: StudyTrialSpec, request: str, usage: Usage | None
    ) -> None:
        super().settle(spec, request, usage)
        if usage is not None:
            return
        active = self._coordinator()
        owner = active.owners.get(
            spec.identity + ":" + request.rsplit(":", 1)[0]
        )
        try:
            if owner is None:
                raise Halt("Failure receipt has no owner")
            evidence = owner.folder / "attempts" / owner.attempt
            native = evidence / f"events-{request.rsplit(':', 1)[1]}.jsonl"
            terminal = terminal_failure(native, request)
            closure = {
                "policy": POLICY,
                "spec_identity": spec.identity,
                "request": request,
                "attempt": owner.attempt,
                "kind": terminal["failure_kind"],
                "cost": None,
                "redispatch": False,
                "thread": terminal["thread"],
                "turn": terminal["turn"],
                "files": manifest(
                    self.root, [str(native.relative_to(self.root))]
                ),
            }
            path = evidence / "terminal-closure.json"
            save(path, closure)
            with self.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute(
                    "INSERT INTO terminal_failures VALUES (?,?)",
                    (
                        spec.identity + ":" + request,
                        canonical(
                            {
                                "path": str(path.relative_to(self.root)),
                                "sha256": file_sha(path),
                            }
                        ),
                    ),
                )
                db.execute(
                    "UPDATE attempts SET state='censored' WHERE id=?",
                    (owner.key,),
                )
            if terminal["failure_kind"] == "serverOverloaded":
                with self.connect() as db:
                    known = db.execute(
                        "SELECT COUNT(*) FROM requests WHERE cost IS NOT NULL"
                    ).fetchone()[0]
                active.capacity_failure(
                    spec.identity + ":" + request, known_settlements=known
                )
        except Exception as exc:
            # Keep both receipts durable even when the evidence is unacceptable.
            # The original provider exception still propagates from the broker.
            active.block(f"Unconfirmed terminal failure: {exc}")


def close_attempt(
    folder: Path, spec: StudyTrialSpec, attempt: str
) -> dict[str, Any]:
    budget = ConcurrentBudget(Path(spec.study_root), spec.study_identity)
    if attempt not in budget.closed_solver(spec).values():
        raise Halt("Attempt has no confirmed terminal closure")
    evidence = folder / "attempts" / attempt
    closure = json.loads((evidence / "terminal-closure.json").read_text())
    failure_path = evidence / "failure.json"
    failure: dict[str, Any] = (
        json.loads(failure_path.read_text()) if failure_path.exists() else {}
    )
    result = {
        "solved": False,
        "certificate": None,
        "cost": None,
        "termination": closure["kind"] + "_usage_unknown",
        "elapsed_seconds": failure.get("elapsed_seconds"),
    }
    Journal(folder / "journal.sqlite3").censor_solver(
        spec, attempt, closure, result
    )
    return result


def execute(
    folder: Path,
    spec: ConcurrentTrialSpec,
    active: Coordinator,
    *,
    workers: int,
    cells: tuple[Cell, ...] | None = None,
) -> dict[str, Any]:
    from .runner import CandidateFailure, run_cell

    state = Journal(folder / "journal.sqlite3").read()
    from .cycle_recovery import pending as pending_recoveries, release_intent

    continuations = {
        value["attempt"]: value
        for value in pending_recoveries(active.root).values()
        if value["spec_identity"] == spec.identity
    }
    completed = {
        a["cell"] for a in state["attempts"] if a["id"] not in continuations
    }
    budget = ConcurrentBudget(active.root, active.identity)
    budget.check()
    closed = set(budget.closed_solver(spec).values())
    if any(
        a["state"] not in ("complete", "failed")
        and a["id"] not in closed | continuations.keys()
        for a in state["attempts"]
    ):
        raise Halt("Interrupted local attempt; never redispatch")
    queue = [
        c
        for c in (cells if cells is not None else spec.cells)
        if c.key not in completed
    ]
    problems = json.loads((folder / "problems.json").read_text())
    started = time.time()

    def run(cell: Cell) -> None:
        def job() -> None:
            continuation = continuations.get(cell.key + ":0")
            if continuation:
                release_intent(active.root, continuation)
            try:
                result = run_cell(
                    folder,
                    folder / "snapshots" / cell.arm,
                    spec,
                    cell,
                    problems[cell.problem],
                    resume=continuation,
                )
            except Halt:
                if cell.key + ":0" not in budget.closed_solver(spec).values():
                    raise
                result = close_attempt(folder, spec, cell.key + ":0")
            except CandidateFailure:
                rows = Journal(folder / "journal.sqlite3").read()["attempts"]
                row = next(a for a in rows if a["cell"] == cell.key)
                if row["state"] != "failed":
                    raise
                result = json.loads(row["result"])
            print(
                json.dumps(
                    {
                        "stage": str(folder.relative_to(active.root)),
                        "cell": cell.key,
                        "solved": result["solved"],
                        "termination": result.get("termination", "complete"),
                    }
                ),
                flush=True,
            )

        active.work(job)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending: dict[Future[None], Cell] = {}
        while queue or pending:
            while (
                queue
                and len(pending) < workers
                and not active.fault
                and time.time() >= active.cooldown_until
                and time.time() + LAUNCH_RESERVE <= active.deadline
            ):
                cell = queue.pop(0)
                pending[pool.submit(run, cell)] = cell
            if pending:
                done, _ = wait(pending, timeout=5, return_when=FIRST_COMPLETED)
                for future in done:
                    cell = pending.pop(future)
                    try:
                        future.result()
                    except LaunchDeferred:
                        queue.insert(0, cell)
                    except Exception as exc:
                        active.block(f"{type(exc).__name__}: {exc}")
            elif (
                active.fault
                or time.time() + LAUNCH_RESERVE > active.deadline
                or not queue
            ):
                break
            else:
                active.stop_heartbeat.wait(
                    min(5, max(0.1, active.cooldown_until - time.time()))
                )
    result = {
        "started_at": started,
        "ended_at": time.time(),
        "workers": workers,
        "unstarted": len(queue),
        "fault": active.fault,
    }
    if active.fault:
        raise Halt(active.fault)
    return result
