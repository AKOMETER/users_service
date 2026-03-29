"""
api/errors.py — Structured application errors + FastAPI exception handlers.
"""

from __future__ import annotations

import sys

if sys.version_info >= (3, 11):
    from enum import StrEnum
else:
    from enum import Enum

    class StrEnum(str, Enum):
        """Backport of StrEnum for Python < 3.11."""
        pass

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


# ---------------------------------------------------------------------------
# Error catalogue
# ---------------------------------------------------------------------------


class ErrorCode(StrEnum):
    USER_NOT_FOUND = "USER_NOT_FOUND"
    INVALID_INPUT = "INVALID_INPUT"
    INTERNAL_KEY_ERROR = "INTERNAL_KEY_ERROR"
    UNEXPECTED = "UNEXPECTED"


# ---------------------------------------------------------------------------
# Exception
# ---------------------------------------------------------------------------


class AppError(Exception):
    """
    Domain-level error that carries enough context to produce a consistent
    JSON error envelope without leaking internal details.
    """

    def __init__(
        self,
        *,
        code: ErrorCode,
        message: str,
        trace_id: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.trace_id = trace_id
        self.status_code = status_code

    def to_dict(self) -> dict:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
            },
            "trace_id": self.trace_id,
        }


# ---------------------------------------------------------------------------
# FastAPI exception handlers — register with register_handlers(app)
# ---------------------------------------------------------------------------


def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())


def _unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
    import uuid

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": ErrorCode.UNEXPECTED,
                "message": "An unexpected error occurred.",
            },
            "trace_id": str(uuid.uuid4()),
        },
    )


def register_handlers(app: FastAPI) -> None:
    """Call once at app startup."""
    app.add_exception_handler(AppError, _app_error_handler)          # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unhandled_error_handler)   # type: ignore[arg-type]
