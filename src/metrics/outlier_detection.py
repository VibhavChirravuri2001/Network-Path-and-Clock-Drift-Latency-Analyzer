"""Tail-latency spike detection."""

from __future__ import annotations

import pandas as pd

from src.metrics.latency_stats import add_total_latency


def top_spikes(df: pd.DataFrame, limit: int = 100) -> pd.DataFrame:
    """Return the largest observed endpoint latency spikes."""

    if df.empty:
        return pd.DataFrame()
    enriched = add_total_latency(df)
    cols = [
        "probe_ts_ns",
        "target_name",
        "region",
        "total_latency_ms",
        "dns_ms",
        "tcp_connect_ms",
        "tls_handshake_ms",
        "http_ttfb_ms",
        "http_total_ms",
        "websocket_connect_ms",
        "websocket_first_msg_ms",
        "ping_rtt_ms",
        "clock_drift_ms",
        "error",
    ]
    available = [col for col in cols if col in enriched.columns]
    return (
        enriched.sort_values("total_latency_ms", ascending=False)
        .head(limit)
        .loc[:, available]
    )


def mark_p99_spikes(df: pd.DataFrame) -> pd.DataFrame:
    """Add an is_p99_spike flag per target and region."""

    if df.empty:
        return df.copy()
    enriched = add_total_latency(df).copy()
    thresholds = enriched.groupby(["target_name", "region"])[
        "total_latency_ms"
    ].transform(lambda s: s.quantile(0.99))
    enriched["is_p99_spike"] = enriched["total_latency_ms"] >= thresholds
    return enriched

