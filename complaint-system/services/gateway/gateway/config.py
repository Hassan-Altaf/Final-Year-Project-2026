"""Gateway settings loader."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from cs_common.config import BaseServiceSettings, load_settings
from cs_common.constants import SERVICES

SERVICE_NAME = "gateway"
SERVICE_DIR = Path(__file__).resolve().parents[1]  # services/gateway/


@lru_cache
def get_settings() -> BaseServiceSettings:
    return load_settings(SERVICE_NAME, SERVICE_DIR, SERVICES[SERVICE_NAME].port)
