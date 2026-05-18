# 24h Network Latency Report

This is the report location used for long-running measurements.

Generate a fresh report after a collection run:

```bash
python -m src.cli report --db data/probes.sqlite --markdown reports/24h_network_latency_report.md
```

Recommended experiment:

- Run the probe loop every 5 or 10 seconds for 24 hours.
- Compare p50, p95, p99, jitter, error windows, and top latency spikes.
- Repeat from laptop, AWS us-east-1, AWS us-west-2, and any optional GCP region.

The generated report intentionally summarizes client-observed network path behavior. It does not claim exchange matching-engine latency.

