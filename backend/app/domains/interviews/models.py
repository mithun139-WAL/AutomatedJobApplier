"""
domains/interviews/models.py

Interview Domain: Interview, InterviewRound, InterviewFeedback

Once an application reaches 'screening' or beyond, an Interview record is
created to track the entire interview process for that application.

Hierarchy:
  Application (1)
    └── Interview (1) — the overall process
          └── InterviewRound (many) — each individual interview session
                └── InterviewFeedback (1 per round) — ratings and notes

Design decisions:
  - Interview is 1:1 with Application (UNIQUE on application_id).
    One application → one interview process.
  - InterviewRound is per-session. A company with 4 rounds = 4 rows.
  - InterviewFeedback is the candidate's self-reflection after each round,
    plus any recruiter feedback received. Kept separate from the round
    for cleaner queries.
  - company_research and interview_prep in Interview store AI-generated content.
    This is JSONB so the structure can vary by company without schema changes.
  - actual_questions in InterviewRound stores Q&A the candidate remembers.
    Valuable for future candidates (and for the self-learning agent in Phase 10).
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin
from app.shared.enums import (
    InterviewNoteType,
    InterviewOutcome,
    InterviewRoundStatus,
    InterviewRoundType,
)

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.applications.models import Application


class Interview(TimestampMixin, Base):
    """
    The overall interview process for a single application.

    Stores:
      - Total expected rounds (from recruiter info or AI research)
      - Current progress
      - AI-generated company research
      - AI-generated interview preparation notes
      - Overall notes

    company_research structure:
      {
        "company": "...",
        "mission": "...",
        "products": [...],
        "tech_stack": [...],
        "culture": "...",
        "recent_news": [...],
        "glassdoor_rating": 4.2,
        "typical_interview_process": "..."
      }

    interview_prep structure:
      {
        "key_topics": [...],
        "expected_questions": [...],
        "suggested_answers": [...],
        "behavioral_stories": [...],
        "questions_to_ask": [...]
      }
    """

    __tablename__ = "interviews"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    total_rounds: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="Expected total number of rounds (can be updated)."
    )
    current_round: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, doc="How many rounds have been completed."
    )
    overall_status: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="High-level status: 'in_progress' | 'completed' | 'withdrawn'",
    )

    # AI-generated content
    company_research: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="AI research on the company. See docstring for structure."
    )
    interview_prep: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="AI-generated prep material. See docstring for structure.",
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("application_id", name="uq_interview_application"),
    )

    # Relationships
    application: Mapped["Application"] = relationship(
        "Application", back_populates="interview"
    )
    user: Mapped["User"] = relationship("User")
    rounds: Mapped[list["InterviewRound"]] = relationship(
        "InterviewRound",
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="InterviewRound.round_number",
    )

    def __repr__(self) -> str:
        return (
            f"<Interview app={self.application_id} "
            f"round={self.current_round}/{self.total_rounds}>"
        )


class InterviewRound(TimestampMixin, Base):
    """
    A single interview session within an interview process.

    Examples:
      Round 1: Recruiter Screening (30 min, Zoom)
      Round 2: Technical Phone Screen (60 min, CoderPad)
      Round 3: System Design (90 min, Zoom)
      Round 4: Behavioral (45 min, Zoom)

    actual_questions stores what was actually asked (filled in after the round):
      [
        {"question": "Design a URL shortener", "answer": "..."},
        {"question": "Tell me about a time you failed", "answer": "..."}
      ]
    """

    __tablename__ = "interview_rounds"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    round_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="See InterviewRoundType enum.",
    )
    round_label: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Custom label, e.g., 'Take-Home Assignment', 'VP Engineering Chat'",
    )

    # Who's on the other side
    interviewer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    interviewer_title: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Scheduling
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # State
    status: Mapped[str] = mapped_column(
        String(50),
        default=InterviewRoundStatus.SCHEDULED,
        nullable=False,
    )
    platform: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="e.g., 'zoom', 'google_meet', 'teams', 'in_person', 'coderpad'",
    )
    meeting_link: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Preparation and execution
    topics_covered: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    prep_notes: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Pre-round preparation notes."
    )
    actual_questions: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="Questions asked and answers given. Filled after round completion.",
    )
    feedback: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Post-round notes from the candidate."
    )
    outcome: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="See InterviewOutcome enum: passed | failed | pending | unknown",
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    interview: Mapped["Interview"] = relationship("Interview", back_populates="rounds")
    feedback_record: Mapped["InterviewFeedback | None"] = relationship(
        "InterviewFeedback",
        back_populates="interview_round",
        uselist=False,
        cascade="all, delete-orphan",
    )
    notes: Mapped[list["InterviewNote"]] = relationship(
        "InterviewNote",
        back_populates="interview_round",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<InterviewRound interview={self.interview_id} "
            f"round={self.round_number} type={self.round_type} status={self.status}>"
        )


class InterviewFeedback(TimestampMixin, Base):
    """
    Structured self-assessment and received feedback for an interview round.

    This is where the candidate rates their own performance and records
    any feedback received from the recruiter or interviewer.

    Ratings are 1-5 (checked at DB level).

    feedback_source: 'self' | 'interviewer' | 'recruiter'

    The separate strengths/areas_for_improvement JSONB fields allow the
    self-learning agent (Phase 10) to extract patterns and improve future
    interview preparation.
    """

    __tablename__ = "interview_feedback"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    interview_round_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interview_rounds.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    feedback_source: Mapped[str] = mapped_column(
        String(100),
        default="self",
        nullable=False,
        doc="Who provided this feedback: self | interviewer | recruiter",
    )

    # Ratings (1-5, nullable if not applicable)
    technical_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    communication_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cultural_fit_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Qualitative
    strengths: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    areas_for_improvement: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint("technical_rating BETWEEN 1 AND 5", name="valid_technical_rating"),
        CheckConstraint(
            "communication_rating BETWEEN 1 AND 5", name="valid_communication_rating"
        ),
        CheckConstraint(
            "cultural_fit_rating BETWEEN 1 AND 5", name="valid_cultural_fit_rating"
        ),
        CheckConstraint("overall_rating BETWEEN 1 AND 5", name="valid_overall_rating"),
    )

    # Relationships
    interview_round: Mapped["InterviewRound"] = relationship(
        "InterviewRound", back_populates="feedback_record"
    )

    def __repr__(self) -> str:
        return (
            f"<InterviewFeedback round={self.interview_round_id} "
            f"source={self.feedback_source} overall={self.overall_rating}/5>"
        )


class InterviewNote(TimestampMixin, Base):
    """
    Free-form notes attached to an interview round.

    Supports multiple note types for organizing post-interview reflections,
    technical notes, behavioral observations, and follow-up items.
    """

    __tablename__ = "interview_notes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    interview_round_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interview_rounds.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    note_type: Mapped[str] = mapped_column(
        String(50),
        default=InterviewNoteType.GENERAL,
        nullable=False,
        doc="See InterviewNoteType enum.",
    )
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            f"note_type IN {tuple(s.value for s in InterviewNoteType)}",
            name="ck_note_type",
        ),
        Index(
            "idx_notes_type",
            "interview_round_id",
            "note_type",
        ),
    )

    interview_round: Mapped["InterviewRound"] = relationship(
        "InterviewRound", back_populates="notes"
    )

    def __repr__(self) -> str:
        return (
            f"<InterviewNote round={self.interview_round_id} "
            f"type={self.note_type} title={self.title!r}>"
        )
