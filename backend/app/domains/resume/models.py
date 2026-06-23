"""
domains/resume/models.py

Resume Domain: MasterResume, ResumeFile, ResumeVersion, ResumeEmbedding

This domain is the heart of the intelligence pipeline.

Hierarchy:
  User
    └── MasterResume (the "source of truth" resume — human-authored)
          ├── ResumeFile (the actual uploaded PDF/DOCX stored in S3)
          └── ResumeVersion (AI-tailored version for a specific job)
                └── ResumeEmbedding (vector representation in Qdrant)

Key design decisions:
  - MasterResume stores structured JSON + raw markdown.
    The JSON allows the AI to surgically edit sections.
    The markdown is the human-readable version for display.
  - ResumeVersion.version_number is scoped per (master_resume, job) pair.
    So Job A can have v1, v2, v3 and Job B also starts at v1.
  - ResumeEmbedding is a pointer into Qdrant.
    The actual float[] vector lives in Qdrant, not PostgreSQL.
    This table stores the reference so we can join metadata to search results.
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
from app.shared.enums import Proficiency, ResumeParsingStatus

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.jobs.models import Job
    from app.domains.ats.models import ATSEvaluation, ATSOptimizationRun
    from app.domains.applications.models import Application


class MasterResume(AuditMixin, Base):
    """
    The user's original, authoritative resume.

    This is the document the user uploads. Everything else is derived
    from this. Never auto-modify this document — only the user can edit it.

    A user can have multiple master resumes (e.g., one for engineering roles,
    one for management roles).
    """

    __tablename__ = "master_resumes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Human name for this resume, e.g., 'Senior Backend Engineer Resume'",
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="If True, this is the default resume used for new job matches.",
    )

    # Content storage — both formats maintained in parallel
    # markdown: for display and human editing
    # json: structured (sections, bullets, dates) for AI editing
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_json: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="Structured JSON with sections: summary, experience[], education[], skills[]",
    )
    raw_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Plain text extracted from the original uploaded file, for full-text search.",
    )

    # Parsing lifecycle
    parsing_status: Mapped[str] = mapped_column(
        String(50),
        default=ResumeParsingStatus.PENDING,
        nullable=False,
    )
    parsed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Timestamp when AI parsing completed.",
    )

    __table_args__ = (
        CheckConstraint(
            f"parsing_status IN {tuple(s.value for s in ResumeParsingStatus)}",
            name="valid_parsing_status",
        ),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="resumes")
    files: Mapped[list["ResumeFile"]] = relationship(
        "ResumeFile",
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    versions: Mapped[list["ResumeVersion"]] = relationship(
        "ResumeVersion",
        back_populates="master_resume",
        cascade="all, delete-orphan",
    )
    optimization_runs: Mapped[list["ATSOptimizationRun"]] = relationship(
        "ATSOptimizationRun",
        back_populates="master_resume",
    )

    def __repr__(self) -> str:
        return f"<MasterResume id={self.id} name={self.name!r}>"


class ResumeFile(TimestampMixin, Base):
    """
    S3 file reference for a master resume.

    A resume can have multiple files — e.g., original PDF + generated DOCX.
    Only one should be is_primary=True at a time.

    Files are stored in S3 (or MinIO locally). This table stores metadata
    and the S3 key to construct a signed URL for download.
    """

    __tablename__ = "resume_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("master_resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    file_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="File format: pdf | docx | md",
    )
    s3_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_key: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        doc="S3 object key. Construct download URL via presigned_url(bucket, key, ttl=3600).",
    )
    file_size: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="File size in bytes."
    )
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    resume: Mapped["MasterResume"] = relationship("MasterResume", back_populates="files")

    def __repr__(self) -> str:
        return f"<ResumeFile id={self.id} type={self.file_type} primary={self.is_primary}>"


class ResumeVersion(AuditMixin, Base):
    """
    An AI-tailored version of a master resume, generated for a specific job.

    One master resume can have many versions, one per (job, iteration).

    version_number is scoped: (master_resume_id, job_id) pair starts at 1.
    If ATS score < threshold, the loop generates v2, v3 (max 3 attempts).

    After human approval (is_approved=True), this version is used to apply.

    ATS score is denormalized here for fast querying without joining
    ats_evaluations. The canonical score lives in ATSEvaluation.
    """

    __tablename__ = "resume_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    master_resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("master_resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="The job this version was tailored for. NULL = generic/untailored version.",
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Auto-incremented per (master_resume_id, job_id). Starts at 1.",
    )
    version_label: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Human-readable label, e.g., 'OpenAI_v1', 'Anthropic_v2'",
    )

    # Lifecycle state
    status: Mapped[str] = mapped_column(
        String(50),
        default="draft",
        nullable=False,
        index=True,
        doc="draft | tailoring | ats_pending | ats_evaluated | approved | superseded | max_iterations | failed",
    )

    # Generated content
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    tailoring_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="AI explanation of what was changed from the master resume.",
    )

    # Approval state — human reviews before applying
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # S3 locations for generated files
    s3_pdf_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    s3_markdown_key: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Denormalized ATS score for fast dashboard queries
    ats_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True, index=True
    )

    __table_args__ = (
        UniqueConstraint(
            "master_resume_id", "job_id", "version_number",
            name="uq_resume_version_per_job"
        ),
    )

    # Relationships
    master_resume: Mapped["MasterResume"] = relationship(
        "MasterResume", back_populates="versions"
    )
    job: Mapped["Job | None"] = relationship("Job", back_populates="resume_versions")
    ats_evaluations: Mapped[list["ATSEvaluation"]] = relationship(
        "ATSEvaluation", back_populates="resume_version"
    )
    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="resume_version"
    )
    embeddings: Mapped[list["ResumeEmbedding"]] = relationship(
        "ResumeEmbedding",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )
    sections: Mapped[list["ResumeSection"]] = relationship(
        "ResumeSection",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )
    experience_entries: Mapped[list["ResumeExperience"]] = relationship(
        "ResumeExperience",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )
    projects: Mapped[list["ResumeProject"]] = relationship(
        "ResumeProject",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )
    education_entries: Mapped[list["ResumeEducation"]] = relationship(
        "ResumeEducation",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )
    skill_entries: Mapped[list["ResumeSkill"]] = relationship(
        "ResumeSkill",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )
    version_history: Mapped[list["ResumeVersionHistory"]] = relationship(
        "ResumeVersionHistory",
        back_populates="resume_version",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<ResumeVersion master={self.master_resume_id} "
            f"job={self.job_id} v{self.version_number} ats={self.ats_score}>"
        )


class ResumeSection(TimestampMixin, Base):
    """
    A normalized section within a resume version.

    Breaks a resume into typed sections (summary, experience, education, etc.)
    so the AI can surgically edit individual sections without regenerating
    the entire resume.
    """

    __tablename__ = "resume_sections"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="summary | experience | education | skills | projects | certifications",
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    content_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("resume_version_id", "section_type", name="uq_resume_section"),
        Index("idx_resume_sections_type", "section_type"),
    )

    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="sections"
    )
    experience_entries: Mapped[list["ResumeExperience"]] = relationship(
        "ResumeExperience", back_populates="section", cascade="all, delete-orphan"
    )
    projects: Mapped[list["ResumeProject"]] = relationship(
        "ResumeProject", back_populates="section", cascade="all, delete-orphan"
    )
    education_entries: Mapped[list["ResumeEducation"]] = relationship(
        "ResumeEducation", back_populates="section", cascade="all, delete-orphan"
    )
    skill_entries: Mapped[list["ResumeSkill"]] = relationship(
        "ResumeSkill", back_populates="section", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ResumeSection version={self.resume_version_id} type={self.section_type}>"


class ResumeExperience(TimestampMixin, Base):
    """
    A work experience entry within a resume version.
    """

    __tablename__ = "resume_experience"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_sections.id", ondelete="SET NULL"),
        nullable=True,
    )
    company_name: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )
    company_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    company_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role_title: Mapped[str] = mapped_column(String(255), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    achievements: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    technologies: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_experience_dates",
        ),
        Index("idx_resume_exp_company", "company_name"),
        Index("idx_resume_exp_technologies", "technologies", postgresql_using="gin"),
    )

    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="experience_entries"
    )
    section: Mapped["ResumeSection | None"] = relationship(
        "ResumeSection", back_populates="experience_entries"
    )

    def __repr__(self) -> str:
        return f"<ResumeExperience company={self.company_name!r} role={self.role_title!r}>"


class ResumeProject(TimestampMixin, Base):
    """
    A project entry within a resume version.
    """

    __tablename__ = "resume_projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_sections.id", ondelete="SET NULL"),
        nullable=True,
    )
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    project_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    technologies: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    highlights: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    __table_args__ = (
        Index("idx_resume_projects_tech", "technologies", postgresql_using="gin"),
    )

    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="projects"
    )
    section: Mapped["ResumeSection | None"] = relationship(
        "ResumeSection", back_populates="projects"
    )

    def __repr__(self) -> str:
        return f"<ResumeProject name={self.project_name!r}>"


class ResumeEducation(TimestampMixin, Base):
    """
    An education entry within a resume version.
    """

    __tablename__ = "resume_education"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_sections.id", ondelete="SET NULL"),
        nullable=True,
    )
    institution_name: Mapped[str] = mapped_column(String(255), nullable=False)
    degree: Mapped[str | None] = mapped_column(String(255), nullable=True)
    field_of_study: Mapped[str | None] = mapped_column(String(255), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    gpa: Mapped[Decimal | None] = mapped_column(Numeric(3, 2), nullable=True)
    achievements: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "gpa IS NULL OR (gpa >= 0 AND gpa <= 4.0)",
            name="ck_education_gpa",
        ),
    )

    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="education_entries"
    )
    section: Mapped["ResumeSection | None"] = relationship(
        "ResumeSection", back_populates="education_entries"
    )

    def __repr__(self) -> str:
        return f"<ResumeEducation institution={self.institution_name!r}>"


class ResumeSkill(Base):
    """
    A skill entry within a resume version.
    """

    __tablename__ = "resume_skills"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_sections.id", ondelete="SET NULL"),
        nullable=True,
    )
    skill_name: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )
    proficiency: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="See Proficiency enum."
    )
    years_used: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    is_highlighted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("resume_version_id", "skill_name", name="uq_resume_skill"),
        Index(
            "idx_resume_skills_highlighted",
            "resume_version_id",
            postgresql_where="is_highlighted = TRUE",
        ),
    )

    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="skill_entries"
    )
    section: Mapped["ResumeSection | None"] = relationship(
        "ResumeSection", back_populates="skill_entries"
    )

    def __repr__(self) -> str:
        return f"<ResumeSkill version={self.resume_version_id} skill={self.skill_name!r}>"


class ResumeVersionHistory(Base):
    """
    Immutable state transition log for resume versions.

    Every status change on a ResumeVersion is recorded here.
    Append-only — never updated or deleted.
    """

    __tablename__ = "resume_version_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="Status before the transition."
    )
    new_status: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="Status after the transition."
    )
    change_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ats_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True, doc="Snapshot of ATS score at this transition."
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Flexible payload for transition-specific data."
    )
    created_by: Mapped[str] = mapped_column(
        String(50), default="system", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index(
            "idx_version_history_created",
            "resume_version_id",
            "created_at",
            postgresql_using="btree",
        ),
    )

    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="version_history"
    )

    def __repr__(self) -> str:
        return (
            f"<ResumeVersionHistory version={self.resume_version_id} "
            f"{self.previous_status} -> {self.new_status}>"
        )


class ResumeEmbedding(TimestampMixin, Base):
    """
    Pointer into the Qdrant vector database for a resume version.

    The float[] vector is stored in Qdrant, not here.
    This table stores the metadata needed to map Qdrant search results
    back to resume versions.

    Query pattern:
      1. Embed job description → search Qdrant → get qdrant_point_ids
      2. SELECT * FROM resume_embeddings WHERE qdrant_point_id = ANY(...)
      3. JOIN resume_versions → return ranked resume matches
    """

    __tablename__ = "resume_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    embedding_model: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Model used, e.g., 'text-embedding-3-large', 'nomic-embed-text'",
    )
    qdrant_collection: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Qdrant collection name, e.g., 'resumes_v1'",
    )
    qdrant_point_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        doc="The UUID used as the point ID in Qdrant.",
    )
    embedding_dims: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc="Vector dimensionality, e.g., 1536 for text-embedding-3-large",
    )

    # Relationships
    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="embeddings"
    )

    def __repr__(self) -> str:
        return (
            f"<ResumeEmbedding version={self.resume_version_id} "
            f"model={self.embedding_model} qdrant_id={self.qdrant_point_id}>"
        )
