#!/usr/bin/env bash
# Shared entry point for Claude Code and Codex; launch in tmux on i34-gpu01.
source ~/.config/omphalos/env.sh
set -euo pipefail
cd /home/guille/anaconda3/envs/guille/delphyne/examples/omphalos
exec python -u -m ladon.v2 output-study output-control-20260928
