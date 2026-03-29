"""
api/users.py — Feature-scoped handler for /users/{user_id}

Structure:
    api/
    ├── users.py          ← this file
    ├── dependencies.py   ← shared DI (db session, trace_id)
    ├── errors.py         ← AppError + handlers
    └── schemas.py        ← Pydantic models
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse

from api.dependencies import get_db_session, DBSession
from api.errors import AppError, ErrorCode
from api.schemas import UserResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"])


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch a single user by ID",
    responses={
        200: {"description": "User found"},
        404: {"description": "User not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def get_user(
    user_id: int,
    db: Annotated[DBSession, Depends(get_db_session)],
    x_trace_id: Annotated[str | None, Header()] = None,
) -> UserResponse:
    """
    Retrieve a user by their numeric ID.

    - **user_id**: positive integer primary key
    - **X-Trace-Id**: optional caller-supplied trace token;
      a UUID is generated when absent
    """
    trace_id: str = x_trace_id or str(uuid.uuid4())
    log = logger.bind(trace_id=trace_id, user_id=user_id) if hasattr(logger, "bind") else logger

    log.info("Fetching user", extra={"trace_id": trace_id, "user_id": user_id})

    try:
        raw = await db.fetch_user(user_id)

    except KeyError as exc:
        # e.g. an internal registry / config lookup failed
        log.error(
            "KeyError while fetching user",
            exc_info=True,
            extra={"trace_id": trace_id, "user_id": user_id},
        )
        raise AppError(
            code=ErrorCode.INTERNAL_KEY_ERROR,
            message="A configuration key is missing; check service setup.",
            trace_id=trace_id,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ) from exc

    except ValueError as exc:
        # e.g. user_id failed a downstream validation rule
        log.error(
            "ValueError while fetching user",
            exc_info=True,
            extra={"trace_id": trace_id, "user_id": user_id},
        )
        raise AppError(
            code=ErrorCode.INVALID_INPUT,
            message=str(exc),
            trace_id=trace_id,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        ) from exc

    # Early return — user not found
    if raw is None:
        log.warning(
            "User not found",
            extra={"trace_id": trace_id, "user_id": user_id},
        )
        raise AppError(
            code=ErrorCode.USER_NOT_FOUND,
            message=f"User {user_id} does not exist.",
            trace_id=trace_id,
            status_code=status.HTTP_404_NOT_FOUND,
        )

    log.info("User fetched successfully", extra={"trace_id": trace_id, "user_id": user_id})
    return UserResponse(**raw, trace_id=trace_id)
