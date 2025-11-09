"""Binance connectors."""
from ....registry import register_connector
from .connector import BinanceSpotConnector

register_connector(
    "market.cex.binance.spot",
    BinanceSpotConnector,
    meta=BinanceSpotConnector.default_meta(),
    enabled=False,
)

__all__ = ["BinanceSpotConnector"]
