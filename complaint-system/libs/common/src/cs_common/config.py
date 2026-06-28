"""Typed configuration shared by every microservice.

Configuration is loaded from environment variables, layered over two optional
``.env`` files: the repo-root ``.env`` (shared secrets such as the database and
Redis connection, JWT secret and external API keys) and an optional
per-service ``.env`` that overrides it. Service-specific settings classes can
subclass :class:`BaseServiceSettings` in later phases to add their own fields.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TypeVar

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


def find_repo_root(start: Path) -> Path:
    """Walk upward from ``start`` until the monorepo root is found.

    The root is identified by containing both ``libs/`` and ``services/``.
    Falls back to ``start`` if no marker is found (e.g. installed package).
    """
    start = start.resolve()
    for candidate in (start, *start.parents):
        if (candidate / "libs").is_dir() and (candidate / "services").is_dir():
            return candidate
    return start


class BaseServiceSettings(BaseSettings):
    """Base settings every service shares. Field names map to UPPER_SNAKE env vars."""

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- runtime / observability ---
    environment: str = "development"
    log_level: str = "INFO"
    log_json: bool = True

    # --- service identity (set by load_settings, not normally via env) ---
    service_name: str = "service"
    host: str = "0.0.0.0"
    port: int = 8000

    # --- PostgreSQL ---
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "complaint_system"
    postgres_user: str = "cs_app"
    postgres_password: str = "cs_app_password"

    # --- Redis ---
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""

    # --- Security ---
    jwt_secret: str = "dev-insecure-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 8
    jwt_refresh_expiry_days: int = 7
    # Shared secret for trusted service-to-service calls (X-Internal-Key header).
    internal_api_key: str = "dev-internal-key-change-me"

    # --- Rate limiting (in-memory, per client IP) ---
    rate_limit_max: int = 240
    rate_limit_window_seconds: int = 60
    login_rate_limit_max: int = 10
    login_rate_limit_window_seconds: int = 60

    # --- CORS ---
    cors_origins: str = "http://localhost:5173"

    # --- External services (filled in later phases) ---
    groq_api_key: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    sendgrid_api_key: str = ""
    sendgrid_from_email: str = ""
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def postgres_dsn(self) -> str:
        """Plain DSN for asyncpg (no SQLAlchemy driver suffix)."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_dsn(self) -> str:
        """Async SQLAlchemy DSN (used once ORM models are introduced)."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def redis_url(self) -> str:
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


SettingsT = TypeVar("SettingsT", bound=BaseServiceSettings)


def load_settings(
    service_name: str,
    service_dir: Path,
    default_port: int,
    settings_cls: type[SettingsT] = BaseServiceSettings,  # type: ignore[assignment]
) -> SettingsT:
    """Build a settings object for a service.

    Loads ``<repo-root>/.env`` first, then ``<service_dir>/.env`` (which takes
    precedence). ``service_name`` is fixed; ``port`` honours an optional ``PORT``
    environment variable, otherwise the registry default. Pass ``settings_cls`` to
    use a service-specific settings subclass with extra fields.
    """
    root = find_repo_root(service_dir)
    env_files = [p for p in (root / ".env", service_dir / ".env") if p.exists()]
    port = int(os.environ.get("PORT", default_port))
    return settings_cls(
        _env_file=[str(p) for p in env_files] or None,  # type: ignore[call-arg]
        service_name=service_name,
        port=port,
    )
