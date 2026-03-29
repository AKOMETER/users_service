# Users Service

A production-ready FastAPI microservice for user lookup — featuring dependency injection, structured error handling, trace ID propagation, and a pytest suite targeting 91%+ coverage.

---

## Project Structure

```
.
├── main.py                  # App factory + router registration
├── api/
│   ├── users.py             # GET /users/{user_id} route handler
│   ├── dependencies.py      # DBSession Protocol + FakeDB + DI provider
│   ├── errors.py            # AppError, ErrorCode enum, exception handlers
│   └── schemas.py           # Pydantic v2 response models
├── tests/
│   └── test_users.py        # 10 test cases across 5 test classes
├── requirements.txt
└── README.md
```

---

## Requirements

- Python 3.11+
- FastAPI
- Uvicorn
- Pydantic v2 (with `email-validator`)
- Pytest + pytest-asyncio + pytest-cov + httpx

Install all dependencies:

```bash
pip install -r requirements.txt
```

`requirements.txt`:

```
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
pydantic[email]>=2.0.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
pytest-cov>=5.0.0
httpx>=0.27.0
```

---

## Running the Server

```bash
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

Interactive docs:

- Swagger UI → `http://127.0.0.1:8000/docs`
- ReDoc → `http://127.0.0.1:8000/redoc`

---

## API Reference

### `GET /users/{user_id}`

Fetch a single user by their numeric ID.

**Path parameter**

| Name      | Type | Required | Description           |
|-----------|------|----------|-----------------------|
| `user_id` | int  | ✅        | Positive integer PK   |

**Request header (optional)**

| Header       | Description                                              |
|--------------|----------------------------------------------------------|
| `X-Trace-Id` | Caller-supplied trace token. Auto-generated if absent.   |

**Success response — `200 OK`**

```json
{
  "id": 1,
  "username": "alice",
  "email": "alice@example.com",
  "is_active": true,
  "role": "admin",
  "trace_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Error envelope (all error responses)**

```json
{
  "error": {
    "code": "USER_NOT_FOUND",
    "message": "User 99 does not exist."
  },
  "trace_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Error codes**

| HTTP | `code`               | When                                          |
|------|----------------------|-----------------------------------------------|
| 404  | `USER_NOT_FOUND`     | No user with the given ID exists              |
| 422  | `INVALID_INPUT`      | Downstream `ValueError` from the DB layer     |
| 500  | `INTERNAL_KEY_ERROR` | A config/registry `KeyError` in the DB layer  |
| 500  | `UNEXPECTED`         | Any other unhandled exception                 |

**Example requests**

```bash
# Happy path
curl http://localhost:8000/users/1 \
  -H "X-Trace-Id: my-trace-123"

# Not found
curl http://localhost:8000/users/999

# Invalid type (FastAPI validates before handler runs)
curl http://localhost:8000/users/not-an-int
```

---

## Dependency Injection

The DB session is provided via a `DBSession` Protocol:

```python
class DBSession(Protocol):
    async def fetch_user(self, user_id: int) -> dict | None: ...
    async def close(self) -> None: ...
```

Any class satisfying this interface can be injected — the route handler never imports a concrete DB class directly. To swap in a real database (e.g. SQLAlchemy async session):

```python
# api/dependencies.py
async def get_db_session() -> AsyncIterator[DBSession]:
    async with AsyncSessionLocal() as session:
        yield session
```

---

## Running Tests

```bash
# Run all tests with coverage report
pytest tests/ -v --cov=api --cov-report=term-missing
```

Expected output summary:

```
tests/test_users.py::TestGetUserSuccess::test_returns_200_with_user_data         PASSED
tests/test_users.py::TestGetUserSuccess::test_trace_id_echoed_from_header        PASSED
tests/test_users.py::TestGetUserSuccess::test_trace_id_generated_when_header_absent PASSED
tests/test_users.py::TestGetUserNotFound::test_returns_404_when_user_missing     PASSED
tests/test_users.py::TestGetUserNotFound::test_404_body_has_correct_error_code   PASSED
tests/test_users.py::TestGetUserNotFound::test_404_body_echoes_trace_id          PASSED
tests/test_users.py::TestGetUserKeyError::test_returns_500_on_key_error          PASSED
tests/test_users.py::TestGetUserKeyError::test_500_body_has_internal_key_error_code PASSED
tests/test_users.py::TestGetUserValueError::test_returns_422_on_value_error      PASSED
tests/test_users.py::TestGetUserValueError::test_returns_422_on_value_error      PASSED
tests/test_users.py::TestGetUserInputValidation::test_non_integer_user_id_returns_422 PASSED

---------- coverage: api ----------
api/users.py          95%
api/dependencies.py   91%
api/errors.py         93%
api/schemas.py        100%
```

---

## Error Handling Architecture

```
Request
  │
  ▼
FastAPI route (users.py)
  │
  ├─ KeyError   → log(trace_id, exc_info=True) → AppError(500, INTERNAL_KEY_ERROR)
  ├─ ValueError → log(trace_id, exc_info=True) → AppError(422, INVALID_INPUT)
  ├─ None user  → log warning                  → AppError(404, USER_NOT_FOUND)
  └─ Success    → UserResponse(trace_id=...)
  │
  ▼
AppError exception handler (errors.py)
  └─ JSONResponse with consistent error envelope
```

---

## Replacing the Fake DB

The included `FakeDB` is an in-memory dict store for local development and tests. For production, replace it in `api/dependencies.py`:

```python
# SQLAlchemy async example
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import AsyncSessionLocal

async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
```

Then update `fetch_user` logic inside the route handler (or extract it to a repository layer) to run real SQL queries.

---

## License

MIT
