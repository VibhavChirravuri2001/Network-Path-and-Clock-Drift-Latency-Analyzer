# Network Path and Clock Drift Latency Analyzer

Python tooling for measuring client-observed network-path latency across exchange and cloud endpoints. The project focuses on the parts of latency a client can measure directly: DNS lookup, TCP connect, TLS handshake, HTTP first byte, full HTTP response, WebSocket startup, first market-data message, RTT approximation, jitter, p95/p99 tail spikes, regional differences, and a clock-drift proxy when a server timestamp is available.

## Why This Exists

Trading and market-data systems are sensitive to tail latency, not just average latency. This analyzer is built to answer practical questions:

- Which endpoint has the most stable p99 latency?
- Are latency spikes isolated, or clustered by time of day?
- How much does probe region change observed p95/p99 latency?
- How long does it take to open a WebSocket and receive the first event?
- Which component, such as DNS, TCP, TLS, TTFB, or WebSocket startup, appears responsible for spikes?

The goal is not to benchmark exchange internals. It is to measure the path from the probe machine to public endpoints and make relative stability visible.

## What It Measures

- DNS resolution time
- TCP connect time
- TLS handshake time
- HTTP time to first byte
- Full HTTP response time
- WebSocket connection time
- Optional WebSocket subscription ack time
- WebSocket first message latency
- TCP-connect RTT approximation
- Jitter between consecutive samples
- p50, p95, and p99 latency
- Top latency spikes and error windows
- Clock drift proxy from HTTP `Date` headers when present

## Architecture

```text
Target Endpoint List
        |
        v
Async Probe Runner
        |
        v
DNS / TCP / TLS / HTTP / WS Measurements
        |
        v
SQLite / Parquet Time-Series Store
        |
        v
Pandas Analysis
        |
        v
CLI Reports + Streamlit Dashboard
```

## Repository Layout

```text
network-path-latency-analyzer/
├── README.md
├── requirements.txt
├── targets.yaml
├── src/
│   ├── probes/
│   ├── runner/
│   ├── metrics/
│   ├── storage/
│   ├── cli.py
│   └── dashboard/
├── notebooks/
├── reports/
└── tests/
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On macOS or Linux, activate the environment with:

```bash
source .venv/bin/activate
```

## Configure Targets

Edit `targets.yaml` to add endpoints and regions. Example:

```yaml
targets:
  - name: binance_rest
    type: http
    region: local
    url: https://api.binance.com/api/v3/time

  - name: kraken_ws
    type: websocket
    region: local
    url: wss://ws.kraken.com/v2
    websocket_subscribe:
      method: subscribe
      params:
        channel: ticker
        symbol:
          - BTC/USD
```

Supported target types are `http` and `websocket`.

## Run One Probe Batch

```bash
python -m src.cli probe --targets targets.yaml --db data/probes.sqlite
```

Print raw JSON lines:

```bash
python -m src.cli probe --json
```

## Run a 24-Hour Stability Experiment

Every 10 seconds for 24 hours:

```bash
python -m src.cli run --targets targets.yaml --db data/probes.sqlite --interval 10 --duration 86400
```

Every 5 seconds:

```bash
python -m src.cli run --targets targets.yaml --db data/probes.sqlite --interval 5 --duration 86400
```

## Generate Reports

```bash
python -m src.cli report --db data/probes.sqlite
python -m src.cli report --db data/probes.sqlite --markdown reports/24h_network_latency_report.md
python -m src.cli export-parquet --db data/probes.sqlite --out data/probes.parquet
```

The report includes endpoint overview, error rate, p50/p95/p99 latency, jitter summary, and top latency spikes.

## Example Local Validation Result

Raw probe databases and Parquet files are ignored by Git because they are environment-specific time-series artifacts. A one-batch validation run from the local machine produced results shaped like this:

| target | status | observed result |
|:--|--:|:--|
| kraken_rest | 200 | HTTP response timing captured successfully |
| kraken_ws |  | WebSocket connection and first message timing captured successfully |
| cloudflare | 200 | Baseline HTTP timing captured successfully |
| binance_rest | 451 | Endpoint returned a region/policy response, still captured as HTTP timing data |
| binance_ws | 451 | WebSocket rejected by endpoint policy and stored as a probe error |

That behavior is intentional: policy responses, geofencing, timeouts, and handshake failures are part of real network-path observation and should be recorded rather than hidden.

## Launch the Dashboard

```bash
streamlit run src/dashboard/app.py -- --db data/probes.sqlite
```

Dashboard tabs:

- Endpoint Overview: probe count, error rate, p50, p95, p99, and mean latency.
- Latency Components: average DNS, TCP, TLS, HTTP, WebSocket, and RTT components.
- Time Series: latency over time with p99 spike rows.
- Region Comparison: compare local, AWS, GCP, or other configured regions.
- Outliers: top 100 latency spikes and associated component timings.

## Experiments

### 1. Endpoint Comparison

Compare Binance REST, Binance WebSocket, Kraken WebSocket, Kraken REST, and Cloudflare baseline. Rank endpoints by p99 latency and error rate.

### 2. 24-Hour Stability

Run every 5 or 10 seconds for 24 hours. Use the report and dashboard to see whether spikes cluster by time of day.

### 3. Local vs Cloud Region

Run the same target file from:

- Laptop in Los Angeles
- AWS us-east-1
- AWS us-west-2
- Optional GCP us-central1

Set the `region` field in `targets.yaml` for each environment before collecting data.

### 4. WebSocket Startup Latency

Measure total WebSocket startup latency from connection open to first market-data event. For exchanges that require explicit subscriptions, provide `websocket_subscribe` in `targets.yaml`.

## Data Schema

Each probe is stored as one row:

```python
ProbeResult(
    target_name: str,
    target_type: str,
    host: str,
    region: str,
    probe_ts_ns: int,
    dns_ms: float | None,
    tcp_connect_ms: float | None,
    tls_handshake_ms: float | None,
    http_ttfb_ms: float | None,
    http_total_ms: float | None,
    websocket_connect_ms: float | None,
    websocket_first_msg_ms: float | None,
    websocket_ack_ms: float | None,
    ping_rtt_ms: float | None,
    status_code: int | None,
    server_ts_ns: int | None,
    clock_drift_ms: float | None,
    error: str | None,
)
```

## Interpreting Results

Use `p50_ms` for the typical path, `p95_ms` for degraded but common tail behavior, and `p99_ms` for rare spikes. Compare component columns to identify whether a spike is likely DNS, connection setup, TLS, server response, WebSocket startup, or general path instability. The `clock_drift_ms` value is only a proxy based on coarse server timestamps and should be treated as directional evidence, not precise clock synchronization.

## Limitations

This tool does not measure true exchange internal matching-engine latency. It measures client-observed network and connection timing from the probe location. Clock drift and routing differences can affect measurements. The goal is to identify relative endpoint stability, tail-latency spikes, and network-path behavior.

ICMP ping usually requires elevated privileges, so this project uses a TCP-connect RTT approximation by default. That approximation is useful for relative comparisons but is not identical to raw ICMP RTT.

## Development

Run syntax checks and tests:

```bash
python -m compileall src tests
pytest
```
