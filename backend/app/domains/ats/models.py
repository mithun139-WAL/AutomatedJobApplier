"""
domains/ats/models.py

ATS Domain: ATSEvaluation, ATSOptimizationRun

ATS = Applicant Tracking System.

This domain tracks the AI-driven quality evaluation of resumes against job
descriptions, and the iterative improvement loop.

Core logic:
  1. User picks a job + master resume.
  2. System creates an ATSOptimizationRun.
  3. AI tailors a ResumeVersion and evaluates it → ATSEvaluation (iteration 1).
  4. If score < target_score AND iterations_completed < max_iterations:
       → Generate new ResumeVersion → new ATSEvaluation (iteration 2, 3...).
  5. Run completes when score >= target_score OR max_iterations reached.
  6. Final version flagged, human reviews and approves.

Tables:
  - ats_evaluations     → one row per (resume_version, job) evaluation
  - ats_optimization_runs → one row per optimization session (contains 1-3 evaluations)

Why separate tables?
  Each optimization run has multiple evaluations. Keeping them separate means
  you can query "all evaluations for this run" or "best evaluation ever for this job"
  without complex aggregations.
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

from app.core.base import Base, TimestampMixin
from app.shared.enums import (
    ATSOptimizationStatus,
    ExpectedImpact,
    KeywordImportance,
    KeywordMatchType,
    SuggestionCategory,
    SuggestionPriority,
)

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.jobs.models import Job
    from app.domains.resume.models import MasterResume, ResumeVersion


class ATSEvaluation(TimestampMixin, Base):
    """
    A single ATS evaluation of a resume version against a job description.

    Each iteration of the optimization loop produces one ATSEvaluation.
    The evaluation captures:
      - Quantitative scores (overall, keyword match, format, relevance)
      - Matched and missing keywords
      - AI-generated strengths, weaknesses, recommendations
      - The raw LLM response (for debugging and auditing)
      - Whether the score passed the configured threshold

    This is append-only — never update an evaluation. If you re-evaluate,
    create a new row. This preserves the full history.
    """

    __tablename__ = "ats_evaluations"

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
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id"),
        nullable=False,
        index=True,
    )

    # Which iteration is this? (1, 2, 3)
    iteration_number: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )

    # Scores — all 0-100
    ats_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        index=True,
        doc="Overall ATS compatibility score. Primary metric.",
    )
    keyword_match_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True, doc="% of required keywords present in resume."
    )
    format_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        doc="ATS format compliance (no tables, proper sections, etc.)",
    )
    relevance_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        doc="How well the experience matches the JD.",
    )

    # Keyword analysis
    matched_keywords: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True, doc="Keywords from JD found in resume."
    )
    missing_keywords: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True, doc="Keywords from JD NOT found in resume."
    )

    # Qualitative analysis (AI-generated)
    # Structure: [{"category": "experience", "point": "5+ years FastAPI matches requirement"}]
    strengths: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    weaknesses: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    recommendations: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="Specific suggestions for the next iteration.",
    )

    # LLM metadata
    raw_llm_response: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Complete LLM response. Stored for debugging."
    )
    model_used: Mapped[str | None] = mapped_column(
        String(255), nullable=True, doc="e.g., 'gpt-4o', 'claude-3-5-sonnet'"
    )

    # Hiring-agent enhanced evaluation (interviewstreet/hiring-agent integration)
    hiring_agent_scores: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc=(
            "Full hiring-agent category scores. Structure: "
            "{'scores': {open_source, self_projects, production, technical_skills}, "
            "'bonus_points': {...}, 'deductions': {...}, 'total_score': int, "
            "'hire_recommendation': str, 'summary': str, 'top_strengths': [], 'key_gaps': []}"
        ),
    )
    github_username: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="GitHub username used for enrichment (if any).",
    )
    github_enriched: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="True if GitHub data was fetched and used in this evaluation.",
    )

    # Threshold check
    passed_threshold: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        doc="True if ats_score >= threshold_score",
    )
    threshold_score: Mapped[int] = mapped_column(
        Integer,
        default=85,
        nullable=False,
        doc="The target score configured at evaluation time.",
    )

    __table_args__ = (
        CheckConstraint("ats_score BETWEEN 0 AND 100", name="valid_ats_score"),
    )

    # Relationships
    user: Mapped["User"] = relationship("User")
    job: Mapped["Job"] = relationship("Job", back_populates="ats_evaluations")
    resume_version: Mapped["ResumeVersion"] = relationship(
        "ResumeVersion", back_populates="ats_evaluations"
    )
    iterations: Mapped[list["ATSIteration"]] = relationship(
        "ATSIteration",
        back_populates="evaluation",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<ATSEvaluation job={self.job_id} v={self.iteration_number} "
            f"score={self.ats_score} passed={self.passed_threshold}>"
        )


class ATSOptimizationRun(TimestampMixin, Base):
    """
    An optimization session: the parent of 1-3 ATSEvaluations.

    One run = one attempt to get a resume to the target ATS score
    for a specific job.

    The run tracks:
      - How many iterations were attempted
      - Whether the target was achieved
      - The final approved resume version
      - Total cost/time (for analytics)

    Status flow:
      running → completed         (score reached)
      running → max_iterations_reached  (score never reached in 3 attempts)
      running → failed            (error during generation or evaluation)
    """

    __tablename__ = "ats_optimization_runs"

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
    master_resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("master_resumes.id"),
        nullable=False,
    )

    # Run state
    status: Mapped[str] = mapped_column(
        String(50),
        default=ATSOptimizationStatus.RUNNING,
        nullable=False,
    )
    iterations_completed: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    max_iterations: Mapped[int] = mapped_column(
        Integer,
        default=3,
        nullable=False,
        doc="Maximum attempts before giving up. Default 3.",
    )
    target_score: Mapped[int] = mapped_column(
        Integer,
        default=85,
        nullable=False,
        doc="ATS score to achieve. Run completes when this is reached.",
    )

    # Results
    final_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True, doc="ATS score of the best resume version generated."
    )
    final_resume_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id"),
        nullable=True,
        doc="The best version produced by this run.",
    )

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            f"status IN {tuple(s.value for s in ATSOptimizationStatus)}",
            name="valid_optimization_run_status",
        ),
    )

    # Relationships
    user: Mapped["User"] = relationship("User")
    job: Mapped["Job"] = relationship("Job", back_populates="optimization_runs")
    master_resume: Mapped["MasterResume"] = relationship(
        "MasterResume", back_populates="optimization_runs"
    )
    final_resume_version: Mapped["ResumeVersion | None"] = relationship(
        "ResumeVersion",
        foreign_keys=[final_resume_version_id],
    )

    def __repr__(self) -> str:
        return (
            f"<ATSOptimizationRun job={self.job_id} status={self.status} "
            f"iterations={self.iterations_completed}/{self.max_iterations} "
            f"final_score={self.final_score}>"
        )


class ATSIteration(Base):
    """
    A single iteration within an ATS optimization evaluation cycle.

    Captures what changed between iterations, the score delta,
    and which skills were added/removed.
    """

    __tablename__ = "ats_iterations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ats_evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resume_versions.id"),
        nullable=False,
        index=True,
    )
    iteration_number: Mapped[int] = mapped_column(
        Integer, nullable=False, doc="1-based iteration number within this evaluation."
    )
    previous_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    score_delta: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    sections_changed: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    skills_added: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    skills_removed: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    tailoring_strategy: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="AI explanation of the tailoring approach."
    )
    agent_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "evaluation_id", "iteration_number", name="uq_iteration_number"
        ),
        Index(
            "idx_iterations_delta",
            "score_delta",
            postgresql_where="score_delta IS NOT NULL",
        ),
    )

    evaluation: Mapped["ATSEvaluation"] = relationship(
        "ATSEvaluation", back_populates="iterations"
    )
    keyword_analyses: Mapped[list["KeywordAnalysis"]] = relationship(
        "KeywordAnalysis",
        back_populates="iteration",
        cascade="all, delete-orphan",
    )
    suggestions: Mapped[list["ImprovementSuggestion"]] = relationship(
        "ImprovementSuggestion",
        back_populates="iteration",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<ATSIteration eval={self.evaluation_id} "
            f"iter={self.iteration_number} delta={self.score_delta}>"
        )


class KeywordAnalysis(Base):
    """
    Granular keyword-level analysis of a resume against a job description.

    One row per keyword analyzed. This enables:
      - Which keywords are most commonly missing across all evaluations?
      - Which categories (required vs optional) have the best match rate?
      - Drill-down: show me all resumes that matched "Kubernetes"
    """

    __tablename__ = "keyword_analysis"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    iteration_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ats_iterations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    keyword: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )
    category: Mapped[str | None] = mapped_column(
        String(100), nullable=True, doc="e.g., 'skill', 'technology', 'qualification'"
    )
    importance: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="See KeywordImportance enum."
    )
    is_matched: Mapped[bool] = mapped_column(Boolean, nullable=False)
    match_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="See KeywordMatchType enum."
    )
    context_before: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_after: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"importance IN {tuple(s.value for s in KeywordImportance)}",
            name="ck_keyword_importance",
        ),
        CheckConstraint(
            f"match_type IN {tuple(s.value for s in KeywordMatchType)}",
            name="ck_keyword_match",
        ),
        Index(
            "idx_keyword_matched",
            "iteration_id",
            "is_matched",
        ),
        Index(
            "idx_keyword_analysis_lookup",
            "keyword",
            "is_matched",
            "category",
        ),
    )

    iteration: Mapped["ATSIteration"] = relationship(
        "ATSIteration", back_populates="keyword_analyses"
    )

    def __repr__(self) -> str:
        return (
            f"<KeywordAnalysis keyword={self.keyword!r} "
            f"matched={self.is_matched} importance={self.importance}>"
        )


class ImprovementSuggestion(Base):
    """
    AI-generated suggestion for improving a resume's ATS score.

    Each suggestion targets a specific section or keyword and
    estimates the impact of applying it.
    """

    __tablename__ = "improvement_suggestions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    iteration_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ats_iterations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="See SuggestionCategory enum."
    )
    priority: Mapped[str] = mapped_column(
        String(20), default="medium", nullable=False, doc="See SuggestionPriority enum."
    )
    suggestion_text: Mapped[str] = mapped_column(
        Text, nullable=False, doc="The actual suggestion content."
    )
    target_section: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="Which resume section to modify."
    )
    target_keyword: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    expected_impact: Mapped[str | None] = mapped_column(
        String(50), nullable=True, doc="See ExpectedImpact enum."
    )
    was_applied: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    applied_in_iteration: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="Which iteration applied this suggestion."
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"category IN {tuple(s.value for s in SuggestionCategory)}",
            name="ck_suggestion_category",
        ),
        CheckConstraint(
            f"priority IN {tuple(s.value for s in SuggestionPriority)}",
            name="ck_suggestion_priority",
        ),
        CheckConstraint(
            f"expected_impact IN {tuple(s.value for s in ExpectedImpact)}",
            name="ck_suggestion_impact",
        ),
        Index(
            "idx_suggestions_unapplied",
            "iteration_id",
            "was_applied",
            postgresql_where="was_applied = FALSE",
        ),
    )

    iteration: Mapped["ATSIteration"] = relationship(
        "ATSIteration", back_populates="suggestions"
    )

    def __repr__(self) -> str:
        return (
            f"<ImprovementSuggestion iter={self.iteration_id} "
            f"category={self.category} priority={self.priority}>"
        )
