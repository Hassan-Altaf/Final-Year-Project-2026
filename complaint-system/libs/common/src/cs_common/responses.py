"""Standardized API response envelopes.

Every endpoint returns a consistent shape so the frontend's typed API client can
handle success and failure uniformly:

    success:  {"success": true,  "data": <payload>}
    error:    {"success": false, "error": {"code", "message", "details"}, "request_id"}
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorBody
    request_id: str | None = None


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T


def success(data: Any) -> dict[str, Any]:
    """Build a success envelope."""
    return {"success": True, "data": data}


def error_payload(
    code: str,
    message: str,
    details: Any | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    """Build an error envelope (used by the exception handlers)."""
    return {
        "success": False,
        "error": {"code": code, "message": message, "details": details},
        "request_id": request_id,
    }
