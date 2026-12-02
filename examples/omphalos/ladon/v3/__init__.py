"""
Ladon v3: the search for program changes that make the solver cheaper.

A planner (an agent session) reads recorded attempts, writes one change
to the baseline program as a variant (`experiments/fresh/programs.py`)
and hands it to code that it cannot edit: gates, a judge, a ledger. What
leaves Ladon is listed in `ladon/KEPT.md`.

Start with `README.md` in this folder; the planner's instructions are
`PROGRAM.md`. Command line: `python -m ladon.v3`.
"""

# pyright: strict
