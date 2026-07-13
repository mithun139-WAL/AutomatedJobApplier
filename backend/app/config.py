"""
app/config.py

Application configuration via pydantic-settings.

All settings are read from environment variables (or a .env file).
Never hardcode credentials. Never commit .env to git.

Usage:
    from app.config import settings
    print(settings.DATABASE_URL)

For local development, create a .env file at backend/.env:
    DATABASE_URL=postgresql+asyncpg://jobsearch:secret@localhost:5432/jobsearch_db
    SECRET_KEY=your-secret-key-min-32-chars
    ...
"""

from functools import lru_cache

from pydantic import Field, PostgresDsn, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # -----------------------------------------------------------------------
    # Application
    # -----------------------------------------------------------------------
    APP_NAME: str = "Job Search OS"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = Field(default="development", description="development | staging | production")
    DEBUG: bool = Field(default=False)

    # -----------------------------------------------------------------------
    # Database
    # -----------------------------------------------------------------------
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://jobsearch:secret@localhost:5432/jobsearch_db",
        description="PostgreSQL async connection string for SQLAlchemy.",
    )
    DATABASE_POOL_SIZE: int = Field(default=10)
    DATABASE_MAX_OVERFLOW: int = Field(default=20)
    DATABASE_POOL_TIMEOUT: int = Field(default=30)
    DATABASE_ECHO: bool = Field(
        default=False, description="Log all SQL queries. Only enable in development."
    )

    # Synchronous URL for Alembic (asyncpg → psycopg2)
    @computed_field
    @property
    def SYNC_DATABASE_URL(self) -> str:
        return self.DATABASE_URL.replace(
            "postgresql+asyncpg://", "postgresql+psycopg2://"
        )

    # -----------------------------------------------------------------------
    # Security
    # -----------------------------------------------------------------------
    SECRET_KEY: str = Field(
        default="CHANGE-ME-IN-PRODUCTION-min-32-chars-please",
        description="JWT signing secret. Generate with: openssl rand -hex 32",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60)      # 1 hour
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30)        # 30 days
    ALGORITHM: str = Field(default="HS256")

    # -----------------------------------------------------------------------
    # Email
    # -----------------------------------------------------------------------
    RESEND_API_KEY: str = Field(default="")
    EMAIL_FROM: str = Field(default="onboarding@resend.dev")

    # -----------------------------------------------------------------------
    # S3 / MinIO Storage
    # -----------------------------------------------------------------------
    S3_ENDPOINT_URL: str = Field(
        default="http://localhost:9000",
        description="MinIO endpoint for local dev. Use AWS S3 URL in production.",
    )
    S3_ACCESS_KEY: str = Field(default="minioadmin")
    S3_SECRET_KEY: str = Field(default="minioadmin")
    S3_BUCKET_RESUMES: str = Field(default="resumes")
    S3_BUCKET_COVERS: str = Field(default="cover-letters")
    S3_PRESIGNED_URL_TTL: int = Field(
        default=3600, description="Signed URL TTL in seconds."
    )

    # -----------------------------------------------------------------------
    # AI / LLM
    # -----------------------------------------------------------------------
    OPENAI_API_KEY: str = Field(default="")
    OPENAI_DEFAULT_MODEL: str = Field(default="gpt-4o-mini")
    ANTHROPIC_API_KEY: str = Field(default="")
    DEEPSEEK_API_KEY: str = Field(default="")

    # Provider selection
    AI_PROVIDER: str = Field(
        default="groq",
        description="Default AI provider: groq, nim, ollama",
    )

    # Groq
    GROQ_API_KEY: str = Field(default="")
    GROQ_BASE_URL: str = Field(default="https://api.groq.com/openai/v1")
    GROQ_DEFAULT_MODEL: str = Field(default="llama-3.1-70b-versatile")
    GROQ_FAST_MODEL: str = Field(default="llama-3.1-8b-instant")
    GROQ_TIMEOUT: int = Field(default=60)

    # NVIDIA NIM
    NVIDIA_NIM_API_KEY: str = Field(default="")
    NVIDIA_NIM_BASE_URL: str = Field(default="https://integrate.api.nvidia.com/v1")
    NVIDIA_NIM_DEFAULT_MODEL: str = Field(default="meta/llama-3.1-70b-instruct")
    NVIDIA_NIM_EMBED_MODEL: str = Field(default="nvidia/nv-embed-qa-4")
    NVIDIA_NIM_TIMEOUT: int = Field(default=60)

    # Ollama
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    OLLAMA_DEFAULT_MODEL: str = Field(default="llama3.1:8b")
    OLLAMA_HIGH_QUALITY_MODEL: str = Field(default="qwen2.5:32b")
    OLLAMA_TIMEOUT: int = Field(default=120)
    OLLAMA_MAX_CONCURRENCY: int = Field(default=4)

    # ATS optimization defaults
    ATS_TARGET_SCORE: int = Field(default=85)
    ATS_MAX_ITERATIONS: int = Field(default=3)

    # -----------------------------------------------------------------------
    # Hiring Agent (interviewstreet/hiring-agent integration)
    # -----------------------------------------------------------------------
    GITHUB_TOKEN: str = Field(
        default="",
        description="GitHub PAT for optional resume enrichment. Leave empty to skip GitHub enrichment.",
    )
    HIRING_AGENT_PROVIDER: str = Field(
        default="groq",
        description="Provider for hiring-agent evaluation: groq or nvidia_nim",
    )
    HIRING_AGENT_MODEL: str = Field(
        default="",
        description="Model override for hiring-agent. Uses provider default if empty.",
    )
    HIRING_AGENT_GITHUB_ENRICHMENT: bool = Field(
        default=False,
        description="Enable GitHub profile enrichment during enhanced ATS evaluation.",
    )

    # -----------------------------------------------------------------------
    # Qdrant (Vector DB — Phase 2+)
    # -----------------------------------------------------------------------
    QDRANT_HOST: str = Field(default="localhost")
    QDRANT_PORT: int = Field(default=6333)
    QDRANT_API_KEY: str = Field(default="")
    QDRANT_COLLECTION_RESUMES: str = Field(default="resumes_v1")
    QDRANT_COLLECTION_JOBS: str = Field(default="jobs_v1")

    # -----------------------------------------------------------------------
    # n8n Workflow Engine
    # -----------------------------------------------------------------------
    N8N_BASE_URL: str = Field(default="http://localhost:5678")
    N8N_API_KEY: str = Field(default="")

    # -----------------------------------------------------------------------
    # Redis
    # -----------------------------------------------------------------------
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string.",
    )
    REDIS_POOL_SIZE: int = Field(default=10)
    REDIS_POOL_TIMEOUT: int = Field(default=5)
    REDIS_SOCKET_TIMEOUT: int = Field(default=5)
    REDIS_RETRY_ATTEMPTS: int = Field(default=3)
    REDIS_RETRY_DELAY: float = Field(default=0.1)

    # -----------------------------------------------------------------------
    # Rate Limiting
    # -----------------------------------------------------------------------
    RATE_LIMIT_ENABLED: bool = Field(default=True)
    RATE_LIMIT_DEFAULT: str = Field(
        default="100/hour",
        description="Default rate limit per user (requests/time_period).",
    )
    RATE_LIMIT_AI_REQUESTS: str = Field(
        default="20/minute",
        description="Rate limit for AI evaluation endpoints.",
    )
    RATE_LIMIT_LOGIN_REQUESTS: str = Field(
        default="5/minute",
        description="Rate limit for login attempts.",
    )
    RATE_LIMIT_IMPORT_REQUESTS: str = Field(
        default="10/minute",
        description="Rate limit for job import requests.",
    )

    # -----------------------------------------------------------------------
    # Background Jobs (Celery / RQ)
    # -----------------------------------------------------------------------
    BACKGROUND_JOB_TIMEOUT: int = Field(
        default=300,
        description="Default timeout for background jobs in seconds.",
    )
    BACKGROUND_JOB_MAX_RETRIES: int = Field(default=3)

    # -----------------------------------------------------------------------
    # Sentry
    # -----------------------------------------------------------------------
    SENTRY_DSN: str = Field(
        default="",
        description="Sentry DSN for error tracking. Leave empty to disable.",
    )
    SENTRY_ENVIRONMENT: str = Field(
        default="",
        description="Override Sentry environment name. Defaults to ENVIRONMENT.",
    )
    SENTRY_TRACES_SAMPLE_RATE: float = Field(default=0.2)
    SENTRY_PROFILES_SAMPLE_RATE: float = Field(default=0.1)

    # -----------------------------------------------------------------------
    # CORS
    # -----------------------------------------------------------------------
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="List of allowed CORS origins.",
    )

    @model_validator(mode="after")
    def warn_if_insecure_production(self) -> "Settings":
        if self.ENVIRONMENT == "production":
            if self.SECRET_KEY == "CHANGE-ME-IN-PRODUCTION-min-32-chars-please":
                raise ValueError("SECRET_KEY must be set in production.")
            if not self.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY must be set in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.
    lru_cache ensures this is a singleton — .env is read once at startup.
    """
    return Settings()


# Convenience singleton — import this everywhere
settings = get_settings()
