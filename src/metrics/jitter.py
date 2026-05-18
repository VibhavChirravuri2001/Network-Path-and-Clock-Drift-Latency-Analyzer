"""Jitter calculations."""

from __future__ import annotations

import pandas as pd

from src.metrics.latency_stats import add_total_latency


def add_jitter(df: pd.DataFrame) -> pd.DataFrame:
    """Add per-target absolute delta between consecutive latency measurements."""

    if df.empty:
        return df.copy()
    enriched = add_total_latency(df).copy()
    enriched = enriched.sort_values(["target_name", "region", "probe_ts_ns"])
    enriched["jitter_ms"] = (
        enriched.groupby(["target_name", "region"])["total_latency_ms"].diff().abs()
    )
    return enriched


def jitter_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize jitter by target and region."""

    enriched = add_jitter(df)
    if enriched.empty:
        return pd.DataFrame()
    return (
        enriched.groupby(["target_name", "region"], dropna=False)
        .agg(
            jitter_mean_ms=("jitter_ms", "mean"),
            jitter_p95_ms=("jitter_ms", lambda s: s.quantile(0.95)),
            jitter_max_ms=("jitter_ms", "max"),
        )
        .reset_index()
    )

