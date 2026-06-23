# Service Layer Architecture

**Version:** 1.0  
**Date:** 2026-06-09  
**System:** AI-Powered Job Search Operating System  
**Python:** 3.13+  
**Stack:** FastAPI, SQLAlchemy 2.0 (async), PostgreSQL 16, asyncpg

---

## Table of Contents

1. [Service Layer Overview](#section-1-service-layer-overview)
2. [Project Structure](#section-2-project-structure)
3. [Base Service Design](#section-3-base-service-design)
4. [Identity Domain Services](#section-4-identity-domain-services)
5. [Resume Domain Services](#section-5-resume-domain-services)
6. [Job Domain Services](#section-6-job-domain-services)
7. [ATS Domain Services](#section-7-ats-domain-services)
8. [Application Domain Services](#section-8-application-domain-services)
9. [Interview Domain Services](#section-9-interview-domain-services)
10. [AI Domain Services](#section-10-ai-domain-services)
11. [Research Domain Services](#section-11-research-domain-services)
12. [Analytics Domain Services](#section-12-analytics-domain-services)
13. [AI Orchestration Services](#section-13-ai-orchestration-services)
14. [Pipeline Orchestrators](#section-14-pipeline-orchestrators)
15. [Domain Event System](#section-15-domain-event-system)
16. [Exception Hierarchy](#section-16-exception-hierarchy)
17. [Transaction & Unit of Work Integration](#section-17-transaction--unit-of-work-integration)
18. [Testing Strategy](#section-18-testing-strategy)
19. [Scalability & Performance](#section-19-scalability--performance)

---

## Section 1: Service Layer Overview

### What Is a Service

A service is an **orchestrator of business operations** that sits between the API layer (routes/controllers) and the repository layer. Services encapsulate business rules, coordinate across domains, manage transaction boundaries, and produce domain events. They do not know about HTTP, authentication tokens, or request/response serialization.

In this system, every service:

- Is a **plain Python class** (no FastAPI dependency, no HTTP awareness)
- Receives a **UnitOfWork** instance at construction time for repository access
- Is **fully async** (every public method is an `async def`)
- Returns **domain models or service-specific result types**, never raw dicts or HTTP responses
- Raises **domain exceptions** (from the service layer's exception hierarchy), never HTTP status codes
- Is **stateless** beyond the UoW reference — all state is in the database or in-memory per call

### Why Services Exist

| Concern | Without Service Layer | With Service Layer |
|---------|----------------------|--------------------|
| Business rules | Spread across routes, agents, and raw SQLAlchemy calls | Centrally enforced in one place per domain |
| Cross-domain coordination | Routes call multiple repositories directly | Service orchestrates repositories + emits events |
| Transaction boundaries | Inconsistent commit patterns | UoW manages one commit per operation |
| Testability | Requires full HTTP stack | Test with UoW + mock repositories |
| Domain event publishing | Manual, inconsistent | Standardized via event bus after commit |
| Agent integration | Agents call repositories directly | Agents call services with defined contracts |
| n8n integration | Direct DB access or raw SQL | Services exposed via internal HTTP API |

### Layered Architecture

```
┌──────────────────────────────────────────────┐
│            n8n Workflows / Agents             │
│  (Call services via internal HTTP API)        │
└──────────────────┬───────────────────────────┘
                   │
┌──────────────────▼───────────────────────────┐
│         FastAPI Routes (future)               │
│  (Handle HTTP, parse requests, authenticate)  │
└──────────────────┬───────────────────────────┘
                   │
┌──────────────────▼───────────────────────────┐
│              Service Layer                     │
│  ┌────────────────────────────────────────┐   │
│  │  Domain Services                       │   │
│  │  (one per aggregate root, business     │   │
│  │   rules, cross-domain calls)           │   │
│  │                                        │   │
│  │  Domain Event Bus                      │   │
│  │  (publish/subscribe after commit)      │   │
│  │                                        │   │
│  │  Pipeline Orchestrators                │   │
│  │  (multi-step: tailor → evaluate →      │   │
│  │   iterate → submit)                    │   │
│  │                                        │   │
│  │  AI Orchestration Services             │   │
│  │  (agent run lifecycle, prompt render,  │   │
│  │   model routing, cost tracking)        │   │
│  └────────────────────────────────────────┘   │
└──────────────────┬───────────────────────────┘
                   │
┌──────────────────▼───────────────────────────┐
│           Repository Layer                    │
│  (Data access via UnitOfWork)                 │
└──────────────────┬───────────────────────────┘
                   │
┌──────────────────▼───────────────────────────┐
│           SQLAlchemy ORM + PostgreSQL         │
└──────────────────────────────────────────────┘
```

### Service Layer Principles

1. **One service per aggregate root.** Every aggregate root (User, MasterResume, ResumeVersion, Job, ATSOptimizationRun, Application, Interview, AgentRun, ApplicationMetrics) has one corresponding service.

2. **Cross-domain via event bus, not direct service calls.** When a domain operation has side effects in another domain, the service publishes a domain event. Event handlers in the target domain react asynchronously.

3. **Transaction boundary = one public service method.** Every public service method that modifies data runs within a single UoW transaction. The method commits once or rolls back entirely.

4. **Read operations never cross domains for writes.** A read service can join across domains (e.g., load an application with its job and resume), but write operations are scoped to one aggregate root per method.

5. **Services are testable without HTTP.** Unit tests instantiate a service with a mock UoW. Integration tests use a real UoW with a test database.

---

## Section 2: Project Structure

```
app/
├── services/
│   ├── __init__.py                    # Exports all services
│   │
│   ├── base/
│   │   ├── __init__.py
│   │   ├── service.py                 # AbstractService, ServiceResult
│   │   ├── errors.py                  # ServiceError hierarchy
│   │   └── events.py                  # DomainEvent, EventBus, EventHandler
│   │
│   ├── identity/
│   │   ├── __init__.py
│   │   ├── user.py                    # UserService
│   │   ├── profile.py                 # UserProfileService
│   │   └── preferences.py             # UserPreferencesService
│   │
│   ├── resume/
│   │   ├── __init__.py
│   │   ├── master.py                  # MasterResumeService
│   │   ├── version.py                 # ResumeVersionService
│   │   ├── embedding.py               # ResumeEmbeddingService
│   │   └── parsing.py                 # ResumeParsingService
│   │
│   ├── job/
│   │   ├── __init__.py
│   │   ├── job.py                     # JobService
│   │   ├── match.py                   # JobMatchService
│   │   ├── company.py                 # CompanyService
│   │   └── dedup.py                   # JobDeduplicationService
│   │
│   ├── ats/
│   │   ├── __init__.py
│   │   ├── evaluation.py              # ATSEvaluationService
│   │   └── optimization.py            # OptimizationLoopService
│   │
│   ├── application/
│   │   ├── __init__.py
│   │   ├── application.py             # ApplicationService
│   │   └── status.py                  # ApplicationStatusService
│   │
│   ├── interview/
│   │   ├── __init__.py
│   │   ├── interview.py               # InterviewService
│   │   ├── research.py                # InterviewResearchService
│   │   └── prep.py                    # InterviewPrepService
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── agent.py                   # AgentService
│   │   ├── llm.py                     # LLMService
│   │   ├── prompt.py                  # PromptService
│   │   └── cost.py                    # CostTrackingService
│   │
│   ├── research/
│   │   ├── __init__.py
│   │   └── research.py                # ResearchService
│   │
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── metrics.py                 # MetricsAggregationService
│   │   └── insights.py                # PerformanceInsightService
│   │
│   ├── orchestration/
│   │   ├── __init__.py
│   │   ├── job_pipeline.py            # JobPipelineOrchestrator
│   │   ├── resume_pipeline.py         # ResumePipelineOrchestrator
│   │   └── application_pipeline.py    # ApplicationPipelineOrchestrator
│   │
│   └── events/
│       ├── __init__.py
│       ├── bus.py                     # InProcessEventBus
│       ├── handlers.py                # All event handler registrations
│       └── handlers/
│           ├── __init__.py
│           ├── job_handlers.py        # JobDomain event handlers
│           ├── resume_handlers.py     # ResumeDomain event handlers
│           ├── ats_handlers.py        # ATSDomain event handlers
│           ├── application_handlers.py # ApplicationDomain event handlers
│           ├── interview_handlers.py  # InterviewDomain event handlers
│           ├── ai_handlers.py         # AIDomain event handlers
│           └── analytics_handlers.py  # AnalyticsDomain event handlers
│
├── core/
│   └── uow.py                         # UnitOfWork (shared with repository layer)
```

---

## Section 3: Base Service Design

### Abstract Service

```python
class AbstractService:
    """
    Base class for all domain services.
    
    Every service receives a UnitOfWork at construction time.
    The UoW provides repository instances for all domains.
    
    Subclasses define their domain-specific operations as public async methods.
    Each public method that mutates data:
      - Operates within the UoW's transaction
      - Does NOT call commit() (UoW handles this)
      - Does NOT call flush() unless it needs the generated PK before continuing
      - Raises ServiceError subclasses for business rule violations
    """

    def __init__(self, uow: UnitOfWork):
        self._uow = uow
```

### Service Result

```python
from dataclasses import dataclass, field

@dataclass
class ServiceResult[T]:
    """Standard result wrapper for all service operations."""
    success: bool
    data: T | None = None
    error: str | None = None
    events: list[DomainEvent] = field(default_factory=list)

    @classmethod
    def ok(cls, data: T, events: list[DomainEvent] | None = None) -> ServiceResult[T]:
        return cls(success=True, data=data, events=events or [])

    @classmethod
    def fail(cls, error: str) -> ServiceResult[T]:
        return cls(success=False, error=error)
```

### Unit of Work Interface (from repository architecture)

```python
class UnitOfWork:
    """
    Transaction coordinator for service layer operations.
    
    Provides access to all domain repositories.
    Manages commit/rollback at the service method boundary.
    """
    
    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *args) -> None: ...
    
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    
    # Repository accessors — one per aggregate root
    @property
    def users(self) -> UserRepository: ...
    @property
    def profiles(self) -> UserProfileRepository: ...
    @property
    def master_resumes(self) -> MasterResumeRepository: ...
    @property
    def resume_versions(self) -> ResumeVersionRepository: ...
    @property
    def jobs(self) -> JobRepository: ...
    @property
    def applications(self) -> ApplicationRepository: ...
    @property
    def interviews(self) -> InterviewRepository: ...
    @property
    def agent_runs(self) -> AgentRunRepository: ...
    @property
    def metrics(self) -> ApplicationMetricsRepository: ...
    # ... one per aggregate root (30 total)
```

---

## Section 4: Identity Domain Services

### UserService

**File:** `services/identity/user.py`

**Purpose:** Manages the user account lifecycle — registration, activation, deactivation, and authentication support.

**Uses repositories:** UserRepository, UserProfileRepository, UserPreferencesRepository

```python
class UserService(AbstractService):
    """
    Manages the user account lifecycle.
    
    Business rules enforced:
      - IR-01: Every entity must have an owning user (creates the root)
      - IR-02: Email uniqueness across the system (tenant-aware in future)
      - IR-03: Auto-apply disabled by default
      - On registration, creates User + UserProfile + UserPreferences atomically
    """

    async def create_user(
        self,
        email: str,
        password: str,
        full_name: str | None = None,
    ) -> ServiceResult[User]: ...

    async def get_user(self, user_id: uuid.UUID) -> ServiceResult[User]: ...

    async def get_user_by_email(self, email: str) -> ServiceResult[User]: ...

    async def verify_email(self, user_id: uuid.UUID) -> ServiceResult[User]: ...

    async def deactivate(self, user_id: uuid.UUID) -> ServiceResult[User]:
        """Soft-deletes the user. All owned entities cascade via FK."""
        ...

    async def update_last_login(self, user_id: uuid.UUID) -> ServiceResult[User]: ...
```

**Domain events published:**
- `UserCreated` — after registration completes
- `UserVerified` — after email verification
- `UserDeactivated` — after account soft-delete
- `UserLoginRecorded` — after last_login_at updated (for analytics)

### UserProfileService

**File:** `services/identity/profile.py`

**Purpose:** Manages the user's professional profile used for job matching and resume tailoring.

**Uses repositories:** UserProfileRepository, UserRepository

```python
class UserProfileService(AbstractService):
    """Professional profile management."""

    async def get_profile(self, user_id: uuid.UUID) -> ServiceResult[UserProfile]: ...

    async def update_profile(
        self,
        user_id: uuid.UUID,
        updates: dict,
    ) -> ServiceResult[UserProfile]:
        """Partial update of profile fields. Only provided fields are changed."""
        ...

    async def calculate_completeness(
        self, user_id: uuid.UUID
    ) -> ServiceResult[dict]:
        """
        Returns profile completeness percentage and list of missing fields.
        Used by the UI to prompt users to complete their profile.
        """
        ...
```

**Domain events published:**
- `ProfileUpdated` — when profile changes significantly (triggers re-matching)

### UserPreferencesService

**File:** `services/identity/preferences.py`

**Purpose:** Manages behavioral automation configuration.

**Uses repositories:** UserPreferencesRepository, UserBlacklistedCompanyRepository

```python
class UserPreferencesService(AbstractService):
    """Behavioral configuration for automation."""

    async def get_preferences(self, user_id: uuid.UUID) -> ServiceResult[UserPreferences]: ...

    async def update_ats_threshold(
        self, user_id: uuid.UUID, min_score: int
    ) -> ServiceResult[UserPreferences]:
        """Updates the minimum ATS score for auto-approval. Validated: 50-100."""
        ...

    async def set_auto_apply(
        self, user_id: uuid.UUID, enabled: bool
    ) -> ServiceResult[UserPreferences]:
        """
        Enables or disables auto-apply. Business rule IR-03:
        Disabled by default. Must be explicitly enabled.
        """
        ...

    async def blacklist_company(
        self, user_id: uuid.UUID, company_id: uuid.UUID, reason: str | None = None
    ) -> ServiceResult[None]:
        """
        Adds a company to the user's blacklist. Business rule IR-05:
        Blacklisted companies are respected by all agents.
        """
        ...

    async def unblacklist_company(
        self, user_id: uuid.UUID, company_id: uuid.UUID
    ) -> ServiceResult[None]: ...
```

---

## Section 5: Resume Domain Services

### MasterResumeService

**File:** `services/resume/master.py`

**Purpose:** Manages the canonical, human-authored master resume lifecycle.

**Uses repositories:** MasterResumeRepository, ResumeFileRepository

```python
class MasterResumeService(AbstractService):
    """
    Manages master resume lifecycle.
    
    Business rules enforced:
      - IR-06: Master resume is never modified by any agent
      - IR-07: Every resume version traces back to exactly one master
      - A user can have multiple master resumes (e.g., engineering vs management)
    """

    async def create_master(
        self,
        user_id: uuid.UUID,
        name: str,
        title: str | None = None,
        summary: str | None = None,
    ) -> ServiceResult[MasterResume]: ...

    async def update_master(
        self, resume_id: uuid.UUID, updates: dict
    ) -> ServiceResult[MasterResume]:
        """Only the user (or authorized agent) can update."""
        ...

    async def archive(self, resume_id: uuid.UUID) -> ServiceResult[MasterResume]:
        """Soft-deletes the master resume."""
        ...

    async def get_with_versions(
        self, resume_id: uuid.UUID
    ) -> ServiceResult[MasterResume]:
        """Returns master resume with all version history."""
        ...

    async def set_default(self, resume_id: uuid.UUID) -> ServiceResult[MasterResume]: ...
```

**Domain events published:**
- `MasterResumeCreated`
- `MasterResumeArchived`

### ResumeVersionService

**File:** `services/resume/version.py`

**Purpose:** Manages AI-generated tailored resume versions.

**Uses repositories:** ResumeVersionRepository, ResumeSectionRepository, ResumeExperienceRepository, ResumeEducationRepository, ResumeSkillRepository, ResumeVersionHistoryRepository

```python
class ResumeVersionService(AbstractService):
    """
    Manages tailored resume versions.
    
    Business rules enforced:
      - IR-08: Version targets exactly one job
      - IR-09: Version numbering scoped to (master_resume_id, job_id)
      - IR-10: Must have ATS evaluation before approval
      - IR-11: Version is immutable after use in application
      - IR-12: No fabricated experience — only rephrase/reorder
    """

    async def create_version(
        self,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        content_markdown: str,
        tailoring_notes: str | None = None,
    ) -> ServiceResult[ResumeVersion]:
        """
        Creates a new version with auto-incremented version_number
        scoped to (master_resume_id, job_id).
        """
        ...

    async def approve(
        self, version_id: uuid.UUID, approved_by: uuid.UUID | None = None
    ) -> ServiceResult[ResumeVersion]:
        """
        Approves a version for application. If ats_score >= threshold,
        auto-approves. Otherwise requires human approval.
        """
        ...

    async def get_best_for_job(
        self, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> ServiceResult[ResumeVersion | None]:
        """Returns the highest-scoring approved version for a job."""
        ...

    async def record_history(
        self,
        version_id: uuid.UUID,
        previous_status: str | None,
        new_status: str,
        change_reason: str,
        ats_score: Decimal | None = None,
        metadata_json: dict | None = None,
    ) -> ServiceResult[ResumeVersionHistory]: ...

    async def get_version_lineage(
        self, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> ServiceResult[list[ResumeVersion]]:
        """
        Returns all versions for a (master_resume, job) pair,
        ordered by version_number.
        """
        ...
```

**Domain events published:**
- `ResumeVersionCreated` — triggers ATS evaluation
- `ResumeVersionApproved` — makes version eligible for application
- `ResumeVersionSubmitted` — version used in an application (becomes immutable)

### ResumeParsingService

**File:** `services/resume/parsing.py`

**Purpose:** Extracts structured JSON content from uploaded PDF/DOCX documents.

**Uses repositories:** MasterResumeRepository, ResumeFileRepository

```python
class ResumeParsingService(AbstractService):
    """
    Parses uploaded resume files into structured content.
    
    Flow:
      1. User uploads PDF/DOCX → file stored in S3
      2. Parsing service reads file from S3
      3. LLM extracts structured content (sections, experience, education, skills)
      4. Structured content stored on MasterResume + normalized tables
      5. parsing_status updated to 'completed' or 'failed'
    """

    async def parse_resume(
        self, master_resume_id: uuid.UUID, file_content: bytes, file_type: str
    ) -> ServiceResult[MasterResume]: ...

    async def get_parsing_status(
        self, master_resume_id: uuid.UUID
    ) -> ServiceResult[str]: ...
```

**Domain events published:**
- `ResumeParsed` — triggers re-matching of active jobs

### ResumeEmbeddingService

**File:** `services/resume/embedding.py`

**Purpose:** Manages the bridge between resume versions and Qdrant vector storage.

**Uses repositories:** ResumeEmbeddingRepository, ResumeVersionRepository

```python
class ResumeEmbeddingService(AbstractService):
    """
    Creates and manages vector embeddings for resume versions.
    
    Flow:
      1. Resume version is created and approved
      2. Embedding service sends content to embedding model
      3. Vector stored in Qdrant, pointer stored in resume_embeddings
    """

    async def embed_version(
        self, resume_version_id: uuid.UUID, model: str = "nomic-embed-text"
    ) -> ServiceResult[ResumeEmbedding]: ...

    async def search_similar(
        self, query_text: str, limit: int = 10
    ) -> ServiceResult[list[ResumeVersion]]:
        """Semantic search: find resume versions similar to query text."""
        ...
```

---

## Section 6: Job Domain Services

### JobService

**File:** `services/job/job.py`

**Purpose:** Manages job posting lifecycle from discovery through expiry.

**Uses repositories:** JobRepository, JobSourceRepository, CompanyRepository

```python
class JobService(AbstractService):
    """
    Manages job posting lifecycle.
    
    Business rules enforced:
      - IR-13: Duplicate detection by (source_id, external_id, user_id)
      - IR-14: Manual jobs (no external_id) always treated as unique
      - IR-15: Raw description immutable after first storage
      - IR-16: Tech stack extracted by classification service
    """

    async def create_job(
        self,
        user_id: uuid.UUID,
        source_id: uuid.UUID,
        source_url: str,
        role_title: str,
        description_raw: str,
        company_name: str | None = None,
        external_id: str | None = None,
        **kwargs,
    ) -> ServiceResult[Job]:
        """
        Creates a new job posting with deduplication check.
        If a duplicate is detected, marks as duplicate instead of creating.
        """
        ...

    async def get_job(self, job_id: uuid.UUID) -> ServiceResult[Job]: ...

    async def get_active_jobs(
        self, user_id: uuid.UUID, page: int = 1, per_page: int = 20
    ) -> ServiceResult[list[Job]]: ...

    async def mark_expired(self, job_id: uuid.UUID) -> ServiceResult[Job]: ...

    async def mark_filled(self, job_id: uuid.UUID) -> ServiceResult[Job]: ...

    async def update_tech_stack(
        self, job_id: uuid.UUID, tech_stack: list[str]
    ) -> ServiceResult[Job]: ...
```

**Domain events published:**
- `JobDiscovered` — triggers job matching
- `JobDeduplicated` — duplicate found, suppressed from UI
- `JobExpired` — triggers application domain to flag saved apps
- `JobMatched` — after scoring against a master resume

### JobMatchService

**File:** `services/job/match.py`

**Purpose:** Computes and manages match scores between jobs and master resumes.

**Uses repositories:** JobMatchRepository, JobRepository, MasterResumeRepository

```python
class JobMatchService(AbstractService):
    """
    Manages job-to-resume matching.
    
    Business rules enforced:
      - IR-17: Match score computed per (job, master_resume) pair
      - Match is immutable — if re-scored, a new record is created
    """

    async def create_match(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        match_score: Decimal,
        score_breakdown: dict | None = None,
        matched_skills: list[str] | None = None,
        missing_skills: list[str] | None = None,
        match_reasons: list[str] | None = None,
        match_gaps: list[str] | None = None,
    ) -> ServiceResult[JobMatch]: ...

    async def get_matches_for_job(
        self, job_id: uuid.UUID
    ) -> ServiceResult[list[JobMatch]]: ...

    async def get_top_matches(
        self, user_id: uuid.UUID, limit: int = 10
    ) -> ServiceResult[list[JobMatch]]: ...

    async def record_user_interest(
        self, match_id: uuid.UUID, is_interested: bool, notes: str | None = None
    ) -> ServiceResult[JobMatch]: ...
```

### JobDeduplicationService

**File:** `services/job/dedup.py`

**Purpose:** Detects and prevents duplicate job postings.

**Uses repositories:** JobRepository

```python
class JobDeduplicationService(AbstractService):
    """
    Detects duplicate job postings by (source_id, external_id, user_id).
    
    Business rules IR-13, IR-14:
      - Duplicate if same source + same external ID + same user
      - Manual jobs (null external_id) always unique
      - Duplicates are marked, not deleted
    """

    async def check_and_mark_duplicates(
        self, job_id: uuid.UUID
    ) -> ServiceResult[bool]:
        """Returns True if job is a duplicate."""
        ...

    async def find_duplicates_for_user(
        self, user_id: uuid.UUID
    ) -> ServiceResult[list[Job]]: ...

    async def merge_duplicates(
        self, keep_job_id: uuid.UUID, remove_job_id: uuid.UUID
    ) -> ServiceResult[Job]: ...
```

### CompanyService

**File:** `services/job/company.py`

**Purpose:** Manages normalized company records across job sources.

**Uses repositories:** CompanyRepository

```python
class CompanyService(AbstractService):
    """
    Manages company deduplication and enrichment.
    
    Companies are normalized by name and deduplicated across sources.
    """

    async def find_or_create(
        self, name: str, **kwargs
    ) -> ServiceResult[Company]:
        """Finds existing company by normalized name or creates new."""
        ...

    async def search_companies(
        self, query: str, limit: int = 10
    ) -> ServiceResult[list[Company]]:
        """Full-text search across company names."""
        ...
```

---

## Section 7: ATS Domain Services

### ATSEvaluationService

**File:** `services/ats/evaluation.py`

**Purpose:** Produces and manages ATS evaluation records for resume versions.

**Uses repositories:** ATSEvaluationRepository, ResumeVersionRepository, KeywordAnalysisRepository, ImprovementSuggestionRepository

```python
class ATSEvaluationService(AbstractService):
    """
    Manages ATS evaluation lifecycle.
    
    Business rules enforced:
      - IR-18: Evaluations are immutable — never updated, never deleted
      - Immutable once created; re-evaluation = new record
    """

    async def create_evaluation(
        self,
        optimization_run_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
        iteration_number: int,
        ats_score: Decimal,
        keyword_match_score: Decimal | None = None,
        format_score: Decimal | None = None,
        relevance_score: Decimal | None = None,
        experience_match_score: Decimal | None = None,
        education_match_score: Decimal | None = None,
        threshold_score: int = 85,
        model_used: str | None = None,
        prompt_template_id: uuid.UUID | None = None,
        prompt_version: int | None = None,
        raw_llm_response: str | None = None,
        keyword_analyses: list[dict] | None = None,
        improvement_suggestions: list[dict] | None = None,
    ) -> ServiceResult[ATSEvaluation]:
        """
        Creates an immutable evaluation record.
        Updates the parent ResumeVersion's denormalized ats_score if this
        evaluation has a higher score.
        """
        ...

    async def get_evaluations_for_version(
        self, resume_version_id: uuid.UUID
    ) -> ServiceResult[list[ATSEvaluation]]: ...

    async def get_latest_evaluation(
        self, job_id: uuid.UUID, resume_version_id: uuid.UUID
    ) -> ServiceResult[ATSEvaluation | None]: ...

    async def get_keyword_analysis(
        self, evaluation_id: uuid.UUID
    ) -> ServiceResult[list[KeywordAnalysis]]: ...
```

**Domain events published:**
- `ATSEvaluationCompleted` — triggers optimization loop check

### OptimizationLoopService

**File:** `services/ats/optimization.py`

**Purpose:** Orchestrates the iterative generate → evaluate → improve loop.

**Uses repositories:** ATSOptimizationRunRepository, ATSEvaluationRepository, ResumeVersionRepository

```python
class OptimizationLoopService(AbstractService):
    """
    Orchestrates iterative resume optimization.
    
    Business rules enforced:
      - IR-19: Max 3 iterations by default, hard cap of 5
      - IR-20: MAX_ITERATIONS_REACHED is not failure — flags best version for review
      - IR-21: Target score configurable per run (50-100)
      - IR-22: No concurrent runs for same (user, job, master_resume)
    """

    async def create_run(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        target_score: int = 85,
        max_iterations: int = 3,
    ) -> ServiceResult[ATSOptimizationRun]:
        """Creates a new optimization run. Validates no concurrent run exists."""
        ...

    async def execute_iteration(
        self, run_id: uuid.UUID
    ) -> ServiceResult[ATSOptimizationRun]:
        """
        Executes one full iteration:
          1. Generate tailored resume version (via Resume Tailor Agent)
          2. Evaluate via ATS Evaluator Agent
          3. Check score against threshold
          4. If score >= target: mark COMPLETED
          5. If iterations < max: loop to step 1 (via event)
          6. If iterations == max: mark MAX_ITERATIONS_REACHED
        """
        ...

    async def get_run_status(
        self, run_id: uuid.UUID
    ) -> ServiceResult[ATSOptimizationRun]: ...

    async def cancel_run(self, run_id: uuid.UUID) -> ServiceResult[ATSOptimizationRun]:
        """Cancels a running optimization."""
        ...
```

**Domain events published:**
- `OptimizationRunCreated`
- `ATSScorePassedThreshold` — triggers version approval, user notification
- `ATSScoreFailedThreshold` — triggers next iteration or MAX_ITERATIONS
- `OptimizationRunCompleted` — triggers analytics recording
- `OptimizationRunFailed` — notifies user

---

## Section 8: Application Domain Services

### ApplicationService

**File:** `services/application/application.py`

**Purpose:** Manages the complete application lifecycle from saved through terminal state.

**Uses repositories:** ApplicationRepository, ApplicationEventRepository, ApplicationDocumentRepository, JobRepository, ResumeVersionRepository

```python
class ApplicationService(AbstractService):
    """
    Manages application lifecycle.
    
    Business rules enforced:
      - IR-23: One application per (user, job) pair
      - IR-24: Cannot submit without resume version attached
      - IR-25: Resume version must be in APPROVED state
      - IR-26: ATS score frozen at time of submission
      - IR-27: Every status change produces an ApplicationEvent
      - IR-28: ApplicationEvents are append-only
      - IR-29: Terminal states cannot be changed by agents
      - IR-30: applied_at set once, never changed
    """

    async def create_application(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID | None = None,
    ) -> ServiceResult[Application]:
        """Creates a new application in SAVED status."""
        ...

    async def submit(
        self,
        application_id: uuid.UUID,
        applied_via: str | None = None,
        application_url: str | None = None,
        cover_letter: str | None = None,
    ) -> ServiceResult[Application]:
        """
        Submits the application. Validates:
          - Resume version is attached and approved
          - ATS score is captured and frozen
          - applied_at is set (once)
        """
        ...

    async def change_status(
        self,
        application_id: uuid.UUID,
        new_status: str,
        note: str | None = None,
        changed_by: str = "user",
    ) -> ServiceResult[Application]:
        """
        Changes application status. Creates ApplicationEvent.
        Validates status transition is allowed.
        Rejects changes if in terminal state (IR-29).
        """
        ...

    async def get_application(
        self, application_id: uuid.UUID
    ) -> ServiceResult[Application]: ...

    async def get_user_applications(
        self, user_id: uuid.UUID, status: str | None = None
    ) -> ServiceResult[list[Application]]: ...

    async def attach_document(
        self,
        application_id: uuid.UUID,
        document_type: str,
        s3_bucket: str,
        s3_key: str,
        filename: str,
    ) -> ServiceResult[ApplicationDocument]: ...
```

**Domain events published:**
- `ApplicationCreated` — triggers notification to user
- `ApplicationSubmitted` — triggers analytics, notification
- `ApplicationStatusChanged` — triggers interview creation (on SCREENING), analytics
- `OfferReceived` — triggers congratulatory notification

### ApplicationStatusService

**File:** `services/application/status.py`

**Purpose:** Enforces valid status transitions with an explicit state machine.

**Uses repositories:** ApplicationRepository, ApplicationEventRepository

```python
class ApplicationStatusService(AbstractService):
    """
    Enforces the application status state machine.
    
    Valid transitions (from domain_model.md Section 6.4):
      saved → ready
      ready → applied | withdrawn
      applied → screening | rejected
      screening → online_assessment | technical_round | rejected
      online_assessment → technical_round | rejected
      technical_round → manager_round | hr_round | rejected
      manager_round → hr_round | offer | rejected
      hr_round → offer | rejected
      offer → accepted | withdrawn | rejected
    """

    VALID_TRANSITIONS: dict[str, set[str]] = {
        "saved": {"ready"},
        "ready": {"applied", "withdrawn"},
        "applied": {"screening", "rejected"},
        "screening": {"online_assessment", "technical_round", "rejected"},
        "online_assessment": {"technical_round", "rejected"},
        "technical_round": {"manager_round", "hr_round", "rejected"},
        "manager_round": {"hr_round", "offer", "rejected"},
        "hr_round": {"offer", "rejected"},
        "offer": {"accepted", "withdrawn", "rejected"},
    }

    TERMINAL_STATES: set[str] = {"accepted", "rejected", "withdrawn"}

    async def validate_transition(
        self, current_status: str, new_status: str, changed_by: str = "user"
    ) -> ServiceResult[bool]:
        """
        Validates a status transition.
        Raises InvalidStatusTransition if not allowed.
        """
        ...

    async def get_allowed_transitions(
        self, current_status: str
    ) -> ServiceResult[list[str]]:
        """Returns valid next states from the current status."""
        ...

    async def get_funnel_summary(
        self, user_id: uuid.UUID
    ) -> ServiceResult[dict[str, int]]:
        """Returns count of applications per status for the user."""
        ...
```

---

## Section 9: Interview Domain Services

### InterviewService

**File:** `services/interview/interview.py`

**Purpose:** Manages the interview process lifecycle for an application.

**Uses repositories:** InterviewRepository, InterviewRoundRepository, InterviewFeedbackRepository, InterviewNoteRepository

```python
class InterviewService(AbstractService):
    """
    Manages interview process lifecycle.
    
    Business rules enforced:
      - IR-31: Interview created when Application → SCREENING
      - IR-32: One interview per application
      - IR-33: Rounds ordered; round N+1 requires round N scheduled
      - IR-34: Feedback only for COMPLETED rounds
      - IR-35: Company research linked to Interview, not individual rounds
    """

    async def create_interview(
        self, application_id: uuid.UUID, user_id: uuid.UUID
    ) -> ServiceResult[Interview]:
        """Creates an Interview when application reaches SCREENING."""
        ...

    async def add_round(
        self,
        interview_id: uuid.UUID,
        round_type: str,
        round_number: int,
        scheduled_at: datetime | None = None,
    ) -> ServiceResult[InterviewRound]:
        """Adds a round. Validates round_number ordering."""
        ...

    async def complete_round(
        self,
        round_id: uuid.UUID,
        outcome: str,
        feedback: dict | None = None,
    ) -> ServiceResult[InterviewRound]:
        """Marks a round as completed and optionally records feedback."""
        ...

    async def record_feedback(
        self,
        round_id: uuid.UUID,
        technical_rating: int | None = None,
        communication_rating: int | None = None,
        cultural_fit_rating: int | None = None,
        overall_rating: int | None = None,
        notes: str | None = None,
    ) -> ServiceResult[InterviewFeedback]: ...

    async def get_interview_with_rounds(
        self, interview_id: uuid.UUID
    ) -> ServiceResult[Interview]: ...
```

**Domain events published:**
- `InterviewCreated` — triggers research agent
- `InterviewRoundScheduled` — triggers calendar notification
- `InterviewRoundCompleted` — triggers application status check (rejection → update app)
- `InterviewFeedbackRecorded` — triggers analytics aggregation

### InterviewResearchService

**File:** `services/interview/research.py`

**Purpose:** Orchestrates AI-generated company research.

**Uses repositories:** InterviewRepository, CompanyResearchRepository, CompanyRepository

```python
class InterviewResearchService(AbstractService):
    """
    Generates company research for an interview process.
    
    Delegate to AI domain to call the LLM, then store the structured result.
    """

    async def generate_research(
        self, interview_id: uuid.UUID
    ) -> ServiceResult[CompanyResearch]:
        """
        Triggers AI agent to research the company.
        Research includes: culture, tech stack, recent news, interview process.
        """
        ...

    async def refresh_research(
        self, research_id: uuid.UUID
    ) -> ServiceResult[CompanyResearch]:
        """Refreshes research older than 30 days."""
        ...
```

### InterviewPrepService

**File:** `services/interview/prep.py`

**Purpose:** Generates AI-powered interview preparation materials.

**Uses repositories:** InterviewRepository, InterviewPreparationRepository

```python
class InterviewPrepService(AbstractService):
    """
    Generates interview preparation materials.
    
    Combines: job description + company research + user's resume + past interview feedback
    """

    async def generate_prep(
        self, interview_id: uuid.UUID
    ) -> ServiceResult[InterviewPreparation]:
        """
        Generates: key topics, expected questions, suggested answers,
        behavioral stories (STAR format), questions to ask the interviewer.
        """
        ...
```

---

## Section 10: AI Domain Services

### AgentService

**File:** `services/ai/agent.py`

**Purpose:** Manages the AI agent execution lifecycle.

**Uses repositories:** AgentRunRepository, LLMResponseRepository, AgentRepository

```python
class AgentService(AbstractService):
    """
    Manages AI agent execution lifecycle.
    
    Business rules enforced:
      - IR-36: Agent run created in PENDING before execution begins
      - IR-37: Completed run must have tokens, cost, duration captured
      - IR-40: LLMResponse always linked to an agent run
    """

    async def create_run(
        self,
        user_id: uuid.UUID | None,
        agent_name: str,
        input_payload: dict | None = None,
        trigger_type: str | None = None,
        trigger_source: str | None = None,
        workflow_id: str | None = None,
    ) -> ServiceResult[AgentRun]:
        """Creates an agent run in PENDING state before execution."""
        ...

    async def start_run(self, run_id: uuid.UUID) -> ServiceResult[AgentRun]: ...

    async def complete_run(
        self,
        run_id: uuid.UUID,
        output_payload: dict | None = None,
        tokens_input: int | None = None,
        tokens_output: int | None = None,
        cost_usd: Decimal | None = None,
        duration_ms: int | None = None,
    ) -> ServiceResult[AgentRun]: ...

    async def fail_run(
        self,
        run_id: uuid.UUID,
        error_message: str,
        error_trace: str | None = None,
    ) -> ServiceResult[AgentRun]: ...

    async def cancel_run(self, run_id: uuid.UUID) -> ServiceResult[AgentRun]: ...

    async def record_llm_response(
        self,
        run_id: uuid.UUID,
        model_provider: str,
        model_name: str,
        system_prompt: str | None = None,
        user_prompt: str | None = None,
        response_text: str | None = None,
        response_json: dict | None = None,
        tokens_input: int | None = None,
        tokens_output: int | None = None,
        cost_usd: Decimal | None = None,
        latency_ms: int | None = None,
        finish_reason: str | None = None,
    ) -> ServiceResult[LLMResponse]:
        """Records a single LLM call within an agent run."""
        ...
```

**Domain events published:**
- `AgentRunStarted`
- `AgentRunCompleted` — triggers cost analytics
- `AgentRunFailed` — triggers retry evaluation, user notification

### LLMService

**File:** `services/ai/llm.py`

**Purpose:** Abstracts LLM API calls behind a unified interface.

**Uses repositories:** AgentRunRepository, LLMResponseRepository

```python
class LLMService(AbstractService):
    """
    Unified interface for LLM API calls.
    
    Supports multiple providers: OpenAI, Anthropic, DeepSeek, Ollama (local).
    Handles prompt rendering, API call, response parsing, and recording.
    """

    async def call(
        self,
        agent_run_id: uuid.UUID | None,
        prompt_template_id: uuid.UUID | None,
        variables: dict | None = None,
        system_prompt: str | None = None,
        user_prompt: str | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> ServiceResult[LLMResponse]:
        """
        Full LLM call pipeline:
          1. Resolve prompt from template if template_id provided
          2. Call the LLM provider
          3. Record response in llm_responses
          4. Calculate and record cost
          5. Return the LLMResponse
        """
        ...
```

### PromptService

**File:** `services/ai/prompt.py`

**Purpose:** Manages the prompt template library.

**Uses repositories:** PromptTemplateRepository, PromptVersionRepository

```python
class PromptService(AbstractService):
    """
    Manages prompt templates and versions.
    
    Business rules enforced:
      - IR-38: is_active=False templates never used by agents
      - IR-39: Templates never deleted — retired by setting is_active=False
    """

    async def get_active_template(
        self, name: str
    ) -> ServiceResult[PromptTemplate]: ...

    async def create_template(
        self,
        name: str,
        template_text: str,
        category: str,
        variables: list[str] | None = None,
        model_provider: str | None = None,
        model_name: str | None = None,
    ) -> ServiceResult[PromptTemplate]: ...

    async def update_template(
        self, template_id: uuid.UUID, template_text: str
    ) -> ServiceResult[PromptTemplate]:
        """
        Creates a new version when template text changes.
        Previous version remains in prompt_versions table.
        """
        ...

    async def render(
        self, template_id: uuid.UUID, variables: dict
    ) -> ServiceResult[str]:
        """Resolves template variables with provided values."""
        ...
```

### CostTrackingService

**File:** `services/ai/cost.py`

**Purpose:** Calculates and tracks LLM usage costs.

```python
class CostTrackingService(AbstractService):
    """
    Calculates LLM costs from token usage and model pricing.
    
    Pricing is read from configuration (not hardcoded) to support:
      - Per-model pricing changes
      - Local model cost estimation (electricity, hardware amortization)
      - Tiered pricing by provider
    """

    PRICING_TABLE: dict[str, dict[str, Decimal]] = {
        "openai/gpt-4o": {"input": Decimal("0.000005"), "output": Decimal("0.000015")},
        "openai/gpt-4o-mini": {"input": Decimal("0.00000015"), "output": Decimal("0.0000006")},
        "anthropic/claude-3.5-sonnet": {"input": Decimal("0.000003"), "output": Decimal("0.000015")},
        "deepseek/deepseek-chat": {"input": Decimal("0.00000027"), "output": Decimal("0.0000011")},
        "local/*": {"input": Decimal("0"), "output": Decimal("0")},
    }

    async def calculate_cost(
        self, provider: str, model: str, input_tokens: int, output_tokens: int
    ) -> ServiceResult[Decimal]:
        """Looks up pricing and calculates cost in USD."""
        ...

    async def get_user_cost_summary(
        self, user_id: uuid.UUID, period_start: datetime, period_end: datetime
    ) -> ServiceResult[dict]: ...
```

---

## Section 11: Research Domain Services

### ResearchService

**File:** `services/research/research.py`

**Purpose:** Generates and manages company research and market intelligence.

**Uses repositories:** CompanyResearchRepository, InterviewPreparationRepository, MarketIntelligenceRepository

```python
class ResearchService(AbstractService):
    """
    Generates AI-powered research and interview preparation materials.
    
    In V1, research is linked to interviews. In future, it becomes its own domain
    with persistent company profiles.
    """

    async def generate_company_research(
        self, interview_id: uuid.UUID, company_id: uuid.UUID
    ) -> ServiceResult[CompanyResearch]:
        """
        Generates comprehensive company research:
        - Company overview (mission, products, market position)
        - Tech stack and engineering culture
        - Recent news and developments
        - Interview process signals from Glassdoor/community
        """
        ...

    async def generate_interview_prep(
        self,
        interview_id: uuid.UUID,
        job_description: str,
        company_research_id: uuid.UUID | None = None,
    ) -> ServiceResult[InterviewPreparation]:
        """
        Generates interview preparation materials:
        - Key topics to study
        - Expected questions with suggested answers
        - Behavioral stories (STAR format) mapped from user experience
        - Questions to ask the interviewer
        """
        ...

    async def generate_market_intelligence(
        self, company_id: uuid.UUID, role_title: str
    ) -> ServiceResult[MarketIntelligence]:
        """
        Generates market intelligence for a company + role:
        - Salary benchmarks
        - Role seniority distribution
        - Common interview process patterns
        """
        ...
```

---

## Section 12: Analytics Domain Services

### MetricsAggregationService

**File:** `services/analytics/metrics.py`

**Purpose:** Computes pre-aggregated performance metrics from raw data.

**Uses repositories:** ApplicationMetricsRepository, ResumeMetricsRepository, ATSMetricsRepository, InterviewMetricsRepository, AgentMetricsRepository

```python
class MetricsAggregationService(AbstractService):
    """
    Aggregates raw operational data into pre-computed metrics.
    
    Business rules enforced:
      - IR-41: Analytics records are derived — never manually created
      - IR-42: One record per (user, period_type, period_start)
      - Designed to run nightly via cron/scheduler
    """

    async def aggregate_daily(self, user_id: uuid.UUID, date: date) -> ServiceResult[ApplicationMetrics]:
        """
        Computes daily metrics:
          - Jobs found, matched, applied, screened, interviewed, offered
          - Average ATS score for applications submitted today
          - Response rate, callback rate
        """
        ...

    async def aggregate_weekly(
        self, user_id: uuid.UUID, week_start: date
    ) -> ServiceResult[ApplicationMetrics]: ...

    async def aggregate_monthly(
        self, user_id: uuid.UUID, month_start: date
    ) -> ServiceResult[ApplicationMetrics]: ...

    async def aggregate_all(self, user_id: uuid.UUID) -> ServiceResult[dict]:
        """Aggregates all period types for a user. Called on first dashboard load."""
        ...

    async def get_latest_metrics(
        self, user_id: uuid.UUID, period_type: str = "weekly"
    ) -> ServiceResult[ApplicationMetrics]: ...
```

### PerformanceInsightService

**File:** `services/analytics/insights.py`

**Purpose:** Produces human-readable insights from aggregated metrics.

```python
class PerformanceInsightService(AbstractService):
    """
    Analyzes metrics data to produce actionable insights.
    
    Insights help the user understand:
      - Which resume versions perform best
      - Which keywords correlate with callbacks
      - Which companies are most responsive
      - Where the funnel is leaking
    """

    async def get_best_performing_resume(
        self, user_id: uuid.UUID
    ) -> ServiceResult[dict]:
        """
        Identifies the resume version with highest callback rate.
        Business rule IR-43: Minimum 3 applications required.
        """
        ...

    async def get_top_keywords(
        self, user_id: uuid.UUID, limit: int = 20
    ) -> ServiceResult[list[dict]]:
        """
        Returns ranked list of keywords that appear in successful applications.
        Keyword = (keyword, frequency, callback_rate, match_score_avg)
        """
        ...

    async def get_funnel_analysis(
        self, user_id: uuid.UUID
    ) -> ServiceResult[dict]:
        """
        Returns funnel conversion rates with stage-by-stage breakdown.
        Identifies the biggest drop-off stages.
        """
        ...
```

**Domain events published:**
- `MetricsCalculated` — triggers notification (weekly report)
- `InsightGenerated` — triggers self-learning agent (future)

---

## Section 13: AI Orchestration Services

### AgentRunFactory

**File:** `services/orchestration/agent_factory.py`

**Purpose:** Creates and initializes AgentRun records with proper context before agent execution begins.

```python
class AgentRunFactory:
    """
    Factory for creating agent runs with consistent initialization.
    
    Ensures:
      - Run is created in PENDING state (IR-36)
      - Input payload is captured before execution
      - Proper context (user_id, trigger_type, workflow_id) is set
      - AgentRun record can be referenced by child LLMResponse records
    """

    @staticmethod
    async def create_resume_tailor_run(
        agent_service: AgentService,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        iteration_number: int,
    ) -> ServiceResult[AgentRun]:
        """Creates a standard Resume Tailor agent run with context."""
        ...

    @staticmethod
    async def create_ats_evaluator_run(
        agent_service: AgentService,
        user_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        job_id: uuid.UUID,
    ) -> ServiceResult[AgentRun]:
        """Creates a standard ATS Evaluator agent run with context."""
        ...

    @staticmethod
    async def create_job_matcher_run(
        agent_service: AgentService,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        master_resume_id: uuid.UUID,
    ) -> ServiceResult[AgentRun]:
        """Creates a standard Job Matcher agent run with context."""
        ...
```

### LLM Provider Router (Future)

**File:** `services/orchestration/provider_router.py`

**Purpose:** Routes LLM calls to the appropriate provider based on task, cost, and availability.

```python
class ProviderRouter(AbstractService):
    """
    Routes LLM calls to the optimal provider.
    
    Strategy:
      - High-cost, high-quality tasks (tailoring, evaluation) → GPT-4o / Claude 3.5
      - Medium-cost tasks (matching, classification) → GPT-4o-mini / DeepSeek
      - Low-cost, high-volume tasks (parsing, extraction) → Local (Ollama)
      - Fallback chain: Primary → Secondary → Error
    
    Configuration:
      - Provider settings stored in app/config.py or llm_provider_configs table
      - Cost thresholds and routing rules configurable per deployment
    """

    async def get_provider_for_task(
        self, task: str, priority: str = "balanced"
    ) -> tuple[str, str]:
        """
        Returns (provider, model_name) for the given task.
        
        priority options:
          - "quality": Best performing model regardless of cost
          - "balanced": Best value for the task type
          - "cost": Cheapest model that meets minimum requirements
        """
        ...

    async def call_with_fallback(
        self,
        task: str,
        system_prompt: str,
        user_prompt: str,
        max_retries: int = 3,
    ) -> ServiceResult[LLMResponse]:
        """
        Calls the LLM with automatic retry and fallback.
        Cycles through provider options if primary is unavailable.
        """
        ...
```

---

## Section 14: Pipeline Orchestrators

### JobPipelineOrchestrator

**File:** `services/orchestration/job_pipeline.py`

**Purpose:** Orchestrates the end-to-end job discovery, matching, and surfacing pipeline.

```python
class JobPipelineOrchestrator(AbstractService):
    """
    Orchestrates: Discover → Deduplicate → Classify → Match → Surface
    
    Called by:
      - Job Scout Agent when it finds new jobs
      - Scheduled cron (nightly)
      - Manual user trigger
    
    Flow:
      1. Store discovered job (raw)
      2. Deduplicate against existing records
      3. If duplicate → mark as duplicate, stop
      4. If unique → classify (extract tech stack, level, work mode)
      5. Match against user's active master resumes
      6. Surface matched jobs to the user
    """

    async def process_discovered_job(
        self, job_data: dict
    ) -> ServiceResult[Job]:
        """Full pipeline for a single discovered job."""
        ...

    async def process_batch(
        self, jobs_data: list[dict]
    ) -> ServiceResult[list[Job]]:
        """Batch process multiple discovered jobs."""
        ...
```

### ResumePipelineOrchestrator

**File:** `services/orchestration/resume_pipeline.py`

**Purpose:** Orchestrates: Parse → Structure → Embed → Tailor → Evaluate → Approve

```python
class ResumePipelineOrchestrator(AbstractService):
    """
    Orchestrates the complete resume lifecycle pipeline.
    
    Called by:
      - User uploads a new resume
      - User initiates tailoring for a specific job
      - Optimization loop requests a new iteration
    
    Flow:
      1. Master resume uploaded → parse into structured JSON
      2. Structured content stored in normalized tables
      3. (Optional) Embed resume content for semantic search
      4. When tailoring: create new ResumeVersion for a specific job
      5. Trigger ATS evaluation
      6. If score >= threshold → auto-approve
      7. If score < threshold → iterate (via optimization loop)
    """

    async def process_upload(
        self, user_id: uuid.UUID, file_content: bytes, filename: str
    ) -> ServiceResult[MasterResume]:
        """Full pipeline: upload → parse → structure → store."""
        ...

    async def process_tailor(
        self,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        target_score: int = 85,
    ) -> ServiceResult[ResumeVersion]:
        """
        Full tailoring pipeline for a specific job.
        Creates a new resume version and triggers the optimization loop.
        """
        ...
```

### ApplicationPipelineOrchestrator

**File:** `services/orchestration/application_pipeline.py`

**Purpose:** Orchestrates: Approve → Submit → Track → Follow-up

```python
class ApplicationPipelineOrchestrator(AbstractService):
    """
    Orchestrates the application submission pipeline.
    
    Called by:
      - User approves an application for submission
      - Auto-apply agent (if auto-apply is enabled)
    
    Flow:
      1. Verify application is in READY state
      2. Verify resume version is APPROVED
      3. Capture frozen ATS score
      4. Submit application via appropriate channel
      5. Set applied_at timestamp
      6. Create ApplicationSubmitted event
      7. On status change: update tracking, trigger interview creation if SCREENING
    """

    async def process_submission(
        self, application_id: uuid.UUID
    ) -> ServiceResult[Application]:
        """
        Full submission pipeline.
        Validates all preconditions before submitting.
        """
        ...
```

---

## Section 15: Domain Event System

### InProcessEventBus

**File:** `services/events/bus.py`

**Purpose:** Synchronous, in-process event bus for domain events. Events are published after the UoW commits, ensuring events are only fired on successful transactions.

```python
from dataclasses import dataclass
from typing import Callable, Awaitable

type EventHandler = Callable[..., Awaitable[None]]

@dataclass
class DomainEvent:
    """Base class for all domain events."""
    event_type: str
    aggregate_id: uuid.UUID
    user_id: uuid.UUID | None
    data: dict
    occurred_at: datetime = field(default_factory=utcnow)


class EventBus:
    """
    Synchronous in-process event bus.
    
    Handlers are registered at startup and dispatched after successful commits.
    Events are delivered within the same process (not via message queue in V1).
    
    Future: Replace with n8n webhook or message queue (RabbitMQ/Redis) for
    cross-process event delivery.
    """

    _handlers: dict[str, list[EventHandler]] = {}

    @classmethod
    def register(cls, event_type: str, handler: EventHandler) -> None:
        """Register a handler for an event type."""
        cls._handlers.setdefault(event_type, []).append(handler)

    @classmethod
    async def dispatch(cls, event: DomainEvent) -> None:
        """Dispatch an event to all registered handlers."""
        for handler in cls._handlers.get(event.event_type, []):
            try:
                await handler(event)
            except Exception:
                # Log and continue — one handler failure should not
                # prevent other handlers from receiving the event
                logger.exception(f"Event handler failed for {event.event_type}")

    @classmethod
    def clear(cls) -> None:
        """Clear all handlers. Used in testing."""
        cls._handlers.clear()
```

### Event Handler Registration

**File:** `services/events/handlers.py`

All event handlers are registered in `handlers.py` which is called at application startup:

```python
def register_event_handlers() -> None:
    """Register all domain event handlers at startup."""
    # Job Domain
    EventBus.register("job_discovered", job_handlers.on_job_discovered)
    EventBus.register("job_expired", job_handlers.on_job_expired)

    # Resume Domain
    EventBus.register("resume_version_created", resume_handlers.on_resume_version_created)
    EventBus.register("resume_version_approved", resume_handlers.on_resume_version_approved)

    # ATS Domain
    EventBus.register("ats_evaluation_completed", ats_handlers.on_ats_evaluation_completed)
    EventBus.register("ats_score_passed_threshold", ats_handlers.on_score_passed_threshold)

    # Application Domain
    EventBus.register("application_created", application_handlers.on_application_created)
    EventBus.register("application_submitted", application_handlers.on_application_submitted)
    EventBus.register("application_status_changed", application_handlers.on_application_status_changed)

    # Interview Domain
    EventBus.register("interview_created", interview_handlers.on_interview_created)
    EventBus.register("interview_round_completed", interview_handlers.on_round_completed)

    # AI Domain
    EventBus.register("agent_run_completed", ai_handlers.on_agent_run_completed)
    EventBus.register("agent_run_failed", ai_handlers.on_agent_run_failed)

    # Analytics Domain
    EventBus.register("metrics_calculated", analytics_handlers.on_metrics_calculated)
```

### Event Flow Example: Resume Tailoring + Optimization

```
1. User initiates tailoring for (job, master_resume)
2. ResumePipelineOrchestrator.process_tailor() called
3. Resume Tailor Agent generates new ResumeVersion
4. ResumeVersionService.create_version()
   └── EventBus.publish(ResumeVersionCreated)
5. ATSEvaluationService.create_evaluation()
   └── EventBus.publish(ATSEvaluationCompleted)
6. OptimizationLoopService checks score:
   ├── Score >= target:
   │   └── EventBus.publish(ATSScorePassedThreshold)
   │   └── ResumeVersionService.approve() (auto-approve)
   └── Score < target, iterations remain:
       └── EventBus.publish(ATSScoreFailedThreshold)
       └→ Resume Tailor Agent generates v2 (loops to step 3)
   └── Score < target, max iterations:
       └── OptimizationRun → MAX_ITERATIONS_REACHED
       └── EventBus.publish(OptimizationRunCompleted)
       └── User notified to review
```

---

## Section 16: Exception Hierarchy

### Service Error Classes

**File:** `services/base/errors.py`

```python
class ServiceError(Exception):
    """Base exception for all service layer errors."""
    def __init__(self, message: str, code: str | None = None):
        self.message = message
        self.code = code or "service_error"
        super().__init__(self.message)


class NotFoundError(ServiceError):
    """Entity not found."""
    def __init__(self, entity_type: str, entity_id: uuid.UUID):
        super().__init__(
            message=f"{entity_type} with id {entity_id} not found",
            code="not_found",
        )


class ValidationError(ServiceError):
    """Business rule violation."""
    def __init__(self, message: str, field: str | None = None):
        super().__init__(message=message, code="validation_error")
        self.field = field


class InvalidStatusTransition(ValidationError):
    """Invalid state transition."""
    def __init__(self, current: str, target: str, entity: str = "entity"):
        super().__init__(
            message=f"Cannot transition {entity} from '{current}' to '{target}'",
            field="status",
        )


class ConcurrencyError(ServiceError):
    """Concurrent operation conflict."""
    def __init__(self, message: str = "Concurrent modification detected"):
        super().__init__(message=message, code="concurrency_error")


class DuplicateError(ServiceError):
    """Entity already exists."""
    def __init__(self, entity_type: str, constraint: str):
        super().__init__(
            message=f"{entity_type} violates unique constraint: {constraint}",
            code="duplicate_error",
        )


class ForbiddenError(ServiceError):
    """Operation not permitted by business rules."""
    def __init__(self, message: str):
        super().__init__(message=message, code="forbidden")


class AgentExecutionError(ServiceError):
    """AI agent execution failure."""
    def __init__(self, agent_run_id: uuid.UUID, error_message: str):
        super().__init__(
            message=f"Agent run {agent_run_id} failed: {error_message}",
            code="agent_execution_error",
        )
        self.agent_run_id = agent_run_id


class ExternalServiceError(ServiceError):
    """External service (LLM, S3, etc.) unavailable or returned error."""
    def __init__(self, service: str, detail: str):
        super().__init__(
            message=f"External service '{service}' error: {detail}",
            code="external_service_error",
        )
```

### Error Handling Pattern in Services

```python
# In service methods:
async def approve(self, version_id: uuid.UUID) -> ServiceResult[ResumeVersion]:
    version = await self._uow.resume_versions.get(version_id)
    if version is None:
        raise NotFoundError("ResumeVersion", version_id)

    if version.is_approved:
        raise ValidationError("Resume version is already approved")

    if version.status == "draft":
        raise InvalidStatusTransition(version.status, "approved", "ResumeVersion")

    # ... approve logic

    return ServiceResult.ok(version)
```

---

## Section 17: Transaction & Unit of Work Integration

### Unit of Work in Service Layer

Services use the same `UnitOfWork` defined in the repository architecture. Each public service method opens a UoW, operates within it, and commits on success:

```python
class ExampleService(AbstractService):
    """Example service showing UoW usage pattern."""

    async def complex_operation(self, user_id: uuid.UUID) -> ServiceResult[SomeEntity]:
        """
        Multi-repository operation within a single transaction.
        
        The UoW ensures:
          - All operations share the same session
          - Commit is atomic — all or nothing
          - On failure, rollback is automatic
          - Domain events are published after commit
        """
        # Repositories are accessed through the UoW
        user = await self._uow.users.get(user_id)
        if user is None:
            raise NotFoundError("User", user_id)

        # Create entity
        entity = SomeEntity(user_id=user_id, ...)
        await self._uow.some_repo.add(entity)

        # Create related record
        related = RelatedEntity(entity_id=entity.id, ...)
        await self._uow.related_repo.add(related)

        # Update parent
        user.some_counter += 1
        await self._uow.users.update(user)

        # Commit happens automatically when UoW context exits
        # Domain events are published after successful commit

        return ServiceResult.ok(entity)
```

### Usage from FastAPI Routes (Future)

```python
@app.post("/applications/{id}/submit")
async def submit_application(
    id: uuid.UUID,
    uow: UnitOfWork = Depends(get_uow),
):
    service = ApplicationService(uow)
    result = await service.submit(application_id=id)
    await uow.commit()
    # Events are dispatched here after successful commit
    return result.data
```

### Usage from AI Agents

```python
@app.post("/internal/agents/tailor")
async def agent_tailor_resume(
    request: AgentTailorRequest,
    uow: UnitOfWork = Depends(get_internal_uow),
):
    """
    Internal API for AI agents.
    No authentication — accessed only from within the cluster or via mTLS.
    """
    service = ResumeVersionService(uow)
    result = await service.create_version(
        master_resume_id=request.master_resume_id,
        job_id=request.job_id,
        content_markdown=request.content,
        tailoring_notes=request.tailoring_notes,
    )
    await uow.commit()
    return result.data
```

### Usage from n8n Workflows

```python
@app.post("/internal/n8n/generate-metrics")
async def n8n_generate_metrics(
    request: MetricsRequest,
    uow: UnitOfWork = Depends(get_internal_uow),
):
    """
    Internal API called by n8n scheduled workflows.
    n8n never accesses the database directly — it calls services.
    """
    service = MetricsAggregationService(uow)
    result = await service.aggregate_daily(
        user_id=request.user_id,
        date=request.date,
    )
    await uow.commit()
    return result.data
```

### Transaction Boundaries Summary

| Caller | Transaction Start | Transaction End | Commit Trigger |
|--------|------------------|------------------|----------------|
| FastAPI route | `get_db()` creates session | Route returns | `get_db()` calls `session.commit()` |
| AI Agent | Internal API endpoint creates session | Agent returns result | Endpoint calls `uow.commit()` |
| n8n workflow | n8n calls internal HTTP API | API response | API endpoint calls `uow.commit()` |
| Background task | `get_background_session()` | Task completes | Session context manager commits |
| Unit test | Test creates UoW | Test asserts | Test calls `uow.commit()` explicitly |

---

## Section 18: Testing Strategy

### Unit Testing Services (Mock UoW)

```python
@pytest.mark.asyncio
async def test_approve_resume_version():
    """Test that approving a valid version works."""
    # Arrange
    uow = MockUnitOfWork()
    version_id = uuid.uuid4()
    version = ResumeVersion(id=version_id, status="ats_evaluated", ats_score=Decimal("88"))
    uow.resume_versions.get.return_value = version

    service = ResumeVersionService(uow)

    # Act
    result = await service.approve(version_id=version_id)

    # Assert
    assert result.success is True
    assert result.data.is_approved is True
    uow.resume_versions.update.assert_called_once_with(version)


@pytest.mark.asyncio
async def test_approve_already_approved():
    """Test that approving an already-approved version raises."""
    # Arrange
    uow = MockUnitOfWork()
    version = ResumeVersion(id=uuid.uuid4(), status="approved", is_approved=True)
    uow.resume_versions.get.return_value = version

    service = ResumeVersionService(uow)

    # Act & Assert
    with pytest.raises(ValidationError, match="already approved"):
        await service.approve(version_id=version.id)
```

### Integration Testing Services (Real UoW + Test DB)

```python
@pytest.mark.asyncio
async def test_create_application_integration(db_session: AsyncSession):
    """Integration test with real repositories."""
    # Arrange
    uow = UnitOfWork(db_session)
    service = ApplicationService(uow)

    user = User(id=uuid.uuid4(), email="test@example.com", hashed_password="pwd")
    job = Job(id=uuid.uuid4(), user_id=user.id, role_title="Engineer", ...)
    resume = ResumeVersion(id=uuid.uuid4(), master_resume_id=..., job_id=job.id, ...)
    db_session.add_all([user, job, resume])
    await db_session.flush()

    # Act
    result = await service.create_application(
        user_id=user.id, job_id=job.id, resume_version_id=resume.id
    )
    await uow.commit()

    # Assert
    assert result.success is True
    assert result.data.status == "saved"
    assert result.data.user_id == user.id
```

### Event Handler Testing

```python
@pytest.mark.asyncio
async def test_ats_evaluation_triggers_optimization_check():
    """Test that ATSEvaluationCompleted triggers the optimization loop check."""
    # Arrange
    events_received = []

    async def mock_handler(event: DomainEvent):
        events_received.append(event)

    EventBus.register("ats_evaluation_completed", mock_handler)

    # Act
    event = DomainEvent(
        event_type="ats_evaluation_completed",
        aggregate_id=evaluation_id,
        user_id=user_id,
        data={"run_id": str(run_id), "score": 88, "threshold": 85},
    )
    await EventBus.dispatch(event)

    # Assert
    assert len(events_received) == 1
    assert events_received[0].data["score"] == 88
```

### Test Categories

| Test Type | What It Tests | Dependencies | Speed |
|-----------|--------------|--------------|-------|
| Unit | Service method with mock UoW | MockUoW, mock repos | Fast |
| Integration | Service + real repos with test DB | Test database, migrations | Medium |
| Event | Event handler reactions | EventBus, mock UoW | Fast |
| Pipeline | Full orchestrator flow | Mock domains, mock AI | Medium |
| E2E | Full system (via HTTP) | Full stack | Slow |

---

## Section 19: Scalability & Performance

### Service Layer Performance Patterns

| Pattern | When | Implementation |
|---------|------|----------------|
| **Bulk operations** | Processing batches of discovered jobs | `JobPipelineOrchestrator.process_batch()` uses chunked repository writes |
| **Read optimization** | Dashboard loads → use metrics tables | `MetricsAggregationService` pre-computes → dashboard reads single table |
| **Lazy orchestration** | Complex pipelines should yield mid-way | Pipeline orchestrators return intermediate results; events trigger next steps async |
| **Cached reads** | Frequently accessed reference data | `PromptService`, `CompanyService` can cache in-memory |
| **Read replicas** | Analytics queries that can tolerate staleness | Future: `MetricsAggregationService` reads from replica connection |

### Service-Method Granularity

| Operation Type | Transaction Scope | Example |
|----------------|------------------|---------|
| Single-aggregate mutation | One UoW, one repository | `UserService.update_last_login()` |
| Multi-aggregate atomic | One UoW, multiple repos | `UserService.create_user()` (creates User + Profile + Preferences) |
| Cross-domain orchestration | Multiple UoWs via events | `ResumePipelineOrchestrator` creates version → event triggers ATS evaluation |
| Read-only aggregation | One read UoW | `PerformanceInsightService.get_funnel_analysis()` |
| Bulk ingestion | Chunked writes in one UoW | `JobPipelineOrchestrator.process_batch()` (100 jobs per chunk) |

### Service Method Design Rules

1. **One public method = one business operation.** Methods should map to user-facing features, not database operations.

2. **Read operations never write.** A method that reads data must not have side effects. If a read triggers a write (e.g., "mark as read"), it belongs in a separate method.

3. **Write operations return the mutated aggregate.** Return the updated root entity, not a boolean or count.

4. **Service methods are not transaction-scoped to themselves.** The caller (route, agent, n8n) manages the UoW commit. Services only raise exceptions on failure.

5. **Pagination parameters are explicit.** `page`, `per_page`, `cursor` are service method parameters, not hidden in a context object.

### N+1 Prevention at the Service Layer

Services must use eager loading when returning collections:

```python
class ApplicationService(AbstractService):
    async def get_user_applications(
        self, user_id: uuid.UUID, status: str | None = None
    ) -> ServiceResult[list[Application]]:
        """Returns applications with job and resume loaded."""
        filters = {"user_id": user_id, "deleted_at": None}
        if status:
            filters["status"] = status

        applications = await self._uow.applications.find(
            filters=filters,
            options=[
                selectinload(Application.job),
                selectinload(Application.resume_version),
            ],
            order_by=[Application.created_at.desc()],
        )
        return ServiceResult.ok(list(applications))
```

### Service Layer Monitoring

Every service method should be instrumented:

```python
import logging
import time
from functools import wraps

logger = logging.getLogger(__name__)

def monitored(service_name: str):
    """Decorator to add basic monitoring to service methods."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start = time.monotonic()
            try:
                result = await func(*args, **kwargs)
                duration = time.monotonic() - start
                logger.info(
                    "Service call: %s.%s completed in %0.2fms",
                    service_name, func.__name__, duration * 1000,
                )
                return result
            except Exception as exc:
                duration = time.monotonic() - start
                logger.error(
                    "Service call: %s.%s failed in %0.2fms: %s",
                    service_name, func.__name__, duration * 1000, exc,
                )
                raise
        return wrapper
    return decorator
```

---

## Section 20: Final Recommendations & Governance

### Service Layer Tenets (S-Te)

1. **S-T1: Services are the only code that calls repositories.** Routes, agents, and n8n scripts never import a repository directly. They call services.

2. **S-T2: Services never import SQLAlchemy directly.** All database access goes through the repository interfaces provided by the UoW.

3. **S-T3: A service method either completes fully or raises an exception.** No partial mutations. The UoW ensures atomicity.

4. **S-T4: One service method creates at most one aggregate root.** If you need to create two aggregates, use two service calls or a pipeline orchestrator.

5. **S-T5: Cross-domain side effects use events, not direct service-to-service calls.** This keeps domains decoupled and enables future async processing via n8n.

6. **S-T6: Service methods accept primitives and return ServiceResult.** They do not accept SQLAlchemy models as input. They do not return raw ORM objects that have been detached from a session.

7. **S-T7: Every public service method has exactly one test that validates its happy path and one test per business rule violation.**

8. **S-T8: AI agents call services through the internal HTTP API. They never receive a UoW or session directly.** The restricted `AgentRepositoryFactory` pattern in the repository architecture ensures this.

### Production Checklist

- [ ] All 30+ services are implemented with proper error handling
- [ ] Event handlers are registered at application startup
- [ ] All service methods use `ServiceResult` or raise typed exceptions
- [ ] Unit tests exist for every public service method
- [ ] Integration tests exist for critical cross-domain flows
- [ ] Monitoring decorators are applied to all public service methods
- [ ] Service-to-repository wiring is verified (no direct SQLAlchemy imports in services)
- [ ] Event bus is wired to publish after commit (not during transaction)
- [ ] Background task sessions are configured for n8n and agent workloads
- [ ] Internal HTTP API endpoints exist for agent and n8n service access
- [ ] Pipeline orchestrators are idempotent (safe to retry)
- [ ] Bulk operations use chunked writes with configurable chunk sizes
- [ ] Service timeout limits are configured (default: 30s for sync, 300s for agent-triggered)

---

## Appendix A: Service-to-Repository Mapping

| Service | Domain | Aggregate Root | Primary Repository | Related Repositories |
|---------|--------|---------------|-------------------|---------------------|
| UserService | Identity | User | UserRepository | UserProfileRepository, UserPreferencesRepository |
| UserProfileService | Identity | UserProfile | UserProfileRepository | — |
| UserPreferencesService | Identity | UserPreferences | UserPreferencesRepository | UserBlacklistedCompanyRepository |
| MasterResumeService | Resume | MasterResume | MasterResumeRepository | ResumeFileRepository |
| ResumeVersionService | Resume | ResumeVersion | ResumeVersionRepository | ResumeSectionRepository, ResumeExperienceRepository, ResumeEducationRepository, ResumeSkillRepository, ResumeVersionHistoryRepository |
| ResumeParsingService | Resume | MasterResume | MasterResumeRepository | ResumeFileRepository |
| ResumeEmbeddingService | Resume | ResumeEmbedding | ResumeEmbeddingRepository | ResumeVersionRepository |
| JobService | Job | Job | JobRepository | CompanyRepository, JobSourceRepository |
| JobMatchService | Job | JobMatch | JobMatchRepository | JobRepository, MasterResumeRepository |
| JobDeduplicationService | Job | Job | JobRepository | — |
| CompanyService | Job | Company | CompanyRepository | — |
| ATSEvaluationService | ATS | ATSEvaluation | ATSEvaluationRepository | ResumeVersionRepository, KeywordAnalysisRepository, ImprovementSuggestionRepository |
| OptimizationLoopService | ATS | ATSOptimizationRun | ATSOptimizationRunRepository | ATSEvaluationRepository, ResumeVersionRepository |
| ApplicationService | Application | Application | ApplicationRepository | ApplicationEventRepository, ApplicationDocumentRepository |
| ApplicationStatusService | Application | Application | ApplicationRepository | ApplicationEventRepository |
| InterviewService | Interview | Interview | InterviewRepository | InterviewRoundRepository, InterviewFeedbackRepository, InterviewNoteRepository |
| InterviewResearchService | Interview | CompanyResearch | CompanyResearchRepository | InterviewRepository, CompanyRepository |
| InterviewPrepService | Interview | InterviewPreparation | InterviewPreparationRepository | InterviewRepository |
| ResearchService | Research | CompanyResearch | CompanyResearchRepository | InterviewPreparationRepository, MarketIntelligenceRepository |
| MetricsAggregationService | Analytics | ApplicationMetrics | ApplicationMetricsRepository | ResumeMetricsRepository, ATSMetricsRepository, InterviewMetricsRepository, AgentMetricsRepository |
| PerformanceInsightService | Analytics | — | ApplicationMetricsRepository | (Read-only across multiple metrics repos) |
| AgentService | AI | AgentRun | AgentRunRepository | LLMResponseRepository, AgentRepository |
| LLMService | AI | LLMResponse | LLMResponseRepository | AgentRunRepository |
| PromptService | AI | PromptTemplate | PromptTemplateRepository | PromptVersionRepository |
| CostTrackingService | AI | — | — | (Reads from LLMResponseRepository) |

---

## Appendix B: Service Method Naming Convention

| Prefix | Returns | Example |
|--------|---------|---------|
| `create_*` | New entity | `create_user()`, `create_application()` |
| `get_*` | Single entity or None | `get_user()`, `get_application()` |
| `find_*` | List of entities | `find_active_jobs()`, `find_matches()` |
| `update_*` | Updated entity | `update_profile()`, `update_preferences()` |
| `delete_*` | None (or deleted entity) | `delete_application()` (soft delete) |
| `approve_*` | Approved entity | `approve_version()` |
| `submit_*` | Submitted entity | `submit_application()` |
| `cancel_*` | Cancelled entity | `cancel_run()`, `cancel_application()` |
| `archive_*` | Archived entity | `archive_resume()`, `archive_job()` |
| `search_*` | List of search results | `search_companies()`, `search_jobs()` |
| `aggregate_*` | Aggregated result | `aggregate_daily()`, `aggregate_weekly()` |
| `generate_*` | AI-generated content | `generate_research()`, `generate_prep()` |
| `process_*` | Orchestrated pipeline result | `process_discovered_job()`, `process_submission()` |

---

*End of Service Layer Architecture Document (v1.0)*
