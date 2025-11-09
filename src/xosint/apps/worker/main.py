"""Minimal worker loop to execute enabled connectors."""
from __future__ import annotations

import asyncio
from datetime import datetime

from xosint.config_loader import load_yaml_config
from xosint.connectors.registry import ConnectorRegistry, load_from_config
from xosint.connectors.base import FetchContext


async def run_once(registry: ConnectorRegistry) -> dict[str, int]:
    results: dict[str, int] = {}
    for record in registry.iter_enabled():
        connector = record.instantiate()
        events = await connector.fetch(FetchContext())
        results[record.key] = len(events)
    return results


async def main() -> None:
    config = load_yaml_config("configs/sources.yml")
    registry = load_from_config(config)
    enabled = list(registry.iter_enabled())
    if not enabled:
        print("no connectors enabled")
        return
    print(f"running {len(enabled)} connectors at {datetime.now()}")
    counts = await run_once(registry)
    for key, count in counts.items():
        print(f"{key}: produced {count} events")


if __name__ == "__main__":
    asyncio.run(main())
