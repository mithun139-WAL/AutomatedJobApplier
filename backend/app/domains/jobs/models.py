"""
domains/jobs/models.py

Jobs Domain: Job, JobMatch

This domain represents the raw job market data and how it relates
to a specific user.

Tables:
  - jobs      → raw job postings collected from external sources
  - job_matches → relationship between a job and a user's resume (match score)

Key design decisions:
  - jobs.user_id is intentional. In V1 this is a single-user system.
    In SaaS mode, jobs are discovered per-user (their search criteria).
    A shared global jobs table would require a junction table and complicates
    tenancy. Per-user jobs is simpler and correct for now.
  - UNIQUE(source, external_id, user_id) prevents re-scraping duplicates
    for the same user.
  - description_md stores the cleaned/parsed markdown version.
    description_raw is the original HTML/text. Both are kept because:
    * AI tailoring uses description_md (cleaner input = better output)
    * ATS matching may need to compare against raw text
  - tech_stack is TEXT[] for easy filtering: WHERE 'Python' = ANY(tech_stack)
  - Full-text search index on description_md via GIN tsvector.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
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

from app.core.base import AuditMixin, Base, SoftDeleteMixin, TimestampMixin
from app.shared.enums import (
    EmploymentType,
    JobSourceType,
    JobStatus,
    WorkMode,
)

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.resume.models import MasterResume, ResumeVersion
    from app.domains.ats.models import ATSEvaluation, ATSOptimizationRun
    from app.domains.applications.models import Application


class Company(SoftDeleteMixin, TimestampMixin, Base):
    """
    Normalized company records with deduplication.

    Allows the system to associate multiple job postings with the same
    company for research, analytics, and blacklisting.
    """

    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(255), nullable=False, doc="Display name."
    )
    normalized_name: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, doc="Lowercase, trimmed, for dedup."
    )
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    industry: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True
    )
    headquarters: Mapped[str | None] = mapped_column(String(255), nullable=True)
    size_range: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    founded_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    glassdoor_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    indeed_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    crunchbase_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_confirmed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    __table_args__ = (
        Index(
            "idx_companies_name_fts",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )

    def __repr__(self) -> str:
        return f"<Company id={self.id} name={self.name!r}>"


class JobSource(Base):
    """
    Reference table for source platforms (LinkedIn, Indeed, etc.).
    Controls scraper configuration per source.
    """

    __tablename__ = "job_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, doc="Code name, e.g., 'linkedin'."
    )
    display_name: Mapped[str] = mapped_column(
        String(100), nullable=False, doc="Human name, e.g., 'LinkedIn'."
    )
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    scraper_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="e.g., 'api', 'html', 'rss'"
    )
    rate_limit: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="Requests per second cap."
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<JobSource name={self.name!r} active={self.is_active}>"


class Job(AuditMixin, Base):
    """
    A job posting collected from an external source.

    The scraper layer populates this table. The AI layer reads from it.
    Human users review it via the dashboard.

    This is the largest table in the system — potentially millions of rows.
    Indexing strategy is critical (see __table_args__).
    """

    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Source tracking
    external_id: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        doc="The job ID on the source platform (e.g., Greenhouse job ID).",
    )
    source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Source platform. See JobSourceType enum.",
    )
    source_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Direct URL to the job posting on the source platform.",
    )

    # Company info
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    company_website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    company_logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    company_size: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="e.g., '1-10', '11-50', '51-200', '201-500', '501-1000', '1000+'",
    )
    company_industry: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Role info
    role_title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role_level: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="e.g., 'junior', 'mid', 'senior', 'staff', 'principal', 'director'",
    )
    department: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Location and work mode
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    work_mode: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="See WorkMode enum."
    )
    employment_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="See EmploymentType enum."
    )

    # Compensation
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_currency: Mapped[str] = mapped_column(
        String(10), default="USD", nullable=False
    )

    # Job description — both formats kept
    description_raw: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Original HTML or plaintext from the scraper."
    )
    description_md: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Cleaned markdown version. AI tailoring reads this."
    )

    # Structured lists — GIN indexed for containment queries
    requirements: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    responsibilities: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    tech_stack: Mapped[list[str] | None] = mapped_column(
        ARRAY(String),
        nullable=True,
        doc="Technologies mentioned. Query: WHERE 'Python' = ANY(tech_stack)",
    )
    benefits: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)

    # Timestamps from source
    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="When the job was posted on the source platform.",
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # State
    status: Mapped[str] = mapped_column(
        String(50), default=JobStatus.ACTIVE, nullable=False, index=True
    )
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplicate_of: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id"),
        nullable=True,
        doc="If this is a duplicate, points to the canonical job.",
    )
    scraped_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="When our scraper last fetched this job.",
    )

    __table_args__ = (
        UniqueConstraint("source", "external_id", "user_id", name="uq_job_source_ext_user"),
        # GIN index for tech_stack array containment queries
        Index("idx_jobs_tech_stack", "tech_stack", postgresql_using="gin"),
        # Partial index — only active, non-deleted jobs
        Index(
            "idx_jobs_active_user",
            "user_id",
            "status",
            postgresql_where="deleted_at IS NULL",
        ),
        # Full-text search on description
        Index(
            "idx_jobs_description_fts",
            "description_md",
            postgresql_using="gin",
            postgresql_ops={"description_md": "gin_trgm_ops"},
        ),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="jobs")
    matches: Mapped[list["JobMatch"]] = relationship(
        "JobMatch", back_populates="job", cascade="all, delete-orphan"
    )
    resume_versions: Mapped[list["ResumeVersion"]] = relationship(
        "ResumeVersion", back_populates="job"
    )
    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="job"
    )
    ats_evaluations: Mapped[list["ATSEvaluation"]] = relationship(
        "ATSEvaluation", back_populates="job"
    )
    optimization_runs: Mapped[list["ATSOptimizationRun"]] = relationship(
        "ATSOptimizationRun", back_populates="job"
    )

    def __repr__(self) -> str:
        return f"<Job id={self.id} company={self.company_name!r} role={self.role_title!r}>"


class JobMatch(TimestampMixin, Base):
    """
    The result of matching a user's master resume against a job.

    This is generated by the job matching agent and represents
    "how well does this person fit this job?"

    match_score: 0-100, AI-generated
    match_reasons: {"skills": ["Python", "FastAPI"], "experience": ["5+ years backend"]}
    match_gaps: {"missing": ["Kubernetes", "AWS"], "experience_gap": "needs 2+ more years"}

    is_interested: set by the user (thumbs up/down in the UI).
    """

    __tablename__ = "job_matches"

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
    master_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("master_resumes.id"),
        nullable=True,
    )

    # Match quality
    match_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    match_reasons: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="Why this is a good match. {"
            "'skills': [], 'experience': [], 'keywords': []}",
    )
    match_gaps: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="What the candidate is missing. {'missing_skills': [], 'experience_gap': ''}",
    )

    # User review
    is_reviewed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_interested: Mapped[bool | None] = mapped_column(
        nullable=True,
        doc="User decision: True=interested, False=not interested, None=not decided",
    )
    user_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "user_id", "job_id", "master_resume_id",
            name="uq_job_match_user_job_resume"
        ),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="job_matches")
    job: Mapped["Job"] = relationship("Job", back_populates="matches")
    master_resume: Mapped["MasterResume | None"] = relationship("MasterResume")

    def __repr__(self) -> str:
        return (
            f"<JobMatch job={self.job_id} user={self.user_id} "
            f"score={self.match_score} interested={self.is_interested}>"
        )


class SavedJob(SoftDeleteMixin, Base):
    """
    A job saved by the user for later review.
    """

    __tablename__ = "saved_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_saved_job"),
        Index("idx_saved_jobs_user", "user_id", postgresql_where="deleted_at IS NULL"),
    )

    def __repr__(self) -> str:
        return f"<SavedJob user={self.user_id} job={self.job_id}>"


class RejectedJob(SoftDeleteMixin, Base):
    """
    A job explicitly rejected by the user.
    Used to filter out unwanted jobs from the feed.
    """

    __tablename__ = "rejected_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_rejected_job"),
        Index(
            "idx_rejected_jobs_user", "user_id", postgresql_where="deleted_at IS NULL"
        ),
    )

    def __repr__(self) -> str:
        return f"<RejectedJob user={self.user_id} job={self.job_id}>"
