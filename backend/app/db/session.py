"""SQLAlchemy 2.0 database engine and session management for NAVIGO.

Supports SQLite for local development/testing and PostgreSQL for production
via the DATABASE_URL environment variable.
"""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SQLITE_PATH = REPO_ROOT / "data" / "navigo_app.db"


def get_database_url() -> str:
    """Return configured DATABASE_URL, defaulting to local SQLite."""
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        # Normalize Heroku/Render-style postgres:// URLs for SQLAlchemy 2.0
        if env_url.startswith("postgres://"):
            return env_url.replace("postgres://", "postgresql+psycopg://", 1)
        return env_url
    DEFAULT_SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"


def _configure_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    """Enable foreign-key enforcement and WAL mode for SQLite connections."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


def create_engine_from_url(url: str | None = None) -> Engine:
    """Create a SQLAlchemy 2.0 Engine configured for SQLite or PostgreSQL."""
    db_url = url or get_database_url()
    is_sqlite = db_url.startswith("sqlite")
    if is_sqlite:
        eng = create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            future=True,
        )
        event.listen(eng, "connect", _configure_sqlite_pragmas)
        return eng

    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
        max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
        future=True,
    )


engine = create_engine_from_url()
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy Session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(bind_engine: Engine | None = None) -> None:
    """Create all database tables defined on Base.metadata."""
    from backend.app.db.models import Base

    target_engine = bind_engine or engine
    Base.metadata.create_all(bind=target_engine)
