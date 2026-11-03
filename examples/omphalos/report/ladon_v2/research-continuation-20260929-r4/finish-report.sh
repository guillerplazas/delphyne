#!/usr/bin/env bash
# Read-only postprocessing for both harnesses. This never dispatches inference.
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
ladon_campaign=experiments/campaigns/ladon_v2/research-continuation-20260929-r4
while [[ ! -f "$ladon_campaign/finished.json" && ! -f "$ladon_campaign/stopped.json" ]]; do
    sleep 15
done
python -m tools.reports.ladon_development_report research-continuation-20260929-r4 \
    --output report/ladon_v2/research-continuation-20260929-r4/development-exports \
    > report/ladon_v2/research-continuation-20260929-r4/development-summary.json
