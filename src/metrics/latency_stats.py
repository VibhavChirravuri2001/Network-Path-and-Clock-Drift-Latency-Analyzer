"""Pandas latency summaries."""

from __future__ import annotations

import pandas as pd


LATENCY_COLUMNS = [
    "dns_ms",
    "tcp_connect_ms",
    "tls_handshake_ms",
    "http_ttfb_ms",
    "http_total_ms",
    "websocket_connect_ms",
    "websocket_first_msg_ms",
    "ping_rtt_ms",
]


def add_total_latency(df: pd.DataFrame) -> pd.DataFrame:
    """Add a total_latency_ms column using HTTP total or WS first-message timing."""

    enriched = df.copy()
    if "total_latency_ms" not in enriched:
        enriched["total_latency_ms"] = enriched["http_total_ms"].combine_first(
            enriched["websocket_first_msg_ms"]
        )
        enriched["total_latency_ms"] = enriched["total_latency_ms"].combine_first(
            enriched["websocket_connect_ms"]
        )
    return enriched


def summarize_by_endpoint(df: pd.DataFrame) -> pd.DataFrame:
    """Return count, error rate, and p50/p95/p99 latency by target and region."""

    if df.empty:
        return pd.DataFrame()
    enriched = add_total_latency(df)
    grouped = enriched.groupby(["target_name", "region"], dropna=False)
    summary = grouped.agg(
        probe_count=("target_name", "size"),
        error_count=("error", lambda s: s.notna().sum()),
        p50_ms=("total_latency_ms", lambda s: s.quantile(0.50)),
        p95_ms=("total_latency_ms", lambda s: s.quantile(0.95)),
        p99_ms=("total_latency_ms", lambda s: s.quantile(0.99)),
        mean_ms=("total_latency_ms", "mean"),
    ).reset_index()
    summary["error_rate"] = summary["error_count"] / summary["probe_count"]
    return summary.sort_values(["p99_ms", "error_rate"], ascending=[True, True])

