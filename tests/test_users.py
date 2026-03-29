"""
tests/test_users.py — Pytest suite for GET /users/{user_id}.

Run:
    pytest tests/ -v --cov=api --cov-report=term-missing
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.dependencies import DBSession
from api.errors import ErrorCode
from main import create_app

# ---------------------------------------------------------------------------
# Mock DB implementations
# ---------------------------------------------------------------------------


class HappyDB:
    """Returns a valid user dict."""

    async def fetch_user(self, user_id: int) -> dict | None:
        return {
            "id": user_id,
            "username": "alice",
            "email": "alice@example.com",
            "is_active": True,
            "role": "admin",
        }

    async def close(self) -> None:
        pass


class MissingDB:
    """Always returns None (user not found)."""

    async def fetch_user(self, user_id: int) -> dict | None:
        return None

    async def close(self) -> None:
        pass


class KeyErrorDB:
    """Simulates a missing config / registry key."""

    async def fetch_user(self, user_id: int) -> dict | None:
        raise KeyError("missing_config_key")

    async def close(self) -> None:
        pass


class ValueErrorDB:
    """Simulates a downstream validation failure."""

    async def fetch_user(self, user_id: int) -> dict | None:
        raise ValueError("user_id must be positive")

    async def close(self) -> None:
        pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_client(db: DBSession) -> TestClient:
    """Build a TestClient with the supplied DB overriding the real one."""
    from api.dependencies import get_db_session

    app = create_app()

    async def override():
        yield db

    app.dependency_overrides[get_db_session] = override
    return TestClient(app, raise_server_exceptions=False)


TRACE = "test-trace-abc-123"


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------


class TestGetUserSuccess:
    def test_returns_200_with_user_data(self):
        client = make_client(HappyDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == 1
        assert body["username"] == "alice"
        assert body["email"] == "alice@example.com"
        assert body["is_active"] is True
        assert body["role"] == "admin"

    def test_trace_id_echoed_from_header(self):
        client = make_client(HappyDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert resp.json()["trace_id"] == TRACE

    def test_trace_id_generated_when_header_absent(self):
        client = make_client(HappyDB())
        resp = client.get("/users/42")

        assert resp.status_code == 200
        assert resp.json()["trace_id"]  # non-empty UUID generated


class TestGetUserNotFound:
    def test_returns_404_when_user_missing(self):
        client = make_client(MissingDB())
        resp = client.get("/users/999", headers={"x-trace-id": TRACE})

        assert resp.status_code == 404

    def test_404_body_has_correct_error_code(self):
        client = make_client(MissingDB())
        resp = client.get("/users/999", headers={"x-trace-id": TRACE})

        body = resp.json()
        assert body["error"]["code"] == ErrorCode.USER_NOT_FOUND
        assert "999" in body["error"]["message"]

    def test_404_body_echoes_trace_id(self):
        client = make_client(MissingDB())
        resp = client.get("/users/999", headers={"x-trace-id": TRACE})

        assert resp.json()["trace_id"] == TRACE


class TestGetUserKeyError:
    def test_returns_500_on_key_error(self):
        client = make_client(KeyErrorDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert resp.status_code == 500

    def test_500_body_has_internal_key_error_code(self):
        client = make_client(KeyErrorDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert resp.json()["error"]["code"] == ErrorCode.INTERNAL_KEY_ERROR


class TestGetUserValueError:
    def test_returns_422_on_value_error(self):
        client = make_client(ValueErrorDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert resp.status_code == 422

    def test_422_body_has_invalid_input_code(self):
        client = make_client(ValueErrorDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert resp.json()["error"]["code"] == ErrorCode.INVALID_INPUT

    def test_422_message_contains_original_error_text(self):
        client = make_client(ValueErrorDB())
        resp = client.get("/users/1", headers={"x-trace-id": TRACE})

        assert "positive" in resp.json()["error"]["message"]


class TestGetUserInputValidation:
    def test_non_integer_user_id_returns_422(self):
        client = make_client(HappyDB())
        resp = client.get("/users/not-an-int")

        assert resp.status_code == 422
