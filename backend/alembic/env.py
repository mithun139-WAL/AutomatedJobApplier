"""
alembic/env.py

Alembic migration environment configuration.

This file is called by Alembic on every migration command.
It configures:
  - The synchronous database connection (Alembic doesn't support async natively)
  - The target metadata (all SQLAlchemy models must be imported here)
  - Online mode: runs migrations against a live DB
  - Offline mode: generates SQL script without a live DB connection

IMPORTANT: Every new model file must be imported below in the
"Import all domain models" section. If you don't import it, Alembic
won't detect new tables during --autogenerate.

Why synchronous?
  Alembic's autogenerate and migration execution are synchronous.
  We use asyncpg for the application, so we use psycopg2 for Alembic.
  The settings.SYNC_DATABASE_URL converts the URL automatically.

Usage:
  alembic revision --autogenerate -m "description_of_change"
  alembic upgrade head
  alembic downgrade -1
  alembic history
  alembic current
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

# ---------------------------------------------------------------------------
# Inject local custom operations into the alembic.operations namespace
# to prevent collision/shadowing by the installed alembic package.
# ---------------------------------------------------------------------------
import sys
import os
import importlib.util
import alembic.operations

_alembic_dir = os.path.dirname(os.path.abspath(__file__))
_operations_dir = os.path.join(_alembic_dir, "operations")

for _mod_name in ["soft_delete", "audit_columns", "indexes"]:
    _file_path = os.path.join(_operations_dir, f"{_mod_name}.py")
    if os.path.exists(_file_path):
        _spec = importlib.util.spec_from_file_location(f"alembic.operations.{_mod_name}", _file_path)
        if _spec and _spec.loader:
            _module = importlib.util.module_from_spec(_spec)
            sys.modules[f"alembic.operations.{_mod_name}"] = _module
            setattr(alembic.operations, _mod_name, _module)
            _spec.loader.exec_module(_module)

# ---------------------------------------------------------------------------
# Import all domain models so Alembic can detect them.
# Add new model imports here as you create new domains.
# ---------------------------------------------------------------------------
from app.core.base import Base  # noqa: F401 — must be first
from app.core.audit import AuditLog  # noqa: F401

# Identity Domain
from app.domains.identity.models import (  # noqa: F401
    Tenant,
    User,
    UserProfile,
    UserPreferences,
    UserSkill,
    UserBlacklistedCompany,
)

# Resume Domain
from app.domains.resume.models import (  # noqa: F401
    MasterResume,
    ResumeFile,
    ResumeVersion,
    ResumeSection,
    ResumeExperience,
    ResumeProject,
    ResumeEducation,
    ResumeSkill,
    ResumeVersionHistory,
    ResumeEmbedding,
)

# Jobs Domain
from app.domains.jobs.models import (  # noqa: F401
    Company,
    JobSource,
    Job,
    JobMatch,
    SavedJob,
    RejectedJob,
)

# ATS Domain
from app.domains.ats.models import (  # noqa: F401
    ATSEvaluation,
    ATSOptimizationRun,
    ATSIteration,
    KeywordAnalysis,
    ImprovementSuggestion,
)

# Applications Domain
from app.domains.applications.models import (  # noqa: F401
    Application,
    ApplicationEvent,
    ApplicationStatusHistory,
    ApplicationDocument,
)

# Interviews Domain
from app.domains.interviews.models import (  # noqa: F401
    Interview,
    InterviewRound,
    InterviewFeedback,
    InterviewNote,
)

# AI Domain
from app.domains.ai.models import (  # noqa: F401
    Agent,
    AgentRun,
    LLMResponse,
    PromptTemplate,
    PromptVersion,
    ExecutionLog,
    EvaluationResult,
)

# Analytics Domain
from app.domains.analytics.models import (  # noqa: F401
    ApplicationMetrics,
    ResumeMetrics,
    ATSMetrics,
    InterviewMetrics,
    AgentMetrics,
)

# Research Domain
from app.domains.research.models import (  # noqa: F401
    CompanyResearch,
    InterviewPreparation,
    MarketIntelligence,
)

# ---------------------------------------------------------------------------
# Alembic Config
# ---------------------------------------------------------------------------

# The Alembic Config object reads from alembic.ini
config = context.config

# Set up Python logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# The metadata object from our DeclarativeBase
# This is what Alembic compares against the live DB to generate migrations
target_metadata = Base.metadata


def get_url() -> str:
    """
    Get the synchronous database URL.
    Alembic needs psycopg2, not asyncpg.
    """
    try:
        from app.config import settings
        return settings.SYNC_DATABASE_URL
    except Exception:
        # Fallback to alembic.ini sqlalchemy.url if settings not available
        return config.get_main_option("sqlalchemy.url", "")


def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    This generates SQL scripts without connecting to the database.
    Useful for reviewing what will be executed before running it.

    Run with: alembic upgrade head --sql
    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,       # Detect column type changes
        compare_server_default=True,  # Detect server_default changes
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations in 'online' mode.

    Connects to the database and applies migrations directly.
    This is the default mode for: alembic upgrade head
    """
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # No connection pooling for migrations
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            # Include schemas if you use PostgreSQL schemas
            # include_schemas=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
