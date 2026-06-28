"""Complaint Service settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from cs_common.config import BaseServiceSettings, find_repo_root, load_settings
from cs_common.constants import SERVICES

SERVICE_NAME = "complaint-service"
SERVICE_DIR = Path(__file__).resolve().parents[1]


class ComplaintSettings(BaseServiceSettings):
    # Where generated official PDFs are stored (empty → <repo>/data/complaints).
    complaint_data_dir: str = ""

    @property
    def pdf_dir(self) -> Path:
        if self.complaint_data_dir:
            return Path(self.complaint_data_dir)
        return find_repo_root(SERVICE_DIR) / "data" / "complaints"


@lru_cache
def get_settings() -> ComplaintSettings:
    return load_settings(SERVICE_NAME, SERVICE_DIR, SERVICES[SERVICE_NAME].port, ComplaintSettings)
