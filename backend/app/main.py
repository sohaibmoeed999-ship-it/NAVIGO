"""NAVIGO FastAPI Application Entrypoint (/api/v1)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.api import (
    routes_auth,
    routes_catalog,
    routes_guidance,
    routes_journey,
    routes_rag_admin,
    routes_tools,
    routes_vault,
)
from backend.app.db.session import get_db, init_db
from backend.app.services.config import get_settings


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure DB tables exist on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "NAVIGO: Non-government Pakistan-to-Germany Higher Education, "
            "Document Attestation, and Student Visa Guidance API."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.API_V1_PREFIX

    @app.get(f"{prefix}/health", tags=["Health"])
    def health_check(db: Session = Depends(get_db)) -> dict:
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "database": "connected",
            "disclaimer": "NAVIGO is an independent self-service guidance platform and is NOT an official German government or embassy portal.",
        }

    app.include_router(routes_auth.router, prefix=prefix)
    app.include_router(routes_catalog.router, prefix=prefix)
    app.include_router(routes_guidance.router, prefix=prefix)
    app.include_router(routes_tools.router, prefix=prefix)
    app.include_router(routes_journey.router, prefix=prefix)
    app.include_router(routes_vault.router, prefix=prefix)
    app.include_router(routes_rag_admin.router, prefix=prefix)

    return app


app = create_app()
