#!/usr/bin/env bash
# Final offline verification for Claude Code and Codex; no model calls.
# Optional argument: regressions, checks, static, replays, accounting, mechanisms, or figures.
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
export PATH="/tmp/ladon-pyright-1406/bin:$PATH"
export PYTHONPATH="/tmp/ladon-pyright-1406:/home/guille/anaconda3/envs/guille/delphyne/examples/libraries/why3py/src"
export PYTEST_ADDOPTS="--tb=short"
ladon_verify_stage="${1:-all}"
case "$ladon_verify_stage" in
    all|regressions|checks|static|replays|accounting|mechanisms|figures) ;;
    *) printf '%s\n' 'Unknown verification stage' >&2; exit 2 ;;
esac
ladon_final_report="report/ladon_v2/cycles-20260930/postrun-verification"
mkdir -p "$ladon_final_report"
python - <<'PY'
from pathlib import Path
base = Path('experiments/campaigns/ladon_v2')
for name in ('cycles-20260930', 'validation-continuation-20260930'):
    root = base / name
    if not (root / 'finished.json').exists() or (root / 'stopped.json').exists():
        raise SystemExit('Both live campaigns must finish before final verification')
for name in ('test_ladon_provider_payload.py', 'test_ladon_mechanism_report.py'):
    if not (Path('tests') / name).exists():
        raise SystemExit('Install the prepared post-run repairs and tests first')
PY
if [[ "$ladon_verify_stage" == regressions ]]; then
ladon_pytest_root="$(mktemp -d /tmp/lcv.XXXXXX)"
export PYTEST_DEBUG_TEMPROOT="$ladon_pytest_root"
python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_output_control.py::test_diagnostic_freeze_and_conditional_study_gate", "tests/test_ladon_continuation.py::test_continuation_advances_and_reports_unknown_preparation", "tests/test_ladon_provider_payload.py", "tests/test_ladon_mechanism_report.py"]))' > "$ladon_final_report/host-worker-regressions.log" 2>&1
fi
if [[ "$ladon_verify_stage" == all || "$ladon_verify_stage" == checks || "$ladon_verify_stage" == static ]]; then
ladon_pytest_root="$(mktemp -d /tmp/lcv.XXXXXX)"
export PYTEST_DEBUG_TEMPROOT="$ladon_pytest_root"
ladon_final_sources=(ladon/v2 tests/test_ladon_concurrent.py tests/test_ladon_cycles.py tests/test_ladon_task_gates.py tests/test_ladon_output_control.py tests/test_ladon_provider_payload.py tests/test_ladon_mechanism_report.py tools/reports/ladon_live.py tools/reports/ladon_mechanism_exposure.py)
if [[ "$ladon_verify_stage" == static ]]; then
python - <<'PY'
from pathlib import Path
import re
log = Path('report/ladon_v2/cycles-20260930/postrun-verification/tests.log').read_text()
assert not re.search(r'\d+ failed|\bERROR\b|\bFAILED\b', log)
assert sum(map(int, re.findall(r'(\d+) passed', log))) == 331
PY
else
make ladon-test > "$ladon_final_report/tests.log" 2>&1
fi
pyright "${ladon_final_sources[@]}" > "$ladon_final_report/pyright.log" 2>&1
make agents-check > "$ladon_final_report/agents-check.log" 2>&1
ruff check "${ladon_final_sources[@]}" > "$ladon_final_report/ruff.log" 2>&1
ruff format --check "${ladon_final_sources[@]}" > "$ladon_final_report/format.log" 2>&1
python - <<'PY'
from runtime.development_only import install
install()
from pathlib import Path
from ladon.v2.artifacts import save, manifest
from ladon.v2.study_runner import code_identity
root = Path('report/ladon_v2/cycles-20260930/postrun-verification')
save(root / 'verification.json', {
    'passed': True, 'code_manifest': code_identity(), 'fresh_inference': 0,
    'scope': 'Permitted unit/gate, type, style and agent-instruction checks; replay and data audits are reported separately',
    'pyright_version': '1.1.406',
    'logs': manifest(root, ['tests.log', 'pyright.log', 'agents-check.log', 'ruff.log', 'format.log']),
}, immutable=False)
PY
fi
if [[ "$ladon_verify_stage" == all || "$ladon_verify_stage" == replays ]]; then
PYTHONPATH=".:$PYTHONPATH" python report/ladon_v2/cycles-20260930/replay_completed.py > "$ladon_final_report/replays.log" 2>&1
fi
if [[ "$ladon_verify_stage" == all || "$ladon_verify_stage" == accounting ]]; then
PYTHONPATH=".:$PYTHONPATH" python report/ladon_v2/validation-continuation-20260930/validation_analysis.py > "$ladon_final_report/accounting.log" 2>&1
fi
if [[ "$ladon_verify_stage" == all || "$ladon_verify_stage" == mechanisms ]]; then
PYTHONPATH=".:$PYTHONPATH" python report/ladon_v2/cycles-20260930/check_reporting_repairs.py > "$ladon_final_report/cycle-mechanisms.log" 2>&1
PYTHONPATH=".:$PYTHONPATH" python report/ladon_v2/validation-continuation-20260930/mechanism_analysis.py > "$ladon_final_report/mechanisms.log" 2>&1
fi
if [[ "$ladon_verify_stage" == all || "$ladon_verify_stage" == figures ]]; then
MPLCONFIGDIR=/tmp/ladon-validation-mpl python report/ladon_v2/validation-continuation-20260930/validation_figures.py > "$ladon_final_report/figures.log" 2>&1
fi
