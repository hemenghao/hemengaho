"""Helpers for normalizing Binance payloads."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from xosint.connectors.base import RawEvent


def build_price_event(source: str, occurred_at: datetime, payload: Mapping[str, Any]) -> RawEvent:
    return RawEvent(
        source=source,
        occurred_at=occurred_at,
        payload=dict(payload),
        kind="price",
        id=f"{source}:{payload.get('symbol', 'unknown')}:{occurred_at.isoformat()}",
    )


__all__ = ["build_price_event"]
