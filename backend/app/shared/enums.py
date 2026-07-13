"""
shared/enums.py

Central registry for all domain enums.

Why a single file?
  - One place to look when you need to know valid values for any column.
  - Prevents duplicate definitions across domains.
  - Alembic generates a single CREATE TYPE per enum — no naming conflicts.
  - Easy to share between SQLAlchemy models and Pydantic schemas.

All enums are also defined as PostgreSQL native ENUM types via SQLAlchemy's
PgEnum. The names here must match exactly what the DB schema expects.
"""

import enum


# ---------------------------------------------------------------------------
# Job Domain Enums
# ---------------------------------------------------------------------------


class JobSourceType(str, enum.Enum):
    """
    Where the job was discovered.
    'str' base allows direct JSON serialization without .value access.
    """

    LINKEDIN = "linkedin"
    LEVER = "lever"
    GREENHOUSE = "greenhouse"
    WELLFOUND = "wellfound"
    NAUKRI = "naukri"
    INDEED = "indeed"
    MANUAL = "manual"
    OTHER = "other"


class JobStatus(str, enum.Enum):
    """Current state of a job posting."""

    ACTIVE = "active"
    EXPIRED = "expired"
    FILLED = "filled"
    UNKNOWN = "unknown"


class EmploymentType(str, enum.Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    FREELANCE = "freelance"
    INTERNSHIP = "internship"
    OTHER = "other"


class WorkMode(str, enum.Enum):
    REMOTE = "remote"
    ONSITE = "onsite"
    HYBRID = "hybrid"


# ---------------------------------------------------------------------------
# Resume Domain Enums
# ---------------------------------------------------------------------------


class ResumeParsingStatus(str, enum.Enum):
    """Lifecycle of a master resume being parsed by AI."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ResumeVersionStatus(str, enum.Enum):
    """Lifecycle state of a tailored resume version."""

    DRAFT = "draft"
    TAILORING = "tailoring"
    ATS_PENDING = "ats_pending"
    ATS_EVALUATED = "ats_evaluated"
    APPROVED = "approved"
    SUPERSEDED = "superseded"
    MAX_ITERATIONS = "max_iterations"
    FAILED = "failed"


class Proficiency(str, enum.Enum):
    """Skill proficiency level."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


# ---------------------------------------------------------------------------
# ATS Domain Enums
# ---------------------------------------------------------------------------


class ATSOptimizationStatus(str, enum.Enum):
    """State of an ATS optimization run (iterative improvement loop)."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    MAX_ITERATIONS_REACHED = "max_iterations_reached"


class KeywordImportance(str, enum.Enum):
    """How important a keyword is for a job description."""

    REQUIRED = "required"
    PREFERRED = "preferred"
    OPTIONAL = "optional"


class KeywordMatchType(str, enum.Enum):
    """How a keyword was matched between JD and resume."""

    EXACT = "exact"
    SYNONYM = "synonym"
    PARTIAL = "partial"
    MISSING = "missing"


class SuggestionCategory(str, enum.Enum):
    """Category of an ATS improvement suggestion."""

    KEYWORD = "keyword"
    FORMAT = "format"
    EXPERIENCE = "experience"
    SKILLS = "skills"
    EDUCATION = "education"
    RELEVANCE = "relevance"


class SuggestionPriority(str, enum.Enum):
    """Priority level of an improvement suggestion."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ExpectedImpact(str, enum.Enum):
    """Expected impact of applying a suggestion."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ---------------------------------------------------------------------------
# Application Domain Enums
# ---------------------------------------------------------------------------


class ApplicationStatus(str, enum.Enum):
    """
    Full lifecycle of an application from saved to final outcome.
    Order matters — it reflects the hiring funnel.
    """

    SAVED = "saved"                         # Found the job, not yet ready
    READY = "ready"                         # Resume tailored, ATS score met
    APPLIED = "applied"                     # Submitted the application
    SCREENING = "screening"                 # Recruiter screening call
    ONLINE_ASSESSMENT = "online_assessment" # Coding/personality test
    TECHNICAL_ROUND = "technical_round"     # Technical interview
    MANAGER_ROUND = "manager_round"         # Manager / hiring manager interview
    HR_ROUND = "hr_round"                   # HR / culture fit round
    OFFER = "offer"                         # Offer extended
    REJECTED = "rejected"                   # Rejected at any stage
    WITHDRAWN = "withdrawn"                 # Candidate withdrew
    ACCEPTED = "accepted"                   # Offer accepted


class ApplicationEventType(str, enum.Enum):
    """Types of events that can occur during an application lifecycle."""

    STATUS_CHANGE = "status_change"
    NOTE_ADDED = "note_added"
    DOCUMENT_UPLOADED = "document_uploaded"
    FOLLOW_UP_SENT = "follow_up_sent"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    OFFER_RECEIVED = "offer_received"
    SYSTEM_UPDATE = "system_update"
    AGENT_ACTION = "agent_action"
    EMAIL_RECEIVED = "email_received"
    EMAIL_SENT = "email_sent"


# ---------------------------------------------------------------------------
# Interview Domain Enums
# ---------------------------------------------------------------------------


class InterviewStatus(str, enum.Enum):
    """High-level status of an interview process."""

    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    WITHDRAWN = "withdrawn"


class FeedbackSource(str, enum.Enum):
    """Who provided the interview feedback."""

    SELF = "self"
    INTERVIEWER = "interviewer"
    RECRUITER = "recruiter"
    COMBINED = "combined"


class InterviewNoteType(str, enum.Enum):
    """Categorization of interview notes."""

    GENERAL = "general"
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    OFFER = "offer"
    FOLLOW_UP = "follow_up"
    COMPANY = "company"
    PREP = "prep"


class InterviewRoundType(str, enum.Enum):
    """Types of interview rounds in a hiring process."""

    RECRUITER_SCREENING = "recruiter_screening"
    HR_ROUND = "hr_round"
    TECHNICAL_PHONE = "technical_phone"
    TECHNICAL_ONSITE = "technical_onsite"
    CODING_CHALLENGE = "coding_challenge"
    SYSTEM_DESIGN = "system_design"
    BEHAVIORAL = "behavioral"
    MANAGER_ROUND = "manager_round"
    FINAL_ROUND = "final_round"
    OFFER_DISCUSSION = "offer_discussion"
    TAKE_HOME = "take_home"
    PANEL = "panel"
    OTHER = "other"


class InterviewRoundStatus(str, enum.Enum):
    """Current state of a scheduled interview round."""

    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"
    NO_SHOW = "no_show"


class InterviewOutcome(str, enum.Enum):
    """Result of a completed interview round."""

    PASSED = "passed"
    FAILED = "failed"
    PENDING = "pending"
    UNKNOWN = "unknown"


class ApplicationDocumentType(str, enum.Enum):
    """Type of document attached to an application."""

    COVER_LETTER = "cover_letter"
    RESUME = "resume"
    PORTFOLIO = "portfolio"
    WRITING_SAMPLE = "writing_sample"
    OTHER = "other"


# ---------------------------------------------------------------------------
# AI Domain Enums
# ---------------------------------------------------------------------------


class ExecutionLogStatus(str, enum.Enum):
    """Status of a single step within an agent execution."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ExecutionStepType(str, enum.Enum):
    """Type of step within an agent execution."""

    LLM_CALL = "llm_call"
    API_CALL = "api_call"
    DATA_TRANSFORM = "data_transform"
    DECISION = "decision"
    DB_WRITE = "db_write"
    FILE_READ = "file_read"
    FILE_WRITE = "file_write"


class EvaluationType(str, enum.Enum):
    """Type of AI evaluation performed."""

    ATS = "ats"
    QUALITY = "quality"
    RELEVANCE = "relevance"
    FORMAT = "format"
    KEYWORD = "keyword"
    CUSTOM = "custom"


class AgentCategory(str, enum.Enum):
    """Functional category of an AI agent."""

    RESUME = "resume"
    ATS = "ats"
    MATCHING = "matching"
    SCRAPER = "scraper"
    ANALYTICS = "analytics"
    INTERVIEW = "interview"
    RESEARCH = "research"
    ORCHESTRATOR = "orchestrator"


class AgentRunStatus(str, enum.Enum):
    """Lifecycle state of an AI agent execution."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentTriggerType(str, enum.Enum):
    """What initiated the agent run."""

    SCHEDULED = "scheduled"     # n8n cron trigger
    MANUAL = "manual"           # User triggered via UI
    EVENT = "event"             # Triggered by a system event
    WEBHOOK = "webhook"         # Triggered via external webhook
    API = "api"                 # Triggered via direct API call


class LLMProvider(str, enum.Enum):
    """Supported LLM providers."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    DEEPSEEK = "deepseek"
    GOOGLE = "google"
    MISTRAL = "mistral"
    GROQ = "groq"
    NVIDIA_NIM = "nvidia_nim"
    OLLAMA = "ollama"
    LOCAL = "local"
    OTHER = "other"


class PromptCategory(str, enum.Enum):
    """Categories for classifying prompt templates."""

    RESUME_TAILORING = "resume_tailoring"
    ATS_EVALUATION = "ats_evaluation"
    JOB_MATCHING = "job_matching"
    INTERVIEW_PREP = "interview_prep"
    COMPANY_RESEARCH = "company_research"
    COVER_LETTER = "cover_letter"
    ANALYTICS = "analytics"
    OTHER = "other"


# ---------------------------------------------------------------------------
# Analytics Domain Enums
# ---------------------------------------------------------------------------


class MetricPeriodType(str, enum.Enum):
    """Granularity of an analytics period."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


# ---------------------------------------------------------------------------
# Research Domain Enums
# ---------------------------------------------------------------------------


class ResearchType(str, enum.Enum):
    """Depth level of company research."""

    QUICK = "quick"
    STANDARD = "standard"
    DEEP = "deep"


# ---------------------------------------------------------------------------
# Tenant / Multi-tenancy Enums
# ---------------------------------------------------------------------------


class TenantPlanType(str, enum.Enum):
    """Subscription plan for a tenant."""

    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
