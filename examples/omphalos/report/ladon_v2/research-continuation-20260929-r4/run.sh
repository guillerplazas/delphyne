#!/usr/bin/env bash
# Both agent harnesses can launch this script in tmux.
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
run_exit=0
python -m ladon.v2 resume-solver research-continuation-20260929-r4 > report/ladon_v2/research-continuation-20260929-r4/live.log 2>&1 || run_exit=$?
python -m ladon.v2 summarize-study research-continuation-20260929-r4 --output report/ladon_v2/research-continuation-20260929-r4/exports > report/ladon_v2/research-continuation-20260929-r4/summary.json
exit "$run_exit"
