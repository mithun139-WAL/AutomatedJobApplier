"""
core/base.py

Defines the SQLAlchemy DeclarativeBase and all reusable mixins.

Every domain model imports from here — never from sqlalchemy directly.
This is the single source of truth for common column behavior:
  - TimestampMixin    → created_at, updated_at
  - SoftDeleteMixin   → deleted_at (logical delete, never physical)
  - AuditMixin        → combines timestamps + soft delete

Design principle:
  Any table that represents a business entity (users, jobs, applications)
  should use AuditMixin. Lookup/join tables use TimestampMixin only.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    The single DeclarativeBase for the entire application.
    All SQLAlchemy models must inherit from this class.
    Import this wherever you need to reference the metadata
    (e.g., Alembic's env.py).
    """

    # Default type annotation map — PostgreSQL UUID maps to Python uuid.UUID
    type_annotation_map: dict[Any, Any] = {
        uuid.UUID: UUID(as_uuid=True),
    }


# ---------------------------------------------------------------------------
# Mixins
# ---------------------------------------------------------------------------


class TimestampMixin:
    """
    Adds created_at and updated_at columns.
    Use on all tables. server_default uses the DB clock, not the app clock,
    which is safer in distributed environments.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=False,
        doc="Timestamp when the record was created (set by DB).",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Timestamp when the record was last updated (auto-maintained by DB trigger or ORM).",
    )


class SoftDeleteMixin:
    """
    Adds deleted_at for logical (soft) deletes.

    Records are NEVER physically deleted from the database.
    To delete: set deleted_at = datetime.utcnow()
    To query active records: filter(deleted_at.is_(None))

    The service layer must enforce the soft-delete filter.
    SQLAlchemy __init_subclass__ with query events can enforce this globally
    — see core/audit.py for the implementation.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        doc="If set, the record is considered deleted. Never physically removed.",
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None


class AuditMixin(TimestampMixin, SoftDeleteMixin):
    """
    Full audit mixin: timestamps + soft delete.
    Apply to all primary business entities.
    """

    pass
