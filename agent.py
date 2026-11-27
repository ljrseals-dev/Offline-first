"""Offline research agent.

- Reasoning: local Ollama model (127.0.0.1:11434)
- web_search: cached results from oxe (127.0.0.1:4479). Runs on the HOST, never in the sandbox.
- run_code: executes in an exec-sandbox QEMU microVM with NO network (the default).
  Search results are handed to the code as files, not via network access.
"""
import asyncio
import json
import os
import sys
import urllib.request

from exec_sandbox import Scheduler

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OXE = os.environ.get("OXE_URL", "http://127.0.0.1:4479")
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")
MAX_STEPS = 8

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the cached offline web index. Returns titles, URLs, snippets.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_code",
            "description": "Run Python in an isolated, network-less sandbox. Previous search results are at /home/user/results.json.",
            "parameters": {
                "type": "object",
                "properties": {"code": {"type": "string"}},
                "required": ["code"],
            },
        },
    },
]


def _post(url: str, payload: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def web_search(query: str) -> list[dict]:
    data = _post(f"{OXE}/search", {"query": query, "numResults": 5, "contents": {"text": True}})
    out = []
    for r in data.get("results", []):
        out.append(
            {
                "title": r.get("title"),
                "url": r.get("url"),
                "snippet": (r.get("text") or r.get("summary") or "")[:800],
            }
        )
    return out


async def run_code(session, code: str, results: list) -> str:
    # Feed cached results in as a file; the VM has no network.
    await session.write_file("results.json", json.dumps(results).encode())
    res = await session.exec(code)
    return f"exit={res.exit_code}\nstdout:\n{res.stdout[:4000]}\nstderr:\n{res.stderr[:2000]}"


async def main(question: str) -> None:
    messages = [
        {
            "role": "system",
            "content": "You are an offline research assistant. Use web_search for facts and run_code for computation. "
            "Only cached content is available; say so if a search returns nothing.",
        },
        {"role": "user", "content": question},
    ]
    all_results: list[dict] = []

    async with Scheduler() as scheduler:
        async with await scheduler.session(language="python") as session:  # network off by default
            for _ in range(MAX_STEPS):
                reply = await asyncio.to_thread(
                    _post, f"{OLLAMA}/api/chat",
                    {"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False},
                    600,
                )
                msg = reply["message"]
                messages.append(msg)
                calls = msg.get("tool_calls") or []
                if not calls:
                    print(msg.get("content", ""))
                    return
                for call in calls:
                    fn = call["function"]["name"]
                    args = call["function"].get("arguments", {})
                    if fn == "web_search":
                        found = await asyncio.to_thread(web_search, args.get("query", ""))
                        all_results.extend(found)
                        result = json.dumps(found)
                    elif fn == "run_code":
                        result = await run_code(session, args.get("code", ""), all_results)
                    else:
                        result = f"unknown tool {fn}"
                    messages.append({"role": "tool", "content": result})
    print("Stopped: step limit reached.")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Summarize what you know about asyncio.gather"))
