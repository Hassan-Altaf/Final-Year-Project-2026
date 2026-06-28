"""Domain exception hierarchy and FastAPI exception handlers.

Services raise the semantic ``AppError`` subclasses; the registered handlers
translate any exception — domain, validation, HTTP or unexpected — into the
standard error envelope, attaching the request id and logging server faults.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .logging import request_id_var
from .responses import error_payload

logger = logging.getLogger("cs.errors")


class AppError(Exception):
    """Base application error. Subclasses set status_code and code."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(
        self,
        message: str | None = None,
        *,
        details: object | None = None,
        code: str | None = None,
        status_code: int | None = None,
    ) -> None:
        self.message = message or self.__class__.__doc__ or "Error"
        self.details = details
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.message)


class NotFoundError(AppError):
    """The requested resource was not found."""

    status_code = 404
    code = "not_found"


class UnauthorizedError(AppError):
    """Authentication is required or has failed."""

    status_code = 401
    code = "unauthorized"


class ForbiddenError(AppError):
    """The caller is not allowed to perform this action."""

    status_code = 403
    code = "forbidden"


class ConflictError(AppError):
    """The request conflicts with the current state of the resource."""

    status_code = 409
    code = "conflict"


class ValidationAppError(AppError):
    """The request payload failed domain validation."""

    status_code = 422
    code = "validation_error"


class ServiceUnavailableError(AppError):
    """A required downstream dependency is unavailable."""

    status_code = 503
    code = "service_unavailable"


def register_exception_handlers(app: FastAPI) -> None:
    """Attach the standard exception handlers to a FastAPI app."""

    @app.exception_handler(AppError)
    async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("app_error", extra={"code": exc.code, "detail": exc.message})
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc.code, exc.message, exc.details, request_id_var.get()),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_payload(
                "validation_error",
                "Request validation failed",
                jsonable_encoder(exc.errors()),
                request_id_var.get(),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload("http_error", str(exc.detail), None, request_id_var.get()),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception")
        return JSONResponse(
            status_code=500,
            content=error_payload(
                "internal_error",
                "An unexpected error occurred.",
                None,
                request_id_var.get(),
            ),
        )
