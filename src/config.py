"""Configuration loading for target endpoint lists."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from src.models import TargetConfig


def load_targets(path: str | Path) -> list[TargetConfig]:
    """Load target definitions from a YAML file."""

    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}

    targets: list[TargetConfig] = []
    for item in raw.get("targets", []):
        normalized = _normalize_target(item)
        targets.append(TargetConfig(**normalized))
    if not targets:
        raise ValueError(f"No targets found in {config_path}")
    return targets


def _normalize_target(item: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise TypeError("Each target entry must be a mapping")

    required = {"name", "type", "url"}
    missing = required.difference(item)
    if missing:
        raise ValueError(f"Target is missing required keys: {sorted(missing)}")

    target_type = str(item["type"]).lower()
    if target_type not in {"http", "websocket"}:
        raise ValueError(f"Unsupported target type: {item['type']}")

    return {
        "name": str(item["name"]),
        "type": target_type,
        "url": str(item["url"]),
        "region": str(item.get("region", "local")),
        "method": str(item.get("method", "GET")).upper(),
        "timeout_s": float(item.get("timeout_s", 10.0)),
        "websocket_subscribe": item.get("websocket_subscribe"),
        "websocket_ack_timeout_s": float(item.get("websocket_ack_timeout_s", 3.0)),
        "websocket_first_message_timeout_s": float(
            item.get("websocket_first_message_timeout_s", 8.0)
        ),
    }

