"""Conservative proof-body boundary; kernel checking remains mandatory.

Comments and strings are lexed, not removed with a regex. This prevents
vernacular commands hidden after a tactic, in nested comments, or across
lines from escaping the theorem being checked. This is deliberately not a
complete Rocq parser. Unsupported commands fail closed.
"""

import re


class UnsafeProof(ValueError):
    pass


def mask_literals(text: str) -> str:
    """Preserve offsets while masking nested comments and quoted strings."""
    out = list(text)
    i, depth, quoted = 0, 0, False
    while i < len(text):
        if not quoted and text.startswith("(*", i):
            depth += 1
            out[i : i + 2] = "  "
            i += 2
        elif depth and text.startswith("*)", i):
            depth -= 1
            out[i : i + 2] = "  "
            i += 2
        elif depth:
            out[i] = "\n" if text[i] == "\n" else " "
            i += 1
        elif text[i] == '"':
            out[i] = " "
            if quoted and text.startswith('""', i):
                out[i : i + 2] = "  "
                i += 2
            else:
                quoted = not quoted
                i += 1
        else:
            if quoted:
                out[i] = " "
            i += 1
    if depth or quoted:
        raise UnsafeProof("Unterminated comment or string")
    return "".join(out)


_FORBIDDEN = frozenset(
    "Abort Admitted admit admit_no_check exact_no_check external "
    "vm_cast_no_check native_cast_no_check "
    "Axiom Axioms Parameter Parameters Hypothesis Hypotheses "
    "Variable Variables Context Goal Theorem Lemma Example Corollary "
    "Proposition Fact Remark Definition Fixpoint CoFixpoint Inductive "
    "CoInductive Record Class Instance Module Section End Reset Restart "
    "Require Import Export Load Declare Add Remove Cd Chdir "
    "Set Unset Local Global Polymorphic Monomorphic Unset "
    "Notation Infix Reserved Tactic Ltac Ltac2 Redirect "
    "Save Proof Qed Defined Opaque Transparent Scheme Derive "
    "Extraction Extract Separate Recursive Time Timeout Fail Succeed "
    "Obligation Obligations Solve Next Program Include".split()
)


def proof_body(script: str, *, wrappers: bool = True) -> str:
    """Accept only a proof body, optionally enclosed by Proof./Qed.."""
    script = script.strip()
    fence = re.fullmatch(r"```(?:rocq|coq)?\s*\n(.*?)\n```", script, re.S)
    if fence:
        script = fence[1].strip()
    clean = mask_literals(script)
    if wrappers:
        start = re.match(r"\s*Proof\s*\.", clean)
        if start:
            script = script[start.end() :]
            clean = mask_literals(script)
        end = re.search(r"\b(?:Qed|Defined)\s*\.\s*$", clean)
        if end:
            script = script[: end.start()]
            clean = mask_literals(script)
    words = set(re.findall(r"[A-Za-z_][A-Za-z_0-9']*", clean))
    bad = sorted(words & _FORBIDDEN)
    if bad:
        raise UnsafeProof("Forbidden proof command: " + ", ".join(bad))
    if not clean.strip():
        raise UnsafeProof("Empty proof")
    return script.strip()
