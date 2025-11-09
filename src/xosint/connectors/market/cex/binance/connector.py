"""Binance connector skeleton."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from xosint.connectors.base import BaseConnector, FetchContext, RawEvent, SourceMeta

from .client import BinanceClient
from .normalizers import build_price_event


class BinanceSpotConnector(BaseConnector):
    """Fetch Binance spot ticker snapshots."""

    def __init__(self, meta: SourceMeta | None = None, *, client: BinanceClient | None = None, symbols: Iterable[str] | None = None) -> None:
        super().__init__(meta)
        self._client = client or BinanceClient()
        self._symbols = tuple(symbols or ("BTCUSDT",))

    @classmethod
    def default_meta(cls) -> SourceMeta:
        return SourceMeta(
            path="spot",
            category=("market", "cex", "binance"),
            default_interval_seconds=2.0,
            description="Binance spot market ticker feed",
        )

    async def fetch(self, ctx: FetchContext) -> list[RawEvent]:
        events: list[RawEvent] = []
        for symbol in self._symbols:
            payload = await self._client.fetch_price(symbol)
            event = build_price_event(self.meta.dotted(), datetime.now(timezone.utc), payload)
            events.append(event)
        return events


__all__ = ["BinanceSpotConnector"]
