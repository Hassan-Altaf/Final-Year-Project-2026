"""FastAPI dependencies: DB session + RBAC from gateway-forwarded identity."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.identity import allow_internal_or_identity, get_identity, require_internal, require_roles

from ..config import get_settings
from .db import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# Knowledge-base management is admin-only (FR-29).
require_admin = require_roles("ADMIN")
require_authenticated = get_identity

# Retrieval allows authenticated users OR trusted internal services (the
# conversation-service drives the public citizen flow via X-Internal-Key).
get_caller = allow_internal_or_identity(get_settings().internal_api_key)

# Trusted internal-only callers (e.g. complaint-service's admin overview aggregator).
require_internal_caller = require_internal(get_settings().internal_api_key)
