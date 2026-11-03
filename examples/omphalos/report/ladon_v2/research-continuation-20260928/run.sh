#!/usr/bin/env bash
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
python -m ladon.v2 continue-study research-continuation-20260928 > report/ladon_v2/research-continuation-20260928/live.log 2>&1
python -m ladon.v2 summarize-study research-continuation-20260928 --output report/ladon_v2/research-continuation-20260928/exports > report/ladon_v2/research-continuation-20260928/summary.json
