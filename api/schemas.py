"""
api/schemas.py — Pydantic v2 request/response models.
"""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class UserResponse(BaseModel):
    """Serialised user returned by GET /users/{user_id}."""

    id: int = Field(..., gt=0, description="Primary key")
    username: str = Field(..., min_length=1, max_length=64)
    email: EmailStr
    is_active: bool
    role: str = Field(..., description="e.g. admin | editor | viewer")
    trace_id: str = Field(..., description="Echoed back for client-side correlation")

    model_config = {"json_schema_extra": {"example": {
        "id": 1,
        "username": "alice",
        "email": "alice@example.com",
        "is_active": True,
        "role": "admin",
        "trace_id": "550e8400-e29b-41d4-a716-446655440000",
    }}}
