"""FastAPI application entry point.

Run from the ``backend`` folder:

    uvicorn app.main:app --reload

The backend is a pure JSON API under ``/api`` (interactive docs: ``/api/docs``).
The frontend is a separate project that calls this API; its dev-server origin
must be listed in CORS_ORIGINS (see backend/.env.example).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.config import get_settings
from app.database import close_db, init_db
from app.errors import ApiError, api_error_handler, validation_error_handler
from app.routers import academics, admin, auth, courses, health, me, search, teacher


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    try:
        yield
    finally:
        close_db()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # The frontend runs on its own dev server (another origin), so the
    # browser needs CORS headers. Only the listed origins are allowed.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(courses.router, prefix="/api")
    app.include_router(me.router, prefix="/api")
    app.include_router(academics.router, prefix="/api")
    app.include_router(teacher.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(search.router, prefix="/api")

    # Must stay AFTER all API routers: unknown /api/... paths get a JSON 404.
    @app.api_route(
        "/api/{path:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        include_in_schema=False,
    )
    async def api_not_found(path: str) -> None:
        raise ApiError(404, "err.apiNotFound", {"path": "/api/" + path})

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {"name": settings.app_name, "version": __version__,
                "docs": "/api/docs", "health": "/api/health"}

    return app


app = create_app()
