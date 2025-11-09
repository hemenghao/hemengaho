"""Connector registration utilities."""
from __future__ import annotations

import importlib
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Dict, MutableMapping, Type

from .base import BaseConnector, SourceMeta


@dataclass(slots=True)
class ConnectorRecord:
    key: str
    connector_cls: Type[BaseConnector]
    meta: SourceMeta
    enabled: bool = False
    options: Dict[str, Any] = field(default_factory=dict)

    def instantiate(
        self,
        override_meta: SourceMeta | None = None,
        *,
        options: MutableMapping[str, Any] | None = None,
    ) -> BaseConnector:
        init_kwargs: dict[str, Any] = dict(self.options)
        if options:
            init_kwargs.update(options)
        return self.connector_cls(override_meta or self.meta, **init_kwargs)


class ConnectorRegistry:
    """Runtime registry for connector implementations."""

    def __init__(self) -> None:
        self._records: Dict[str, ConnectorRecord] = {}

    def register(
        self,
        key: str,
        connector_cls: Type[BaseConnector],
        *,
        meta: SourceMeta | None = None,
        enabled: bool = False,
        options: MutableMapping[str, Any] | None = None,
    ) -> None:
        if key in self._records:
            raise ValueError(f"connector '{key}' already registered")
        default_meta = meta or connector_cls.default_meta()
        self._records[key] = ConnectorRecord(
            key=key,
            connector_cls=connector_cls,
            meta=default_meta,
            enabled=enabled,
            options=dict(options or {}),
        )

    def enable(self, key: str) -> None:
        self._get_record(key).enabled = True

    def disable(self, key: str) -> None:
        self._get_record(key).enabled = False

    def get(self, key: str) -> BaseConnector:
        record = self._get_record(key)
        return record.instantiate()

    def configured(self) -> dict[str, ConnectorRecord]:
        return dict(self._records)

    def iter_enabled(self) -> Iterable[ConnectorRecord]:
        return (record for record in self._records.values() if record.enabled)

    def _get_record(self, key: str) -> ConnectorRecord:
        try:
            return self._records[key]
        except KeyError as exc:
            raise KeyError(f"connector '{key}' not found") from exc


GLOBAL_REGISTRY = ConnectorRegistry()


def register_connector(
    key: str,
    connector_cls: Type[BaseConnector],
    *,
    meta: SourceMeta | None = None,
    enabled: bool = False,
    options: MutableMapping[str, Any] | None = None,
) -> None:
    """Register a connector globally."""

    GLOBAL_REGISTRY.register(key, connector_cls, meta=meta, enabled=enabled, options=options)


def _module_name_from_key(key: str) -> str:
    parts = key.split(".")[:-1]  # drop terminal connector variant
    return ".".join(["xosint", "connectors", *parts])


def load_from_config(config: MutableMapping[str, Any]) -> ConnectorRegistry:
    """Create a registry instance using a configuration mapping."""

    registry = ConnectorRegistry()
    sources_cfg: MutableMapping[str, Any] = config.get("sources", {})  # type: ignore[assignment]
    for key, options in sources_cfg.items():
        importlib.import_module(_module_name_from_key(key))
        global_configured = GLOBAL_REGISTRY.configured()
        try:
            record = global_configured[key]
        except KeyError as exc:
            raise KeyError(f"connector '{key}' referenced in configuration but not registered") from exc
        enabled_flag = bool(options.get("enabled", False)) if isinstance(options, dict) else False
        connector_options = dict(options) if isinstance(options, dict) else {}
        connector_options.pop("enabled", None)
        registry.register(
            key,
            record.connector_cls,
            meta=record.meta,
            enabled=enabled_flag,
            options=connector_options,
        )
    enabled_sources = config.get("enabled", [])
    for key in enabled_sources:
        if key in registry.configured():
            registry.enable(key)
    return registry
