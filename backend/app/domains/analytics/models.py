"""
domains/analytics/models.py

Analytics Domain: ApplicationMetrics

Pre-aggregated performance metrics for dashboard and reporting.

Why pre-aggregate instead of querying raw tables?
  - The dashboard would need to JOIN applications + interviews + resume_versions
    every time it loads. At 10k applications per user, that's slow.
  - Pre-aggregate on a schedule (daily/weekly) into this table.
  - Dashboard reads = fast single-table queries.
  - Raw data is still available for ad-hoc analysis.

Tables:
  - application_metrics → aggregated stats per user per time period

Design decision: one row per (user, period_type, period_start).
  This means a user has:
    - daily rows (365/year)
    - weekly rows (52/year)
    - monthly rows (12/year)
  At 100k users: 100k × (365+52+12) = ~43M rows/year.
  Partition this table by period_start (monthly) for performance.

The analytics agent (Phase 9) populates this table on a nightly cron.
The self-learning agent (Phase 10) reads from it to improve resume quality.
"""

import uuid
from decimal import Decimal
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin
from app.shared.enums import MetricPeriodType

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.resume.models import MasterResume


class ApplicationMetrics(TimestampMixin, Base):
    """
    Pre-aggregated job search performance metrics for a time period.

    Populated nightly by the analytics agent. One row per (user, period).

    Key metrics:
      - Funnel: found → matched → applied → callback → interview → offer
      - Quality: avg_ats_score, response_rate
      - Performance: which resume worked best, which keywords appeared most
      - Outcome: offers received, rejections

    applications_by_status structure:
      {
        "applied": 42,
        "screening": 8,
        "technical_round": 3,
        "offer": 1,
        "rejected": 30
      }

    top_keywords structure:
      [
        {"keyword": "Python", "frequency": 38, "match_rate": 0.92},
        {"keyword": "FastAPI", "frequency": 22, "match_rate": 0.85}
      ]
    """

    __tablename__ = "application_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Time period
    period_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="See MetricPeriodType enum: daily | weekly | monthly | quarterly",
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    # Discovery funnel
    total_jobs_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_jobs_matched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Application funnel
    total_applications: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    applications_by_status: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Count of applications in each status. See docstring."
    )

    # Quality
    avg_ats_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    # Response metrics
    callbacks_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    interviews_scheduled: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    offers_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejection_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    response_rate: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        doc="callbacks_received / total_applications * 100",
    )

    # Intelligence
    top_keywords: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Most frequent keywords. See docstring."
    )
    best_performing_resume_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("master_resumes.id"),
        nullable=True,
        doc="The master resume with the highest callback rate this period.",
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id", "period_type", "period_start",
            name="uq_metrics_user_period"
        ),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="metrics")
    best_resume: Mapped["MasterResume | None"] = relationship("MasterResume")

    def __repr__(self) -> str:
        return (
            f"<ApplicationMetrics user={self.user_id} "
            f"{self.period_type} {self.period_start} "
            f"apps={self.total_applications} response_rate={self.response_rate}%>"
        )


class ResumeMetrics(Base):
    """
    Per-resume performance metrics aggregated over a time period.

    Tracks how often a resume was used, tailored, its ATS scores,
    and the resulting callback/interview/offer rates.
    """

    __tablename__ = "resume_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    master_resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("master_resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    period_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="See MetricPeriodType enum."
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    times_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    times_tailored: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_ats_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    best_ats_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    avg_match_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    applications_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    callback_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    interview_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    offer_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    callback_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    total_versions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_iterations_to_approve: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "master_resume_id", "period_type", "period_start",
            name="uq_resume_metrics",
        ),
        Index("idx_resume_metrics_period", "period_start"),
    )

    def __repr__(self) -> str:
        return (
            f"<ResumeMetrics resume={self.master_resume_id} "
            f"{self.period_type} {self.period_start} "
            f"ats_avg={self.avg_ats_score}>"
        )


class ATSMetrics(Base):
    """
    Aggregated ATS evaluation performance over a time period.
    """

    __tablename__ = "ats_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    period_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="See MetricPeriodType enum."
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    total_evaluations: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    total_optimization_runs: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    avg_initial_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    avg_final_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    avg_score_improvement: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    best_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    worst_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    pass_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    avg_threshold: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    avg_iterations_per_run: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    max_iterations_reached_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    top_matched_keywords: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    top_missing_keywords: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    keyword_match_rate: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id", "period_type", "period_start",
            name="uq_ats_metrics",
        ),
        Index("idx_ats_metrics_period", "period_start"),
    )

    def __repr__(self) -> str:
        return (
            f"<ATSMetrics user={self.user_id} "
            f"{self.period_type} {self.period_start} "
            f"evals={self.total_evaluations}>"
        )


class InterviewMetrics(Base):
    """
    Aggregated interview performance over a time period.
    """

    __tablename__ = "interview_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    period_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="See MetricPeriodType enum."
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    total_interviews: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    total_rounds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_interviews: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    offers_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejections_after_interview: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    withdrawn_after_interview: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    interview_to_offer_rate: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    avg_rounds_per_interview: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    pass_rate_by_round: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    avg_technical_rating: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    avg_communication_rating: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    avg_overall_rating: Mapped[Decimal | None] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    avg_days_to_first_round: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 1), nullable=True
    )
    avg_days_to_offer: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 1), nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id", "period_type", "period_start",
            name="uq_interview_metrics",
        ),
        Index("idx_interview_metrics_period", "period_start"),
    )

    def __repr__(self) -> str:
        return (
            f"<InterviewMetrics user={self.user_id} "
            f"{self.period_type} {self.period_start} "
            f"interviews={self.total_interviews}>"
        )


class AgentMetrics(Base):
    """
    Aggregated AI agent cost and performance over a time period.
    """

    __tablename__ = "agent_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    period_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="See MetricPeriodType enum."
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    total_runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    successful_runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avg_retries: Mapped[Decimal | None] = mapped_column(Numeric(3, 1), nullable=True)
    total_tokens_input: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )
    total_tokens_output: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )
    total_cost_usd: Mapped[Decimal] = mapped_column(
        Numeric(14, 6), default=0, nullable=False
    )
    avg_cost_per_run: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 6), nullable=True
    )
    cost_by_provider: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    runs_with_errors: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "user_id", "agent_id", "period_type", "period_start",
            name="uq_agent_metrics",
        ),
        Index("idx_agent_metrics_period", "period_start"),
        Index(
            "idx_agent_metrics_cost",
            "user_id",
            "period_start",
            postgresql_where="total_cost_usd > 0",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<AgentMetrics user={self.user_id} "
            f"{self.period_type} {self.period_start} "
            f"runs={self.total_runs} cost=${self.total_cost_usd}>"
        )
