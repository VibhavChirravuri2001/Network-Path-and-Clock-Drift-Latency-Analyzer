"""Async probe orchestration."""

from __future__ import annotations

import asyncio
import traceback

from src.models import ProbeResult, TargetConfig
from src.probes.common import now_ns, parse_endpoint
from src.probes.dns_probe import measure_dns
from src.probes.http_probe import measure_http
from src.probes.ping_probe import approximate_rtt
from src.probes.tcp_probe import measure_tcp_connect
from src.probes.tls_probe import measure_tls_handshake
from src.probes.websocket_probe import measure_websocket


class AsyncProbeRunner:
    """Runs endpoint probes concurrently with bounded fan-out."""

    def __init__(self, concurrency: int = 10) -> None:
        self._semaphore = asyncio.Semaphore(concurrency)

    async def probe_once(self, target: TargetConfig) -> ProbeResult:
        async with self._semaphore:
            return await self._probe_once_unbounded(target)

    async def probe_all(self, targets: list[TargetConfig]) -> list[ProbeResult]:
        return await asyncio.gather(*(self.probe_once(target) for target in targets))

    async def _probe_once_unbounded(self, target: TargetConfig) -> ProbeResult:
        endpoint = parse_endpoint(target.url)
        result = ProbeResult(
            target_name=target.name,
            target_type=target.type,
            host=endpoint.host,
            region=target.region,
            probe_ts_ns=now_ns(),
        )

        try:
            result.dns_ms, _addresses = await measure_dns(endpoint.host, endpoint.port)
            result.tcp_connect_ms = await measure_tcp_connect(
                endpoint.host, endpoint.port, target.timeout_s
            )

            if endpoint.scheme in {"https", "wss"}:
                result.tls_handshake_ms = await measure_tls_handshake(
                    endpoint.host, endpoint.port, target.timeout_s
                )

            result.ping_rtt_ms = await approximate_rtt(
                endpoint.host, endpoint.port, target.timeout_s
            )

            if target.type == "http":
                http_metrics = await measure_http(
                    endpoint,
                    method=target.method,
                    timeout_s=target.timeout_s,
                )
                _apply_metrics(result, http_metrics)
            elif target.type == "websocket":
                ws_metrics = await measure_websocket(
                    target.url,
                    subscribe_message=target.websocket_subscribe,
                    timeout_s=target.timeout_s,
                    ack_timeout_s=target.websocket_ack_timeout_s,
                    first_message_timeout_s=target.websocket_first_message_timeout_s,
                )
                _apply_metrics(result, ws_metrics)
            else:
                result.error = f"Unsupported target type: {target.type}"
        except Exception as exc:  # noqa: BLE001 - probe errors are data, not crashes.
            result.error = f"{type(exc).__name__}: {exc}"
            if not result.error.strip():
                result.error = traceback.format_exc(limit=1).strip()
        return result


def run_probe_batch(
    targets: list[TargetConfig],
    concurrency: int = 10,
) -> list[ProbeResult]:
    """Synchronous convenience wrapper for one async probe batch."""

    return asyncio.run(AsyncProbeRunner(concurrency=concurrency).probe_all(targets))


def _apply_metrics(result: ProbeResult, metrics: dict[str, float | int | None]) -> None:
    for key, value in metrics.items():
        setattr(result, key, value)

