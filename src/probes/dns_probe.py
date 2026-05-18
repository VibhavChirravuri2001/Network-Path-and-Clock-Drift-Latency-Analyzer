"""DNS resolution timing."""

from __future__ import annotations

import asyncio
import socket
import time


async def measure_dns(hostname: str, port: int) -> tuple[float, list[str]]:
    """Resolve a hostname and return elapsed milliseconds plus IP addresses."""

    loop = asyncio.get_running_loop()
    start = time.perf_counter_ns()
    infos = await loop.run_in_executor(
        None,
        socket.getaddrinfo,
        hostname,
        port,
        socket.AF_UNSPEC,
        socket.SOCK_STREAM,
    )
    elapsed = (time.perf_counter_ns() - start) / 1_000_000
    addresses = sorted({info[4][0] for info in infos})
    return elapsed, addresses

