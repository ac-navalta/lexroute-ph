"""Load YAML configs and environment variables."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


def load_config(path: str | Path) -> dict[str, Any]:
    load_dotenv()
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
