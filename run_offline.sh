#!/usr/bin/env bash
# PHASE 2 - OFFLINE. Starts oxe (cache only, long TTL) and runs the agent.
set -euo pipefail
export OXE_TTL_DEFAULT=315360000 OXE_TTL_MAX=315360000
export OXE_CACHE_DIR="${OXE_CACHE_DIR:-$HOME/.cache/oxe}"
export EXEC_SANDBOX_OFFLINE=1          # never fetch VM images at runtime

oxe >/tmp/oxe.log 2>&1 &
OXE_PID=$!
trap 'kill $OXE_PID 2>/dev/null || true' EXIT
for i in $(seq 1 30); do
  curl -fs http://127.0.0.1:4479/health >/dev/null && break
  sleep 1
done

.venv/bin/python agent.py "$@"
