"""WebSocket connection and first-message timing."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

import websockets


async def measure_websocket(
    url: str,
    subscribe_message: str | dict[str, Any] | list[Any] | None = None,
    timeout_s: float = 10.0,
    ack_timeout_s: float = 3.0,
    first_message_timeout_s: float = 8.0,
) -> dict[str, float | None]:
    """Measure WebSocket open, optional ack, and first message receive timing."""

    start = time.perf_counter_ns()
    async with asyncio.timeout(timeout_s):
        async with websockets.connect(
            url,
            open_timeout=timeout_s,
            close_timeout=1,
            ping_interval=None,
            user_agent_header="network-path-latency-analyzer/0.1",
        ) as ws:
            connected_ns = time.perf_counter_ns()
            ack_ms: float | None = None

            if subscribe_message is not None:
                await ws.send(_serialize_ws_message(subscribe_message))
                try:
                    await asyncio.wait_for(ws.recv(), timeout=ack_timeout_s)
                    ack_ms = (time.perf_counter_ns() - start) / 1_000_000
                except TimeoutError:
                    ack_ms = None

            try:
                await asyncio.wait_for(ws.recv(), timeout=first_message_timeout_s)
                first_msg_ms = (time.perf_counter_ns() - start) / 1_000_000
            except TimeoutError:
                first_msg_ms = None

    return {
        "websocket_connect_ms": (connected_ns - start) / 1_000_000,
        "websocket_ack_ms": ack_ms,
        "websocket_first_msg_ms": first_msg_ms,
    }


def _serialize_ws_message(message: str | dict[str, Any] | list[Any]) -> str:
    if isinstance(message, str):
        return message
    return json.dumps(message, separators=(",", ":"))

