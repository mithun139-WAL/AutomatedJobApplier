from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, APIRouter, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.config import settings
from app.core.audit import setup_audit_listeners
from app.core.logging import setup_logging
import app.models  # noqa: F401 - registers all SQLAlchemy models
from app.domains.identity.router import router as identity_router
from app.domains.resume.router import router as resume_router
from app.domains.jobs.router import router as jobs_router
from app.domains.ats.router import router as ats_router
from app.domains.applications.router import router as applications_router
from app.domains.interviews.router import router as interviews_router
from app.domains.ai.router import router as ai_router
from app.domains.analytics.router import router as analytics_router
from app.domains.research.router import router as research_router
from app.domains.cover_letter.router import router as cover_letter_router
from app.services.sse import router as sse_router
from app.domains.observability.router import router as observability_router

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    setup_audit_listeners()

    redis_connected = False
    sentry_connected = False
    try:
        from app.core.redis import redis_client

        await redis_client.connect()
        redis_connected = await redis_client.ping()
        if redis_connected:
            logger.info("redis_connected")
        else:
            logger.warning("redis_connection_failed")
    except Exception as e:
        logger.warning("redis_not_available", error=str(e))

    try:
        if settings.SENTRY_DSN:
            import sentry_sdk

            sentry_sdk.init(
                dsn=settings.SENTRY_DSN,
                environment=settings.SENTRY_ENVIRONMENT or settings.ENVIRONMENT,
                traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
                profiles_sample_rate=settings.SENTRY_PROFILES_SAMPLE_RATE,
                enable_tracing=True,
            )
            sentry_connected = True
            logger.info("sentry_initialized")
    except Exception as e:
        logger.warning("sentry_not_available", error=str(e))

    yield

    try:
        from app.core.redis import redis_client

        await redis_client.disconnect()
    except Exception:
        pass


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-powered Job Search Operating System",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
    )

    if settings.ENVIRONMENT == "production":
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_ORIGINS,
        )

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        import uuid

        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        import time

        start = time.time()
        response: Response = await call_next(request)
        duration_ms = int((time.time() - start) * 1000)
        logger.info(
            "request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
            request_id=getattr(request.state, "request_id", None),
            user_id=getattr(request.state, "user_id", None),
        )
        return response

    try:
        from prometheus_fastapi_instrumentator import Instrumentator

        Instrumentator().instrument(app).expose(app, endpoint="/metrics")
    except Exception:
        pass

    root_router = APIRouter(prefix="/api/v1")

    root_router.include_router(identity_router, tags=["identity"])
    root_router.include_router(resume_router, tags=["resume"])
    root_router.include_router(jobs_router, tags=["jobs"])
    root_router.include_router(ats_router, tags=["ats"])
    root_router.include_router(applications_router, tags=["applications"])
    root_router.include_router(interviews_router, tags=["interviews"])
    root_router.include_router(ai_router, tags=["ai"])
    root_router.include_router(analytics_router, tags=["analytics"])
    root_router.include_router(research_router, tags=["research"])
    root_router.include_router(cover_letter_router, tags=["cover-letters"])
    root_router.include_router(sse_router, tags=["sse"])
    root_router.include_router(observability_router, tags=["observability"])

    app.include_router(root_router)

    @app.get("/health", tags=["system"])
    async def health_check():
        health_status = {"status": "ok", "version": settings.APP_VERSION}
        try:
            from app.core.redis import redis_client

            redis_ok = await redis_client.ping()
            health_status["redis"] = "ok" if redis_ok else "degraded"
        except Exception:
            health_status["redis"] = "unavailable"
        return health_status

    @app.get("/ready", tags=["system"])
    async def readiness_check():
        from app.database import async_engine
        from app.ai.providers.factory import ProviderFactory

        try:
            async with async_engine.connect() as conn:
                await conn.execute("SELECT 1")
        except Exception:
            return {"status": "not_ready", "detail": "database_unavailable"}

        try:
            provider = ProviderFactory.get_default()
            status_result = await provider.health()
            if not status_result.healthy:
                return {"status": "not_ready", "detail": "ai_provider_unhealthy"}
        except Exception:
            return {"status": "not_ready", "detail": "ai_provider_check_failed"}

        return {"status": "ready"}

    return app


app = create_app()
