#!/usr/bin/env bash
# Shared finite-campaign launcher for Claude Code and Codex.
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
export PATH="$HOME/.codex/packages/standalone/releases/0.159.2-x86_64-unknown-linux-musl/bin:$PATH"
export MPLCONFIGDIR=/tmp/ladon-night-20261001-matplotlib
ladon_night_report=report/ladon_v2/night-20261001
case "${1:-status}" in
  inspect-retry)
    python "$ladon_night_report/provider-retry-repair/check.py"
    ;;
  capture-input-limit)
    python "$ladon_night_report/offline-input-limit-repair/capture.py"
    ;;
  prepare)
    python -m ladon.v2 prepare-night night-20261001 > "$ladon_night_report/prepare.log"
    python -m ladon.v2 check-night night-20261001 > "$ladon_night_report/check.log"
    python - <<'PY'
from runtime.development_only import install
install()
import json
from pathlib import Path
from ladon.v2.artifacts import save
from ladon.v2.study_runner import code_identity
root = Path("experiments/campaigns/ladon_v2/night-20261001")
verification = json.loads(Path("report/ladon_v2/night-20261001/verification.json").read_text())
study = json.loads((root / "study.json").read_text())
assert verification["passed"] and verification["code_manifest"] == study["code_manifest"] == code_identity()
save(root / "verification.json", verification)
print("Prepared and verified exact frozen campaign; no inference")
PY
    ;;
  launch)
    tmux new-session -d -s ladon-night-20261001 'bash /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos/report/ladon_v2/night-20261001/run.sh run'
    ;;
  repair-1|repair-2|repair-3|repair-4|repair-5)
    ladon_night_repair_id="${1#repair-}"
    if [[ "$ladon_night_repair_id" == 1 ]]; then
      ladon_night_reason='One notification shifted the weekly reset by two seconds; the next strict quota RPC confirmed the frozen window. Bound notification jitter, preserve strict full reads, and continue the same fully accounted 23-response prefix with its original remaining time.'
    elif [[ "$ladon_night_repair_id" == 2 ]]; then
      ladon_night_reason='One full quota RPC shifted the weekly reset by two seconds; three subsequent full reads confirmed the original anchor. Apply the same fixed five-second timestamp tolerance to full reads, retain the original quota high-water and limits, and continue four exactly replayed known prefixes with their consumed time and admissions intact.'
    elif [[ "$ladon_night_repair_id" == 3 ]]; then
      ladon_night_reason='Explicitly authorized third repair: normalize the local version-check timeout into the existing readiness timeout contract so an exhausted admission reserve ends one attempt. Preserve the triggering failed opportunity and continue only three exactly replayed collateral prefixes with known receipts, no dispatch, and original remaining time. The original study, quota limits, schedule and deadlines remain fixed.'
    elif [[ "$ladon_night_repair_id" == 5 ]]; then
      ladon_night_reason='Routine repair under Guille'"'"'s standing repair autonomy and approved three-hour continuation: accept valid pre-output native retry notices without renewing the admission clock. Preserve nine strictly verified host-interrupted calls as consumed with unknown cost; resume only five fully accounted exact prefixes and 92 original unstarted cells. Check one original unstarted cell before reopening sixteen workers. Keep the existing execution cutoff, quota ceiling, models, candidates and cell budgets unchanged.'
    else
      ladon_night_reason='Explicitly authorized fourth repair and execution extension: contain an oversized known-cost request within its original failed attempt, replay four exact prefixes without renewed budgets, and continue the 149 unstarted cells. Guille requested reliable maximum parallelism and approved a three-hour extension; a separately bound record sets sixteen workers and the new deadline. Candidate behavior, the fixed 240-cell schedule, paid opportunities, and original 77/79 percent quota limits remain unchanged.'
    fi
    python -m ladon.v2 repair-night night-20261001 --evidence "$ladon_night_report/repair-$ladon_night_repair_id/verification.json" --reason "$ladon_night_reason" > "$ladon_night_report/repair-$ladon_night_repair_id/registration.log"
    python - "$ladon_night_repair_id" <<'PY'
from runtime.development_only import install
install()
import json
import shutil
import sys
from pathlib import Path
from ladon.v2.artifacts import file_sha, manifest, save
index = int(sys.argv[1])
root = Path("experiments/campaigns/ladon_v2/night-20261001/operational-revisions") / f"{index:02}"
revision = json.loads((root / "revision.json").read_text())
for name in revision["changed"]:
    source = Path(name)
    assert file_sha(source) == revision["code_manifest"][name]
    target = root / "sources" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
save(root / "source-files.json", manifest(root / "sources", revision["changed"]))
print(f"Repair {index} registered; changed host sources preserved; original registration and allowances retained")
PY
    ;;
  run)
    exec >> "$ladon_night_report/run.log" 2>&1
    printf '%s\n' "Starting bounded October 1 campaign"
    if python -m ladon.v2 run-night night-20261001; then
      python "$ladon_night_report/finalize.py" --seal
    else
      ladon_night_exit=$?
      python -m ladon.v2 report-night night-20261001
      printf 'Campaign stopped with exit %s; inspect stopped.json and native evidence.\n' "$ladon_night_exit"
      exit "$ladon_night_exit"
    fi
    ;;
  status)
    python -m ladon.v2 report-night night-20261001
    ;;
  seal)
    python "$ladon_night_report/finalize.py" --seal
    ;;
  audit)
    python -m ladon.v2 report-night night-20261001 --audit
    python "$ladon_night_report/finalize.py"
    ;;
  *) printf '%s\n' 'Usage: run.sh prepare|launch|run|status|audit|repair-1|repair-2|repair-3|repair-4' >&2; exit 2 ;;
esac
