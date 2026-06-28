"""cs_common — shared library for the Complaint Management System microservices."""

from __future__ import annotations

from .app import create_app
from .config import BaseServiceSettings, find_repo_root, load_settings
from .errors import (
    AppError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
    ValidationAppError,
)
from .events import publish_event
from .identity import (
    Identity,
    allow_internal_or_identity,
    ensure_org_access,
    get_identity,
    require_internal,
    require_roles,
)
from .ratelimit import RateLimiter, RateLimitMiddleware
from .responses import error_payload, success
from .security import TokenError, create_token, decode_token
from .sla import (
    PRIORITIES,
    SLA_MATRIX,
    field_signal_bump,
    final_priority,
    normalize_priority,
    raise_priority,
    sla_deadlines,
    sla_hours,
)
from .version import __version__

__all__ = [
    "__version__",
    "create_app",
    "BaseServiceSettings",
    "load_settings",
    "find_repo_root",
    "AppError",
    "NotFoundError",
    "UnauthorizedError",
    "ForbiddenError",
    "ConflictError",
    "ValidationAppError",
    "ServiceUnavailableError",
    "success",
    "error_payload",
    "create_token",
    "decode_token",
    "TokenError",
    "publish_event",
    "RateLimiter",
    "RateLimitMiddleware",
    "Identity",
    "get_identity",
    "require_roles",
    "ensure_org_access",
    "allow_internal_or_identity",
    "require_internal",
    "PRIORITIES",
    "SLA_MATRIX",
    "normalize_priority",
    "raise_priority",
    "sla_hours",
    "sla_deadlines",
    "field_signal_bump",
    "final_priority",
]
