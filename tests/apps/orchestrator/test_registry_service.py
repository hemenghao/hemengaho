from pathlib import Path

import pytest

from xosint.apps.orchestrator.services.registry import bootstrap_registry, list_sources, toggle_source


@pytest.fixture(scope="module")
def config_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    config_dir = tmp_path_factory.mktemp("config")
    config_path = config_dir / "sources.yml"
    config_path.write_text(
        """
{
  "sources": {
    "market.cex.binance.spot": {"enabled": true}
  }
}
""",
        encoding="utf-8",
    )
    return config_path


def test_bootstrap_and_toggle(config_file: Path) -> None:
    state = bootstrap_registry(config_file)
    sources = list_sources(state)
    binance_entry = next(item for item in sources if item["key"] == "market.cex.binance.spot")
    assert binance_entry["enabled"] is True

    toggle_source(state, "market.cex.binance.spot", False)
    sources = list_sources(state)
    binance_entry = next(item for item in sources if item["key"] == "market.cex.binance.spot")
    assert binance_entry["enabled"] is False
