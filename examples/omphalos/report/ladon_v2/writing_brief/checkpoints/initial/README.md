# Ladon evidence review — October 2, 2026

Open [LADON-evidence-review-2026-10-02.pdf](LADON-evidence-review-2026-10-02.pdf).
The five-page report has four sections: implementation, experiments, ideas
and conclusion. Its typography, colors, tables and conclusion boxes follow
the requested ACE V2 review. Four figures show the research loop, execution
throughput and repair time, automatic completion, and recent candidates.

## Files

- `report.md`: editable prose. Marked tables are regenerated from evidence.
- `report.pdf`: the same PDF as the dated deliverable.
- `figures/`: each figure in PDF, SVG and PNG. The PDF embeds vector figures.
- `figure_data.json`: plotted coordinates, tables and source hashes.
- `cells.csv`: 896 Ladon solver opportunities plus 160 separate ACE baseline
  attempts used to evaluate automatic completion.
- `sources.md`: accounting scope, interpretation and provenance.
- `source_manifest.json`: pinned input hashes. Rebuilding refuses input drift.
- `validation.json`: checks performed for this delivery.

These are selected development studies, not a census of every historical
Ladon call. Continuations are counted once. Unknown receipts remain unknown.
API charges and normalized login costs are kept separate. Existing archives,
protocols and the reference ACE PDF are preserved.

## Rebuild or check

From `examples/omphalos`, in the project Python environment:

```bash
MPLCONFIGDIR=/tmp/ladon-writing-mpl OPENBLAS_NUM_THREADS=1 \
  python -m tools.reports.ladon_writing_brief
MPLCONFIGDIR=/tmp/ladon-writing-mpl OPENBLAS_NUM_THREADS=1 \
  python -m tools.reports.ladon_writing_brief --check
```

Both Claude Code and Codex use these commands. They make no model or prover
calls. Dependencies are Matplotlib, Pandoc, XeLaTeX, Caladea and DejaVu Sans
Mono. The build log records PDF compiler output.

The exporter uses an explicit list of archived development summaries. It
imports no experiment driver, benchmark loader or provider. It reconciles
counts, paired panels, costs, certification membership and exported cells.
The check also verifies the reference style and the source hashes. It does
not repeat historical prover replay or independent kernel checks.

The report's numerical, formatting, scoped type and instruction checks pass.
The full repository type check reports 27 errors in two ACE files outside
this change. The details are preserved in `root-pyright.log` and
`validation.json`; no ACE code was edited for this report.

Do not run the repository-wide experiment or repricing targets to rebuild
this document. The closed partitions remain excluded. No new runs, statistical
reanalysis, candidate promotion or added spending are part of this report.
