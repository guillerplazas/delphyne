"""Bounded research proposals; isolated branches retain every candidate.

The model returns data, never commands. Only the host applies exact edits
to a positive-list copy; it never executes candidate code in this process.
"""

import ast
from dataclasses import asdict, replace
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
from typing import Any, cast

from delphyne.core.refs import Structured

from delphyne.stdlib.models import LLMRequest, LLMResponse, Schema, UserMessage
from delphyne.utils.typing import pydantic_dump, pydantic_load
from runtime.paths import OMPHALOS_ROOT

from .artifacts import canonical, digest, file_sha, manifest, save
from .contracts import (
    Cell,
    ConcurrentTrialSpec,
    Tariff,
    TrialSpec,
    decode_spec,
)
from .inference import Broker
from .journal import Halt, Journal
from .reassessment import entries
from .registration import tariff
from .sandbox import EDITABLE, validate_changes

PROPOSAL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "hypothesis", "risk", "edits"],
    "properties": {
        "title": {"type": "string"},
        "hypothesis": {"type": "string"},
        "risk": {"type": "string"},
        "edits": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["path", "old", "new"],
                "properties": {
                    "path": {"type": "string", "enum": list(EDITABLE)},
                    "old": {"type": "string"},
                    "new": {"type": "string"},
                },
            },
        },
    },
}

# Frozen context only: these files remain outside the editable surface.
REFERENCE_FILES = (
    ".framework/delphyne/core/chats.py",
    ".framework/delphyne/core/errors.py",
    ".framework/delphyne/stdlib/search/interactive.py",
    ".framework/delphyne/stdlib/queries.py",
    "prompts/baselines/standard/ProposeProofScript.feedback.jinja",
    "prompts/baselines/agentic/ProposeProofScriptAgentic.feedback.jinja",
)


def research_context(source: Path) -> dict[str, dict[str, str]]:
    return {
        "editable_source": {
            name: (source / name).read_text() for name in EDITABLE
        },
        "read_only_framework": {
            name: (source / name).read_text() for name in REFERENCE_FILES
        },
    }


def source_manifest(root: Path) -> dict[str, str]:
    paths = [
        str(p.relative_to(root))
        for p in root.rglob("*")
        if (p.is_file() or p.is_symlink())
        and ".git" not in p.relative_to(root).parts
        and p.relative_to(root) != Path("snapshot.json")
    ]
    return manifest(root, paths)


def reuse_origin(folder: Path, hint: int) -> dict[str, Any]:
    """Seal a completed historical research slot without copying its bill."""
    record = json.loads((folder / "candidate.json").read_text())
    proposal = json.loads((folder / "proposal.json").read_text())
    prompt = json.loads((folder / "prompt.json").read_text())
    spec = decode_spec(json.loads((folder / "registration.json").read_text()))
    state = Journal(folder / "journal.sqlite3").read()
    if record["proposal"] != proposal or prompt["hint"] != hint:
        raise Halt("Reused candidate proposal or hint mismatch")
    if (
        spec.role != "researcher"
        or not state["exists"]
        or len(state["registration"]) != 1
        or state["registration"][0]["spec"] != canonical(asdict(spec))
        or len(state["attempts"]) != 1
        or state["attempts"][0]["state"] != "complete"
        or not state["requests"]
        or any(
            q["cost"] is None or q["receipt"] is None
            for q in state["requests"]
        )
    ):
        raise Halt("Reuse requires a complete, accounted research journal")
    if not json.loads(state["attempts"][0]["result"]).get("retained"):
        raise Halt("Historical research did not retain a candidate")
    path = folder.resolve()
    origin = (
        str(path.relative_to(OMPHALOS_ROOT))
        if path.is_relative_to(OMPHALOS_ROOT)
        else str(path)
    )
    return {
        "hint": hint,
        "origin": origin,
        "registration": spec.identity,
        "backend": spec.backend,
        "files": {
            name: file_sha(folder / name)
            for name in (
                "candidate.json",
                "proposal.json",
                "prompt.json",
                "registration.json",
            )
        },
        "journal_digest": digest(state),
        "historical_requests": len(state["requests"]),
        "historical_cost": sum(q["cost"] for q in state["requests"]),
        "new_research_requests": 0,
    }


def retain_reused(
    source: Path, folder: Path, origin: dict[str, Any]
) -> dict[str, Any]:
    path = OMPHALOS_ROOT / origin["origin"]
    if reuse_origin(path, origin["hint"]) != origin:
        raise Halt("Historical candidate changed after pilot registration")
    proposal = json.loads((path / "proposal.json").read_text())
    record = retain(source, folder, proposal)
    save(folder / "proposal.json", proposal)
    save(folder / "reuse.json", origin)
    return record


def git(root: Path, *args: str) -> str:
    # New repository, no shared index/history, credentials, remote or hooks.
    proc = subprocess.run(
        [
            "git",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "user.name=Ladon Research",
            "-c",
            "user.email=ladon@localhost",
            *args,
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return proc.stdout.strip()


def retain(
    source: Path, folder: Path, proposal: dict[str, Any]
) -> dict[str, Any]:
    if (folder / "candidate.json").exists() or (folder / "repo").exists():
        raise Halt(
            "Candidate already retained; no overwrite or implicit retry"
        )
    if set(proposal) != {"title", "hypothesis", "risk", "edits"}:
        raise ValueError("Invalid proposal fields")
    for field in ("title", "hypothesis", "risk"):
        if not isinstance(proposal[field], str) or not proposal[field].strip():
            raise ValueError("Missing proposal rationale")
    raw_edits = proposal["edits"]
    if (
        not isinstance(raw_edits, list)
        or not 1 <= len(cast(list[Any], raw_edits)) <= 4
    ):
        raise ValueError("A proposal must contain one to four exact edits")
    edits = cast(list[dict[str, Any]], raw_edits)
    if len(canonical(proposal).encode()) > 64 * 1024:
        raise ValueError("Candidate exceeds the registered edit allowance")
    base = source_manifest(source)
    # Validate every replacement before writing anything.
    updated: dict[str, str] = {}
    for edit in edits:
        if set(edit) != {"path", "old", "new"} or any(
            not isinstance(v, str) for v in edit.values()
        ):
            raise ValueError("Invalid exact edit")
        name = edit["path"]
        if name not in EDITABLE or not edit["old"]:
            raise ValueError("Edit outside the allowed surface")
        text = updated.get(name, (source / name).read_text())
        if text.count(edit["old"]) != 1:
            raise ValueError("Replacement must match exactly once")
        updated[name] = text.replace(edit["old"], edit["new"], 1)
    for name, text in updated.items():
        if name.endswith(".py"):
            ast.parse(text, filename=name)
    folder.mkdir(parents=True, exist_ok=True)
    repo = folder / "repo"
    repo.mkdir()
    for name in base:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, path)
    # Git and the positive file manifest do not preserve empty mount points.
    # Retained repositories also run directly in the offline microbenchmark.
    (repo / ".rocq_cache").mkdir(exist_ok=True)
    (repo / "experiments/logs").mkdir(parents=True, exist_ok=True)
    save(repo / "snapshot.json", base)
    git(repo, "init", "--initial-branch=control")
    git(repo, "add", "--all")
    git(repo, "commit", "-m", "Frozen research control")
    baseline_commit = git(repo, "rev-parse", "HEAD")
    branch = "research/" + digest(proposal)[:16]
    git(repo, "switch", "-c", branch)
    for name, text in updated.items():
        (repo / name).write_text(text)
    changes = validate_changes(base, repo)
    patch = git(repo, "diff", "--no-ext-diff", "--binary")
    git(repo, "add", "--all")
    git(repo, "commit", "-m", "Retain bounded candidate for review")
    record = {
        "proposal": proposal,
        "baseline": base,
        "manifest": source_manifest(repo),
        "changed": changes,
        "baseline_commit": baseline_commit,
        "commit": git(repo, "rev-parse", "HEAD"),
        "branch": branch,
        "promoted": False,
        "repository": "repo",
    }
    save(folder / "candidate.json", record)
    save(folder / "patch.json", {"unified_diff": patch})
    return record


def propose(
    source: Path,
    folder: Path,
    baseline: TrialSpec,
    hint: int,
    *,
    model: str = "gpt-6-astra",
    effort: str = "high",
    task_contract: dict[str, Any] | None = None,
    frozen_tariff: Tariff | None = None,
) -> dict[str, Any]:
    if folder.exists():
        raise Halt(
            "Research slot exists; inspect/reconcile it, never redispatch"
        )
    hints = (
        {}
        if task_contract is not None
        else {
            **entries(OMPHALOS_ROOT / "docs/CLOSED_HINTS.md"),
            **entries(OMPHALOS_ROOT / "HINTS.md"),
        }
    )
    if task_contract is None and hint not in hints:
        raise ValueError("Unknown hint")
    source_files = source_manifest(source)
    expected = baseline.arm_manifests.get("control", baseline.source_manifest)
    if source_files != expected:
        raise Halt("Research control differs from its registration")
    context = research_context(source)
    prompt = (
        "Propose one small, mechanism-driven Omphalos improvement for hint "
        f"{hint}. Return exact text replacements in the supplied JSON schema. "
        "No shell, external tools, benchmark-specific special cases, new files, "
        "weakened proof checks, or changes to budgets, logs or the evaluator. "
        "Do not treat historical notes as established facts. The host will "
        "validate syntax and independently test the retained candidate. "
        "Framework files are read-only context. AnswerPrefix contains "
        "FeedbackMessage records; interactive search converts Error into "
        "FeedbackMessage before appending it to the prefix. For hint #79, "
        "omit only the unchanged pitfalls block until failed or incomplete "
        "proof verification, then retain it on later turns. "
        "Explain a falsifiable hypothesis and a concrete failure mode.\n"
        + canonical(
            {
                "hint": task_contract
                if task_contract is not None
                else hints[hint]["text"],
                "source": context,
            }
        )
    )
    cell = Cell("research", 0, "candidate", "qualification")
    spec = replace(
        baseline,
        campaign=str(
            folder.resolve().relative_to(Path(baseline.study_root).resolve())
        )
        if isinstance(baseline, ConcurrentTrialSpec)
        else folder.name,
        model=model,
        effort=effort,
        tariff=frozen_tariff if frozen_tariff is not None else tariff(model),
        cells=(cell,),
        families={"research": "research"},
        max_decisions=1,
        role="researcher",
        cell_seconds=600,
    )
    folder.mkdir(parents=True)
    save(folder / "registration.json", asdict(spec))
    save(folder / "prompt.json", {"hint": hint, "prompt": prompt})
    journal = Journal(folder / "journal.sqlite3")
    journal.create(spec)
    attempt = journal.begin(cell, spec)
    evidence = folder / "attempts" / attempt
    evidence.mkdir(parents=True)
    broker = Broker(
        journal, spec, attempt, evidence, time.monotonic() + spec.cell_seconds
    )
    request = LLMRequest(
        chat=(UserMessage(prompt),),
        options={},
        structured_output=Schema("research_proposal", None, PROPOSAL_SCHEMA),
    )
    try:
        response = pydantic_load(
            LLMResponse,
            broker.request(
                cast(dict[str, Any], pydantic_dump(LLMRequest, request))
            ),
        )
        if len(response.outputs) != 1 or not response.outputs[0].content:
            raise ValueError("Missing research proposal")
        content = response.outputs[0].content
        if isinstance(content, Structured):
            proposal = content.structured
        else:
            proposal = json.loads(content)
        save(folder / "proposal.json", proposal)
        record = retain(source, folder, proposal)
        journal.finish(
            attempt, {"retained": True, "candidate": digest(record)}
        )
        return record
    except BaseException as exc:
        save(
            folder / "failure.json",
            {"type": type(exc).__name__, "message": str(exc)},
        )
        try:
            journal.finish(
                attempt,
                {"retained": False, "error": type(exc).__name__},
                state="censored"
                if isinstance(exc, (Halt, KeyboardInterrupt, TimeoutError))
                else "failed",
            )
        except Halt:
            pass
        raise
    finally:
        broker.close()


def candidate_sources(arguments: list[str]) -> dict[str, Path]:
    result: dict[str, Path] = {}
    for item in arguments:
        name, value = item.split("=", 1)
        if (
            not re.fullmatch(r"[a-z][a-z0-9_]{0,40}", name)
            or name == "control"
            or name in result
        ):
            raise ValueError("Unique candidate arm names are required")
        path = Path(value).resolve()
        base = OMPHALOS_ROOT / "experiments/campaigns/ladon_v2"
        if not path.is_relative_to(base.resolve()):
            raise ValueError(
                "Candidate must be inside the Ladon v2 artifact directory"
            )
        result[name] = path
    return result
