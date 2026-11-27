#!/usr/bin/env bash
# PHASE 1 - run ONCE while online. After this, run offline with run_offline.sh.
set -euo pipefail

# Long-lived cache so entries do not expire while offline (default max TTL is 24h).
export OXE_TTL_DEFAULT=315360000   # 10 years
export OXE_TTL_MAX=315360000
export OXE_NEGATIVE_TTL=300
export OXE_CACHE_DIR="${OXE_CACHE_DIR:-$HOME/.cache/oxe}"

echo "[1/5] System packages (QEMU for exec-sandbox)"
if command -v apt >/dev/null; then sudo apt install -y qemu-system python3-venv curl; fi
if command -v brew >/dev/null; then brew install qemu; fi

echo "[2/5] Python deps"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv .venv
uv pip install --python .venv/bin/python exec-sandbox
uv tool install oxe

echo "[3/5] Pre-download microVM images for offline use"
.venv/bin/sbx prefetch

echo "[4/5] Local LLM (Ollama)"
command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
ollama pull "${OLLAMA_MODEL:-llama3.2}"

echo "[5/5] Done. Next: edit queries.txt, then:  bash ingest.sh"
