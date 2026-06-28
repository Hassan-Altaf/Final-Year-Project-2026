"""Notification Service settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from cs_common.config import BaseServiceSettings, load_settings
from cs_common.constants import SERVICES

SERVICE_NAME = "notification-service"
SERVICE_DIR = Path(__file__).resolve().parents[1]


class NotificationSettings(BaseServiceSettings):
    # SLA escalation scheduler (FR-26). Short interval for the demo (override via env).
    notify_poll_interval_seconds: int = 60
    notify_scheduler_enabled: bool = True
    # Redis event consumer (the direct /internal/notify call is the broker-optional path).
    notify_consumer_enabled: bool = True
    # Send retries (exponential backoff) before marking a notification 'failed'.
    notify_max_attempts: int = 3

    @property
    def sms_enabled(self) -> bool:
        return bool(self.twilio_account_sid and self.twilio_auth_token and self.twilio_from_number)

    @property
    def email_enabled(self) -> bool:
        return bool(self.sendgrid_api_key and self.sendgrid_from_email)


@lru_cache
def get_settings() -> NotificationSettings:
    return load_settings(SERVICE_NAME, SERVICE_DIR, SERVICES[SERVICE_NAME].port, NotificationSettings)
