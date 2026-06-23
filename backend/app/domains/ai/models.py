"""
domains/ai/models.py

AI Domain: AgentRun, LLMResponse, PromptTemplate

This domain is the observability layer for every AI operation.

Without this, you have a black box. With this, you have:
  - Full audit trail of every agent execution
  - Complete LLM call history (input, output, cost, latency)
  - Versioned prompt templates
  - Cost tracking across providers
  - Debugging capability when the AI produces garbage

Tables:
  - agent_runs       → one row per agent execution (n8n workflow or direct)
  - llm_responses    → one row per LLM API call (an agent_run may have many)
  - prompt_templates → the prompt library, versioned

Design decisions:
  - agent_runs.input_payload and output_payload are JSONB.
    This is intentional — agent inputs/outputs vary widely by agent type.
    The schema doesn't enforce structure; the application layer does.
  - llm_responses stores the full system_prompt and user_prompt.
    This seems expensive but it's critical for:
    * Debugging bad outputs (what exactly did we send?)
    * Prompt versioning analysis (did v2 produce better results than v1?)
    * Cost attribution (which prompts are expensive?)
  - cost_usd uses NUMERIC(10,6) for micro-dollar precision.
    OpenAI charges per 1000 tokens; a single call can cost $0.000030.
  - prompt_templates.version is a simple integer.
    When you improve a prompt, increment the version. Old versions are kept.
    This lets you A/B test: run_v1 vs run_v2 ATS scores.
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
from sqlalchemy.dialects.postgresql import BIGINT, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin
from app.shared.enums import (
    AgentCategory,
    AgentRunStatus,
    AgentTriggerType,
    EvaluationType,
    ExecutionLogStatus,
    ExecutionStepType,
    LLMProvider,
    PromptCategory,
)

if TYPE_CHECKING:
    from app.domains.identity.models import User


class AgentRun(TimestampMixin, Base):
    """
    A single execution of an AI agent or automated workflow.

    Every time n8n runs a workflow, or FastAPI triggers an AI task,
    a row is created here BEFORE the execution begins, then updated
    on completion or failure.

    This gives you:
      - Real-time status visibility
      - Historical execution log
      - Cost aggregation
      - Retry tracking
      - Error forensics

    workflow_id links back to the n8n workflow ID.
    trigger_source is the entity that caused this run
    (e.g., job_id for a tailoring run, 'cron' for a daily scrape).
    """

    __tablename__ = "agent_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="NULL for system-level runs (e.g., global job scraping).",
    )

    # Agent identity
    agent_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        doc="e.g., 'resume_tailor', 'ats_evaluator', 'job_scraper', 'interview_prep'",
    )
    agent_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        doc="e.g., 'v1.2.0'. Allows comparing performance across agent versions.",
    )
    workflow_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="n8n workflow ID. Allows tracing back to the exact n8n workflow.",
    )

    # Trigger context
    trigger_type: Mapped[str | None] = mapped_column(
        String(100), nullable=True, doc="See AgentTriggerType enum."
    )
    trigger_source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="What triggered this run. e.g., 'job_id:abc123', 'cron:daily_scrape'",
    )

    # Payloads
    input_payload: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Input data passed to the agent."
    )
    output_payload: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Final output produced by the agent."
    )

    # Execution state
    status: Mapped[str] = mapped_column(
        String(50),
        default=AgentRunStatus.PENDING,
        nullable=False,
        index=True,
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Human-readable error message on failure."
    )
    error_trace: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Full stack trace or LLM error response."
    )

    # Cost and performance
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 6), nullable=True, doc="Total cost of this run in USD."
    )
    duration_ms: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="Wall-clock time for the entire agent run."
    )
    retries: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped["User | None"] = relationship("User", back_populates="agent_runs")
    agent_ref: Mapped["Agent | None"] = relationship(
        "Agent",
        primaryjoin="AgentRun.agent_name == Agent.name",
        foreign_keys="[AgentRun.agent_name]",
        back_populates="runs",
    )
    llm_responses: Mapped[list["LLMResponse"]] = relationship(
        "LLMResponse",
        back_populates="agent_run",
        cascade="all, delete-orphan",
    )
    execution_logs: Mapped[list["ExecutionLog"]] = relationship(
        "ExecutionLog",
        back_populates="agent_run",
        cascade="all, delete-orphan",
    )
    evaluation_results: Mapped[list["EvaluationResult"]] = relationship(
        "EvaluationResult",
        back_populates="agent_run",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<AgentRun id={self.id} agent={self.agent_name} "
            f"status={self.status} cost=${self.cost_usd}>"
        )


class Agent(TimestampMixin, Base):
    """
    Reference table for AI agent definitions.

    Each row represents a type of AI agent or workflow.
    Agents are versioned so we can track which version produced which results.
    """

    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        doc="Code name, e.g., 'resume_tailor_v2'",
    )
    display_name: Mapped[str] = mapped_column(
        String(255), nullable=False, doc="Human-readable name."
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(
        String(100), nullable=False, doc="See AgentCategory enum."
    )
    version: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="Semver string, e.g., '1.2.0'."
    )
    default_model: Mapped[str | None] = mapped_column(
        String(255), nullable=True, doc="Default LLM for this agent."
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    config: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Agent-specific configuration."
    )

    __table_args__ = (
        CheckConstraint(
            f"category IN {tuple(s.value for s in AgentCategory)}",
            name="ck_agent_category",
        ),
    )

    runs: Mapped[list["AgentRun"]] = relationship(
        "AgentRun",
        primaryjoin="AgentRun.agent_name == Agent.name",
        foreign_keys="[AgentRun.agent_name]",
        back_populates="agent_ref",
    )

    def __repr__(self) -> str:
        return f"<Agent name={self.name!r} category={self.category} v{self.version}>"


class LLMResponse(TimestampMixin, Base):
    """
    A single LLM API call — the atomic unit of AI work.

    One agent_run may contain many LLM calls (e.g., an ATS evaluator
    calls the LLM once per resume section).

    Stores the complete prompt and response for:
      - Debugging (why did the AI produce this output?)
      - Cost attribution (which feature is most expensive?)
      - Prompt performance analysis (A/B testing prompt versions)
      - Compliance (audit trail of what the AI was asked to do)

    Note: system_prompt and user_prompt can be large. If storage cost
    is a concern, these can be truncated and the full version stored in S3.
    """

    __tablename__ = "llm_responses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # LLM identity
    model_provider: Mapped[str | None] = mapped_column(
        String(100), nullable=True, doc="See LLMProvider enum."
    )
    model_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True, doc="e.g., 'gpt-4o', 'claude-3-5-sonnet-20241022'"
    )

    # The actual call
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_json: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        doc="Parsed JSON if the response was structured output.",
    )

    # Usage and cost
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="Time from request to first token (or full response)."
    )
    finish_reason: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="OpenAI finish reason: 'stop' | 'length' | 'content_filter' | 'tool_calls'",
    )

    # Relationships
    agent_run: Mapped["AgentRun | None"] = relationship(
        "AgentRun", back_populates="llm_responses"
    )
    user: Mapped["User | None"] = relationship("User")

    def __repr__(self) -> str:
        return (
            f"<LLMResponse id={self.id} model={self.model_name} "
            f"tokens={self.tokens_input}+{self.tokens_output} cost=${self.cost_usd}>"
        )


class PromptTemplate(TimestampMixin, Base):
    """
    Versioned prompt templates — the prompt library.

    Every prompt used by agents is stored here. This enables:
      - Version control: increment version when you improve a prompt
      - A/B testing: run v1 and v2 simultaneously, compare ATS scores
      - Audit: know exactly which prompt version was active at any time
      - Easy rollback: set is_active=False to disable a bad prompt version

    variables is a JSONB list describing the template placeholders:
      [
        {"name": "job_description", "description": "The full JD text"},
        {"name": "resume_content", "description": "The resume in markdown"}
      ]

    The template_text uses Python str.format() style:
      "Evaluate the following resume against the job description:\\n\\n
       JD: {job_description}\\n\\nResume: {resume_content}"
    """

    __tablename__ = "prompt_templates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        doc="Unique identifier, e.g., 'ats_evaluator_v2', 'resume_tailor_v1'",
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(
        String(100), nullable=True, doc="See PromptCategory enum."
    )

    template_text: Mapped[str] = mapped_column(
        Text, nullable=False, doc="The prompt text with {variable} placeholders."
    )
    variables: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="List of variable definitions. See docstring."
    )

    # Target model hints (not enforced, just documentation)
    model_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Version management
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Only active templates are used by agents. Set False to retire a template.",
    )

    # Relationships
    versions: Mapped[list["PromptVersion"]] = relationship(
        "PromptVersion",
        back_populates="prompt_template",
        cascade="all, delete-orphan",
        order_by="PromptVersion.version_number.desc()",
    )

    def __repr__(self) -> str:
        return f"<PromptTemplate name={self.name!r} v{self.version} active={self.is_active}>"


class ExecutionLog(Base):
    """
    Step-by-step execution log for an agent run.

    Each agent run consists of multiple steps (LLM calls, API calls,
    data transforms, etc.). This table records each step for
    observability and debugging.
    """

    __tablename__ = "execution_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_log_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("execution_logs.id"),
        nullable=True,
    )
    step_number: Mapped[int] = mapped_column(
        Integer, nullable=False, doc="Order of this step within the run."
    )
    step_name: Mapped[str] = mapped_column(
        String(255), nullable=False, doc="Human-readable step name."
    )
    step_type: Mapped[str] = mapped_column(
        String(100), nullable=False, doc="See ExecutionStepType enum."
    )
    status: Mapped[str] = mapped_column(
        String(50),
        default=ExecutionLogStatus.RUNNING,
        nullable=False,
        doc="See ExecutionLogStatus enum.",
    )
    input_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"status IN {tuple(s.value for s in ExecutionLogStatus)}",
            name="ck_exec_log_status",
        ),
        CheckConstraint(
            f"step_type IN {tuple(s.value for s in ExecutionStepType)}",
            name="ck_exec_log_type",
        ),
        Index(
            "idx_exec_logs_parent",
            "parent_log_id",
            postgresql_where="parent_log_id IS NOT NULL",
        ),
        Index("idx_exec_logs_type", "agent_run_id", "step_type"),
    )

    agent_run: Mapped["AgentRun"] = relationship(
        "AgentRun", back_populates="execution_logs"
    )

    def __repr__(self) -> str:
        return (
            f"<ExecutionLog run={self.agent_run_id} "
            f"step={self.step_number} name={self.step_name!r} status={self.status}>"
        )


class EvaluationResult(Base):
    """
    Bridges AI evaluation outputs with domain entities.

    Evaluation results are produced by agents and may reference
    ATS evaluations, quality checks, or custom evaluations.
    """

    __tablename__ = "evaluation_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ats_evaluation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ats_evaluations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    evaluation_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="See EvaluationType enum."
    )
    score: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, doc="Evaluation score (0-100)."
    )
    score_breakdown: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Per-category score breakdown."
    )
    raw_output: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Raw LLM output text."
    )
    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True, doc="AI's confidence in this evaluation."
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            f"evaluation_type IN {tuple(s.value for s in EvaluationType)}",
            name="ck_eval_type",
        ),
        Index("idx_eval_results_score", "score", postgresql_using="btree"),
    )

    agent_run: Mapped["AgentRun"] = relationship(
        "AgentRun", back_populates="evaluation_results"
    )

    def __repr__(self) -> str:
        return (
            f"<EvaluationResult run={self.agent_run_id} "
            f"type={self.evaluation_type} score={self.score}>"
        )


class PromptVersion(Base):
    """
    Immutable version record for prompt templates.

    Each time a prompt template is updated, a new version is created.
    This enables A/B testing and rollback of prompt changes.
    """

    __tablename__ = "prompt_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    prompt_template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("prompt_templates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(
        Integer, nullable=False, doc="Auto-incremented version number."
    )
    template_text: Mapped[str] = mapped_column(
        Text, nullable=False, doc="The prompt text with {variable} placeholders."
    )
    system_prompt: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="System-level prompt for the LLM."
    )
    variables: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, doc="Variable definitions."
    )
    model_provider: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    max_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(3, 2), nullable=True)
    change_notes: Mapped[str | None] = mapped_column(
        Text, nullable=True, doc="Why this version was created."
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "prompt_template_id", "version_number",
            name="uq_prompt_version",
        ),
        Index(
            "idx_prompt_versions_active",
            "prompt_template_id",
            "version_number",
            postgresql_using="btree",
        ),
    )

    prompt_template: Mapped["PromptTemplate"] = relationship(
        "PromptTemplate", back_populates="versions"
    )

    def __repr__(self) -> str:
        return (
            f"<PromptVersion template={self.prompt_template_id} "
            f"v{self.version_number}>"
        )
