#!/usr/bin/env bash
# Shared Claude Code/Codex entry point; one bounded batch, then old validation.
set -euo pipefail
source "$HOME/.config/omphalos/env.sh"
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
mkdir -p report/ladon_v2/validation-continuation-20260930
export PATH="$HOME/.codex/packages/standalone/releases/0.159.2-x86_64-unknown-linux-musl/bin:$PATH"
python -m ladon.v2 run-cycles cycles-20260930 >> report/ladon_v2/cycles-20260930/live.log 2>&1
export PATH="$HOME/.codex/packages/standalone/releases/0.158.0-x86_64-unknown-linux-musl/bin:$PATH"
python -m ladon.v2 resume-validation validation-continuation-20260930 --cycles cycles-20260930 >> report/ladon_v2/validation-continuation-20260930/live.log 2>&1
