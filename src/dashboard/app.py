"""Streamlit latency dashboard."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import streamlit as st

from src.metrics.jitter import add_jitter
from src.metrics.latency_stats import LATENCY_COLUMNS, add_total_latency, summarize_by_endpoint
from src.metrics.outlier_detection import mark_p99_spikes, top_spikes
from src.storage.sqlite_writer import read_results


def main() -> None:
    args = _parse_args()
    st.set_page_config(page_title="Network Path Latency", layout="wide")
    st.title("Network Path Latency Analyzer")

    db_path = st.sidebar.text_input("SQLite database", value=str(args.db))
    refresh = st.sidebar.button("Refresh")
    _ = refresh

    df = _load_data(db_path)
    if df.empty:
        st.info("No probe results found yet. Run `python -m src.cli probe` first.")
        return

    df = _prepare_frame(df)
    tabs = st.tabs(
        [
            "Endpoint Overview",
            "Latency Components",
            "Time Series",
            "Region Comparison",
            "Outliers",
        ]
    )

    with tabs[0]:
        st.dataframe(summarize_by_endpoint(df), use_container_width=True)

    with tabs[1]:
        component_cols = [col for col in LATENCY_COLUMNS if col in df.columns]
        component_means = (
            df.groupby("target_name")[component_cols].mean(numeric_only=True).fillna(0)
        )
        st.bar_chart(component_means)
        st.dataframe(component_means.reset_index(), use_container_width=True)

    with tabs[2]:
        series = df.dropna(subset=["total_latency_ms"]).copy()
        st.line_chart(
            series.pivot_table(
                index="probe_time",
                columns="target_name",
                values="total_latency_ms",
                aggfunc="mean",
            )
        )
        spike_rows = mark_p99_spikes(df)
        st.dataframe(
            spike_rows[spike_rows["is_p99_spike"]].sort_values(
                "total_latency_ms", ascending=False
            ),
            use_container_width=True,
        )

    with tabs[3]:
        region_table = (
            df.groupby(["region", "target_name"])["total_latency_ms"]
            .quantile([0.5, 0.95, 0.99])
            .unstack()
            .rename(columns={0.5: "p50_ms", 0.95: "p95_ms", 0.99: "p99_ms"})
            .reset_index()
        )
        st.dataframe(region_table, use_container_width=True)
        st.bar_chart(region_table, x="region", y=["p50_ms", "p95_ms", "p99_ms"])

    with tabs[4]:
        jittered = add_jitter(df)
        st.dataframe(top_spikes(jittered, limit=100), use_container_width=True)


@st.cache_data(ttl=10)
def _load_data(db_path: str) -> pd.DataFrame:
    path = Path(db_path)
    if not path.exists():
        return pd.DataFrame()
    return read_results(path)


def _prepare_frame(df: pd.DataFrame) -> pd.DataFrame:
    prepared = add_total_latency(df)
    prepared["probe_time"] = pd.to_datetime(prepared["probe_ts_ns"], unit="ns")
    return prepared


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--db", default="data/probes.sqlite")
    args, _unknown = parser.parse_known_args()
    return args


if __name__ == "__main__":
    main()

