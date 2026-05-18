"""HTTP timing with first-byte and full-response measurements."""

from __future__ import annotations

import asyncio
import email.utils
import ssl
import time
from datetime import datetime, timezone

from src.probes.common import EndpointParts


async def measure_http(
    endpoint: EndpointParts,
    method: str = "GET",
    timeout_s: float = 10.0,
) -> dict[str, float | int | None]:
    """Measure HTTP status, time to first byte, full response time, and drift proxy."""

    use_tls = endpoint.scheme == "https"
    context = ssl.create_default_context() if use_tls else None
    start = time.perf_counter_ns()
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(
            endpoint.host,
            endpoint.port,
            ssl=context,
            server_hostname=endpoint.host if use_tls else None,
        ),
        timeout=timeout_s,
    )

    request = (
        f"{method} {endpoint.path} HTTP/1.1\r\n"
        f"Host: {endpoint.host}\r\n"
        "User-Agent: network-path-latency-analyzer/0.1\r\n"
        "Accept: */*\r\n"
        "Connection: close\r\n\r\n"
    )
    writer.write(request.encode("ascii"))
    await writer.drain()

    first = await asyncio.wait_for(reader.read(1), timeout=timeout_s)
    ttfb_ns = time.perf_counter_ns()
    rest = await asyncio.wait_for(reader.read(), timeout=timeout_s)
    total_ns = time.perf_counter_ns()

    writer.close()
    await writer.wait_closed()

    response = first + rest
    status_code = _parse_status_code(response)
    server_ts_ns = _parse_server_date_ns(response)
    wall_clock_at_first_byte_ns = time.time_ns() - (total_ns - ttfb_ns)
    clock_drift_ms = (
        (wall_clock_at_first_byte_ns - server_ts_ns) / 1_000_000
        if server_ts_ns is not None
        else None
    )

    return {
        "http_ttfb_ms": (ttfb_ns - start) / 1_000_000,
        "http_total_ms": (total_ns - start) / 1_000_000,
        "status_code": status_code,
        "server_ts_ns": server_ts_ns,
        "clock_drift_ms": clock_drift_ms,
    }


def _parse_status_code(response: bytes) -> int | None:
    first_line = response.split(b"\r\n", 1)[0].decode("iso-8859-1", errors="ignore")
    parts = first_line.split()
    if len(parts) >= 2 and parts[1].isdigit():
        return int(parts[1])
    return None


def _parse_server_date_ns(response: bytes) -> int | None:
    header_blob = response.split(b"\r\n\r\n", 1)[0].decode(
        "iso-8859-1", errors="ignore"
    )
    for line in header_blob.split("\r\n")[1:]:
        if line.lower().startswith("date:"):
            value = line.split(":", 1)[1].strip()
            parsed = email.utils.parsedate_to_datetime(value)
            if parsed is None:
                return None
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return int(parsed.timestamp() * 1_000_000_000)
    return None

