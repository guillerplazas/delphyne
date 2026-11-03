# ACE writing brief V2

Read the [open-questions revision](ACE-V2-open-questions-2026-10-02.pdf), the current
[report.pdf](report.pdf), or edit [report.md](report.md).
The new filename avoids an old cached preview. The
[role-clarity snapshot](ACE-V2-role-clarity-2026-10-02.pdf),
[diagnosis snapshot](ACE-V2-diagnosis-2026-10-02.pdf),
[evidence review](ACE-V2-evidence-review-2026-10-02.pdf),
[workflow snapshot](ACE-V2-workflows-2026-10-01.pdf) and
[presentation snapshot](ACE-V2-presentation-2026-10-01.pdf) remain unchanged;
`v2_checkpoints.json` pins all five PDFs.
The previous [ten-page checkpoint](../writing_brief/report.pdf), its sources
and its exporter are preserved byte-for-byte. `checkpoint.json` records all
37 original file hashes; a rebuild refuses checkpoint drift.

V2 has four main experiment figures: checker completion, learned advice,
budget curves and a final contribution map. A compact configuration line
distinguishes playbook, tools, completion and limits. Every result table adds
relative coverage change and inference spending saved against a named control.

## Reading order

| Pages | Content |
|---|---|
| 1–2 | Implementation decisions, experiment setup and configuration key |
| 3–5 | Agentic baseline, learning diagrams, paper/model comparison and book results |
| 6 | B1/B2 evidence distinction, Sol selection and separate learning-cache fees |
| 7–8 | Budget curves and combined results against assisted and plain agents |
| 9–10 | Insights, paper mechanisms and conclusion |
| 11–12 | Appendices A–B: demonstrations, other books and online learning costs |
| 13 | Appendix C: manual corrections and their budget comparison |
| 14–16 | Appendix D: money, requests, output limits and session resets |
| 17 | Appendix E: role policies |
| 18 | Appendix F: reliability checks |
| 19 | Appendix G: fixed-source cost regression, faulty advice and causal limits |
| 20 | Appendix H: uncertainty for both baseline comparisons |
| 21–23 | Appendix I: fifteen proposed studies addressing the open questions |

This twenty-three-page revision explicitly compares the whole package
O1/$0.05 with the original plain B0/$0.10: training 61→63/80 proofs with
27.33% less inference spending; validation 49→55/80 with 20.60% less.
These combine automatic completion, learned advice and a lower allowance.
Preparation is additional. The original runs have replay and proof certificates;
the $0.05 outcomes replay saved responses rather than sampling new ones.
The matched A0 comparisons remain visible. Primary validation uncertainty
is retained, including p = 0.123 for the new whole-package cost comparison.

Appendix I replaces the short Future work list. It groups sixty unresolved
statements into fifteen proposed studies, with controlled comparisons and
the evidence needed to answer each question. The source index retains exact
quotations and separates eight evidence boundaries or archival gaps.
Repeatability, cheaper adaptive learning and isolated adaptation/review effects
have priority. No proposed experiment was run.

Appendix G retains the matched A0/A2 diagnosis and the checked chain through
which one incorrect lesson survived review. Uncertainty stays in Appendix H;
the requested roadmap is now the last appendix, I. Four conclusion boxes follow
the paragraphs on context collapse and brevity bias. Existing outcomes,
figures and statistical estimates are unchanged.

The manual R1 corrections do not enter O1 or its budget results. Earlier
learning roles did use demonstrations, but the package did not isolate their
effect. Earlier reproduced studies used 64 requests/$0.20, and a diagnostic
extended requests/verifier time to 128/600. These are separated from the main
audit because their implementation and admission policy differ.

## Rebuild and check

Both Codex and Claude Code use these commands from `examples/omphalos`:

```bash
# Check the explicitly authorized testX category-count record.
# This standalone command reads the list only, with no experiment imports.
python experiments/ace_independent_audit/writing_brief_v2_evidence.py --test-composition check

# Verify all evidence and the V1 checkpoint without writing report files.
MPLCONFIGDIR=/tmp/ace-writing-v2-mpl OPENBLAS_NUM_THREADS=1 python -m experiments.ace_independent_audit.writing_brief_v2 --check

# Refresh generated tables, figures, evidence exports and the PDF.
MPLCONFIGDIR=/tmp/ace-writing-v2-mpl OPENBLAS_NUM_THREADS=1 python -m experiments.ace_independent_audit.writing_brief_v2

# Test accounting and preservation guards without model or prover calls.
MPLCONFIGDIR=/tmp/ace-writing-v2-mpl OPENBLAS_NUM_THREADS=1 pytest -q experiments/ace_independent_audit/writing_brief_v2_tests.py
```

Dependencies: the project Python environment, Matplotlib, NumPy, Pandoc,
XeLaTeX, Caladea, STIX and DejaVu Sans Mono fonts. The exporter preserves
prose and replaces only named `report-table` blocks. Dollar math parsing is
disabled for currency.

Caladea gives the text and figures a Cambria-like serif style. Body text is
dark gray; short phrases carrying the main message are bold black. Role and
tool names use monospace code styling with a light gray background. STIX
supplies the coverage delta symbol. Each appendix has a conclusion box.
Numbered branches explain rule updates; separate diagrams show how fixed-source
and adaptive learning differ. The role-policy appendix explains search, models,
demonstrations and request limits. The final review credits the early informal
AutoResearch origin supplied by Guille, distinguishes learning from frozen
evaluation, and explains statistical uncertainty without changing the analysis.

## Evidence

- [sources.md](sources.md): exact totals, both uncertainty analyses, role
  demonstrations, full corrected rule text and evidence limitations.
- `cells.csv`: 1,280 original independent-audit attempts and 1,040 conditional
  controller scenarios, with failures and category labels retained. Eighty
  existing training B0 attempts are newly displayed; none is newly run.
- `supplement_cells.csv`: 1,040 earlier full-panel attempts and 96 cumulative
  continuation observations. The 96 observations use 61 execution directories;
  carried paths are not independent repetitions or extra spending.
- `figure_data.json`: complete numeric tables, source hashes, coordinates,
  240 online curriculum attempts, six cache-diagnostic pairs, the independently
  reconciled A0/A2 cost diagnosis, and disposition of all 43 historical
  comparisons reviewed. Three author/preparation protocols are also checked
  against the sealed manifest and recorded under `preparation_protocol_hashes`.
  `pipeline_certification` covers the original B0/O1 proofs and the 160
  lower-allowance replay certificates used by the whole-package comparison.
- `open_questions.json`: exact quotations, section references and links to
  all fifteen Appendix I entries. Each build checks the quotations against
  the report and rejects missing or repeated roadmap anchors.
- `figures/`: eight figures in PDF, SVG and PNG: four main experiment figures,
  three workflow diagrams and one larger-budget appendix figure.
- `supplement_manifest.json`: pinned development-only supplemental artifacts,
  source files and replay certificates. No original mixed economy seal is read.
- `test_partition_composition.json`: pinned list hash and category counts,
  collected separately under the user's composition-only authorization.
- `validation.json`: verification outcomes and final layout inspection.

Historical costs use the independent audit's reconstructed token accounting,
including cache writes, at its dated tariff. They intentionally differ from
older summaries. Every displayed successful historical proof belongs to the
independent kernel certificate; every displayed attempt has recorded replay
evidence. This verifies saved behavior, not a fresh draw from the model.

Experimental evidence remains limited to trainX/validationX. The user also
authorized reading the **testX partition list for category counts only**.
The standalone check above verifies its hash and aggregate counts. The report
exporter reads the pinned count record, preserving the experiment package's
closed-data guard. Neither command reads test statements or results or exports
test theorem identities. The exporter launches no solver,
verifier or API call. Global benchmark
tests, partition checks and repricing are excluded because they access closed
data; evidence checks, scoped tests, type checks and instruction checks are used.
