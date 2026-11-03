"""Bounded tested host repairs; an explicit amendment can add one revision."""

import json
from pathlib import Path
from typing import Any, cast

from .artifacts import digest, file_sha, save
from .concurrent import ConcurrentBudget, Coordinator
from .journal import Halt
from .study_runner import code_identity

HOST_FILES = {
    "ladon/v2/" + name + ".py"
    for name in (
        "concurrent",
        "failure_evidence",
        "output_control",
        "inference",
        "journal",
        "study_budget",
        "cycles",
        "cycle_report",
        "cycle_repairs",
        "cycle_recovery",
        "retry_recovery",
        "codex",
        "__main__",
        "night",
        "night_report",
        "night_quota",
    )
}

HOST_FILES.add("tools/reports/ladon_mechanism_exposure.py")


def repair_limit(root: Path, record: dict[str, Any]) -> int:
    """Keep the original registration intact; allow one bound exception.

    The caller writes this separate record only after explicit user approval.
    It binds one third repair to the second revision and original stop. It
    cannot add trials or extend deadlines. A fourth repair requires its own
    separately bound approval record. A fifth requires a bound record of
    routine repair within the user's approved three-hour continuation.
    """
    path = root / "operational-extension.json"
    if not path.exists():
        return min(2, record["max_operational_revisions"])
    value = json.loads(path.read_text())
    window = json.loads((root / "live-window.json").read_text())
    if (
        record.get("protocol") != "ladon-night-1"
        or record["max_operational_revisions"] != 2
        or value.get("protocol") != "ladon-night-third-repair-1"
        or value.get("study_identity") != digest(record)
        or value.get("authorized_by") != "Guille"
        or not isinstance(value.get("authorization"), str)
        or not value["authorization"].strip()
        or value.get("additional_revisions") != 1
        or value.get("previous_revision_sha256")
        != file_sha(root / "operational-revisions/02/revision.json")
        or value.get("deadline") != window["deadline"]
        or value.get("allowances_replenished") is not False
        or type(value.get("authorized_at")) not in (int, float)
        or not window["started_at"]
        <= value["authorized_at"]
        < window["deadline"]
    ):
        raise Halt("Invalid third-repair authorization amendment")
    fourth = root / "operational-extension-4.json"
    if not fourth.exists():
        return 3
    value = json.loads(fourth.read_text())
    if (
        value.get("protocol") != "ladon-night-fourth-repair-1"
        or value.get("study_identity") != digest(record)
        or value.get("authorized_by") != "Guille"
        or not isinstance(value.get("authorization"), str)
        or not value["authorization"].strip()
        or value.get("additional_revisions") != 1
        or value.get("previous_revision_sha256")
        != file_sha(root / "operational-revisions/03/revision.json")
        or value.get("deadline") != window["deadline"]
        or value.get("allowances_replenished") is not False
        or type(value.get("authorized_at")) not in (int, float)
        or not window["started_at"]
        <= value["authorized_at"]
        < window["deadline"]
    ):
        raise Halt("Invalid fourth-repair authorization amendment")
    fifth = root / "operational-extension-5.json"
    if not fifth.exists():
        return 4
    value = json.loads(fifth.read_text())
    execution = json.loads((root / "execution-extension.json").read_text())
    if (
        value.get("protocol") != "ladon-night-retry-repair-1"
        or value.get("study_identity") != digest(record)
        or value.get("basis") != "standing_routine_repair_autonomy"
        or not value.get("authorization")
        or value.get("additional_revisions") != 1
        or value.get("previous_revision_sha256")
        != file_sha(root / "operational-revisions/04/revision.json")
        or value.get("execution_extension_sha256")
        != file_sha(root / "execution-extension.json")
        or value.get("deadline") != execution["deadline"]
        or value.get("allowances_replenished") is not False
        or value.get("retry_closed_unknowns") != 9
        or value.get("known_prefixes") != 5
        or value.get("unstarted") != 92
        or value.get("canary_cells") != 1
    ):
        raise Halt("Invalid routine retry-repair amendment")
    return 5


def extension_path(root: Path, index: int) -> Path:
    return root / (
        "operational-extension.json"
        if index == 3
        else f"operational-extension-{index}.json"
    )


def revisions(root: Path) -> list[dict[str, Any]]:
    study = json.loads((root / "study.json").read_text())
    rows: list[dict[str, Any]] = []
    for path in sorted(
        (root / "operational-revisions").glob("*/revision.json")
    ):
        record = json.loads(path.read_text())
        if record["index"] != len(rows) + 1 or record[
            "study_identity"
        ] != digest(json.loads((root / "study.json").read_text())):
            raise Halt("Invalid operational revision chain")
        if file_sha(path.parent / "stopped.json") != record["stopped_sha256"]:
            raise Halt("Repair terminal evidence changed")
        if (
            file_sha(path.parent / "verification.json")
            != record["verification_sha256"]
        ):
            raise Halt("Repair verification evidence changed")
        window = json.loads((root / "live-window.json").read_text())
        if (
            record["deadline"] != window["deadline"]
            or record["allowances_replenished"] is not False
        ):
            raise Halt("Repair changed the registered deadline or allowance")
        if record["index"] in (3, 4, 5):
            path = extension_path(root, record["index"])
            if (
                not path.exists()
                or record.get("authorization_amendment_sha256")
                != file_sha(path)
                or json.loads(path.read_text()).get("stopped_sha256")
                != record["stopped_sha256"]
            ):
                raise Halt(
                    "Additional repair does not match its authorization"
                )
        execution = root / "execution-extension.json"
        if record["index"] == 4 and (
            execution.exists() or "execution_amendment_sha256" in record
        ):
            if not execution.exists() or record.get(
                "execution_amendment_sha256"
            ) != file_sha(execution):
                raise Halt("Execution amendment differs from its revision")
        rows.append(record)
    if len(rows) > repair_limit(root, study):
        raise Halt("Operational repair allowance exhausted")
    return rows


def current_manifest(root: Path, record: dict[str, Any]) -> dict[str, str]:
    rows = revisions(root)
    return rows[-1]["code_manifest"] if rows else record["code_manifest"]


def repair(root: Path, evidence: Path, reason: str) -> dict[str, Any]:
    record = json.loads((root / "study.json").read_text())
    if (
        record.get("protocol") not in ("ladon-cycles-1", "ladon-night-1")
        or not reason.strip()
    ):
        raise Halt(
            "Repair requires a bounded cycle registration and diagnosis"
        )
    rows = revisions(root)
    if len(rows) >= repair_limit(root, record):
        raise Halt("Operational repair allowance exhausted")
    if (root / "finished.json").exists() or not (
        root / "stopped.json"
    ).exists():
        raise Halt("Only a stopped batch can receive an operational repair")
    verification = json.loads(evidence.read_text())
    if len(rows) in (2, 3, 4):
        extension = json.loads(extension_path(root, len(rows) + 1).read_text())
        if extension.get("stopped_sha256") != file_sha(root / "stopped.json"):
            raise Halt("Additional repair does not match its authorized stop")
    current = code_identity()
    prior = current_manifest(root, record)
    changed = {
        p
        for p in current.keys() | prior.keys()
        if current.get(p) != prior.get(p)
    }
    if not changed or not changed.issubset(HOST_FILES):
        raise Halt("Repair exceeds the registered host-only surface")
    if (
        verification.get("passed") is not True
        or verification.get("code_manifest") != current
    ):
        raise Halt("Repair lacks passing tests for the exact current sources")
    window = json.loads((root / "live-window.json").read_text())
    from .cycle_recovery import prepare as prepare_recovery

    recovery = prepare_recovery(root)
    stopped = json.loads((root / "stopped.json").read_text())
    quota: dict[str, Any] | None = None
    quota_path = root / "quota-state.json"
    if recovery and recovery.get("kind") in (
        "quota_notification_jitter",
        "quota_reset_jitter",
    ):
        archive = root / recovery.get("archive", "pre-admission-recovery")
        quota = cast(dict[str, Any], json.loads(quota_path.read_text()))
        if (
            file_sha(archive / "stopped.json")
            != file_sha(root / "stopped.json")
            or quota.get("stop_reason")
            != "Unknown quota: Weekly quota reset identity changed"
            or quota.get("high_water_used_percent", 100) >= 77
        ):
            raise Halt("Quota repair does not match the recorded stop")
    active = Coordinator(
        root, digest(record), workers=4, deadline=window["deadline"]
    )
    with active.running():
        # Every pending or orphaned request still blocks. A code patch alone
        # cannot authorize redispatch or forgive unknown native evidence.
        ConcurrentBudget(root, digest(record)).check()
    index = len(rows) + 1
    folder = root / "operational-revisions" / f"{index:02}"
    save(folder / "stopped.json", stopped)
    save(folder / "verification.json", verification)
    value = {
        "index": index,
        "study_identity": digest(record),
        "reason": reason,
        "changed": sorted(changed),
        "code_manifest": current,
        "stopped_sha256": file_sha(folder / "stopped.json"),
        "verification_sha256": file_sha(folder / "verification.json"),
        "deadline": window["deadline"],
        "allowances_replenished": False,
        "pre_admission_recovery": digest(recovery) if recovery else None,
    }
    if index in (3, 4, 5):
        value["authorization_amendment_sha256"] = file_sha(
            extension_path(root, index)
        )
    if index == 4 and (root / "execution-extension.json").exists():
        from .concurrent import execution_window

        execution_window(root, record)
        value["execution_amendment_sha256"] = file_sha(
            root / "execution-extension.json"
        )
    save(folder / "revision.json", value)
    if quota is not None:
        save(folder / "quota-before.json", quota)
        quota["stop_reason"] = None
        quota["acknowledged_revision"] = index
        # Freshness is never restored from disk. Restart still requires
        # the fixed-window full quota RPC before every model admission.
        save(quota_path, quota, immutable=False)
    # The terminal record remains durable in the immutable revision folder.
    (root / "stopped.json").unlink()
    return value
