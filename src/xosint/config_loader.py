"""Configuration utilities for loading YAML (or JSON) files."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, MutableMapping

try:  # pragma: no cover - optional dependency
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    yaml = None


def load_yaml_config(path: str | Path) -> MutableMapping[str, Any]:
    config_path = Path(path)
    text = config_path.read_text(encoding="utf-8")
    data: MutableMapping[str, Any]
    if yaml is not None:
        parsed = yaml.safe_load(text) or {}
        if not isinstance(parsed, dict):
            raise ValueError(f"configuration at {path} must evaluate to a mapping")
        data = parsed
    else:
        parsed = json.loads(text or "{}")
        if not isinstance(parsed, dict):
            raise ValueError(f"configuration at {path} must evaluate to a mapping")
        data = parsed
    return data
