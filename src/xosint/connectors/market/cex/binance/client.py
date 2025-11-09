"""Placeholder Binance HTTP client."""
from __future__ import annotations

import asyncio
from typing import Any, Mapping


class BinanceClient:
    """Minimal async client wrapper to highlight dependency seams."""

    async def fetch_price(self, symbol: str) -> Mapping[str, Any]:
        await asyncio.sleep(0)
        return {"symbol": symbol, "price": "0"}
