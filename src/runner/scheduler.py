"""Repeated probe execution helpers."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable

from src.models import ProbeResult, TargetConfig
from src.runner.async_runner import AsyncProbeRunner


ResultSink = Callable[[list[ProbeResult]], Awaitable[None] | None]


async def run_for_duration(
    targets: list[TargetConfig],
    interval_s: float,
    duration_s: float | None,
    sink: ResultSink,
    concurrency: int = 10,
) -> int:
    """Run probe batches on a fixed interval and pass results to a sink."""

    if interval_s <= 0:
        raise ValueError("interval_s must be positive")

    runner = AsyncProbeRunner(concurrency=concurrency)
    started = time.monotonic()
    batches = 0

    while duration_s is None or (time.monotonic() - started) < duration_s:
        batch_start = time.monotonic()
        results = await runner.probe_all(targets)
        maybe_awaitable = sink(results)
        if maybe_awaitable is not None:
            await maybe_awaitable
        batches += 1

        elapsed = time.monotonic() - batch_start
        await asyncio.sleep(max(0, interval_s - elapsed))

    return batches

