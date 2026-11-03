#!/usr/bin/env bash
# Run from examples/omphalos; usable from either agent harness.
set -euo pipefail
source ~/.config/omphalos/env.sh
python -m ladon.v2 qualify-login readiness-repair-20260928 \
  > report/ladon_v2/readiness-repair-20260928/qualification.stdout.log 2>&1
