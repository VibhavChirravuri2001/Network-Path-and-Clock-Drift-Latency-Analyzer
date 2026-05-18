"""Parquet export for probe results."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.models import ProbeResult


def append_parquet(results: list[ProbeResult], path: str | Path) -> None:
    """Append probe results to a Parquet file using pandas."""

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    incoming = pd.DataFrame([result.to_dict() for result in results])
    if output.exists():
        existing = pd.read_parquet(output)
        incoming = pd.concat([existing, incoming], ignore_index=True)
    incoming.to_parquet(output, index=False)

