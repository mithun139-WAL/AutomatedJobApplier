"""
domains/applications/models.py

Applications Domain: Application, ApplicationEvent

The application is the central operational record of the job search.
It ties together: User + Job + ResumeVersion → outcome.

Tables:
  - applications       → one row per (user, job) application
  - application_events → immutable event log of every status change and action

Design decisions:
  - UNIQUE(user_id, job_id): a user can only apply to a job once.
    If they want to re-apply, the existing application is updated.
  - application_events is the audit trail. Every time status changes,
    an event row is inserted. This gives you:
    * Full history: when did they go from 'applied' to 'screening'?
    * Time-in-stage analytics: how long did screening take?
    * AI agent actions: what did the agent do?
  - ats_score_at_apply is denormalized from the resume version.
    Reason: the resume version's ATS score could theoretically be updated
    later. We want to know what the score WAS at the time of application.
  - cover_letter is stored both as text (for AI generation) and S3 key
    (for formatted PDF downloads).

Application status is an ordered enum reflecting the hiring funnel:
  saved → ready → applied → screening → [rounds] → offer/rejected/withdrawn
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import AuditMixin, Base, TimestampMixin
from app.shared.enums import ApplicationDocumentType, ApplicationStatus

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.jobs.models import Job
    from app.domains.resume.models import ResumeVersion
    from app.domains.interviews.models import Interview


class Application(AuditMixin, Base):
    """
    A job application — the single source of truth for one
    (user, job) application attempt.

    Status progresses through the hiring funnel. Every status change
    is recorded in application_events.

    Applied via: 'company_portal' | 'email' | 'referral' | 'linkedin_easy_apply'
    """

    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id"),
        nullable=False,
        index=True,
    )
    resume_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id"),
        nullable=True,
        doc="The specific resume version submitted for this application.",
    )

    # Cover letter
    cover_letter: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Plain text of the cover letter."
    )
    cover_letter_s3_key: Mapped[str | None] = mapped_column(
        String(500), nullable=True, doc="S3 key for the formatted PDF cover letter."
    )

    # Application state
    status: Mapped[str] = mapped_column(
        String(50),
        default=ApplicationStatus.SAVED,
        nullable=False,
        index=True,
    )

    # Submission details
    applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="When the application was submitted.",
    )
    applied_via: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="How the application was submitted: company_portal | email | referral | agent",
    )
    application_url: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="URL of the application confirmation page."
    )
    referral_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Name of the employee who referred the candidate.",
    )

    # ATS score snapshot at time of application
    ats_score_at_apply: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        doc="ATS score of the resume version at the time of submission. Frozen snapshot.",
    )

    # Tracking
    follow_up_date: Mapped[date | None] = mapped_column(
        Date, nullable=True, doc="Date to send a follow-up email."
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_application_user_job"),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="applications")
    job: Mapped["Job"] = relationship("Job", back_populates="applications")
    resume_version: Mapped["ResumeVersion | None"] = relationship(
        "ResumeVersion", back_populates="applications"
    )
    events: Mapped[list["ApplicationEvent"]] = relationship(
        "ApplicationEvent",
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="ApplicationEvent.occurred_at",
    )
    interview: Mapped["Interview | None"] = relationship(
        "Interview",
        back_populates="application",
        uselist=False,
        cascade="all, delete-orphan",
    )
    status_history: Mapped[list["ApplicationStatusHistory"]] = relationship(
        "ApplicationStatusHistory",
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="ApplicationStatusHistory.occurred_at",
    )
    documents: Mapped[list["ApplicationDocument"]] = relationship(
        "ApplicationDocument",
        back_populates="application",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Application id={self.id} job={self.job_id} status={self.status}>"
        )


class ApplicationEvent(TimestampMixin, Base):
    """
    Immutable event log for an application.

    Every action taken on an application is recorded here:
      - Status changes (with from/to state)
      - Notes added by user
      - Documents uploaded
      - Follow-ups sent
      - AI agent actions

    This table is append-only. No updates, no deletes.
    It is the authoritative history of what happened to an application.

    Analytics use case: time between events reveals pipeline velocity.
    e.g., avg(screening_event.occurred_at - applied_event.occurred_at) = avg_time_to_respond
    """

    __tablename__ = "application_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="See ApplicationEventType enum: status_change | note_added | follow_up_sent | ...",
    )
    from_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="Previous status (for status_change events)."
    )
    to_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="New status (for status_change events)."
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="Flexible payload for event-specific data. "
            "e.g., for agent_action: {'agent': 'resume_tailor', 'run_id': '...'}",
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="When this event occurred. Defaults to NOW() at insert time.",
    )
    created_by: Mapped[str] = mapped_column(
        String(255),
        default="user",
        nullable=False,
        doc="Who/what created this event: user | system | agent",
    )

    # Relationships
    application: Mapped["Application"] = relationship(
        "Application", back_populates="events"
    )

    def __repr__(self) -> str:
        return (
            f"<ApplicationEvent app={self.application_id} "
            f"type={self.event_type} {self.from_status}→{self.to_status}>"
        )


class ApplicationStatusHistory(Base):
    """
    Immutable status transition log for applications.

    Every status change on an Application is recorded here.
    Append-only — never updated or deleted.

    This is the authoritative timeline for analytics:
      - Time in each stage
      - Funnel velocity
      - Agent vs user-driven transitions
    """

    __tablename__ = "application_status_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="Previous status. NULL for initial state."
    )
    to_status: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    changed_by: Mapped[str] = mapped_column(
        String(50), default="user", nullable=False
    )
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    agent_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index(
            "idx_status_history_timing",
            "application_id",
            "occurred_at",
        ),
    )

    application: Mapped["Application"] = relationship(
        "Application", back_populates="status_history"
    )

    def __repr__(self) -> str:
        return (
            f"<ApplicationStatusHistory app={self.application_id} "
            f"{self.from_status} -> {self.to_status}>"
        )


class ApplicationDocument(Base):
    """
    Documents associated with an application submission.

    Stores references to S3/MinIO objects for cover letters, resumes,
    portfolios, and other submitted materials.
    """

    __tablename__ = "application_documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="See ApplicationDocumentType enum.",
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checksum: Mapped[str | None] = mapped_column(
        String(64), nullable=True, doc="SHA-256 hex digest."
    )
    is_submitted: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "application_id", "document_type", "s3_key",
            name="uq_application_document",
        ),
        Index(
            "idx_documents_type",
            "application_id",
            "document_type",
        ),
    )

    application: Mapped["Application"] = relationship(
        "Application", back_populates="documents"
    )

    def __repr__(self) -> str:
        return f"<ApplicationDocument app={self.application_id} type={self.document_type}>"
