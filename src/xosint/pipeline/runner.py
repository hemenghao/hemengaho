"""Simple pipeline runner."""
from __future__ import annotations

from collections.abc import Iterable

from xosint.connectors.base import RawEvent
from .stages.base import Stage, identity


class PipelineRunner:
    def __init__(self, stages: Iterable[Stage] | None = None) -> None:
        self._stages = tuple(stages or (identity,))

    async def run(self, events: Iterable[RawEvent]) -> list[RawEvent]:
        processed: list[RawEvent] = []
        for event in events:
            current = event
            for stage in self._stages:
                current = await stage(current)
            processed.append(current)
        return processed
