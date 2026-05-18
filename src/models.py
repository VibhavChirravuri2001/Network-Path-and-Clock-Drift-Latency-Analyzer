"""Shared data models for latency probes."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal


TargetType = Literal["http", "websocket"]


@dataclass(slots=True)
class TargetConfig:
    """Configuration for one endpoint in targets.yaml."""

    name: str
    type: TargetType
    url: str
    region: str = "local"
    method: str = "GET"
    timeout_s: float = 10.0
    websocket_subscribe: str | dict[str, Any] | list[Any] | None = None
    websocket_ack_timeout_s: float = 3.0
    websocket_first_message_timeout_s: float = 8.0


@dataclass(slots=True)
class ProbeResult:
    """One complete probe result for a target endpoint."""

    target_name: str
    target_type: str
    host: str
    region: str
    probe_ts_ns: int
    dns_ms: float | None = None
    tcp_connect_ms: float | None = None
    tls_handshake_ms: float | None = None
    http_ttfb_ms: float | None = None
    http_total_ms: float | None = None
    websocket_connect_ms: float | None = None
    websocket_first_msg_ms: float | None = None
    websocket_ack_ms: float | None = None
    ping_rtt_ms: float | None = None
    status_code: int | None = None
    server_ts_ns: int | None = None
    clock_drift_ms: float | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def total_latency_ms(self) -> float | None:
        if self.target_type == "http":
            return self.http_total_ms
        if self.websocket_first_msg_ms is not None:
            return self.websocket_first_msg_ms
        return self.websocket_connect_ms

