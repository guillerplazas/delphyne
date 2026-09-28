"""Independent compilation of the original theorem and kernel validation.

The caller supplies trusted source, never a candidate-selected path. The
only substitution is the single admitted proof body. Each invocation uses
a fresh directory and checks the resulting module with coqchk. Certificates
bind the statement, preamble, proof, imports, executable and axiom policy.
"""

from dataclasses import asdict
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any

from runtime.proof_safety import mask_literals, proof_body

from .artifacts import digest, file_sha
from .process import run
from .sandbox import command

VERSION = "original-theorem-kernel-v1"
# These are standard Rocq real/classical assumptions, not candidate axioms.
# Unknown assumptions fail closed and require a new registered policy.
STANDARD_AXIOMS = (
    "ClassicalDedekindReals.sig_forall_dec",
    "ClassicalDedekindReals.sig_not_dec",
    "Classical_Prop.classic",
    "ClassicalEpsilon.constructive_indefinite_description",
    "ClassicalDescription.constructive_definite_description",
    "FunctionalExtensionality.functional_extensionality_dep",
)


def compilation_source(
    source: str, theorem: str, proof: str, imports: tuple[str, ...] = ()
) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9']*", theorem):
        raise ValueError("Invalid theorem identifier")
    clean = mask_literals(source)
    headers = list(
        re.finditer(r"\b(?:Theorem|Lemma|Example|Corollary)\s+(\w+)\b", clean)
    )
    if len(headers) != 1 or headers[0][1] != theorem:
        raise ValueError("Expected exactly the original target theorem")
    holes = list(re.finditer(r"\bProof\s*\.\s*Admitted\s*\.", clean))
    if len(holes) != 1 or holes[0].start() < headers[0].end():
        raise ValueError("Expected one admitted target body")
    # Source may have trusted definitions, but not extra admitted theorems.
    if len(re.findall(r"\bAdmitted\b", clean)) != 1:
        raise ValueError("Additional admitted source declarations")
    h = holes[0]
    body = proof_body(proof)
    return (
        "\n".join(imports)
        + "\n"
        + source[: h.start()]
        + "Proof.\n"
        + body
        + "\nQed.\n"
        + source[h.end() :]
        + f"\nCheck {theorem}.\nPrint Assumptions {theorem}.\n"
    )


def assumptions(output: str) -> set[str]:
    if "Axioms:" not in output:
        if "Closed under the global context" not in output:
            raise ValueError("Missing assumption report")
        return set()
    tail = output.rsplit("Axioms:", 1)[1]
    names = re.findall(r"(?m)^([A-Za-z_][\w'.]*)\s*:", tail)
    if not names:
        raise ValueError("Unparseable assumption report")
    return set(names)


def verify(
    source: str,
    theorem: str,
    proof: str,
    *,
    imports: tuple[str, ...] = (),
    allowed_axioms: tuple[str, ...] = STANDARD_AXIOMS,
    seconds: float = 120,
) -> dict[str, Any]:
    identity = dict(
        version=VERSION,
        source=digest(source),
        theorem=theorem,
        proof=digest(proof),
        imports=imports,
        allowed_axioms=allowed_axioms,
    )
    result: dict[str, Any] = {"identity": identity, "passed": False}
    try:
        generated = compilation_source(source, theorem, proof, imports)
        compiler, checker = shutil.which("rocq"), shutil.which("coqchk")
        if compiler is None or checker is None:
            raise ValueError(
                "Independent Rocq compiler and coqchk are required"
            )
        result.update(
            compiler_sha=file_sha(Path(compiler).resolve()),
            checker_sha=file_sha(Path(checker).resolve()),
        )
        module = "LadonProof_" + digest(identity)[:24]
        result["qualified_constant"] = module + "." + theorem
        with tempfile.TemporaryDirectory(prefix="ladon-kernel-") as temp:
            root = Path(temp)
            source_dir, scratch = root / "source", root / "scratch"
            (source_dir / ".rocq_cache").mkdir(parents=True)
            (source_dir / "experiments/logs").mkdir(parents=True)
            scratch.mkdir()
            (scratch / f"{module}.v").write_text(generated)
            compiled = run(
                command(
                    source_dir,
                    scratch,
                    [compiler, "compile", "-q", f"{module}.v"],
                    cwd="/scratch",
                ),
                cwd=root,
                seconds=seconds,
            )
            result["compile"] = asdict(compiled)
            if (
                compiled.returncode
                or compiled.timed_out
                or compiled.output_limited
            ):
                return result
            used = assumptions(compiled.stdout)
            result["assumptions"] = sorted(used)
            if used - set(allowed_axioms):
                raise ValueError(
                    "Unregistered assumptions: "
                    + ", ".join(sorted(used - set(allowed_axioms)))
                )
            checked = run(
                command(
                    source_dir,
                    scratch,
                    [checker, "-silent", module],
                    cwd="/scratch",
                ),
                cwd=root,
                seconds=seconds - compiled.elapsed,
            )
            result["kernel"] = asdict(checked)
            result["compiled_sha"] = file_sha(scratch / f"{module}.vo")
            result["passed"] = (
                checked.returncode == 0
                and not checked.timed_out
                and not checked.output_limited
            )
    except (ValueError, OSError, TimeoutError) as exc:
        result["error"] = str(exc)
    return result
