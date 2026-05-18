"""TCP connect timing."""

from __future__ import annotations

import asyncio
import time


async def measure_tcp_connect(hostname: str, port: int, timeout_s: float) -> float:
    """Measure how long it takes to open and close a TCP socket."""

    start = time.perf_counter_ns()
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(hostname, port),
        timeout=timeout_s,
    )
    elapsed = (time.perf_counter_ns() - start) / 1_000_000
    writer.close()
    await writer.wait_closed()
    _ = reader
    return elapsed

