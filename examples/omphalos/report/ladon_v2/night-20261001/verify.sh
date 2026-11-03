#!/usr/bin/env bash
# Shared offline verification for Claude Code and Codex; never dispatches.
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
export PATH="$HOME/.codex/packages/standalone/releases/0.159.2-x86_64-unknown-linux-musl/bin:/tmp/ladon-pyright-1406/bin:$PATH"
export PYTHONPATH="/tmp/ladon-pyright-1406:/home/guille/anaconda3/envs/guille/delphyne/examples/libraries/why3py/src"
export PYTEST_DEBUG_TEMPROOT="$(mktemp -d /tmp/ldn.XXXXXX)"
ladon_night_mode="${1:-all}"
if [[ "$ladon_night_mode" == postrun-report ]]; then
  ladon_postrun=report/ladon_v2/night-20261001/postrun-reporting
  python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_night_reporting.py", "tests/test_ladon_development_report.py", "tests/test_ladon_mechanism_report.py"]))' > "$ladon_postrun/tests.log" 2>&1
  pyright --pythonpath /home/guille/anaconda3/envs/guille/bin/python ladon/v2 tests/test_ladon_night_reporting.py > "$ladon_postrun/pyright.log" 2>&1
  ruff check ladon/v2/night_report.py tests/test_ladon_night_reporting.py > "$ladon_postrun/ruff.log" 2>&1
  ruff format --check ladon/v2/night_report.py tests/test_ladon_night_reporting.py > "$ladon_postrun/format.log" 2>&1
  make agents-check > "$ladon_postrun/agents.log" 2>&1
  printf '%s\n' 'Post-run reporting checks passed'
  exit 0
fi
if [[ "$ladon_night_mode" == repair-5-finish ]]; then
  exec python report/ladon_v2/night-20261001/repair-5/verify.py
fi
if [[ "$ladon_night_mode" == repair-4-finish ]]; then
  exec python report/ladon_v2/night-20261001/repair-4/verify.py
fi
if [[ "$ladon_night_mode" == offline-input || "$ladon_night_mode" == offline-input-full ]]; then
  if [[ "$ladon_night_mode" == offline-input-full ]]; then
    exec python report/ladon_v2/night-20261001/offline-input-limit-repair/verify.py --full
  fi
  exec python report/ladon_v2/night-20261001/offline-input-limit-repair/verify.py
fi
if [[ "$ladon_night_mode" == repair-3-application ]]; then
  mkdir -p report/ladon_v2/night-20261001/repair-3/verification
  python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_deadline_repair.py"]))' > report/ladon_v2/night-20261001/repair-3/verification/application-tests.log 2>&1
  pyright --pythonpath /home/guille/anaconda3/envs/guille/bin/python ladon/v2 tests/test_ladon_deadline_repair.py > report/ladon_v2/night-20261001/repair-3/verification/application-pyright.log 2>&1
  ruff check tests/test_ladon_deadline_repair.py ladon/v2/codex.py ladon/v2/cycle_recovery.py ladon/v2/cycle_repairs.py > report/ladon_v2/night-20261001/repair-3/verification/application-ruff.log 2>&1
  ruff format --check tests/test_ladon_deadline_repair.py ladon/v2/codex.py ladon/v2/cycle_recovery.py ladon/v2/cycle_repairs.py > report/ladon_v2/night-20261001/repair-3/verification/application-format.log 2>&1
  printf '%s\n' 'Exact-source application checks passed'
  exit 0
fi
if [[ "$ladon_night_mode" == offline-timeout || "$ladon_night_mode" == offline-timeout-full ]]; then
  if [[ "$ladon_night_mode" == offline-timeout-full ]]; then
    exec python report/ladon_v2/night-20261001/offline-timeout-repair/verify.py --full
  fi
  exec python report/ladon_v2/night-20261001/offline-timeout-repair/verify.py
fi
ladon_night_evidence=report/ladon_v2/night-20261001
ladon_night_finish=0
if [[ "$ladon_night_mode" == repair-5 ]]; then
  ladon_night_evidence="$ladon_night_evidence/repair-5"
  ladon_night_mode=all
fi
if [[ "$ladon_night_mode" == repair-4 ]]; then
  ladon_night_evidence="$ladon_night_evidence/repair-4"
  ladon_night_mode=all
fi
if [[ "$ladon_night_mode" == repair-2 || "$ladon_night_mode" == repair-2-focused || "$ladon_night_mode" == repair-2-finish ]]; then
  ladon_night_evidence="$ladon_night_evidence/repair-2"
  case "$ladon_night_mode" in
    repair-2) ladon_night_mode=all ;;
    repair-2-focused) ladon_night_mode=focused ;;
    repair-2-finish) ladon_night_mode=static; ladon_night_finish=1 ;;
  esac
fi
if [[ "$ladon_night_mode" == repair-1 ]]; then
  ladon_night_evidence="$ladon_night_evidence/repair-1"
  ladon_night_mode=all
fi
if [[ "$ladon_night_mode" == repair-1-finish ]]; then
  ladon_night_evidence="$ladon_night_evidence/repair-1"
  ladon_night_mode=static
  ladon_night_finish=1
fi
ladon_night_report="$ladon_night_evidence/verification"
mkdir -p "$ladon_night_report"
if [[ "$ladon_night_mode" == all ]]; then
  python -c 'from runtime.development_only import install; install(); from ladon.v2.artifacts import save; from ladon.v2.study_runner import code_identity; from pathlib import Path; import time, sys; save(Path(sys.argv[1]) / "verification-start.json", {"at": time.time(), "code_manifest": code_identity()}, immutable=False)' "$ladon_night_evidence"
fi
case "$ladon_night_mode" in
  report)
    python -c 'import json; from pathlib import Path; Path("report/ladon_v2/night-20261001/pyright-report.json").write_text(json.dumps({"extends": "../../../pyrightconfig.json", "exclude": [], "include": ["finalize.py", "status.py"], "extraPaths": ["../../.."]}))'
    pyright --pythonpath /home/guille/anaconda3/envs/guille/bin/python --project report/ladon_v2/night-20261001/pyright-report.json > report/ladon_v2/night-20261001/report-pyright.log 2>&1
    ruff check report/ladon_v2/night-20261001/finalize.py report/ladon_v2/night-20261001/status.py > report/ladon_v2/night-20261001/report-ruff.log 2>&1
    ruff format --check report/ladon_v2/night-20261001/finalize.py report/ladon_v2/night-20261001/status.py > report/ladon_v2/night-20261001/report-format.log 2>&1
    ;;
  focused)
    python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "--tb=short", "tests/test_ladon_night.py", "tests/test_ladon_night_recovery.py", "tests/test_ladon_task_gates.py", "tests/test_ladon_concurrent.py", "tests/test_ladon_provider_payload.py", "tests/test_rocq_server.py"]))' > "$ladon_night_report/focused.log" 2>&1
    ;;
  static|all)
    if [[ "$ladon_night_finish" == 1 ]]; then
      python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_night.py", "tests/test_ladon_night_recovery.py"]))' > "$ladon_night_report/night-recheck.log" 2>&1
    fi
    if [[ "$ladon_night_mode" == all ]]; then
      make ladon-test > "$ladon_night_report/tests.log" 2>&1
      python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_rocq_server.py"]))' > "$ladon_night_report/rocq.log" 2>&1
    fi
    pyright --pythonpath /home/guille/anaconda3/envs/guille/bin/python ladon/v2 tests/test_ladon_night.py tests/test_ladon_night_recovery.py tests/test_ladon_input_limit.py tests/test_ladon_execution_extension.py tests/test_ladon_retry_repair.py runtime/rocq_server.py tools/reports/ladon_mechanism_exposure.py > "$ladon_night_report/pyright.log" 2>&1
    ruff check ladon/v2 tests/test_ladon_night.py tests/test_ladon_night_recovery.py tests/test_ladon_input_limit.py tests/test_ladon_execution_extension.py tests/test_ladon_retry_repair.py runtime/rocq_server.py tools/reports/ladon_mechanism_exposure.py report/ladon_v2/night-20261001/finalize.py > "$ladon_night_report/ruff.log" 2>&1
    ruff format --check ladon/v2 tests/test_ladon_night.py tests/test_ladon_night_recovery.py tests/test_ladon_input_limit.py tests/test_ladon_execution_extension.py tests/test_ladon_retry_repair.py runtime/rocq_server.py tools/reports/ladon_mechanism_exposure.py report/ladon_v2/night-20261001/finalize.py > "$ladon_night_report/format.log" 2>&1
    make agents-check > "$ladon_night_report/agents.log" 2>&1
    ;;
  *) exit 2 ;;
esac
if [[ "$ladon_night_mode" == all || "$ladon_night_finish" == 1 ]]; then
  python - "$ladon_night_evidence" <<'PY'
from runtime.development_only import install
install()
import json
import time
import sys
import re
from pathlib import Path
from ladon.v2.artifacts import manifest, save
from ladon.v2.study_runner import code_identity
out = Path(sys.argv[1])
start = json.loads((out / "verification-start.json").read_text())
current = code_identity()
assert current == start["code_manifest"], "Sources changed during verification"
counts = {n: sum(int(v) for v in re.findall(r"(?m)^(\d+) passed", (out / "verification" / (n+".log")).read_text())) for n in ("tests", "rocq")}
save(out / "verification.json", {"passed": True, "started_at": start["at"], "finished_at": time.time(), "code_manifest": current, "logs": manifest(out / "verification", sorted(p.name for p in (out / "verification").glob("*.log"))), "test_counts": counts, "scope": "Permitted Ladon and Rocq tests; scoped Pyright 1.1.406; Ruff; canonical instructions; closed datasets excluded", "fresh_inference": 0}, immutable=False)
PY
fi
printf '%s\n' "Night verification completed: $ladon_night_mode"
