"""
Launch-layer check that needs the X config class: `make test-final` only.

`experiments.common.minif2f_x` eagerly loads every X partition, testX
included, so this read-only rebuild of the archived `x_validation_agentic`
run stays out of the routine testX-free `make test` until Guille opens
testX for the final experiments.
"""

from runtime.paths import OBSOLETE_ROOT, OMPHALOS_ROOT

# pyright: strict

import experiments.common.omphalos_launch as ol  # noqa: E402

_OMPHALOS_DIR = OMPHALOS_ROOT


def test_rebuild_identity_on_archived_run() -> None:
    """A finished archived run must need zero changes (read-only)."""
    run = OBSOLETE_ROOT / "experiments" / "output" / "x_validation_agentic"
    if not (run / "experiment.yaml").exists():
        print("  (archived run not present; skipped)")
        return
    import experiments.common.minif2f_x as x

    import delphyne as dp

    exp = ol.OmphalosExperiment(
        config_class=x.XAgenticConfig,
        context=dp.workspace_execution_context(
            str(
                _OMPHALOS_DIR
                / "obsolete/experiments/baselines/x_validation_experiment.py"
            )
        ),
        configs=None,
        output_dir="obsolete/experiments/output/x_validation_agentic",
    )
    delta = exp.rebuild(write=False)
    assert delta.counts.get("done", 0) == 80, delta.counts
    assert not delta.changes, delta.changes


def main() -> int:
    try:
        test_rebuild_identity_on_archived_run()
    except Exception as e:
        print(f"FAIL  test_rebuild_identity_on_archived_run: {e!r}")
        return 1
    print("ok    test_rebuild_identity_on_archived_run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
