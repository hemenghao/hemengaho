"""FastAPI application exposing orchestrator endpoints."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

try:  # pragma: no cover - optional dependency
    from fastapi import Depends, FastAPI, HTTPException
    from pydantic import BaseModel
except ModuleNotFoundError as exc:  # pragma: no cover - optional dependency
    raise RuntimeError(
        "FastAPI orchestrator requires the 'fastapi' and 'pydantic' packages. Install them to use this module."
    ) from exc

from .services.registry import RegistryState, bootstrap_registry, list_sources, toggle_source


class SourceToggleRequest(BaseModel):
    enabled: bool


def get_registry_state() -> RegistryState:
    return bootstrap_registry(default_config_path())


@lru_cache(maxsize=1)
def default_config_path() -> Path:
    return Path(__file__).resolve().parents[4] / "configs" / "sources.yml"


app = FastAPI(title="XOsint Orchestrator", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/sources")
async def get_sources(state: RegistryState = Depends(get_registry_state)) -> list[dict[str, object]]:
    return list_sources(state)


@app.post("/sources/{source_key}/toggle")
async def toggle_source_endpoint(
    source_key: str,
    request: SourceToggleRequest,
    state: RegistryState = Depends(get_registry_state),
) -> dict[str, object]:
    try:
        toggle_source(state, source_key, request.enabled)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"key": source_key, "enabled": request.enabled}
