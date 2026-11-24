"""
Checks of the independent re-check (`experiments/fresh/recheck.py`).

The proofs below were certified by the independent audit on validationX
problems; they are compiled again here, with `rocq compile` and
`coqchk`. No model call.
"""

import json
from pathlib import Path

import yaml

from experiments.fresh import recheck as rc
from experiments.fresh.panels import panel
from runtime.paths import OMPHALOS_ROOT

CHECK = panel("check")

CLOSED = ("amc12b_2020_p5", "lia.")
REALS = ("mathd_algebra_234", "intros d H.\nnra.")
SHORT_NAME = (
    "mathd_algebra_393",
    """intros f Hf Hbij.
destruct Hbij as [g [Hleft Hright]].
exists g.
split.
- unfold inverse.
split.
+ exact Hleft.
+ exact Hright.
- assert (H2 : f (2%R) = 33%R).
+ rewrite Hf.
lra.
+ rewrite <- H2.
apply Hleft.""",
)
"""Rocq prints this proof's axiom as `functional_extensionality_dep`,
without its module."""
DECLARED = (
    "amc12a_2016_p3",
    """intros f Hf.
assert (Hy : (-(2 / 5) : R) <> 0) by nra.
rewrite (Hf (3 / 8) (-(2 / 5)) Hy).
assert (Harg : ((3 / 8 : R) / (-(2 / 5))) = -15 / 16) by field.
rewrite Harg.
assert (Hs := Rfloor_spec (-15 / 16)).
assert (HloZ : ((-2)%Z < Rfloor (-15 / 16))%Z).
{ apply lt_IZR.
nra.
}
assert (HupZ : (Rfloor (-15 / 16) < 0%Z)%Z).
{ apply lt_IZR.
nra.
}
assert (Hz : Rfloor (-15 / 16) = (-1)%Z) by lia.
rewrite Hz.
lra.""",
)
"""Uses `Rfloor_spec`, an axiom the problem file declares."""


def _recheck(case: tuple[str, str]) -> dict[str, object]:
    theorem, proof = case
    return rc.recheck(CHECK[theorem].file, theorem, proof)


def test_certified_proofs_pass() -> None:
    closed = _recheck(CLOSED)
    assert closed["passed"] and closed["assumptions"] == []
    reals = _recheck(REALS)
    assert reals["passed"]
    assert "ClassicalDedekindReals.sig_forall_dec" in reals["assumptions"]  # type: ignore[operator]


def test_short_axiom_names_are_recognized() -> None:
    result = _recheck(SHORT_NAME)
    assert result["passed"], result.get("error")
    assert "functional_extensionality_dep" in result["assumptions"]  # type: ignore[operator]


def test_axioms_declared_by_the_problem_are_allowed_for_it_only() -> None:
    result = _recheck(DECLARED)
    assert result["passed"], result.get("error")
    assert {"Rfloor", "Rfloor_spec"} <= set(result["assumptions"])  # type: ignore[arg-type]
    source = (OMPHALOS_ROOT / CHECK[DECLARED[0]].file).read_text()
    assert rc.declared_axioms(source) == ("Rfloor", "Rfloor_spec")
    other = (OMPHALOS_ROOT / CHECK[REALS[0]].file).read_text()
    assert rc.declared_axioms(other) == ()
    assert "Rfloor_spec" not in rc.allowed_axioms(other)


def test_declarations_inside_comments_are_not_axioms() -> None:
    source = "(* Axiom fake : False. *)\nParameter n : nat.\nTheorem t : True."
    assert rc.declared_axioms(source) == ("n",)


def test_wrong_and_unsafe_proofs_are_rejected() -> None:
    theorem = REALS[0]
    wrong = _recheck((theorem, "intros d H.\nlia."))
    assert not wrong["passed"] and "assumptions" not in wrong
    for unsafe in (
        "intros d H.\nadmit.",
        "Admitted.",
        "Abort.\nGoal True.\nexact I.",
        "intros d H.\nnra.\nQed.\nAxiom fake : False.",
    ):
        result = _recheck((theorem, unsafe))
        assert not result["passed"]
        assert "compile" not in result, unsafe
        assert result["error"]


def test_a_run_gets_one_certificate_per_reported_proof(tmp_path: Path) -> None:
    def cell(name: str, success: bool, values: list[str]) -> Path:
        directory = tmp_path / "configs" / name
        directory.mkdir(parents=True)
        (directory / "result.yaml").write_text(
            yaml.safe_dump(
                {"outcome": {"result": {"success": success, "values": values}}}
            )
        )
        (directory / "cache.yaml").write_text("[]\n")
        return directory

    good = cell(f"check__luna__{CLOSED[0]}__draw0", True, [CLOSED[1]])
    bad = cell(f"check__luna__{REALS[0]}__draw0", True, ["intros d H.\nlia."])
    cell(f"check__luna__{REALS[0]}__draw1", False, [])
    (tmp_path / "configs" / "check__luna__unfinished__draw0").mkdir()
    verdicts = rc.recheck_run(tmp_path, workers=2)
    assert verdicts == {
        good.name: True,
        bad.name: False,
        f"check__luna__{REALS[0]}__draw1": None,
    }
    assert json.loads((good / rc.CERTIFICATE).read_text())["passed"]
    assert not json.loads((bad / rc.CERTIFICATE).read_text())["passed"]
    # A second pass reads the certificates instead of compiling again.
    (good / rc.CERTIFICATE).write_text(json.dumps({"passed": False}))
    assert rc.recheck_run(tmp_path, workers=1)[good.name] is False
