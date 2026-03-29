"""
api/dependencies.py — Shared FastAPI dependency providers.
"""

from __future__ import annotations

import contextlib
from typing import AsyncIterator, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# DB protocol — any object satisfying this can be injected (real or mock)
# ---------------------------------------------------------------------------


@runtime_checkable
class DBSession(Protocol):
    """Minimal async DB interface expected by route handlers."""

    async def fetch_user(self, user_id: int) -> dict | None:
        """Return a user dict or None when not found."""
        ...

    async def close(self) -> None:
        """Release the connection back to the pool."""
        ...


# ---------------------------------------------------------------------------
# Production implementation (swap out for SQLAlchemy / asyncpg / etc.)
# ---------------------------------------------------------------------------


class FakeDB:
    """
    Stand-in implementation used when no real DB is wired up.
    Replace with an AsyncSession / asyncpg connection in production.
    """

    _STORE: dict[int, dict] = {
        1: {
            "id": 1,
            "username": "alice",
            "email": "alice@example.com",
            "is_active": True,
            "role": "admin",
        },
        2: {
            "id": 2,
            "username": "bob",
            "email": "bob@example.com",
            "is_active": True,
            "role": "viewer",
        },
    }

    async def fetch_user(self, user_id: int) -> dict | None:
        return self._STORE.get(user_id)

    async def close(self) -> None:
        pass  # no-op for in-memory store


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------


async def get_db_session() -> AsyncIterator[DBSession]:
    """
    Yield a DB session and guarantee cleanup.

    In production, replace FakeDB() with e.g.:
        async with AsyncSessionLocal() as session:
            yield session
    """
    db = FakeDB()
    try:
        yield db
    finally:
        await db.close()
