"""Run a Python module under the testX / protected-data guard.

    python -m tools.maintenance.guarded -m <module> [args...]

Installs `runtime.development_only.install()` (an audit hook that raises
on any open of a testX, protected-challenge or mixed-scope path and on
importing the eager X-partition loader) and only then runs `<module>` as
`__main__`, exactly like `python -m <module> [args...]`. The guard is
installed before the target module, or anything it imports, is loaded.

This is how the routine `make test`, `make ladon-status` and
`make ladon-report` stay testX-free by construction. It is plain Python
and Make, shared by Claude Code and Codex CLI alike.

Limits: the audit hook guards this process only. A subprocess started by
the target module runs unguarded unless it also goes through this runner.
"""

# pyright: strict

from collections.abc import Sequence
import runpy
import sys

USAGE = "usage: python -m tools.maintenance.guarded -m <module> [args...]"


def parse(argv: Sequence[str]) -> tuple[str, list[str]]:
    """Return `(module, module_args)` from this runner's arguments."""
    if len(argv) < 2 or argv[0] != "-m" or not argv[1]:
        raise SystemExit(USAGE)
    return argv[1], list(argv[2:])


def main(argv: Sequence[str] | None = None) -> None:
    module, args = parse(sys.argv[1:] if argv is None else argv)
    # Imported here so that `parse` stays importable without side effects.
    from runtime.development_only import install

    install()
    # `runpy` executes the target without the `import` audit event that a
    # plain import raises, so raise it here: the guard's import policy then
    # applies to the target itself, not only to what it imports.
    sys.audit("import", module, None, sys.path, sys.meta_path, sys.path_hooks)
    sys.argv = [module, *args]
    runpy.run_module(module, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()
