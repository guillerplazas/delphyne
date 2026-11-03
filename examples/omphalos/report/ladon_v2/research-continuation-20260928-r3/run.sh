#!/usr/bin/env bash
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
run_exit=0
python -m ladon.v2 resume-research research-continuation-20260928-r3 > report/ladon_v2/research-continuation-20260928-r3/live.log 2>&1 || run_exit=$?
python -m ladon.v2 summarize-study research-continuation-20260928-r3 --output report/ladon_v2/research-continuation-20260928-r3/exports > report/ladon_v2/research-continuation-20260928-r3/summary.json
exit "$run_exit"
