"""Runtime registry service for the orchestrator."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ....config_loader import load_yaml_config
from ....connectors import GLOBAL_REGISTRY, ConnectorRegistry
from ....connectors.registry import load_from_config


@dataclass(slots=True)
class RegistryState:
    registry: ConnectorRegistry
    config_path: Path


def bootstrap_registry(config_path: str | Path) -> RegistryState:
    path = Path(config_path)
    config = load_yaml_config(path)
    registry = load_from_config(config)
    return RegistryState(registry=registry, config_path=path)


def toggle_source(state: RegistryState, key: str, enabled: bool) -> None:
    if enabled:
        state.registry.enable(key)
    else:
        state.registry.disable(key)


def list_sources(state: RegistryState) -> list[dict[str, Any]]:
    sources = []
    configured = state.registry.configured()
    for key, record in configured.items():
        sources.append(
            {
                "key": key,
                "enabled": record.enabled,
                "interval": record.meta.default_interval_seconds,
                "description": record.meta.description,
            }
        )
    # Append any global connectors not yet configured
    for key, record in GLOBAL_REGISTRY.configured().items():
        if key not in configured:
            sources.append(
                {
                    "key": key,
                    "enabled": False,
                    "interval": record.meta.default_interval_seconds,
                    "description": record.meta.description,
                    "registered_only": True,
                }
            )
    sources.sort(key=lambda item: item["key"])
    return sources
