# Ladon evidence review

Open [LADON-evidence-review.pdf](LADON-evidence-review.pdf).
The four-page report has four sections and three vector figures. It follows
Guille's requested ACE presentation: Caladea, concise scientific prose,
compact tables, configuration boxes and cost/coverage plots.

## Revision

The report now covers informal AutoResearch origins, early automated nights,
qualification and pilots, and later comparative studies. It explains why
candidate changes use a separate repository and shows the shared baseline
in the diagram. A short subsection explains subscription-backed execution.
Section 2 occupies one page. The execution/repair-time figure is removed;
its throughput result remains in the text. Study labels describe purpose.
Exact dates and operational detail remain in the evidence notes.

## Evidence and files

- `report.md`: editable prose; marked tables are generated from evidence.
- `report.pdf` and `LADON-evidence-review.pdf`: identical current deliverables.
- `figures/`: three figures, each in PDF, SVG and PNG; PDF embeds vectors.
- `figure_data.json`: plotted values, tables, historical inventory and hashes.
- `cells.csv`: 944 subscription-backed solver attempts plus 160 separate
  ACE baseline attempts for automatic completion, giving 1,104 rows.
- `sources.md`: complete accounting boundaries, dates, audit and provenance.
- `source_manifest.json`: pinned inputs; `source_revision.json` explains the
  added historical records and replacement of a mutable ACE plot export
  with the already checked initial Ladon export.
- `validation.json`: checks for this revision; `root-pyright.log`: full type check.

The historical census contains **1,233 recorded solver attempts**. Of these,
289 early automated attempts are reconstructed from night/arm/verdict
metadata, including 80 shared baseline attempts counted once and nine smoke
checks. They are not newly certified row-level measurements. The earliest
informal work lacks a complete ledger and receives no invented run count.
The 160 ACE evaluation attempts are separate from the Ladon census.

## Preserved checkpoint

[LADON-evidence-review-2026-10-02.pdf](LADON-evidence-review-2026-10-02.pdf)
is the original five-page report. `checkpoints/initial/` preserves its prose,
exports, figures and exporter. `checkpoint_manifest.json` checks all original
bytes. The removed timing figure remains there. Existing comparisons and
all 1,056 original CSV rows are checked for exact preservation in the revision.

## Rebuild and check

From `examples/omphalos`, using the project Python environment:

```bash
MPLCONFIGDIR=/tmp/ladon-writing-mpl OPENBLAS_NUM_THREADS=1 \
  python -m tools.reports.ladon_writing_brief
MPLCONFIGDIR=/tmp/ladon-writing-mpl OPENBLAS_NUM_THREADS=1 \
  python -m tools.reports.ladon_writing_brief --check
```

Both Codex and Claude Code use these commands. Dependencies are Matplotlib,
PyYAML, Pandoc, XeLaTeX, Caladea and DejaVu Sans Mono. The exporter imports no
experiment driver, provider or benchmark loader. It makes no model/prover
calls. The historical reader opens an explicit metadata allowlist.

Unknown costs, consumed failures and historical verdicts are preserved.
Normalized login costs and API fees remain separate. No runtime change,
new statistical analysis, candidate promotion or spending is included.
Repository-wide experiment/repricing targets remain excluded because they
can access closed partitions; report and instruction checks are used instead.

The report's evidence, layout, formatting, scoped type and instruction checks
pass. The pinned full-repository type check retains 27 diagnostics in two ACE
files outside this revision. Details are in `validation.json`.
