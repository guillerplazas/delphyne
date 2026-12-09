"""
Checks of the sealed store of reference proofs
(`tools/data/reference_proofs.py`).

Every test uses a store and a GnuPG folder below a temporary folder,
with throwaway keys: the project's store and its keys are never touched.
The proofs are the certified ones of `tests/test_fresh_recheck.py`; they
are compiled again here. No model call.
"""

import gzip
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

import pytest
import yaml

from experiments.fresh.panels import Problem
from tools.data import reference_proofs as rp

CHECK_PROOF = ("mathd_algebra_234", "intros d H.\nnra.")
"""A validationX problem: the check part."""

FALSE_STATEMENT = (
    "imo_1987_p6",
    """assert (P : prime (Z.of_nat (0 ^ 2 + 0 + 4))).
{ apply (imo_1987_p6 4); [lia | | lia].
  intros k [Hk1 Hk2]. exfalso.
  assert (Hs : (sqrt (INR 4 / 3) < 2)%R).
  { assert (E : sqrt (2 * 2) = 2%R) by (apply sqrt_square; lra).
    rewrite <- E. apply sqrt_lt_1_alt. simpl. lra. }
  lra. }
simpl in P. destruct P as [_ P].
assert (Q : rel_prime 2 4) by (apply P; lia).
apply Zgcd_1_rel_prime in Q. compute in Q. discriminate.""",
)
"""A fit problem that is false as written: its hypothesis starts at
k = 2, so for n = 4 it holds of nothing, and 4 is not prime."""

LISTED = "g1_test"
"""The one campaign the tests list as allowed to release."""


def _fit_problems() -> list[str]:
    return [n for n, (part, _) in rp.problems().items() if part == "fit"]


def _fit_problem() -> str:
    return _fit_problems()[0]


def _listed_run(store: Path, tmp_path: Path) -> tuple[Path, Path]:
    """A campaigns folder, and in it the learning run of a campaign that
    the store lists as allowed to release."""
    campaigns = tmp_path / "campaigns"
    (store / rp.EXPERIMENTS).write_text(f"# authorized\n{LISTED}  # G1\n")
    return campaigns, campaigns / LISTED / "runs" / "learn"


@pytest.fixture(scope="module")
def keys(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One pair of throwaway keys without passphrase for the module: a
    folder with the GnuPG home (`gnupg`) and a store holding the public
    keys."""
    root = tmp_path_factory.mktemp("keys")
    rp.keygen(root / "store", root / "gnupg")
    return root


@pytest.fixture
def home(keys: Path) -> Path:
    return keys / "gnupg"


@pytest.fixture
def store(keys: Path, tmp_path: Path) -> Path:
    """An empty store that seals to the module's keys."""
    root = tmp_path / "store"
    shutil.copytree(keys / "store" / "keys", root / "keys")
    return root


def _accept_everything(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stand-in for the re-check, for tests about the store itself."""

    def check(problem: Problem, proof: str) -> dict[str, Any]:
        return {
            "passed": "wrong" not in proof,
            "compiler_sha": "c",
            "checker_sha": "k",
        }

    monkeypatch.setattr(rp, "check", check)


def test_the_parts_are_disjoint_and_complete() -> None:
    parts = [part for part, _ in rp.problems().values()]
    assert parts.count("fit") == 200 and parts.count("check") == 80


def test_a_checked_proof_is_sealed_and_read_back_by_the_tool_only(
    store: Path, home: Path, tmp_path: Path
) -> None:
    name, proof = CHECK_PROOF
    work = tmp_path / "work"
    work.mkdir()
    (work / f"{name}.proof").write_text(proof)
    (work / "not_a_problem.proof").write_text("lia.")
    verdicts = rp.seal(work, store=store, workers=1)
    assert verdicts[name] == "sealed"
    assert verdicts["not_a_problem"] == "refused: not an open problem"

    entry = rp.read_manifest(store)[name]
    assert (entry.part, entry.status, entry.source) == (
        "check",
        "proved",
        "session",
    )
    # Nothing in the store shows the proof.
    for file in store.rglob("*"):
        if file.is_file():
            assert b"nra." not in file.read_bytes(), file

    sealed = rp.sealed_file(store, "check", name)
    payload = json.loads(rp.decrypt(sealed, home))
    assert payload["proof"] == proof and payload["certificate"]["passed"]
    assert rp.audit(store=store, home=home) == {name: True}
    # Without the private keys there is no reading.
    with pytest.raises(rp.StoreError):
        rp.decrypt(sealed, tmp_path / "another_home")


def test_a_passphrase_can_protect_the_keys(tmp_path: Path) -> None:
    store, home = tmp_path / "store", tmp_path / "gnupg"
    words: dict[rp.Part, str] = {"fit": "fit words", "check": "check words"}
    rp.keygen(store, home, words)
    assert rp.needs_passphrase(store, "check", home)
    sealed = tmp_path / "sealed.gpg"
    sealed.write_bytes(rp.encrypt(b"a proof", rp.key_file(store, "check")))
    assert rp.decrypt(sealed, home, words["check"]) == b"a proof"
    for wrong in (None, "a guess", words["fit"]):
        with pytest.raises(rp.StoreError):
            rp.decrypt(sealed, home, wrong)
    with pytest.raises(rp.StoreError, match="protects nothing"):
        rp.keygen(tmp_path / "s", tmp_path / "g", {"fit": "", "check": "x"})


def test_keys_without_passphrase_need_none(store: Path, home: Path) -> None:
    assert not rp.needs_passphrase(store, "fit", home)
    with pytest.raises(rp.StoreError, match="not replaced"):
        rp.keygen(store, home)


def test_wrong_and_unsafe_proofs_are_not_sealed(
    store: Path, tmp_path: Path
) -> None:
    name = CHECK_PROOF[0]
    work = tmp_path / "work"
    work.mkdir()
    for attempt in ("intros d H.\nlia.", "intros d H.\nadmit."):
        (work / f"{name}.proof").write_text(attempt)
        verdict = rp.seal(work, store=store, workers=1)[name]
        assert verdict.startswith("refused"), verdict
    assert rp.read_manifest(store) == {}
    assert not rp.sealed_file(store, "check", name).exists()


def test_sealing_needs_the_public_keys_and_verifying_does_not(
    tmp_path: Path,
) -> None:
    name, proof = CHECK_PROOF
    work, no_store = tmp_path / "work", tmp_path / "no_store"
    work.mkdir()
    (work / f"{name}.proof").write_text(proof)
    with pytest.raises(rp.StoreError, match="keygen"):
        rp.seal(work, store=no_store, workers=1)
    verdicts = rp.seal(work, store=no_store, workers=1, only_verify=True)
    assert verdicts == {name: "accepted"}
    assert not no_store.exists()


def test_a_false_statement_is_sealed_as_a_checked_refutation(
    store: Path, home: Path, tmp_path: Path
) -> None:
    name, body = FALSE_STATEMENT
    _, problem = rp.problems()[name]
    certificate = rp.refute(problem, body)
    assert certificate["passed"], certificate.get("error")
    assert name in certificate["assumptions"]

    work = tmp_path / "work"
    work.mkdir()
    (work / f"{name}.false").write_text(body)
    assert rp.seal(work, store=store, workers=1) == {name: "sealed"}
    assert rp.read_manifest(store)[name].status == "false"
    table = rp.status(store)
    assert table["fit"]["false"] == [name]
    assert len(table["fit"]["open"]) == 199
    assert rp.audit(store=store, home=home) == {name: True}
    # A refutation is no reference proof: it cannot be released.
    campaigns, run = _listed_run(store, tmp_path)
    with pytest.raises(rp.StoreError, match="not a sealed, proved fit"):
        rp.release(run, [name], store=store, home=home, campaigns=campaigns)


def test_a_true_statement_is_not_refuted() -> None:
    name = CHECK_PROOF[0]
    _, problem = rp.problems()[name]
    for body in (f"pose proof {name} as H.\nlia.", "Abort."):
        certificate = rp.refute(problem, body)
        assert not certificate["passed"]


def test_release_is_for_a_listed_experiment_and_fit_proofs_only(
    store: Path,
    home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _accept_everything(monkeypatch)
    fit, check = _fit_problem(), CHECK_PROOF[0]
    work = tmp_path / "work"
    work.mkdir()
    (work / f"{fit}.proof").write_text("a fit proof.")
    (work / f"{check}.proof").write_text("a check proof.")
    assert set(rp.seal(work, store=store, workers=1).values()) == {"sealed"}
    campaigns = tmp_path / "campaigns"
    run = campaigns / LISTED / "runs" / "learn"

    def release(folder: Path, names: list[str]) -> dict[str, str]:
        return rp.release(
            folder, names, store=store, home=home, campaigns=campaigns
        )

    # While no experiment is listed, nothing can be released.
    assert rp.experiments(store) == ()
    with pytest.raises(rp.StoreError, match="not inside a campaign listed"):
        release(run, [fit])
    _listed_run(store, tmp_path)
    assert rp.experiments(store) == (LISTED,)
    # Another campaign's run gets nothing, and no run gets a check proof.
    with pytest.raises(rp.StoreError, match="not inside a campaign listed"):
        release(campaigns / "other" / "runs" / "learn", [fit])
    with pytest.raises(rp.StoreError, match="nothing was released"):
        release(run, [fit, check])
    assert rp.read_releases(store) == []

    # The proof comes back in memory; nothing is written but the log.
    assert release(run, [fit]) == {fit: "a fit proof."}
    assert not campaigns.exists()
    (record,) = rp.read_releases(store)
    assert record["names"] == [fit] and record["run"] == str(run.resolve())
    assert record["experiment"] == LISTED and record["role"] == "reflector"


def _long_proof(variable: str) -> str:
    """A proof long enough to scan for. Its name ends in a prime, which
    a YAML dumper escapes."""
    return f"intros {variable}' y H.\n" + "\n".join(
        f"assert (H{i} : {variable}' + {i} + y * ({variable}' + {i}) = "
        f"{i} + {variable}' + ({variable}' + {i}) * y)"
        " by (rewrite Nat.mul_comm; lia)."
        for i in range(4)
    )


def test_scan_accepts_a_released_proof_in_the_reflector_input_only(
    store: Path,
    home: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _accept_everything(monkeypatch)
    written, old = _fit_problems()[:2]
    proofs = {written: _long_proof("x"), old: _long_proof("z")}
    work = tmp_path / "work"
    work.mkdir()
    for name, proof in proofs.items():
        (work / f"{name}.proof").write_text(proof)
    (work / f"{old}.meta.json").write_text(json.dumps({"source": "old-run"}))
    rp.seal(work, store=store, workers=1)
    campaigns, learner = _listed_run(store, tmp_path)
    solver = campaigns / "baseline" / "runs" / "solver"
    learner.mkdir(parents=True)
    solver.mkdir(parents=True)
    rp.release(
        learner, [written, old], store=store, home=home, campaigns=campaigns
    )

    def hits() -> dict[str, list[str]]:
        return rp.scan(campaigns, store=store, home=home)

    def request(role: str, text: str) -> dict[str, Any]:
        return {"input": {"chat": [{"role": role, "content": text}]}}

    def reflector(name: str) -> dict[str, Any]:
        text = f"The attempt failed.\n{rp.REFLECTOR_MARK}\n{proofs[name]}"
        return request("user", text)

    # In the run they were released to, the Reflector's input holds them.
    cache = learner / "cache.yaml"
    both = [reflector(written), reflector(old)]
    cache.write_text(yaml.safe_dump(both, width=40))
    assert " ".join(proofs[written].split()) not in " ".join(
        cache.read_text().split()
    )
    assert hits() == {}
    # No other message of that run may: not a Curator's request, whatever
    # the proof's source, and not the book.
    for name in (written, old):
        curator = request("user", "Reflection:\n" + proofs[name])
        cache.write_text(yaml.safe_dump([*both, curator], width=40))
        assert hits() == {name: [str(cache)]}
    cache.write_text(yaml.safe_dump(both, width=40))
    book = learner / "book.md"
    book.write_text("- A rule.\n" + proofs[old])
    assert hits() == {old: [str(book)]}
    book.unlink()

    # Outside that run, a proof written for the store is a leak, with or
    # without the mark. A cache folds long strings and escapes quotes, so
    # the raw file does not contain the proof as a text.
    leak = solver / "cache.yaml"
    marked = rp.REFLECTOR_MARK + "\n" + proofs[written]
    leak.write_text(yaml.safe_dump([request("tool", marked)], width=40))
    assert hits() == {written: [str(leak)]}
    # An old run's proof is not looked for there: a solver may find it.
    leak.write_text(yaml.safe_dump([request("assistant", proofs[old])]))
    assert hits() == {}
    leak.unlink()
    # A compressed snapshot of what went to the gateway, re-indented.
    snapshot = solver / "transport" / "cell" / "0a.json.gz"
    snapshot.parent.mkdir(parents=True)
    indented = proofs[written].replace("\n", "\n    ")
    snapshot.write_bytes(gzip.compress(json.dumps([indented]).encode()))
    assert hits() == {written: [str(snapshot)]}


def test_a_key_backup_opens_the_store_and_stays_out_of_the_project(
    store: Path, home: Path, tmp_path: Path
) -> None:
    name, proof = CHECK_PROOF
    work = tmp_path / "work"
    work.mkdir()
    (work / f"{name}.proof").write_text(proof)
    assert rp.seal(work, store=store, workers=1) == {name: "sealed"}

    with pytest.raises(rp.StoreError, match="never goes inside the project"):
        rp.backup(
            rp.OMPHALOS_ROOT / "reference_proofs", store=store, home=home
        )
    copy = rp.backup(tmp_path / "safe", store=store, home=home)
    assert (
        copy.name.startswith(rp.KEY_BACKUP) and copy.stat().st_mode & 0o77 == 0
    )
    with pytest.raises(rp.StoreError, match="not replaced"):
        rp.backup(tmp_path / "safe", store=store, home=home)

    # Restoring is an import into an empty key folder.
    restored = tmp_path / "restored"
    restored.mkdir(mode=0o700)
    subprocess.run(
        ["gpg", "--homedir", str(restored), "--batch", "--import", str(copy)],
        check=True,
        capture_output=True,
    )
    assert rp.audit(store=store, home=restored) == {name: True}


def test_harvest_takes_the_first_old_proof_that_passes(
    store: Path, tmp_path: Path
) -> None:
    name, proof = CHECK_PROOF
    runs = tmp_path / "experiments" / "output"

    def cell(run: str, cell_name: str, success: bool, value: Any) -> None:
        directory = runs / run / "configs" / cell_name
        directory.mkdir(parents=True)
        (directory / "result.yaml").write_text(
            yaml.safe_dump(
                {
                    "outcome": {
                        "result": {"success": success, "values": [value]}
                    }
                }
            )
        )

    cell("a", f"{name}__core__seed0", True, "lia.")
    cell("a", f"check__luna__{name}__draw0", True, proof)
    cell("a", f"{name}__core__seed1", False, proof)
    cell("b", "some_closed_problem__core__seed0", True, proof)
    # A role's record is not a proof, however short it is.
    cell("a", f"reflect__{name}", True, {"a": 1})
    work = tmp_path / "work"
    accepted = rp.harvest(work, store=store, roots=[runs], workers=2)
    assert accepted == {name: True}
    assert (work / f"{name}.proof").read_text() == proof
    assert sorted(p.name for p in work.iterdir()) == [
        f"{name}.meta.json",
        f"{name}.proof",
    ]
