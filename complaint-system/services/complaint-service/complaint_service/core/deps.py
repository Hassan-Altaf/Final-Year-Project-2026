"""FastAPI dependencies: DB session + RBAC.

- POST /complaints is internal-only (conversation-service via X-Internal-Key).
- GET {id} / PATCH {id}/status require an authenticated officer (same org) or admin,
  resolved from the gateway-forwarded identity headers.
- {id}/track and {id}/pdf are public (no dependency).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.identity import get_identity, require_internal

from ..config import get_settings
from .db import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

# Internal-only creation (trusted service-to-service).
require_internal_caller = require_internal(get_settings().internal_api_key)

# Authenticated staff (officer/admin); org scoping is enforced per-record in handlers.
require_staff = get_identity
