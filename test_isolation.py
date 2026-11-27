"""Proves the sandbox cannot reach the network. Exit code 0 = PASS."""
import asyncio
import sys

from exec_sandbox import Scheduler

PROBE = """
import socket
for host, port in [("1.1.1.1", 443), ("8.8.8.8", 53), ("127.0.0.1", 4479), ("127.0.0.1", 11434)]:
    s = socket.socket(); s.settimeout(3)
    try:
        s.connect((host, port)); print("REACHABLE", host, port)
    except Exception as e:
        print("blocked", host, port, type(e).__name__)
    finally:
        s.close()
"""


async def main() -> int:
    async with Scheduler() as scheduler:
        res = await scheduler.run(code=PROBE, language="python")
    print(res.stdout)
    if "REACHABLE" in res.stdout:
        print("FAIL: sandbox reached the network")
        return 1
    print("PASS: no outbound or host-loopback connectivity from sandbox")
    return 0


sys.exit(asyncio.run(main()))
