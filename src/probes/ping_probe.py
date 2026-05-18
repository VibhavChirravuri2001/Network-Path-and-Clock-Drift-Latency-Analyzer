"""Small TCP-based RTT approximation for environments without raw ICMP."""

from __future__ import annotations

from src.probes.tcp_probe import measure_tcp_connect


async def approximate_rtt(hostname: str, port: int, timeout_s: float) -> float:
    """Approximate RTT using a short TCP connect measurement."""

    return await measure_tcp_connect(hostname, port, timeout_s)

