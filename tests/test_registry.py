from xosint.connectors.base import SourceMeta, BaseConnector, FetchContext, RawEvent
from xosint.connectors.registry import ConnectorRegistry


class DummyConnector(BaseConnector):
    @classmethod
    def default_meta(cls) -> SourceMeta:
        return SourceMeta(path="dummy", category=("tests",))

    async def fetch(self, ctx: FetchContext) -> list[RawEvent]:
        return []


def test_registry_enable_disable():
    registry = ConnectorRegistry()
    registry.register("tests.dummy", DummyConnector)

    assert not registry.configured()["tests.dummy"].enabled

    registry.enable("tests.dummy")
    assert registry.configured()["tests.dummy"].enabled

    registry.disable("tests.dummy")
    assert not registry.configured()["tests.dummy"].enabled
