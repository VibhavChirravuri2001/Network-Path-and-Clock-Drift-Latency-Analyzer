import pandas as pd

from src.metrics.jitter import add_jitter
from src.metrics.latency_stats import summarize_by_endpoint
from src.metrics.outlier_detection import top_spikes


def _sample_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "target_name": "a",
                "region": "local",
                "probe_ts_ns": 1,
                "http_total_ms": 10.0,
                "websocket_first_msg_ms": None,
                "websocket_connect_ms": None,
                "error": None,
            },
            {
                "target_name": "a",
                "region": "local",
                "probe_ts_ns": 2,
                "http_total_ms": 14.0,
                "websocket_first_msg_ms": None,
                "websocket_connect_ms": None,
                "error": None,
            },
            {
                "target_name": "b",
                "region": "us-east-1",
                "probe_ts_ns": 3,
                "http_total_ms": None,
                "websocket_first_msg_ms": 25.0,
                "websocket_connect_ms": 20.0,
                "error": "TimeoutError",
            },
        ]
    )


def test_summarize_by_endpoint_calculates_error_rate_and_percentiles() -> None:
    summary = summarize_by_endpoint(_sample_frame())
    row = summary[summary["target_name"] == "b"].iloc[0]

    assert row["probe_count"] == 1
    assert row["error_rate"] == 1.0
    assert row["p99_ms"] == 25.0


def test_add_jitter_uses_per_endpoint_latency_delta() -> None:
    jittered = add_jitter(_sample_frame())
    row = jittered[
        (jittered["target_name"] == "a") & (jittered["probe_ts_ns"] == 2)
    ].iloc[0]

    assert row["jitter_ms"] == 4.0


def test_top_spikes_sorts_by_total_latency() -> None:
    spikes = top_spikes(_sample_frame(), limit=1)

    assert spikes.iloc[0]["target_name"] == "b"

