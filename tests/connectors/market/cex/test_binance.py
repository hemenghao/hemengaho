import asyncio

from xosint.connectors.base import FetchContext
from xosint.connectors.market.cex.binance.connector import BinanceSpotConnector


class StubClient:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def fetch_price(self, symbol: str):  # pragma: no cover - signature match
        self.calls.append(symbol)
        return {"symbol": symbol, "price": "12345"}


def test_binance_connector_fetch():
    stub = StubClient()
    connector = BinanceSpotConnector(client=stub, symbols=["BTCUSDT", "ETHUSDT"])

    events = asyncio.run(connector.fetch(FetchContext()))

    assert [event.payload["symbol"] for event in events] == ["BTCUSDT", "ETHUSDT"]
    assert stub.calls == ["BTCUSDT", "ETHUSDT"]
    assert all(event.kind == "price" for event in events)
