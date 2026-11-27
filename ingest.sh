#!/usr/bin/env bash
# PHASE 1b - ONLINE. Runs each query in queries.txt through oxe so results land in the SQLite cache.
set -euo pipefail
export OXE_TTL_DEFAULT=315360000 OXE_TTL_MAX=315360000
export OXE_CACHE_DIR="${OXE_CACHE_DIR:-$HOME/.cache/oxe}"

oxe >/tmp/oxe-ingest.log 2>&1 &
OXE_PID=$!
trap 'kill $OXE_PID 2>/dev/null || true' EXIT

for i in $(seq 1 30); do
  curl -fs http://127.0.0.1:4479/health >/dev/null && break
  sleep 1
done

while IFS= read -r q; do
  [ -z "$q" ] && continue
  echo "caching: $q"
  curl -fs -X POST http://127.0.0.1:4479/search \
    -H 'Content-Type: application/json' \
    -d "$(python3 -c 'import json,sys; print(json.dumps({"query": sys.argv[1], "numResults": 10, "contents": {"text": True}}))' "$q")" \
    >/dev/null || echo "  (failed: $q)"
done < queries.txt
echo "Cache at $OXE_CACHE_DIR. You can now disconnect and use run_offline.sh"
