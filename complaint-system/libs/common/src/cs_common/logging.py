"""Structured logging configuration shared by every service.

Emits one JSON object per log line (machine-parseable, includes the per-request
correlation id) or a human-friendly plain format in dev. The current request id
is carried in a :class:`~contextvars.ContextVar` so it is available to any log
call within the request, without threading it through call signatures.
"""

from __future__ import annotations

import contextvars
import json
import logging
import sys

# Correlation id for the in-flight request; set by RequestContextMiddleware.
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)

# Mutable holder so the formatter can stamp the service name without a global.
_service_name: dict[str, str] = {"value": "service"}

# Standard LogRecord attributes; anything else passed via ``extra=`` is surfaced.
_RESERVED = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
    "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
    "created", "msecs", "relativeCreated", "thread", "threadName",
    "processName", "process", "taskName", "message", "asctime",
}


class JsonFormatter(logging.Formatter):
    """Render log records as compact single-line JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "service": _service_name["value"],
            "request_id": request_id_var.get(),
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(service_name: str, level: str = "INFO", json_logs: bool = True) -> None:
    """Configure the root logger. Idempotent — safe to call on each app build."""
    _service_name["value"] = service_name
    handler = logging.StreamHandler(sys.stdout)
    if json_logs:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)-7s [%(name)s] %(message)s",
                datefmt="%H:%M:%S",
            )
        )

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())

    # We emit our own access logs via middleware; silence Uvicorn's duplicate.
    access = logging.getLogger("uvicorn.access")
    access.handlers.clear()
    access.propagate = False

    error = logging.getLogger("uvicorn.error")
    error.handlers.clear()
    error.propagate = True
