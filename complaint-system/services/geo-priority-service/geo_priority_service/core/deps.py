"""FastAPI dependencies: DB session + RBAC.

- /check-duplicate and /detect-cluster are internal-only (X-Internal-Key), called
  directly by conversation-service and complaint-service.
- /clusters (list) and /clusters/{id}/resolve require authenticated staff; org
  scoping is enforced per-record in the handlers (officers limited to their org).
- /reverse-geocode is public (no dependency).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.identity import get_identity, require_internal

from ..config import get_settings
from .db import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

require_internal_caller = require_internal(get_settings().internal_api_key)
require_staff = get_identity
