"""
app/database.py

SQLAlchemy async engine, session factory, and FastAPI dependency.

We use async SQLAlchemy (asyncpg driver) for all application code.
Alembic uses a synchronous connection for migrations (separate config in alembic/env.py).

Architecture:
  async_engine        → the connection pool (created once at startup)
  AsyncSessionLocal   → session factory (creates one session per request)
  get_db()            → FastAPI dependency that yields a session

Session lifecycle per request:
  1. Request arrives → FastAPI calls get_db() → creates a new AsyncSession
  2. Route handler uses the session for all DB operations
  3. If no exception: session is committed
  4. If exception: session is rolled back
  5. Session is always closed (via finally block)

Important: Never create sessions manually in route handlers.
Always use the get_db() dependency via Depends(get_db).

Audit context injection:
  The get_db() dependency reads request context (user_id, IP, request_id)
  and injects it into session.info for the audit event listeners.
  See core/audit.py for how this is consumed.
"""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# pool_pre_ping=True — test connections before use (handles DB restarts gracefully)
# echo=settings.DATABASE_ECHO — log SQL in development, silent in production

async_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_pre_ping=True,
    echo=settings.DATABASE_ECHO,
)

# ---------------------------------------------------------------------------
# Session Factory
# ---------------------------------------------------------------------------
# expire_on_commit=False — prevents lazy-load errors after commit.
# Without this, accessing an attribute after commit would trigger another
# DB query. Since we're async, that's a problem.

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ---------------------------------------------------------------------------
# FastAPI Dependency
# ---------------------------------------------------------------------------

async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides an async database session per request.

    Injects audit context from the request into session.info so audit
    event listeners can record who made each change.

    Usage in route handlers:
        @router.post("/jobs")
        async def create_job(
            job_in: JobCreate,
            db: AsyncSession = Depends(get_db),
            current_user: User = Depends(get_current_user),
        ):
            ...
    """
    async with AsyncSessionLocal() as session:
        # Inject audit context — consumed by core/audit.py event listeners
        session.info["audit_ip"] = (
            request.client.host if request.client else None
        )
        session.info["audit_request_id"] = request.headers.get("X-Request-ID")
        # Note: audit_user_id is set in get_current_user dependency after auth

        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Type alias for cleaner route signatures
DBSession = Annotated[AsyncSession, Depends(get_db)]
