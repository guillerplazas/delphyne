#!/usr/bin/env bash
# Rebuilds the hand-out: Word file from the Markdown source, PDF from the
# Word file. Needs pandoc and LibreOffice; works from either agent harness.
#
#   bash report/experiment_proposal/handout/build.sh
#
# tables.lua sets the column widths. Filled-in text is dark blue (fill.lua +
# the "Fill" style of reference.docx); PLAIN=1 gives an all-black file.
set -euo pipefail
cd "$(dirname "$0")"

filter=(--lua-filter=fill.lua)
if [[ "${PLAIN:-0}" == "1" ]]; then
  filter=()
fi

pandoc experiment_proposal.md \
  --from=markdown-tex_math_dollars \
  --lua-filter=tables.lua \
  "${filter[@]}" \
  --reference-doc=reference.docx \
  --output=Experiment_Proposal.docx

soffice --headless --convert-to pdf --outdir . Experiment_Proposal.docx \
  >/dev/null
echo "built Experiment_Proposal.docx and Experiment_Proposal.pdf"
