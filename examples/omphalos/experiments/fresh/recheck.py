"""
Independent re-check of every proof a fresh run reports.

Why this exists: the solver's own checker runs inside the search, on a
live prover session, and the run trusts it. A proof counts in a result
only if a second check, outside the run, agrees. Until 2026-09-28 the
online checker accepted `Abort. Goal True. exact I.` as a proof of
anything (`docs/ladon_v2_audit.md`), and the audit's later re-check
compiled each proof but never read the assumptions it printed.

What the re-check does, for one proof (`recheck`):

1. Takes the **original problem file** as the statement. The proof text
   replaces its single `Proof. Admitted.` and nothing else; a proof that
   holds a forbidden command (`Admitted`, `Axiom`, a second theorem, ...)
   is refused before compiling (`runtime/proof_safety.py`). A file that
   holds a further theorem after the problem's own (`imo_1966_p5.v`
   adds `imo_1966_p5'`) is cut after the problem's admitted proof
   (`statement_source`, since 2026-12-09); until then the verifier
   refused every proof of such a problem.
2. Compiles the file with `rocq compile` in a fresh folder.
3. Reads `Print Assumptions` and refuses any axiom outside an allow-list.
4. Runs `coqchk` on the compiled module.

Steps 1 to 4 are Ladon v2's verifier (`ladon/v2/verifier.py`), reused as
it is. This module adds what a miniF2F problem needs around it:

- the four `Require Import` lines the online checker prepends
  (`pt.DEFAULT_EXTRA_IMPORTS`), so that both checks see the same tactics;
- the allow-list: Rocq's standard classical and real-number axioms, set
  extensionality of `Ensembles` (used by problems stated with finite
  sets), and the axioms **the problem file itself declares** (one
  problem declares a floor function). An axiom is matched by its full
  name or its last component, because Rocq prints the short name when
  the module is imported.

`recheck_run` applies it to every solved cell of a run and writes one
certificate per cell (`recheck.json`), which `experiments/fresh/
records.py` reads. No model call.

Usage:
    python -m experiments.fresh.recheck <campaign> <batch>
"""

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, cast

import yaml

import runtime.pytanque_utils as pt
from experiments.common import omphalos_launch as ol
from experiments.fresh import panels
from experiments.fresh.campaign import campaign_dir
from ladon.v2 import verifier
from runtime.paths import OMPHALOS_ROOT
from runtime.proof_safety import mask_literals

CERTIFICATE = "recheck.json"
SECONDS = 300.0
"""Deadline of one re-check, compile and kernel check together."""

STDLIB_AXIOMS = (
    *verifier.STANDARD_AXIOMS,
    "Ensembles.Extensionality_Ensembles",
)
"""Standard-library axioms a proof may rest on. The first six are Ladon
v2's list; set extensionality is added because the audit's certificates
show accepted proofs of finite-set problems using it."""

_DECLARATION = re.compile(
    r"(?m)^\s*(?:Axiom|Axioms|Parameter|Parameters|Conjecture|Hypothesis|"
    r"Variable)\s+([A-Za-z_][\w']*)"
)


def declared_axioms(source: str) -> tuple[str, ...]:
    """Names the problem file declares without proof before its theorem.
    They are part of the statement, so a proof may use them."""
    return tuple(_DECLARATION.findall(mask_literals(source)))


def allowed_axioms(source: str) -> tuple[str, ...]:
    names = {*STDLIB_AXIOMS, *declared_axioms(source)}
    names |= {n.rsplit(".", 1)[-1] for n in names}
    return tuple(sorted(names))


_THEOREM = re.compile(r"\b(?:Theorem|Lemma|Example|Corollary)\s+([\w']+)")
_ADMITTED_PROOF = re.compile(r"\bProof\s*\.\s*Admitted\s*\.")


def statement_source(source: str, theorem: str) -> str:
    """The statement the verifier is given: `source`, a problem file,
    cut right after the admitted proof of `theorem` if further theorems
    follow it.

    The verifier accepts a file with exactly one theorem. What follows a
    theorem cannot bear on its proof, so the cut changes nothing about
    what is proved. A file is cut only if `theorem` is its first theorem
    and its admitted proof comes before the second; any other file is
    returned as it is, and the verifier refuses it as before."""
    clean = mask_literals(source)
    headers = list(_THEOREM.finditer(clean))
    if len(headers) <= 1 or headers[0][1] != theorem:
        return source
    hole = _ADMITTED_PROOF.search(clean, headers[0].end())
    if hole is None or hole.start() > headers[1].start():
        return source
    return source[: hole.end()] + "\n"


def recheck(
    problem_file: str, theorem: str, proof: str, seconds: float = SECONDS
) -> dict[str, Any]:
    """The verifier's certificate for `proof` against the original
    problem file. `passed` is true only if the file compiles, every
    assumption is allowed and the kernel check accepts the module."""
    source = statement_source(
        (OMPHALOS_ROOT / problem_file).read_text(), theorem
    )
    return verifier.verify(
        source,
        theorem,
        proof,
        imports=pt.DEFAULT_EXTRA_IMPORTS,
        allowed_axioms=allowed_axioms(source),
        seconds=seconds,
    )


#####
##### A whole run
#####


def reported_proof(result: Path) -> str | None:
    """The proof a finished cell reports, or `None` if it reports none."""
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    with result.open() as f:
        raw: Any = yaml.load(f, Loader=loader)  # type: ignore[reportUnknownMemberType]
    outcome = cast(dict[str, Any], raw["outcome"]["result"])
    values = cast(list[Any], outcome.get("values") or [])
    if not outcome.get("success") or not values:
        return None
    return str(values[0])


def _recheck_cell(cell: str) -> tuple[str, bool | None]:
    directory = Path(cell)
    panel, _, problem, _ = directory.name.split("__")
    proof = reported_proof(directory / "result.yaml")
    if proof is None:
        return directory.name, None
    target = directory / CERTIFICATE
    if target.exists():
        return directory.name, bool(json.loads(target.read_text())["passed"])
    statement = panels.panel(panel)[problem]
    certificate = recheck(statement.file, statement.name, proof)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(certificate, indent=2, sort_keys=True))
    temporary.replace(target)
    return directory.name, bool(certificate["passed"])


def recheck_run(run: Path, workers: int = 4) -> dict[str, bool | None]:
    """Re-check every finished cell of `run` that reports a proof. A
    certificate that exists is read, not recomputed. Returns the verdict
    per cell; `None` marks a cell without a proof."""
    cells = [
        str(d)
        for d in sorted((run / "configs").iterdir())
        if ol.ground_truth(d) == "done"
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(_recheck_cell, cells))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign")
    parser.add_argument("batch")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    verdicts = recheck_run(
        campaign_dir(args.campaign) / "runs" / args.batch, args.workers
    )
    proofs = [v for v in verdicts.values() if v is not None]
    rejected = sorted(c for c, v in verdicts.items() if v is False)
    print(
        f"{len(verdicts)} finished cells, {len(proofs)} report a proof, "
        f"{sum(proofs)} pass the re-check."
    )
    for cell in rejected:
        print(f"REJECTED {cell}")
    if rejected:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
