"""Pipeline stage protocol definitions."""
from __future__ import annotations

from typing import Protocol

from xosint.connectors.base import RawEvent


class Stage(Protocol):
    async def __call__(self, event: RawEvent) -> RawEvent:
        """Process a single event and return a possibly modified copy."""


async def identity(event: RawEvent) -> RawEvent:
    return event
