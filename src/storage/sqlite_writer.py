"""SQLite persistence for probe results."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.models import ProbeResult


SCHEMA = """
CREATE TABLE IF NOT EXISTS probe_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_name TEXT NOT NULL,
    target_type TEXT NOT NULL,
    host TEXT NOT NULL,
    region TEXT NOT NULL,
    probe_ts_ns INTEGER NOT NULL,
    dns_ms REAL,
    tcp_connect_ms REAL,
    tls_handshake_ms REAL,
    http_ttfb_ms REAL,
    http_total_ms REAL,
    websocket_connect_ms REAL,
    websocket_first_msg_ms REAL,
    websocket_ack_ms REAL,
    ping_rtt_ms REAL,
    status_code INTEGER,
    server_ts_ns INTEGER,
    clock_drift_ms REAL,
    error TEXT
);
CREATE INDEX IF NOT EXISTS idx_probe_results_target_ts
ON probe_results(target_name, region, probe_ts_ns);
"""


class SQLiteWriter:
    """Append-only SQLite result writer."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def write_many(self, results: list[ProbeResult]) -> None:
        if not results:
            return
        rows = [result.to_dict() for result in results]
        columns = list(rows[0].keys())
        placeholders = ", ".join("?" for _ in columns)
        sql = (
            f"INSERT INTO probe_results ({', '.join(columns)}) "
            f"VALUES ({placeholders})"
        )
        with sqlite3.connect(self.path) as conn:
            conn.executemany(sql, [[row[col] for col in columns] for row in rows])

    def read_frame(self) -> pd.DataFrame:
        with sqlite3.connect(self.path) as conn:
            return pd.read_sql_query("SELECT * FROM probe_results", conn)

    def _init_schema(self) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.executescript(SCHEMA)


def read_results(path: str | Path) -> pd.DataFrame:
    """Read probe results from SQLite into a DataFrame."""

    return SQLiteWriter(path).read_frame()

