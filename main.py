"""
main.py — Application factory. Run with: uvicorn main:app --reload
"""

from fastapi import FastAPI

from api.errors import register_handlers
from api.users import router as users_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Users Service",
        version="1.0.0",
        description="Feature-scoped FastAPI example with DI, tracing, and structured errors.",
    )
    register_handlers(app)
    app.include_router(users_router)
    return app


app = create_app()
