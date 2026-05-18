"""Shared probe helpers."""

from __future__ import annotations

import time
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True, slots=True)
class EndpointParts:
    scheme: str
    host: str
    port: int
    path: str


def now_ns() -> int:
    return time.time_ns()


def elapsed_ms(start_ns: int, end_ns: int | None = None) -> float:
    end = time.perf_counter_ns() if end_ns is None else end_ns
    return (end - start_ns) / 1_000_000


def parse_endpoint(url: str) -> EndpointParts:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.hostname:
        raise ValueError(f"Invalid endpoint URL: {url}")

    default_port = 443 if parsed.scheme in {"https", "wss"} else 80
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"
    return EndpointParts(
        scheme=parsed.scheme,
        host=parsed.hostname,
        port=parsed.port or default_port,
        path=path,
    )

