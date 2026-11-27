# Offline "Faux Intranet" Research Environment

```
 Ollama (local LLM) <--> agent.py --> oxe cache (127.0.0.1:4479, SQLite)
                              |
                              +--> exec-sandbox QEMU microVM (no network, no host files)
```

## Usage
1. **Online, once:** `bash setup.sh`, edit `queries.txt`, then `bash ingest.sh`.
2. **Disconnect.** Run `bash run_offline.sh "your question"`.
3. **Verify isolation:** `EXEC_SANDBOX_OFFLINE=1 .venv/bin/python test_isolation.py`

## Honest limits
- `oxe` is a DuckDuckGo proxy with a cache. Offline, only queries cached in step 1 return results; new queries return nothing. It caches search results (with `contents.text` requested), not a crawl of whole sites.
- Default cache TTL is 24h; the scripts raise it to 10 years so entries do not expire offline.
- The sandbox gets results as a file (`/home/user/results.json`). It has no network, not even to oxe or Ollama.
- The agent process itself runs on the host and is trusted; only generated code is sandboxed.
- Needs KVM (Linux) or HVF (macOS) for fast VMs; without it QEMU falls back to software emulation (10-50x slower).
- Local-only inference means no prompts leave the machine. Tor, crypto-paid APIs and VPS hosting from your notes are not needed for this design and are not included.

## Alternatives
- `microsandbox` (`uv add microsandbox`, beta) is a drop-in alternative to exec-sandbox.
- gVisor (`pip install gvisor`, `NetworkMode.NONE`) if you prefer containers over microVMs.
- IronClaw is a full Docker control plane with gVisor `network=none`, heavier than needed here.
