from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import AuditMixin, Base

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.jobs.models import Job
    from app.domains.resume.models import MasterResume


class CoverLetter(AuditMixin, Base):
    """A generated cover letter for a job application."""

    __tablename__ = "cover_letters"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True
    )
    master_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("master_resumes.id"), nullable=True
    )
    title: Mapped[str] = mapped_column(
        String(255), nullable=False, doc="Human-readable label, e.g. 'Senior Dev Cover Letter'"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    s3_key: Mapped[str | None] = mapped_column(String(500), nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "job_id", "version_number", name="uq_cover_letter_version"),
    )

    user: Mapped["User"] = relationship("User")
    job: Mapped["Job"] = relationship("Job")
    master_resume: Mapped["MasterResume | None"] = relationship("MasterResume")
