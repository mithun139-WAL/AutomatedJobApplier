"""
core/audit.py

Audit Logging: AuditLog model + SQLAlchemy event listeners.

Two things live here:
  1. AuditLog — the table that records every write operation on business entities.
  2. setup_audit_listeners() — the SQLAlchemy event hooks that populate it.

Why event listeners instead of triggers?
  - PostgreSQL triggers work, but they run outside application context.
    You lose: current user_id, request_id, IP address.
  - SQLAlchemy after_flush events run inside the same transaction.
    You get full context. If the main transaction rolls back, so does the audit log.
  - Trade-off: slightly more application code, but much richer audit records.

Tables audited (configure in AUDITED_TABLES below):
  - users
  - master_resumes
  - resume_versions
  - jobs
  - applications
  - application_events (append-only, but we still audit it)

The audit_logs table itself is NOT audited (no infinite loops).

IMPORTANT: audit_logs is append-only. Never UPDATE or DELETE from it.
If you need to correct an audit log, insert a new row with event_type='correction'.

Usage:
    from app.core.audit import setup_audit_listeners
    # Call once at application startup, after all models are imported.
    setup_audit_listeners()
"""

import uuid
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    String,
    Text,
    event,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET, JSONB, UUID
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.base import Base, TimestampMixin

# Tables that should be audited. Add new table names here as the system grows.
AUDITED_TABLES: set[str] = {
    "users",
    "master_resumes",
    "resume_versions",
    "jobs",
    "applications",
}


class AuditLog(TimestampMixin, Base):
    """
    Immutable record of every write operation on a business entity.

    This table is append-only. No updates, no deletes. Ever.

    old_values: JSON snapshot of the row before the change (None for INSERTs)
    new_values: JSON snapshot of the row after the change (None for DELETEs)
    changed_fields: list of column names that changed (for UPDATE operations)

    ip_address and user_agent are populated from request context when available.
    They will be NULL for background agent operations.

    For high-volume tables (jobs, llm_responses), consider partitioning
    audit_logs by created_at monthly to keep query performance fast.
    """

    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Context: who, what, where
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="User who performed the action. NULL for system/agent operations.",
    )
    table_name: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        doc="Primary key of the affected row.",
    )
    operation: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        doc="INSERT | UPDATE | DELETE",
    )

    # Data snapshot
    old_values: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Row state before the change."
    )
    new_values: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Row state after the change."
    )
    changed_fields: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True, doc="Which columns changed (UPDATE only)."
    )

    # Request context
    ip_address: Mapped[str | None] = mapped_column(
        INET, nullable=True, doc="Request IP. Populated from FastAPI request context."
    )
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Correlation ID for tracing. Matches the X-Request-ID header.",
    )

    __table_args__ = (
        CheckConstraint(
            "operation IN ('INSERT', 'UPDATE', 'DELETE')",
            name="valid_audit_operation",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog {self.operation} on {self.table_name}:{self.record_id} "
            f"by user={self.user_id}>"
        )


# ---------------------------------------------------------------------------
# SQLAlchemy Event Listeners
# ---------------------------------------------------------------------------

def _serialize_instance(instance: Any) -> dict:
    """Convert a SQLAlchemy model instance to a plain dict for audit storage."""
    result = {}
    for column in instance.__table__.columns:
        value = getattr(instance, column.name, None)
        if value is not None and hasattr(value, "isoformat"):
            # Serialize datetime to ISO string
            result[column.name] = value.isoformat()
        elif value is not None and isinstance(value, uuid.UUID):
            result[column.name] = str(value)
        else:
            result[column.name] = value
    return result


def setup_audit_listeners() -> None:
    """
    Register SQLAlchemy after_flush event listeners for audit logging.

    Call this once during application startup, after all models have been
    imported. The listener fires after every flush (before commit), ensuring
    audit logs are in the same transaction as the change.

    How to attach request context (user_id, ip, request_id):
        Use SQLAlchemy's Session.info dict:
            db.info["audit_user_id"] = current_user.id
            db.info["audit_ip"] = request.client.host
            db.info["audit_request_id"] = request.headers.get("X-Request-ID")
        This is done in the FastAPI dependency that provides the DB session.
    """

    @event.listens_for(Session, "after_flush")
    def receive_after_flush(session: Session, flush_context: Any) -> None:
        audit_entries: list[AuditLog] = []

        # Capture INSERTs
        for instance in session.new:
            table_name = getattr(instance, "__tablename__", None)
            if table_name not in AUDITED_TABLES:
                continue
            audit_entries.append(
                AuditLog(
                    user_id=session.info.get("audit_user_id"),
                    table_name=table_name,
                    record_id=instance.id,
                    operation="INSERT",
                    old_values=None,
                    new_values=_serialize_instance(instance),
                    ip_address=session.info.get("audit_ip"),
                    request_id=session.info.get("audit_request_id"),
                )
            )

        # Capture UPDATEs
        for instance in session.dirty:
            table_name = getattr(instance, "__tablename__", None)
            if table_name not in AUDITED_TABLES:
                continue

            # Identify which attributes changed
            changed_fields = []
            old_values = {}
            for attr in session.identity_map.values():
                pass  # simplified — in production, use inspect(instance).attrs

            # Get the history for each column
            from sqlalchemy import inspect as sa_inspect
            inspector = sa_inspect(instance)
            changed_fields = []
            old_snapshot = {}
            new_snapshot = _serialize_instance(instance)

            for attr in inspector.attrs:
                history = attr.history
                if history.has_changes() and attr.key != "updated_at":
                    changed_fields.append(attr.key)
                    if history.deleted:
                        old_snapshot[attr.key] = (
                            history.deleted[0].isoformat()
                            if hasattr(history.deleted[0], "isoformat")
                            else str(history.deleted[0])
                            if isinstance(history.deleted[0], uuid.UUID)
                            else history.deleted[0]
                        )

            if not changed_fields:
                continue

            audit_entries.append(
                AuditLog(
                    user_id=session.info.get("audit_user_id"),
                    table_name=table_name,
                    record_id=instance.id,
                    operation="UPDATE",
                    old_values=old_snapshot if old_snapshot else None,
                    new_values=new_snapshot,
                    changed_fields=changed_fields,
                    ip_address=session.info.get("audit_ip"),
                    request_id=session.info.get("audit_request_id"),
                )
            )

        # Capture DELETEs (hard deletes — soft deletes appear as UPDATEs)
        for instance in session.deleted:
            table_name = getattr(instance, "__tablename__", None)
            if table_name not in AUDITED_TABLES:
                continue
            audit_entries.append(
                AuditLog(
                    user_id=session.info.get("audit_user_id"),
                    table_name=table_name,
                    record_id=instance.id,
                    operation="DELETE",
                    old_values=_serialize_instance(instance),
                    new_values=None,
                    ip_address=session.info.get("audit_ip"),
                    request_id=session.info.get("audit_request_id"),
                )
            )

        # Add all audit entries to the session
        for entry in audit_entries:
            session.add(entry)
