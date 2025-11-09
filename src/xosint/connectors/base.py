"""Connector base classes and event schemas."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping, MutableMapping, Tuple


@dataclass(slots=True, frozen=True)
class SourceMeta:
    """Metadata that uniquely identifies and configures a connector."""

    path: str
    category: Tuple[str, ...] = ()
    default_interval_seconds: float = 60.0
    description: str | None = None

    def dotted(self) -> str:
        return ".".join(self.category + (self.path,)) if self.category else self.path


@dataclass(slots=True)
class FetchContext:
    """Runtime context for a connector fetch execution."""

    since: datetime | None = None
    until: datetime | None = None
    retry_count: int = 0
    metadata: MutableMapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RawEvent:
    """Uniform raw event structure produced by connectors."""

    source: str
    occurred_at: datetime
    payload: Mapping[str, Any]
    kind: str = "generic"
    id: str | None = None


class BaseConnector(ABC):
    """Abstract connector interface."""

    meta: SourceMeta

    def __init__(self, meta: SourceMeta | None = None) -> None:
        self.meta = meta or self.default_meta()

    @classmethod
    def default_meta(cls) -> SourceMeta:
        raise NotImplementedError("Connector must provide a SourceMeta via meta or override default_meta().")

    @abstractmethod
    async def fetch(self, ctx: FetchContext) -> list[RawEvent]:
        """Collect raw events."""

    async def checkpoint(self, ctx: FetchContext, events: list[RawEvent]) -> None:
        """Persist incremental state (optional)."""

    async def healthcheck(self) -> bool:
        """Return True if the connector is healthy."""

        return True
