"""Command-line interface for network path latency analysis."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

import pandas as pd

from src.config import load_targets
from src.metrics.jitter import jitter_summary
from src.metrics.latency_stats import summarize_by_endpoint
from src.metrics.outlier_detection import top_spikes
from src.runner.async_runner import run_probe_batch
from src.runner.scheduler import run_for_duration
from src.storage.parquet_writer import append_parquet
from src.storage.sqlite_writer import SQLiteWriter, read_results


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "probe":
        command_probe(args)
    elif args.command == "run":
        command_run(args)
    elif args.command == "report":
        command_report(args)
    elif args.command == "export-parquet":
        command_export_parquet(args)
    else:
        parser.print_help()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="network-latency",
        description="Measure DNS, TCP, TLS, HTTP, and WebSocket latency components.",
    )
    subparsers = parser.add_subparsers(dest="command")

    probe = subparsers.add_parser("probe", help="Run one probe batch")
    _add_common_probe_args(probe)
    probe.add_argument("--json", action="store_true", help="Print raw JSON lines")

    run = subparsers.add_parser("run", help="Run repeated probe batches")
    _add_common_probe_args(run)
    run.add_argument("--interval", type=float, default=10.0, help="Seconds per batch")
    run.add_argument(
        "--duration",
        type=float,
        default=None,
        help="Total seconds to run. Omit for an open-ended run.",
    )

    report = subparsers.add_parser("report", help="Analyze stored probe results")
    report.add_argument("--db", default="data/probes.sqlite", help="SQLite DB path")
    report.add_argument("--markdown", help="Write a markdown report to this path")
    report.add_argument("--top", type=int, default=20, help="Spike rows to include")

    export = subparsers.add_parser("export-parquet", help="Export SQLite results")
    export.add_argument("--db", default="data/probes.sqlite", help="SQLite DB path")
    export.add_argument(
        "--out", default="data/probes.parquet", help="Output Parquet path"
    )

    return parser


def _add_common_probe_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--targets", default="targets.yaml", help="Target YAML path")
    parser.add_argument("--db", default="data/probes.sqlite", help="SQLite DB path")
    parser.add_argument("--parquet", help="Optional Parquet output path")
    parser.add_argument("--concurrency", type=int, default=10, help="Concurrent probes")


def command_probe(args: argparse.Namespace) -> None:
    targets = load_targets(args.targets)
    results = run_probe_batch(targets, concurrency=args.concurrency)
    _persist_results(results, args.db, args.parquet)
    if args.json:
        for result in results:
            print(json.dumps(result.to_dict(), default=str))
    else:
        _print_batch(results)


def command_run(args: argparse.Namespace) -> None:
    targets = load_targets(args.targets)
    writer = SQLiteWriter(args.db)

    def sink(results):
        writer.write_many(results)
        if args.parquet:
            append_parquet(results, args.parquet)
        _print_batch(results)

    batches = asyncio.run(
        run_for_duration(
            targets=targets,
            interval_s=args.interval,
            duration_s=args.duration,
            sink=sink,
            concurrency=args.concurrency,
        )
    )
    print(f"Completed {batches} probe batches")


def command_report(args: argparse.Namespace) -> None:
    df = read_results(args.db)
    report = build_markdown_report(df, top_n=args.top)
    if args.markdown:
        output = Path(args.markdown)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
        print(f"Wrote {output}")
    else:
        print(report)


def command_export_parquet(args: argparse.Namespace) -> None:
    df = read_results(args.db)
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output, index=False)
    print(f"Wrote {len(df)} rows to {output}")


def build_markdown_report(df: pd.DataFrame, top_n: int = 20) -> str:
    if df.empty:
        return "# Network Latency Report\n\nNo probe results found yet.\n"

    summary = summarize_by_endpoint(df)
    jitter = jitter_summary(df)
    spikes = top_spikes(df, limit=top_n)

    return "\n\n".join(
        [
            "# Network Latency Report",
            "## Endpoint Overview",
            _markdown_table(summary),
            "## Jitter",
            _markdown_table(jitter),
            f"## Top {top_n} Latency Spikes",
            _markdown_table(spikes),
        ]
    )


def _persist_results(results, db_path: str, parquet_path: str | None) -> None:
    SQLiteWriter(db_path).write_many(results)
    if parquet_path:
        append_parquet(results, parquet_path)


def _print_batch(results) -> None:
    rows = [
        {
            "target": result.target_name,
            "region": result.region,
            "dns_ms": result.dns_ms,
            "tcp_ms": result.tcp_connect_ms,
            "tls_ms": result.tls_handshake_ms,
            "http_total_ms": result.http_total_ms,
            "ws_first_msg_ms": result.websocket_first_msg_ms,
            "status": result.status_code,
            "error": result.error,
        }
        for result in results
    ]
    print(pd.DataFrame(rows).to_string(index=False))


def _markdown_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_No rows._"
    return df.to_markdown(index=False, floatfmt=".3f")


if __name__ == "__main__":
    main()

