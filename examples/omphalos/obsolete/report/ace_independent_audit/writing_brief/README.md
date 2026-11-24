# ACE writing brief

Read [report.pdf](report.pdf), or edit the prose in [report.md](report.md).
The ten-page report explains implementation choices, introduces the agentic
controls and follows the evidence through advice quality, adaptive learning
and budgeted proof search. [sources.md](sources.md) contains exact numbers,
uncertainty, code references and the arm-selection rationale.

## Rebuild or check

Both Codex and Claude Code use these commands from `examples/omphalos`:

```bash
# Read-only evidence checks: source seals, raw hashes and complete panels.
MPLCONFIGDIR=/tmp/ace-writing-mpl OPENBLAS_NUM_THREADS=1 python -m experiments.ace_independent_audit.writing_brief --check

# Rebuild numeric tables, figures, evidence exports and the PDF.
MPLCONFIGDIR=/tmp/ace-writing-mpl OPENBLAS_NUM_THREADS=1 python -m experiments.ace_independent_audit.writing_brief
```

The exporter preserves prose and refreshes tables between `report-table`
markers. Edit the table definitions in `writing_brief.py` to change their
presentation. All performance numbers derive from the preserved audit;
rebuilding makes no model calls and does not need a running Rocq server.

Dependencies: the project's Python environment with Matplotlib and NumPy,
Pandoc, XeLaTeX, DejaVu fonts, and the existing LaTeX styling packages.
Dollar math parsing is disabled so currency symbols remain literal.

## Reading order

| Page | Content |
|---|---|
| 1 | Four implementation decisions and an advice-update diagram |
| 2 | Limits, partition composition, learning models and preparation costs |
| 3 | Agentic baselines, checker assistance, tools and reference guides |
| 4 | Fixed-book recipes, Luna authoring and verified training evidence |
| 5 | Joint rule corrections and adaptive learning followed by frozen reuse |
| 6 | Allowance–success and actual-spending–success curves |
| 7 | Successful-attempt cost distribution, failed spending and uncertainty |
| 8 | Final contribution map and budget decomposition |
| 9 | Insights, category comparisons and configuration rankings |
| 10 | Context collapse, brevity bias and overall conclusion |

## Evidence and exports

- `report.md` / `report.pdf`: editable text and rendered report.
- `figures/`: eight experiment figures and one diagram, each in PNG, SVG
  and PDF. The contribution map closes experiments.
- `sources.md`: exact totals, both uncertainty analyses and evidence limits.
- `figure_data.json`: 25 complete panels, 16 budget-curve points, 13 summary
  configurations, 239 successful staircase steps, category summaries,
  preparation costs and raw/source hashes. `visuals` holds graph coordinates;
  `uncertainty` holds named control/treatment comparisons.
- `cells.csv`: 1,040 selected original attempts and 960 recorded controller
  scenarios, including failures and category labels.
- `style.tex` / `layout.lua`: formatting and vector-image selection.
- `validation.json`: checks and final page inspection.

A1 is a fresh audit evaluation of an older book; its historical performance
and unreconstructed preparation cost are not used. R1 was jointly edited by
Guille and the coding assistant, outside the learned Auditor. A2 includes
terminal review; O1 freezes without it. S1 uses Luna for learning; other
selected new books use Sol, with Luna source attempts.

Inference costs include every attempt and actual provider cache charges.
Preparation is reported separately. Stopping allowances admit a crossing
request and are not hard billing ceilings. Replays add no independent model
attempts. Primary inference clusters by problem; the evidence index also
reports broader proof-method families. Selection used development data.

The exporter reads only trainX/validationX path lists for category labels;
it never imports an eager partition loader or reads testX or protected
challenge material. Sealed audit reports and solver behavior remain intact.
