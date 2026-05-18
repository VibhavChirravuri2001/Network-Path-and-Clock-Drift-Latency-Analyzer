"""TLS handshake timing."""

from __future__ import annotations

import asyncio
import ssl
import time


async def measure_tls_handshake(hostname: str, port: int, timeout_s: float) -> float:
    """Measure TCP connect plus TLS handshake time for a TLS endpoint."""

    context = ssl.create_default_context()
    start = time.perf_counter_ns()
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(hostname, port, ssl=context, server_hostname=hostname),
        timeout=timeout_s,
    )
    elapsed = (time.perf_counter_ns() - start) / 1_000_000
    writer.close()
    await writer.wait_closed()
    _ = reader
    return elapsed

