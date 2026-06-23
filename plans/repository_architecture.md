# Repository Layer Architecture

**Version:** 1.0  
**Date:** 2026-06-09  
**System:** AI-Powered Job Search Operating System  
**Python:** 3.13+  
**Stack:** FastAPI, SQLAlchemy 2.0 (async), PostgreSQL 16, asyncpg

---

## Table of Contents

1. [Repository Architecture Overview](#section-1-repository-architecture-overview)
2. [Project Structure](#section-2-project-structure)
3. [Base Repository Design](#section-3-base-repository-design)
4. [Domain Repositories](#section-4-domain-repositories)
5. [Query Strategy](#section-5-query-strategy)
6. [Transaction Management](#section-6-transaction-management)
7. [Domain-Specific Operations](#section-7-domain-specific-operations)
8. [Performance Strategy](#section-8-performance-strategy)
9. [Search Strategy](#section-9-search-strategy)
10. [Error Handling Strategy](#section-10-error-handling-strategy)
11. [Testing Strategy](#section-11-testing-strategy)
12. [AI Agent Integration](#section-12-ai-agent-integration)
13. [n8n Integration](#section-13-n8n-integration)
14. [Scalability Review](#section-14-scalability-review)
15. [Final Recommendations](#section-15-final-recommendations)

---

## Section 1: Repository Architecture Overview

### What Is a Repository

A repository is a **collection-oriented abstraction** over persistent storage. It mediates between the domain model and the data mapper (SQLAlchemy), presenting the illusion of an in-memory collection of domain objects. The repository pattern is the boundary where **domain language meets data access**.

In this system, every repository:

- Accepts and returns **domain models** (SQLAlchemy mapped instances), not raw dicts or tuples
- Encapsulates all query logic behind a **domain-named interface**
- Is **fully async** (every method is an `async def`)
- Operates within a **single session** injected at construction time
- Is **stateless** beyond the session reference
- Is **testable** with a real or mock database

### Why Repositories Exist

| Concern | Without Repository | With Repository |
|---------|-------------------|-----------------|
| Query logic | Scattered across services, agents, and API routes | Centralized in one place per aggregate |
| Testing | Requires full stack or complex mocking | Can test queries against test DB in isolation |
| SQLAlchemy coupling | Services import Session, select, and models directly | Services depend only on repository interface |
| Soft delete enforcement | Forgot a filter? Expose deleted records. | Every query auto-filters `deleted_at IS NULL` |
| Transaction boundaries | Scattered `commit()` calls | UoW enforces one commit per operation |
| Domain language | `session.execute(select(User).where(...))` | `user_repo.get_by_email(email)` |
| Change impact | Changing a query means changing every caller | Change one repository method |

### Benefits

1. **Testability** — Repository methods can be tested against a test database without FastAPI, auth, or service orchestration
2. **Query consistency** — Soft delete filtering, tenant isolation, audit context injection happen in one place
3. **Domain language** — Service code reads like business requirements, not SQL
4. **Migration safety** — Schema changes are contained behind the repository interface
5. **Lazy evaluation** — Complex queries can be composed in services and executed by repositories
6. **Cross-domain coordination** — One repository can call another through the UoW when a single operation spans domains

### Tradeoffs

| Tradeoff | Mitigation |
|----------|------------|
| **Indirection** — services no longer call SQLAlchemy directly | The abstraction is thin; most methods are 3-5 lines delegating to SQLAlchemy |
| **Boilerplate** — CRUD methods repeat across domains | `BaseRepository` eliminates ~80% of repetitive code via generics |
| **Performance hiding** — service authors may not realize a query touches 5 tables | Repository methods document their query profile (eager loads, index usage) |
| **Over-isolation** — joining across domains becomes awkward | Cross-domain joins are explicit methods on the primary domain's repository |
| **Learning curve** — new developers must learn the pattern | The pattern is well-known; BaseRepository provides clear examples |

### How Repositories Interact with the System

```
┌─────────────────────────────────────────────────────────┐
│                     FastAPI Routes                       │
│  (Handle HTTP, parse requests, return responses)         │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                   Service Layer                           │
│  (Business logic, orchestration, validation)              │
│  Collaborates with:                                       │
│    - Multiple repositories                                │
│    - Unit of Work for transactions                        │
│    - Domain services for complex rules                    │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                Repository Layer                           │
│  (Data access abstraction)                                │
│  - Each domain has its own repository                     │
│  - Repositories receive a session at construction time    │
│  - Repositories return domain models, not raw data        │
│  - Complex queries live in query objects or methods       │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│               SQLAlchemy ORM                              │
│  (Session, Query, Unit of Work)                           │
│  - AsyncSession via asyncpg                               │
│  - expire_on_commit=False                                 │
│  - autoflush=False                                        │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│               PostgreSQL 16                               │
│  (Async connection via asyncpg)                           │
└──────────────────────────────────────────────────────────┘
```

**FastAPI Integration:**
- Routes inject `AsyncSession` via `Depends(get_db)`
- Services receive the session and instantiate repositories
- The same session is shared across all repositories within a request

**AI Agent Integration:**
- Agents receive a **repository factory** (not a session directly)
- The factory creates scoped repositories within an agent-run transaction
- Agents never touch SQLAlchemy directly

**n8n Workflow Integration:**
- n8n calls internal HTTP APIs that are backed by services and repositories
- n8n never accesses the database directly
- For long-running workflows, n8n triggers agent runs that use repositories

---

## Section 2: Project Structure

### Directory Layout

```
app/
├── repositories/
│   ├── __init__.py                    # Exports all repositories
│   │
│   ├── base/
│   │   ├── __init__.py
│   │   ├── base.py                    # AbstractRepository, get_session dependency
│   │   ├── crud.py                    # CreateRepository, ReadRepository, UpdateRepository, DeleteRepository
│   │   ├── generic.py                 # GenericRepository (combined CRUD with generics)
│   │   ├── pagination.py              # Page, PaginationParams, CursorPage
│   │   ├── filtering.py               # FilterSet, FilterOperator, SortSpec
│   │   └── errors.py                  # RepositoryError, NotFoundError, ConcurrencyError
│   │
│   ├── identity/
│   │   ├── __init__.py
│   │   ├── user.py                    # UserRepository
│   │   ├── tenant.py                  # TenantRepository
│   │   └── profile.py                 # UserProfileRepository
│   │
│   ├── resume/
│   │   ├── __init__.py
│   │   ├── master.py                  # MasterResumeRepository
│   │   ├── version.py                 # ResumeVersionRepository
│   │   ├── section.py                 # ResumeSectionRepository
│   │   ├── experience.py              # ResumeExperienceRepository
│   │   ├── education.py               # ResumeEducationRepository
│   │   ├── skill.py                   # ResumeSkillRepository
│   │   └── embedding.py               # ResumeEmbeddingRepository
│   │
│   ├── job/
│   │   ├── __init__.py
│   │   ├── job.py                     # JobRepository
│   │   ├── match.py                   # JobMatchRepository
│   │   ├── company.py                 # CompanyRepository
│   │   ├── source.py                  # JobSourceRepository
│   │   ├── saved.py                   # SavedJobRepository
│   │   └── rejected.py                # RejectedJobRepository
│   │
│   ├── ats/
│   │   ├── __init__.py
│   │   ├── evaluation.py              # ATSEvaluationRepository
│   │   ├── iteration.py               # ATSIterationRepository
│   │   ├── keyword.py                 # KeywordAnalysisRepository
│   │   └── suggestion.py              # ImprovementSuggestionRepository
│   │
│   ├── application/
│   │   ├── __init__.py
│   │   ├── application.py             # ApplicationRepository
│   │   ├── event.py                   # ApplicationEventRepository
│   │   ├── history.py                 # ApplicationStatusHistoryRepository
│   │   └── document.py                # ApplicationDocumentRepository
│   │
│   ├── interview/
│   │   ├── __init__.py
│   │   ├── interview.py               # InterviewRepository
│   │   ├── round.py                   # InterviewRoundRepository
│   │   ├── feedback.py                # InterviewFeedbackRepository
│   │   └── note.py                    # InterviewNoteRepository
│   │
│   ├── research/
│   │   ├── __init__.py
│   │   ├── company.py                 # CompanyResearchRepository
│   │   ├── preparation.py             # InterviewPreparationRepository
│   │   └── intelligence.py            # MarketIntelligenceRepository
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── agent.py                   # AgentRepository
│   │   ├── run.py                     # AgentRunRepository
│   │   ├── llm.py                     # LLMResponseRepository
│   │   ├── prompt.py                  # PromptTemplateRepository
│   │   ├── execution.py               # ExecutionLogRepository
│   │   └── evaluation.py              # EvaluationResultRepository
│   │
│   └── analytics/
│       ├── __init__.py
│       ├── application.py             # ApplicationMetricsRepository
│       ├── resume.py                  # ResumeMetricsRepository
│       ├── ats.py                     # ATSMetricsRepository
│       ├── interview.py               # InterviewMetricsRepository
│       └── agent.py                   # AgentMetricsRepository
│
├── core/
│   ├── uow.py                         # UnitOfWork (central transaction coordinator)
│   └── factory.py                     # RepositoryFactory (creates repositories with session)
```

### Responsibility Breakdown

| Layer | Responsibility |
|-------|---------------|
| `repositories/base/` | Abstract interfaces, generic CRUD mixins, pagination/filtering primitives, error types |
| `repositories/{domain}/` | One file per aggregate root; encapsulates all query logic for that domain |
| `core/uow.py` | Opens a session, instantiates all needed repositories, commits or rolls back |
| `core/factory.py` | Creates repository instances bound to a given session; used by services and agents |

### Rules for Repository Organization

1. **One repository per aggregate root.** An aggregate root is a domain entity that has a lifecycle and owns children (e.g., `Application` owns `ApplicationEvent` and `ApplicationDocument`).
2. **Child entities are accessed through the parent aggregate's repository.** Services never directly inject a `ResumeSectionRepository` — they go through `MasterResumeRepository` or `ResumeVersionRepository`.
3. **Cross-domain repositories are never called from within a domain repository.** A resume repository never calls a job repository. Cross-domain coordination is the service layer's responsibility.
4. **Read-only repositories** (for analytics, reporting) live under `analytics/` and use read-only sessions.
5. **Repository files are named after the model** they serve (lowercase, singular).

---

## Section 3: Base Repository Design

### Abstract Base

```python
class AbstractRepository[T]:
    """
    Generic abstract repository over model type T.
    
    All domain repositories inherit from this.
    T is the SQLAlchemy model class (e.g., User, Job, Application).
    
    Responsibilities:
      - Provide a consistent interface for CRUD operations
      - Enforce soft-delete filtering on all queries
      - Inject tenant isolation when multi-tenancy is active
      - Expose a session for subclasses to build custom queries
    
    Design decisions:
      - Session is injected at construction time (not created internally)
      - No commit is called — the UnitOfWork manages commits
      - Methods return domain models or None, never raw Result objects
      - All methods are async — every DB call awaits
    """
```

### Generic CRUD Interface

The generic repository provides these standard methods. Every domain repository inherits them and can override where needed.

#### CreateRepository

```python
class CreateRepository[T]:
    """Adds create and bulk_create operations."""

    async def create(self, model: T) -> T
    async def create_many(self, models: list[T]) -> list[T]
```

- `create` adds the model to the session and returns it with generated fields (id, created_at) populated
- `create_many` uses `session.add_all()` for batch inserts
- Neither calls `flush()` or `commit()` — that is the UoW's responsibility
- After `create`, the model is attached to the session and will be persisted on next flush

#### ReadRepository

```python
class ReadRepository[T]:
    """Provides read operations with filtering, pagination, and sorting."""

    async def get(self, id: UUID) -> T | None
    async def get_many(self, ids: list[UUID]) -> list[T]
    async def exists(self, id: UUID) -> bool
    async def count(self, filters: FilterSet | None = None) -> int
    async def list(
        self,
        pagination: PaginationParams | None = None,
        filters: FilterSet | None = None,
        sorts: list[SortSpec] | None = None,
    ) -> Page[T]
```

- `get` returns a single model by primary key, or None
- `get_many` uses `WHERE id IN (...)` — efficient for batch lookups
- `exists` uses `SELECT 1 WHERE EXISTS(...)` — never fetches full rows
- `count` uses `SELECT COUNT(*)` with the same filters as list
- `list` returns a paginated, filtered, sorted result set
- All queries automatically apply `WHERE deleted_at IS NULL` for soft-deletable entities
- All queries automatically apply `WHERE tenant_id = X` in multi-tenant mode

#### UpdateRepository

```python
class UpdateRepository[T]:
    """Provides update operations."""

    async def update(self, model: T) -> T
    async def update_many(self, models: list[T]) -> list[T]
    async def update_fields(self, id: UUID, fields: dict[str, Any]) -> T | None
```

- `update` merges a detached model or updates an already-attached model
- `update_many` processes models in bulk
- `update_fields` performs a targeted `UPDATE SET col=val WHERE id=X` — avoids loading the full model when changing one or two columns
- All updates respect optimistic concurrency if the model has a version column

#### DeleteRepository

```python
class DeleteRepository[T]:
    """Provides soft and hard delete operations."""

    async def soft_delete(self, id: UUID) -> bool
    async def soft_delete_many(self, ids: list[UUID]) -> int
    async def hard_delete(self, id: UUID) -> bool
    async def restore(self, id: UUID) -> bool
```

- `soft_delete` sets `deleted_at = now()` — the standard delete for business entities
- `soft_delete_many` updates multiple rows in a single statement
- `hard_delete` physically removes a row — restricted to junction tables, audit logs, and cleanup operations
- `restore` sets `deleted_at = NULL` — available for business entities only
- Soft-deleted records remain accessible via a `include_deleted=True` parameter on read methods

#### GenericRepository

```python
class GenericRepository[T](
    CreateRepository[T],
    ReadRepository[T],
    UpdateRepository[T],
    DeleteRepository[T],
    AbstractRepository[T],
):
    """Full CRUD repository. Most domain repositories inherit from this."""
```

### Pagination

```python
@dataclass
class PaginationParams:
    """Standard offset/limit pagination."""
    offset: int = 0
    limit: int = 50  # Default page size; max enforced at router level

@dataclass
class Page[T]:
    """A page of results with metadata."""
    items: list[T]
    total: int          # Total matching records (for pagination UI)
    page: int           # Current page number (1-based)
    page_size: int      # Items per page
    pages: int          # Total pages

@dataclass
class CursorPaginationParams:
    """Cursor-based pagination for infinite scroll / real-time feeds."""
    cursor: str | None = None   # Opaque cursor (base64-encoded sort value)
    limit: int = 50

@dataclass
class CursorPage[T]:
    """A page of results with a cursor for the next page."""
    items: list[T]
    next_cursor: str | None     # Pass this to get the next page
    has_next: bool
```

**Pagination Rules:**
1. Offset pagination for admin UIs, reporting, and list pages (where jumping to page N is needed)
2. Cursor pagination for feeds, activity streams, and infinite scroll (where consistency matters)
3. Page size is capped at 100 by the repository; the API layer may set a lower cap
4. Total count is computed via a separate `COUNT` query (not from the data query)

### Filtering

```python
@dataclass
class FilterSpec:
    """A single filter condition."""
    field: str          # Field name on the model (e.g., "status")
    op: FilterOperator  # eq, neq, gt, gte, lt, lte, in, not_in, like, ilike, contains
    value: Any          # The value to filter by

class FilterOperator(enum.Enum):
    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    NOT_IN = "not_in"
    LIKE = "like"
    ILIKE = "ilike"
    CONTAINS = "contains"       # For ARRAY containment: WHERE :val = ANY(arr)
    OVERLAP = "overlap"         # For ARRAY overlap: WHERE arr && :vals
    IS_NULL = "is_null"
    NOT_NULL = "not_null"
    JSON_EXTRACT = "json_extract"  # For JSONB field extraction

@dataclass
class FilterSet:
    """A conjunction (AND) of filter specs."""
    filters: list[FilterSpec]
    # Future: support OR groups, nested filters
```

**Filtering Rules:**
1. Filters are applied as `AND` — every filter must match
2. Domain repositories expose **named filter methods** (e.g., `list_by_status(status)`) over generic filter sets for the most common queries
3. Generic `list(filters=FilterSet(...))` is available for ad-hoc querying from services
4. Filtering on JSONB fields uses `json_extract` operator with `->>` syntax
5. Text search uses ILIKE or full-text search (see Section 9)

### Sorting

```python
@dataclass
class SortSpec:
    field: str
    direction: SortDirection = SortDirection.ASC

class SortDirection(enum.Enum):
    ASC = "asc"
    DESC = "desc"
```

**Sorting Rules:**
1. Always require an explicit sort for paginated queries (deterministic ordering)
2. Default sort is by `created_at DESC` unless otherwise specified
3. Multi-field sorts are supported (e.g., `status ASC, created_at DESC`)
4. Sorting on JSONB fields is not allowed — extract to a column first

### Bulk Operations

| Operation | Method | Implementation |
|-----------|--------|---------------|
| Batch insert | `create_many(models)` | `session.add_all()` — efficient for < 1000 rows |
| Batch update (same fields) | `update_fields(ids, fields)` | Single `UPDATE ... WHERE id IN (...)` |
| Batch update (different values) | `create_many()` on a temporary table then `INSERT ... ON CONFLICT DO UPDATE` | For bulk upsert workflows |
| Batch soft delete | `soft_delete_many(ids)` | `UPDATE SET deleted_at=NOW() WHERE id IN (...)` |
| Batch hard delete | `hard_delete_many(ids)` | `DELETE FROM ... WHERE id IN (...)` — rare |

**Bulk Rules:**
1. Batch operations > 1000 rows use chunked execution (1000 per batch)
2. Never use ORM per-row processing for bulk operations — use core SQL
3. Bulk operations do not fire SQLAlchemy ORM events (including audit)
4. Audit for bulk operations is a single audit log entry with the operation summary

### Soft Delete Support

Every repository method automatically appends `WHERE deleted_at IS NULL` for models that include `SoftDeleteMixin`. This is enforced at the base repository level, not at the service layer.

```python
class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None]

class BaseRepository:
    def _apply_soft_delete(self, stmt: Select) -> Select:
        if hasattr(self.model, "deleted_at"):
            stmt = stmt.where(self.model.deleted_at.is_(None))
        return stmt

    def _include_deleted(self, stmt: Select) -> Select:
        """Bypass soft-delete filtering for admin queries."""
        return stmt  # No WHERE deleted_at IS NULL added
```

**Soft Delete Rules:**
1. All `list`, `get`, `count`, and `exists` methods auto-filter deleted records
2. `get(include_deleted=True)` bypasses the filter for admin recovery
3. Soft-deleted records that are also referenced by FKs must remain for historical integrity
4. Hard delete is only available for: junction tables, temporary data, and PII purge workflows

### Audit Support

The repository layer does NOT implement audit directly. Audit is handled by SQLAlchemy event listeners (see `core/audit.py`). The repository's responsibility is:

1. Ensure `session.info["audit_user_id"]` is set before any write operation
2. Operate within the same transaction as the audit log entries
3. Never bypass the event listener by using core SQL for individual row operations

For bulk operations that bypass the ORM, the repository manually creates audit log entries.

---

## Section 4: Domain Repositories

### UserRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages the User aggregate root — authentication identity, account state, and the 1:1 profile/preferences graph |
| **Model** | `User` (owns `UserProfile`, `UserPreferences`, `UserSkill`, `UserBlacklistedCompany`) |
| **Session** | Injected from the request context |
| **Soft Delete** | Yes — users are soft-deleted for 30 days, then hard-deleted by a cleanup cron |
| **Owner** | Identity domain |

**Responsibilities:**
- Authenticate by email (unique within tenant)
- Manage profile and preferences as a single unit (create user + profile + preferences in one transaction)
- Enforce unique email per tenant
- Manage user skills (add, remove, list)
- Manage company blacklist (add, remove, check)
- Return `User` with `selectinload(User.profile)` for display workflows
- Return `User` with `selectinload(User.skills)` for matching workflows

**Boundaries:**
- Does NOT manage roles/permissions (future: handled by a separate authorization service)
- Does NOT manage password hashing (handled by auth service)
- Does NOT manage tenant lifecycle (delegated to TenantRepository)

### TenantRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages tenant configuration and lifecycle |
| **Model** | `Tenant` |
| **Session** | Injected; uses a separate session pool in multi-tenant mode |
| **Soft Delete** | Yes |
| **Owner** | Identity domain |

**Responsibilities:**
- CRUD for tenant configuration
- Lookup by slug for subdomain routing
- Plan management (upgrade, downgrade, feature flags)
- Settings management (JSONB)

**Boundaries:**
- Does NOT manage tenant-scoped data (jobs, applications, etc.)
- Does NOT manage tenant provisioning (schema creation, RLS setup)

### ResumeRepositories

The resume domain has multiple repositories because the data graph is large and different consumers need different slices.

#### MasterResumeRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages the master resume — the user's canonical resume document |
| **Model** | `MasterResume` (owns `ResumeFile`, `ResumeVersion`, `ResumeEmbedding`) |
| **Soft Delete** | Yes |
| **Owner** | Resume domain |

**Responsibilities:**
- CRUD for master resumes
- Set/unset default resume per user (enforce exactly one default)
- List user's resumes with version count and latest ATS score
- Upload file association (add ResumeFile, set primary)
- Full content save (markdown + JSON + raw text)
- Get default resume for job matching workflows

**Boundaries:**
- Does NOT create resume versions (delegated to ResumeVersionRepository)
- Does NOT manage embeddings (delegated to ResumeEmbeddingRepository)

#### ResumeVersionRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages tailored resume versions — one per (master_resume, job) pair |
| **Model** | `ResumeVersion` (owns `ResumeSection`, `ResumeExperience`, `ResumeProject`, `ResumeEducation`, `ResumeSkill`, `ResumeVersionHistory`) |
| **Soft Delete** | Yes |
| **Owner** | Resume domain |

**Responsibilities:**
- Create a new version scoped to (master_resume, job) — auto-increment version_number
- Get the latest version for a (master_resume, job) pair
- List all versions for a job
- Approve/flag a version (set is_approved, approved_at, approved_by)
- Record status transitions in ResumeVersionHistory
- Update ATS score denormalized value
- Return version with full content graph (sections, experience, education, skills)

**Boundaries:**
- Does NOT evaluate ATS scores (delegated to ATS domain)
- Does NOT manage the tailoring process (orchestrated by ATS optimization run)

#### ResumeSectionRepository, ResumeExperienceRepository, etc.

These are detail repositories. They are not injected into services directly. Instead, they are used by `ResumeVersionRepository` internally. Services that need to modify individual sections call `ResumeVersionRepository.update_section(version_id, section_type, content)`.

### JobRepositories

#### JobRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages job postings — the largest table in the system |
| **Model** | `Job` |
| **Soft Delete** | Yes |
| **Owner** | Job domain |

**Responsibilities:**
- Store scraped jobs (upsert by source + external_id + user_id)
- List jobs with full-text search on description
- Filter by: status, source, company, tech_stack (array containment), salary range, location, work mode, employment type
- Paginate and sort by: posted_at, salary_min, match_score (from job_matches), created_at
- Deduplicate by external_id
- Batch update job status (mark expired, filled)
- Return job with selectinload of match data for the dashboard

**Boundaries:**
- Does NOT manage the scraping process (that's the Job Scraper agent)
- Does NOT compute match scores (delegated to JobMatchRepository)

#### CompanyRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Normalized company records with deduplication |
| **Model** | `Company` |
| **Soft Delete** | Yes |
| **Owner** | Job domain |

**Responsibilities:**
- Find or create by normalized name
- Search by name (trigram similarity)
- Update company research data
- Merge duplicate company records

**Boundaries:**
- Does NOT manage company research content (delegated to Research domain)

#### JobMatchRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Stores the result of matching a resume against a job |
| **Model** | `JobMatch` |
| **Soft Delete** | No (junction/history table) |
| **Owner** | Job domain |

**Responsibilities:**
- Create or update match score for a (user, job, resume) combination
- List matches for a user, sorted by score descending
- Get best match for a job
- Record user interest (is_interested, is_reviewed)
- Return match with preloaded job details for the feed

#### SavedJobRepository / RejectedJobRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | User preferences for filtering the job feed |
| **Models** | `SavedJob`, `RejectedJob` |
| **Soft Delete** | Yes |
| **Owner** | Job domain |

**Responsibilities:**
- Toggle save/reject status for a (user, job) pair
- Check if a job is saved/rejected by the user
- List all saved jobs for a user (with preloaded job details)
- List rejection reasons for analytics

### ATSRepositories

#### ATSEvaluationRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Records ATS evaluation results — one per (resume_version, job) evaluation |
| **Model** | `ATSEvaluation` (owns `ATSIteration`) |
| **Soft Delete** | No (append-only) |
| **Owner** | ATS domain |

**Responsibilities:**
- Create evaluation with scores, keyword lists, and LLM metadata
- Get evaluation history for a resume version
- Get best/worst/average scores for a user
- Return evaluation with iteration data

**Boundaries:**
- Does NOT run the evaluation (that's the ATS Agent)
- Does NOT manage optimization runs (delegated to ATSOptimizationRun)

#### ATSIterationRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Records individual iterations within an evaluation cycle |
| **Model** | `ATSIteration` (owns `KeywordAnalysis`, `ImprovementSuggestion`) |
| **Soft Delete** | No (append-only) |
| **Owner** | ATS domain |

**Responsibilities:**
- Create iteration with score delta, skills changed
- List iterations for an evaluation, ordered by iteration_number
- Get score progression across iterations

### ApplicationRepositories

#### ApplicationRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | The central operational record — ties User + Job + ResumeVersion together |
| **Model** | `Application` (owns `ApplicationEvent`, `ApplicationStatusHistory`, `ApplicationDocument`, references `Interview`) |
| **Soft Delete** | Yes |
| **Owner** | Application domain |

**Responsibilities:**
- Create application with initial status (saved → ready → applied)
- Update status and record the transition in ApplicationStatusHistory
- Get full application with event history, status history, documents, and interview
- List applications by status for the pipeline view
- Compute time-in-stage from status history
- Freeze ATS score snapshot at time of application

**Boundaries:**
- Does NOT manage the application submission process (that's the Application Agent)
- Does NOT manage interviews (delegated to Interview domain)

#### ApplicationEventRepository / ApplicationStatusHistoryRepository / ApplicationDocumentRepository

These are detail repositories. `ApplicationRepository` internally delegates to these for specific operations. Services never inject them directly.

### InterviewRepositories

#### InterviewRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages the interview process for an application |
| **Model** | `Interview` (owns `InterviewRound`, `InterviewPreparation`) |
| **Soft Delete** | Yes |
| **Owner** | Interview domain |

**Responsibilities:**
- Create interview linked to an application (1:1)
- Get interview with all rounds, feedback, and notes
- Update overall status, current round count
- Add preparation content (generated by the Interview Research Agent)

#### InterviewRoundRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Manages individual interview rounds |
| **Model** | `InterviewRound` (owns `InterviewFeedback`, `InterviewNote`) |
| **Soft Delete** | Yes |
| **Owner** | Interview domain |

**Responsibilities:**
- Create round with type, scheduled time, interviewer details
- Update round status (scheduled → completed → cancelled)
- Add actual questions asked (after the round)
- Link feedback and notes

### ResearchRepositories

#### CompanyResearchRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Cached AI-generated research on companies |
| **Model** | `CompanyResearch` |
| **Soft Delete** | No (cache with freshness score) |
| **Owner** | Research domain |

**Responsibilities:**
- Fetch by company, check freshness score
- Create or refresh research content
- Invalidate stale research (set freshness_score = 0)
- List all research for a user's upcoming interviews

### AIRepositories

#### AgentRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Reference data for agent definitions |
| **Model** | `Agent` |
| **Soft Delete** | No (reference table) |
| **Owner** | AI domain |

**Responsibilities:**
- CRUD for agent definitions
- Lookup by name/version
- Get active agents by category

#### AgentRunRepository

| Aspect | Detail |
|--------|--------|
| **Purpose** | Records every agent execution for observability |
| **Model** | `AgentRun` (owns `LLMResponse`, `ExecutionLog`, `EvaluationResult`) |
| **Soft Delete** | No (observability) |
| **Owner** | AI domain |

**Responsibilities:**
- Create run record before execution starts
- Update status on completion/failure
- Log cost, duration, token usage
- List runs by user, agent, status, time range
- Get full run detail with all LLM calls and execution logs

### AnalyticsRepositories

#### Metrics Repositories (ApplicationMetrics, ResumeMetrics, ATSMetrics, InterviewMetrics, AgentMetrics)

| Aspect | Detail |
|--------|--------|
| **Purpose** | Read-only access to pre-aggregated metrics |
| **Models** | All `*Metrics` tables |
| **Soft Delete** | No (aggregate data) |
| **Owner** | Analytics domain |

**Responsibilities:**
- Query by (user, period_type, period_start) — one row per period
- Get latest period's metrics for dashboard
- Get trend data across multiple periods
- Upsert when the analytics agent runs nightly

**Boundaries:**
- All metrics repositories are **read-only** in the service context
- Only the Analytics Agent writes to these tables (via a dedicated write path)

---

## Section 5: Query Strategy

### Query Placement Rules

| Query Type | Where It Lives | Example |
|------------|---------------|---------|
| **Simple CRUD** | Generic repository methods | `get(id)`, `list()`, `create()`, `update()` |
| **Domain-scoped queries** | Named methods on domain repository | `list_by_status(status)`, `get_default_resume(user_id)` |
| **Cross-domain queries** | Service layer (using multiple repositories) | "Get the application with its job and latest interview" |
| **Complex reporting** | Dedicated query objects in `repositories/queries/` | `ApplicationFunnelQuery`, `TimeInStageQuery` |
| **Aggregations** | Analytics repositories | `ApplicationMetricsRepository.get_trend()` |
| **Full-text search** | Repository methods that build tsvector queries | `JobRepository.search(query, filters)` |
| **Bulk operations** | Static methods on repository or dedicated batch classes | `JobRepository.batch_update_status(ids, status)` |

### Simple Queries

Simple queries are single-table operations with standard filters. They live directly on the repository as named methods. Examples:

- `UserRepository.get_by_email(email)` — `SELECT * FROM users WHERE email = :email AND deleted_at IS NULL`
- `JobRepository.list_active_by_user(user_id, pagination)` — `SELECT * FROM jobs WHERE user_id = :uid AND status = 'active' AND deleted_at IS NULL`
- `ApplicationRepository.list_by_status(user_id, status)` — `SELECT * FROM applications WHERE user_id = :uid AND status = :status AND deleted_at IS NULL`
- `AgentRepository.list_active_by_category(category)` — `SELECT * FROM agents WHERE category = :cat AND is_active = TRUE`

These use `select()` with `where()` clauses. They are 5-15 lines of code each.

### Complex Queries

Complex queries involve joins across 2-3 tables with conditional filters. They live as named methods on the primary repository and use explicit eager loading.

Examples:

- `ApplicationRepository.get_full_application(id)` — Loads the application with its job, events, status history, documents, and interview. Uses `selectinload` for each relationship.

```python
# Pseudocode — this is a single method on ApplicationRepository
stmt = (
    select(Application)
    .options(
        selectinload(Application.job),
        selectinload(Application.events).order_by(ApplicationEvent.occurred_at),
        selectinload(Application.status_history).order_by(ApplicationStatusHistory.occurred_at),
        selectinload(Application.documents),
        selectinload(Application.interview)
            .selectinload(Interview.rounds)
            .selectinload(InterviewRound.feedback_record),
    )
    .where(Application.id == id, Application.deleted_at.is_(None))
)
```

- `ResumeVersionRepository.get_version_with_full_content(id)` — Loads the version with all sections, experience entries, education, skills, and projects in one query with all selectinloads.
- `JobMatchRepository.list_matches_with_jobs(user_id, pagination)` — Loads matches with their associated job details, sorted by score descending.

### Aggregations

Aggregations compute summary statistics. They use `func.count()`, `func.avg()`, `func.max()`, etc.

Examples:

- `ApplicationMetricsRepository` methods use pre-aggregated data from the metrics tables (written nightly by the Analytics Agent).
- For real-time counts that can't wait for the nightly aggregation, lightweight aggregations live on the repository:

```
ApplicationRepository.count_by_status(user_id)  → Returns dict[str, int]
ApplicationRepository.funnel_summary(user_id)   → Returns FunnelSummary dataclass
JobRepository.salary_range(user_id, filters)    → Returns (min, max, avg, median)
```

### Reporting Queries

Reporting queries are complex, multi-table joins with grouping and aggregation. They are extracted into dedicated **query objects** (separate files in `repositories/queries/`) to keep repositories focused on domain operations.

Examples:

- `TimeInStageQuery` — Computes average time spent in each application stage across a date range
- `SourceEfficiencyQuery` — Compares callback rates by job source
- `KeywordPerformanceQuery` — Analyzes which keywords correlate with higher ATS scores
- `AgentCostQuery` — Aggregates LLM costs by agent, model, and time period

Query objects accept a `Session` and return typed dataclasses (never raw tuples). They are stateless and reusable.

```python
# Example query object interface
class TimeInStageQuery:
    """Computes average days spent in each application status."""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def execute(
        self,
        user_id: UUID,
        period_start: date,
        period_end: date,
    ) -> list[StageTiming]:
        ...
```

### Full-Text Search

Full-text search queries live on the repository as dedicated methods. They use PostgreSQL's `to_tsvector` and `to_tsquery` functions directly via `func`.

Examples:

- `JobRepository.search(query_text, filters, pagination)` — Full-text search on `description_md` with trigram support
- `CompanyRepository.search(query_text)` — Trigram similarity search on company names

See Section 9 for detailed search strategy.

---

## Section 6: Transaction Management

### Unit of Work Pattern

The Unit of Work (UoW) is the transaction coordinator. It:

1. Creates or receives an `AsyncSession`
2. Instantiates all repositories that participate in the operation, binding them to that session
3. Executes the operation (which may span multiple repositories)
4. Commits on success, rolls back on exception

```python
# Pseudocode — UnitOfWork interface
class UnitOfWork:
    """Coordinates a single unit of work across multiple repositories."""
    
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]):
        ...
    
    async def __aenter__(self) -> "UnitOfWork":
        self._session = self._session_factory()
        # Instantiate repositories bound to this session
        self.users = UserRepository(self._session)
        self.jobs = JobRepository(self._session)
        self.applications = ApplicationRepository(self._session)
        # ... all repositories are available
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            await self._session.commit()
        else:
            await self._session.rollback()
        await self._session.close()
    
    async def flush(self):
        """Explicit flush to get generated values (id, created_at) before commit."""
        await self._session.flush()
    
    async def refresh(self, model):
        """Refresh a model from the database."""
        await self._session.refresh(model)
```

### Transaction Boundaries

| Scope | Boundary | Pattern |
|-------|----------|---------|
| **Single repository, single method** | One create/update/delete operation | Method runs directly on the session; caller commits |
| **Multiple repositories, same domain** | e.g., Create application + log status history + add document | Use UoW; one commit at the end |
| **Multiple repositories, cross-domain** | e.g., ATS evaluation → update resume version ATS score | Use UoW; both operations in one transaction |
| **Service orchestration** | e.g., Submit application (update status, send email, log event) | Service layer creates UoW, calls multiple repositories, commits |
| **AI Agent operation** | e.g., Agent run that evaluates 5 resume versions | Each version evaluation is a separate UoW; the agent orchestrates at a higher level |
| **Background job** | e.g., Nightly analytics aggregation | UoW per batch of records; commit every N records |

### Commit Strategy

| Scenario | Strategy |
|----------|----------|
| **Standard HTTP request** | Commit in `get_db()` after the route handler returns. Repository methods never commit. |
| **Multi-repository service operation** | UoW commits after all repositories complete their work. |
| **AI Agent batch operation** | Commit per entity (each resume evaluation is its own transaction). Never hold a transaction open for LLM calls. |
| **Background aggregation** | Commit every 1000 records (batch size). |
| **n8n-triggered operation** | Call the service layer (which uses UoW internally). n8n never manages transactions. |

### Rollback Strategy

| Scenario | Strategy |
|----------|----------|
| **Validation error** | Service layer raises; `get_db()` rolls back. |
| **Database constraint violation** | SQLAlchemy raises `IntegrityError`; UoW rolls back and wraps in `RepositoryError`. |
| **Concurrency conflict** | Optimistic lock check fails; retry the operation. |
| **Deadlock** | PostgreSQL detects deadlock; rollback and retry (up to 3 times). |
| **Network failure** | Connection pool handles retry; existing transaction rolls back. |

### Best Practices

1. **Never call `commit()` from inside a repository.** The repository does not own the transaction.
2. **Never call `commit()` from inside a service method** unless that method IS the UoW boundary.
3. **Explicit `flush()` only when you need generated values** (e.g., to get the `id` of a newly created entity before using it in a subsequent operation).
4. **LLM calls must NOT happen inside an open database transaction.** AI agents should: close the transaction → call LLM → open a new transaction to store results.
5. **Background tasks use a separate session factory** from HTTP requests, with their own pool configuration.
6. **Nested transactions use `savepoints`** (`session.begin_nested()`) for partial rollback within a larger transaction.

---

## Section 7: Domain-Specific Operations

This section defines the repository-level operations for each domain. These are the methods that domain repositories expose. The architecture is specified here; the implementation is in code.

### Resume Domain

#### MasterResumeRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `get_with_files(id)` | Returns master resume with its file attachments | 1 query + selectinload |
| `get_default(user_id)` | Returns the default resume for a user | 1 query with `WHERE is_default = TRUE` |
| `list_by_user(user_id, pagination)` | Paginated list with version count and best ATS score | 1 query + selectinload version count |
| `set_default(id, user_id)` | Unsets all other defaults, sets this one | 2 UPDATE statements within a transaction |
| `create_with_file(data, file_data)` | Creates resume + file attachment in one transaction | 2 inserts in 1 UoW |
| `update_content(id, content_data)` | Updates markdown, JSON, and raw_text | 1 UPDATE |
| `soft_delete_cascade(id)` | Soft-deletes resume + all versions + files | Multiple updates in 1 transaction |

#### ResumeVersionRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `create_version(master_id, job_id)` | Creates a new version, auto-incrementing version_number | 1 SELECT MAX + 1 INSERT |
| `get_latest(master_id, job_id)` | Returns the highest version_number for a (master, job) | 1 query with ORDER BY DESC LIMIT 1 |
| `get_with_content(id)` | Returns version with sections, experience, education, skills | 1 query with 5 selectinloads |
| `list_by_master(master_id, pagination)` | Paginated list ordered by version_number DESC | 1 query |
| `list_by_job(job_id)` | All versions for a job across all master resumes | 1 query |
| `approve_version(id, user_id)` | Sets is_approved, approved_by, approved_at | 1 UPDATE |
| `update_ats_score(id, score)` | Updates the denormalized ATS score | 1 UPDATE |
| `record_status_transition(id, from_status, to_status, reason)` | Updates status + creates ResumeVersionHistory row | 1 UPDATE + 1 INSERT in 1 transaction |

### Job Domain

#### JobRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `store_from_scraper(job_data)` | Upsert by (source, external_id, user_id) | 1 INSERT ... ON CONFLICT DO UPDATE |
| `store_batch(jobs_data)` | Bulk upsert — returns created and updated counts | INSERT ... ON CONFLICT with batch size 500 |
| `get_with_details(id)` | Returns job with company, source, and match data | 1 query with selectinloads |
| `list_active(user_id, filters, pagination)` | Filtered, paginated list of active jobs | 1 query with dynamic WHERE + 1 COUNT |
| `search(query, filters, pagination)` | Full-text search on description and title | tsquery + GIN index |
| `count_by_source(user_id)` | Aggregated count grouped by source | SELECT COUNT + GROUP BY |
| `batch_update_status(ids, status)` | Mark jobs as expired/filled | 1 UPDATE with WHERE id = ANY(...) |
| `mark_duplicates(source, external_ids)` | Flag jobs that share external_ids as duplicates | 1 UPDATE |
| `salary_stats(user_id, filters)` | Min, max, avg, median salary for filtering | Aggregate query |

#### CompanyRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `find_or_create(name)` | Lookup by normalized_name; create if missing | 1 SELECT + optional 1 INSERT |
| `search(query, limit)` | Trigram similarity search on name | `similarity(name, query) > threshold` |
| `merge_duplicates(canonical_id, duplicate_ids)` | Reassign all FKs, soft-delete duplicates | Multiple UPDATEs + soft deletes in 1 transaction |

### Application Domain

#### ApplicationRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `create_application(user_id, job_id, resume_version_id)` | Creates app with SAVED status + initial status history entry | 1 INSERT + 1 INSERT (history) in 1 transaction |
| `get_full_application(id)` | Returns app with job, events, status history, documents, interview | 1 query with 5 selectinloads |
| `get_pipeline(user_id)` | All applications grouped by status for Kanban view | Multiple queries or 1 query with Python grouping |
| `update_status(id, new_status, reason, changed_by)` | Updates status field + creates status history entry | 1 UPDATE + 1 INSERT in 1 transaction |
| `get_funnel_summary(user_id)` | Counts by status for pipeline metrics | SELECT COUNT + GROUP BY |
| `get_time_in_stage(application_id)` | Computes time spent in each status | Query status_history and compute diffs |
| `list_by_date_range(user_id, start, end)` | Applications created within a date range | 1 query with WHERE created_at BETWEEN |

### Interview Domain

#### InterviewRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `create_for_application(application_id, user_id)` | Creates interview linked to application | 1 INSERT |
| `get_with_rounds(id)` | Returns interview with all rounds, feedback, notes | 1 query with nested selectinloads |
| `update_current_round(id, round_number)` | Advances the current round counter | 1 UPDATE |
| `add_preparation_content(id, prep_data)` | Stores AI-generated interview prep | 1 UPDATE (JSONB field) |

#### InterviewRoundRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `add_round(interview_id, round_data)` | Creates a new round, validates round_number uniqueness | 1 INSERT |
| `complete_round(id, outcome, feedback_data)` | Sets outcome, completed_at, links feedback | 1 UPDATE + 1 INSERT (feedback) in 1 transaction |
| `add_notes(round_id, notes_data)` | Adds interview notes | 1 INSERT per note |

### ATS Domain

#### ATSEvaluationRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `create_evaluation(run_id, version_id, job_id, scores)` | Creates evaluation record | 1 INSERT |
| `get_history(version_id)` | All evaluations for a version, ordered by iteration | 1 query |
| `get_best_score(job_id)` | Highest score across all versions for a job | SELECT MAX + GROUP BY |
| `get_score_trend(user_id, days)` | Score progression over time | Aggregate query with date_trunc |

#### ATSIterationRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `create_iteration(evaluation_id, iteration_data)` | Records a single iteration's results | 1 INSERT |
| `get_keyword_analysis(iteration_id)` | All keyword analysis rows for the iteration | 1 query with selectinload |
| `get_suggestions(iteration_id, was_applied)` | Filtered list of improvement suggestions | 1 query with WHERE |

### AI Domain

#### AgentRunRepository

| Operation | Description | Query Profile |
|-----------|-------------|---------------|
| `create_run(agent_name, user_id, input_data)` | Creates run record with PENDING status | 1 INSERT |
| `start_run(id)` | Sets status to RUNNING, started_at to now | 1 UPDATE |
| `complete_run(id, output_data, cost_data)` | Sets status to COMPLETED, records cost/timing | 1 UPDATE |
| `fail_run(id, error_message, error_trace)` | Sets status to FAILED, records error | 1 UPDATE |
| `get_with_logs(id)` | Returns run with all LLM responses and execution logs | 1 query with 2 selectinloads |

---

## Section 8: Performance Strategy

### Pagination

| Technique | When to Use | Implementation |
|-----------|-------------|---------------|
| **Offset/Limit** | Admin UIs, reporting, page N navigation | `OFFSET :offset LIMIT :limit` with total COUNT |
| **Cursor-based** | Feeds, activity streams, infinite scroll | `WHERE sort_col > :cursor ORDER BY sort_col LIMIT :limit` |
| **Keyset pagination** | Large offset scenarios (page 1000+) | `WHERE (created_at, id) > (:cursor_time, :cursor_id)` — avoids OFFSET scan |

**Rules:**
- Default page size: 50 (configurable per endpoint)
- Maximum page size: 100 (enforced by repository, not API)
- Offset pagination is fine for < 10K rows; beyond that, use cursor or keyset
- Total count is always a separate `COUNT` query (use `count()` method)

### Batch Queries

| Pattern | Use Case | Implementation |
|---------|----------|---------------|
| **IN clause** | Fetch N known entities by ID | `WHERE id IN (:ids)` — effective for < 100 IDs |
| **selectinload** | Load relationships for N parent rows | SQLAlchemy emits one `WHERE parent_id IN (...)` per relationship — efficient |
| **subquery load** | Load relationships when the parent query is complex | SQLAlchemy uses a subquery instead of IN list |
| **Batch fetch** | Load related data across domain boundaries | Service layer collects IDs, then fetches in one query via the other repository |

### Bulk Inserts

| Method | Rows | Speed | Notes |
|--------|------|-------|-------|
| `session.add_all()` | < 500 | Fast | ORM overhead per row |
| `session.add_all()` + manual flush | < 1000 | Fast | Allows batch insert with generated PKs |
| Core `insert().returning()` | 1000+ | Fastest | Bypasses ORM; returns generated values |
| `COPY` (via asyncpg) | 10,000+ | Fastest | Use for bulk data loads, not for API requests |

**Bulk Insert Rules:**
- API requests: use ORM `add_all()` (under 100 rows)
- Scraper batch jobs: use core `insert().returning()` with batch size 500
- Analytics aggregation: use `COPY` for nightly metrics materialization
- All bulk operations bypass SQLAlchemy ORM events (including audit) — manual audit logging is required

### Bulk Updates

| Method | Rows | Notes |
|--------|------|-------|
| `UPDATE ... WHERE id IN (...)` | < 1000 | Use `update_fields()` on repository |
| Core `update()` with `executemany` | 1000+ | Parameters via `executemany` for different values per row |
| Temp table + `UPDATE ... FROM` | 10,000+ | Fastest for large-scale data migrations |

### Lazy Loading

| Setting | Behavior | When to Use |
|---------|----------|-------------|
| `lazy="select"` (default) | Loads on first access, emits separate query | Default for all relationships |
| `lazy="selectin"` | Batch loads via IN clause | Small-to-medium collections (< 100 items) |
| `lazy="joined"` | Loads via LEFT JOIN | 1:1 relationships (always needed) |
| `lazy="subquery"` | Loads via subquery | Complex parent queries that can't use selectin |
| `lazy="raise"` | Raises an error if accessed unloaded | Safety net — catch missing eager loads in dev |

**Lazy Loading Rules:**
1. Model defaults stay at `lazy="select"` for most relationships
2. Service layer uses `selectinload()`/`joinedload()` at query time for explicit eager loading
3. Cross-domain relationships (e.g., `Application.job`) use `lazy="select"` — always load explicitly
4. 1:1 relationships (`User.profile`, `Interview.feedback_record`) use `lazy="joined"` at model level
5. Aggressive eager loading is fine for read endpoints; avoid for write endpoints

### Selectin Loading

`selectinload` is the preferred eager loading strategy for most scenarios:

```python
# Efficient: emits 2 queries total
stmt = (
    select(Application)
    .options(selectinload(Application.job))
    .options(selectinload(Application.events))
    .where(Application.user_id == user_id)
)
# Query 1: SELECT * FROM applications WHERE user_id = :uid
# Query 2: SELECT * FROM jobs WHERE id IN (:app1_job_id, :app2_job_id, ...)
# Query 3: SELECT * FROM application_events WHERE application_id IN (:id1, :id2, ...)
```

**Selectin Performance Considerations:**
- A query with 5 `selectinload`s emits 6 queries total (1 main + 5 IN queries)
- This is fast when each IN query returns < 100 rows per parent
- For large parent sets (> 100), `selectinload` can become slow — use `subqueryload` instead
- Nested selectinload (e.g., `selectinload(A.interview).selectinload(Interview.rounds)`) is fine for 2-3 levels

### Caching Opportunities

| Cache Target | Strategy | Benefit |
|-------------|----------|---------|
| **Reference data** (job_sources, agents, prompt_templates) | Application-level cache (30 min TTL) | Eliminates repeated SELECTs for static data |
| **Company research** | Freshness score (0-100) stored in DB | Avoids regenerating AI research for every view |
| **Full-text search results** | Materialized view (refresh every 15 min) | Avoids repeated tsquery scans for common searches |
| **Dashboard metrics** | Pre-aggregated tables | Avoids million-row GROUP BYs on every dashboard load |
| **Resume content** | No cache | Resume content changes frequently during tailoring; cache invalidation is too complex |
| **LLM responses** | No cache | Each response is unique to the input; caching has low ROI |

**Cache Rules:**
1. No caching at the repository level — caching is a service layer or infrastructure concern
2. Repositories should support cache invalidation hooks (e.g., after a write, the service layer invalidates related cache keys)
3. Use `cachetools` or `redis` for application-level caching, not SQLAlchemy's built-in query cache

---

## Section 9: Search Strategy

### PostgreSQL Full-Text Search

Full-text search capabilities are provided by PostgreSQL's built-in `tsvector`/`tsquery` functionality, accessed through SQLAlchemy's `func` expressions.

**Implementation pattern:**
- Search methods live on the domain repository (e.g., `JobRepository.search()`)
- They accept a query string and a filter set
- They use `func.to_tsvector('english', column)` and `func.plainto_tsquery('english', query)` for matching
- Results are ranked by `ts_rank` and ordered by rank descending
- Non-text filters (status, date range, salary) are applied as additional WHERE clauses

### Job Search

The primary search surface. Searches across:
- `role_title` — weighted higher
- `description_md` — full body
- `company_name` — exact match preferred, fallback to trigram
- `tech_stack` — array containment

**Index:**
```sql
CREATE INDEX idx_jobs_description_fts ON jobs
    USING GIN (to_tsvector('english', description_md));
```

**Repository method:** `JobRepository.search(query, filters, pagination)`

```python
# Pseudocode — search implementation
tsquery = func.plainto_tsquery("english", query)
tsvector = func.to_tsvector("english", Job.description_md)
rank = func.ts_rank(tsvector, tsquery)

stmt = (
    select(Job, rank.label("relevance"))
    .where(tsvector.op("@@")(tsquery))
    .order_by(rank.desc())
)
# Apply status, location, salary filters as additional WHERE clauses
# Paginate the results
```

**Result:** Returns `SearchResult[Job]` with items, total count, and relevance scores. The service layer post-processes to add match scores.

### Company Search

Searches across `name` using PostgreSQL's `pg_trgm` extension.

**Index:**
```sql
CREATE INDEX idx_companies_name_trgm ON companies
    USING GIN (name gin_trgm_ops);
```

**Repository method:** `CompanyRepository.search(query, limit)`

```python
stmt = (
    select(Company)
    .where(func.similarity(Company.name, query) > 0.3)
    .order_by(func.similarity(Company.name, query).desc())
    .limit(limit)
)
```

### Resume Search

Resumes are searched by content (when looking for specific experience across all of a user's resumes). Uses full-text search on:
- `content_markdown` from MasterResume
- Section content from ResumeSection
- Skill names from ResumeSkill

**Repository method:** `MasterResumeRepository.search_content(user_id, query)`

### Future Vector Search (Qdrant)

Vector search is not implemented in the repository layer. The `ResumeEmbedding` model stores the reference to Qdrant point IDs. The search flow is:

1. **Service or Agent layer** sends the query text to Qdrant's vector search API
2. **Qdrant** returns matching point IDs (UUIDs)
3. **Repository layer** is called to convert point IDs to domain models:

```
ResumeEmbeddingRepository.find_by_qdrant_point_ids(point_ids)
→ Returns ResumeEmbedding rows with their associated ResumeVersion
```

This keeps the Qdrant integration at the service layer and the database access at the repository layer. No direct Qdrant calls happen inside repositories.

**Future evolution:**
- When Qdrant is fully integrated, a `VectorSearchRepository` can be added that wraps the Qdrant client and returns domain models
- The repository would abstract whether results come from PostgreSQL FTS or Qdrant vector search, allowing the service layer to switch between strategies

---

## Section 10: Error Handling Strategy

### Exception Hierarchy

```
RepositoryError (base)
├── EntityNotFoundError     # get() returned None
├── DuplicateEntityError    # Unique constraint violation
├── ConcurrencyError        # Optimistic lock failure / deadlock
├── ForeignKeyError         # Referenced entity does not exist
├── BulkOperationError      # Partial failure in batch operation
│   └── contains failed_items: list[FailedItem]
└── DataIntegrityError      # CHECK constraint violation, data too long, etc.
```

### Repository Exceptions

| Exception | When Raised | Example |
|-----------|-------------|---------|
| `EntityNotFoundError` | `get(id)` with `raise_on_empty=True` or a named method that expects existence | `get_by_email_or_raise(email)` |
| `DuplicateEntityError` | Unique constraint violation on create/update | Creating a user with an existing email |
| `ConcurrencyError` | Deadlock detected, serialization failure, or optimistic lock version mismatch | Two agents trying to update the same application simultaneously |
| `ForeignKeyError` | Referential integrity violation | Creating an Application with a non-existent job_id |
| `BulkOperationError` | Partial failure in a batch operation | Bulk upsert where some rows fail validation |

### Database Exceptions

SQLAlchemy exceptions are caught at the repository boundary and re-raised as `RepositoryError` subclasses:

| SQLAlchemy Exception | Repository Exception |
|---------------------|---------------------|
| `NoResultFound` | `EntityNotFoundError` |
| `MultipleResultsFound` | `DataIntegrityError` |
| `IntegrityError` (unique) | `DuplicateEntityError` |
| `IntegrityError` (FK) | `ForeignKeyError` |
| `IntegrityError` (check) | `DataIntegrityError` |
| `DeadlockDetectedError` | `ConcurrencyError` |
| `SerializationError` | `ConcurrencyError` |
| `OperationalError` | `RepositoryError` (wraps with context) |

### Validation Exceptions

Validation is the **service layer's responsibility**, not the repository's. The repository assumes valid data. However, the repository does catch constraint violations at the database level and translates them.

**Rule:** Repository methods must document what constraints they enforce:
```python
async def create_user(self, user: User) -> User:
    """
    Creates a new user.
    Raises DuplicateEntityError if email already exists for the tenant.
    Raises ForeignKeyError if tenant_id does not reference a valid tenant.
    """
```

### Concurrency Exceptions

| Scenario | Detection | Handling |
|----------|-----------|----------|
| **Optimistic lock** | Version column (future) | Retry the entire operation (service layer) |
| **Deadlock** | PostgreSQL 40P01 error code | Retry up to 3 times with exponential backoff |
| **Serialization failure** | PostgreSQL 40001 error code | Retry the entire transaction |
| **Update conflict** | Two agents modifying the same application | Last writer wins for non-critical fields; check-and-set for critical fields |

### Error Boundaries

```
┌────────────────────────────────────────────┐
│            FastAPI Exception Handler         │
│  Catches HTTPException and ServiceError      │
└──────────────────┬─────────────────────────┘
                   │ raises
┌──────────────────▼─────────────────────────┐
│            Service Layer                     │
│  Catches RepositoryError and raises          │
│  ServiceError (with business context)        │
└──────────────────┬─────────────────────────┘
                   │ raises
┌──────────────────▼─────────────────────────┐
│            Repository Layer                  │
│  Catches SQLAlchemy exceptions and raises    │
│  RepositoryError subclasses                  │
└──────────────────┬─────────────────────────┘
                   │ raises
┌──────────────────▼─────────────────────────┐
│            SQLAlchemy / Database             │
│  Raises SQLAlchemy exceptions                │
└─────────────────────────────────────────────┘
```

**Rules:**
1. Repositories catch SQLAlchemy exceptions and raise `RepositoryError` subclasses — SQLAlchemy never leaks out of the repository layer
2. Service layer catches `RepositoryError` and raises `ServiceError` with domain context — repositories never leak out of the service layer
3. FastAPI exception handlers catch `ServiceError` and `HTTPException` — services never leak to the HTTP layer
4. Bulk operations that partially fail raise `BulkOperationError` containing both successful and failed items
5. All repository errors are logged with structured context (operation, model, parameters)

---

## Section 11: Testing Strategy

### Testing Pyramid

```
         ╱─────╲
        ╱  E2E  ╲           Few — full system tests
       ╱─────────╲
      ╱ Service   ╲         Some — service + repository integration
     ╱─────────────╲
    ╱  Repository   ╲       Many — repository tests against test DB
   ╱─────────────────╲
  ╱   Unit (Models)   ╲     Many — model + enum + mixin tests
 ╱─────────────────────╲
```

### Unit Testing

**What to test:**
- Model column definitions (nullable, default, type)
- Relationship definitions (back_populates matches)
- Enum values (cover all expected states)
- Mixin behavior (TimestampMixin sets created_at, SoftDeleteMixin works)
- Custom properties (is_deleted, computed fields)

**What NOT to test:**
- SQLAlchemy's ability to execute queries (trust the ORM)
- Database constraint enforcement (test at integration level)

**Tools:** `pytest` with no database required

```python
# Example unit test pattern
def test_user_has_required_fields():
    user = User(email="test@example.com", hashed_password="hash")
    assert user.email == "test@example.com"
    assert user.is_active is True  # default
    assert user.deleted_at is None  # not soft-deleted
```

### Repository Testing

**What to test:**
- CRUD operations (create, read, update, delete)
- Soft delete behavior (filtering, restoration)
- Pagination correctness (page size, total count, ordering)
- Filter application (single, multi-field, edge cases)
- Unique constraint enforcement
- Custom query methods (search, aggregation, complex joins)
- Error cases (not found, duplicate, FK violation)
- Bulk operations (partial success, rollback)

**Strategy:** Each repository test class:
1. Creates fresh test data in `setup_method`
2. Runs assertions against the repository
3. Cleans up in `teardown_method`

**Tools:** `pytest`, `pytest-asyncio`, test database with `asyncpg`

```python
# Example repository test pattern
@pytest.mark.asyncio
class TestUserRepository:
    async def test_create_and_retrieve(self, db_session: AsyncSession):
        repo = UserRepository(db_session)
        user = User(email="a@b.com", hashed_password="hash")
        created = await repo.create(user)
        assert created.id is not None
        
        fetched = await repo.get(created.id)
        assert fetched is not None
        assert fetched.email == "a@b.com"
    
    async def test_soft_delete_filters(self, db_session: AsyncSession):
        repo = UserRepository(db_session)
        user = User(email="a@b.com", hashed_password="hash")
        created = await repo.create(user)
        await db_session.flush()
        
        await repo.soft_delete(created.id)
        await db_session.flush()
        
        # Normal get should not return deleted
        assert await repo.get(created.id) is None
        # With include_deleted=True, should return
        assert await repo.get(created.id, include_deleted=True) is not None
```

### Integration Testing

**What to test:**
- Repository + service interaction
- Transaction rollback across multiple repositories
- Cross-domain operations (creating an application also creates status history)
- Audit log entries are created on write operations
- Background session behavior

**Tools:** `pytest-asyncio`, test database with migrations applied

**Setup:**
- Test database is created before the test suite runs
- Migrations are applied via Alembic
- Each test function gets a fresh transaction that is rolled back after the test
- Fixtures create realistic test data using factory functions or `factory-boy`

### Database Testing

**What to test:**
- Index effectiveness (query plans use expected indexes)
- Constraint enforcement at the database level
- Partition pruning (for partitioned tables)
- Full-text search ranking correctness
- Migrations (forward and backward)

**Strategy:**
- Run the full migration suite against a fresh database
- Verify that `alembic upgrade head` and `alembic downgrade -1` work
- Verify that `alembic check` detects schema drift
- Use `EXPLAIN ANALYZE` to verify query plans for critical queries

### Test Fixtures

```python
# Conftest pattern
@pytest_asyncio.fixture
async def db_session():
    """Creates a fresh session with a transaction that rolls back after the test."""
    async with async_engine.connect() as conn:
        transaction = await conn.begin()
        session = AsyncSession(bind=conn, expire_on_commit=False)
        yield session
        await transaction.rollback()

@pytest_asyncio.fixture
async def user_repo(db_session):
    return UserRepository(db_session)

@pytest_asyncio.fixture
async def sample_user(db_session):
    """Creates a user for tests that need one."""
    repo = UserRepository(db_session)
    user = User(email="test@example.com", hashed_password="hash")
    return await repo.create(user)
```

### Testing Best Practices

1. **Never test SQLAlchemy internals.** Test your queries, not the ORM.
2. **Use factories for test data.** `factory-boy` with SQLAlchemy support creates realistic test data without hardcoding.
3. **Test edge cases:** empty results, null fields, boundary values, concurrent access.
4. **Test pagination at boundaries:** page 1, middle page, last page, page beyond total.
5. **Test filter combinations:** single filter, multiple filters, no filters, conflicting filters.
6. **Test race conditions:** two concurrent operations on the same entity should not corrupt data.
7. **Run tests in parallel.** Use `pytest-xdist` with database isolation (different schemas per worker).

---

## Section 12: AI Agent Integration

### Integration Principle

AI agents **never access the database directly**. They interact with the database exclusively through the repository layer, mediated by the service layer.

```
┌──────────────┐     ┌──────────────┐     ┌────────────────┐     ┌──────────┐
│  AI Agent     │────▶│  Service     │────▶│  Repository    │────▶│  DB      │
│  (LLM calls)  │     │  (logic)     │     │  (data access)  │     │          │
└──────────────┘     └──────────────┘     └────────────────┘     └──────────┘
```

### Agent Types and Repository Usage

#### Job Scout Agent

**Purpose:** Scrapes job postings from external sources and stores them.

**Repository interaction:**
1. Agent receives raw job data from scraper (HTML, API response)
2. Agent parses and transforms data into `Job` domain model fields
3. Agent calls `JobService.store_jobs(jobs_data)` → calls `JobRepository.store_batch(jobs_data)`
4. Repository performs upsert by (source, external_id, user_id)
5. Agent reads back stored jobs via `JobRepository.list_active()` for verification

**Restrictions:**
- Agent never calls `JobRepository` directly — it uses a job service method
- Agent never constructs SQL or raw queries
- Agent cannot delete or modify job data outside of the defined workflow

#### Resume Tailor Agent

**Purpose:** Generates tailored resume versions for specific jobs.

**Repository interaction:**
1. Agent requests resume data via `MasterResumeRepository.get_with_content(id)`
2. Agent requests job data via `JobRepository.get_with_details(id)`
3. Agent calls LLM with resume + job description → gets tailored content
4. Agent calls `ResumeVersionService.create_version(master_id, job_id, content)`
5. Service calls `ResumeVersionRepository.create_version()` + section/experience repositories

**Restrictions:**
- Agent never directly creates database records — it populates a data structure and passes it to the service
- Agent cannot overwrite the master resume
- Agent cannot approve its own versions (human approval required)

#### ATS Agent

**Purpose:** Evaluates resume versions against job descriptions.

**Repository interaction:**
1. Agent reads `ResumeVersion` content via `ResumeVersionRepository.get_with_content(id)`
2. Agent reads `Job` via `JobRepository.get(id)`
3. Agent calls LLM for evaluation → gets scores, keyword matches, suggestions
4. Agent calls `ATSEvaluationService.create_evaluation(version_id, job_id, results)`
5. Service creates `ATSEvaluation`, `ATSIteration`, `KeywordAnalysis`, `ImprovementSuggestion` records

**Restrictions:**
- Agent cannot modify ATS scores directly on `ResumeVersion` — the service handles the denormalized update
- Agent cannot skip the evaluation storage workflow
- Agent cannot delete evaluation history

#### Application Agent

**Purpose:** Submits applications on behalf of the user.

**Repository interaction:**
1. Agent reads user preferences via `UserPreferencesRepository.get_by_user_id(id)` (min ATS score, auto-apply settings)
2. Agent reads the approved resume version with full content
3. Agent calls `ApplicationService.submit_application(user_id, job_id, version_id)`
4. Service creates application, logs status history, increments resume usage metrics

**Restrictions:**
- Agent cannot submit applications if `auto_apply_enabled = False` (service enforces this)
- Agent cannot modify the application after submission (updates go through the service)
- Agent cannot bypass the resume approval check

#### Interview Research Agent

**Purpose:** Generates company research and interview preparation materials.

**Repository interaction:**
1. Agent reads company info via `CompanyRepository.get(id)`
2. Agent reads interview schedule via `InterviewRepository.get_with_rounds(id)`
3. Agent calls LLM for research → generates preparation content
4. Agent calls `CompanyResearchRepository.create()` and `InterviewRepository.add_preparation_content()`

**Restrictions:**
- Agent cannot overwrite existing research without checking freshness score
- Agent cannot access user personal data beyond the scope of the interview
- Agent cannot schedule or modify interview times

#### Analytics Agent

**Purpose:** Runs nightly aggregation queries to populate metrics tables.

**Repository interaction:**
1. Agent calls analytics repository methods to perform aggregations
2. Agent writes results to metrics tables via the analytics repository
3. Agent reads previous metrics for trend computation

**Restrictions:**
- Agent has read-only access to all domain repositories
- Agent has write access only to analytics repositories
- Agent cannot modify business entities

### Agent Repository Factory

Agents receive a restricted repository factory, not a full session:

```python
class AgentRepositoryFactory:
    """
    Creates repository instances for an AI agent.
    
    - Restricts which repositories the agent can access
    - Enforces a transaction boundary per agent operation
    - Logs all repository activity for audit
    - Sets session context for audit logging (agent_run_id)
    """
    
    def __init__(self, agent_name: str, agent_run_id: UUID):
        self._session = self._create_session()
        self._agent_name = agent_name
        self._agent_run_id = agent_run_id
        self._session.info["audit_user_id"] = None  # System operation
        self._session.info["audit_request_id"] = str(agent_run_id)
    
    # Factories for read-only repositories (available to all agents)
    @property
    def jobs(self) -> JobRepository:
        return JobRepository(self._session)
    
    # Explicit opt-in for write repositories
    def get_write_repository(self, repo_type: type) -> object:
        """Returns a write-capable repository or raises for unauthorized access."""
        if repo_type not in self._allowed_write_repos:
            raise UnauthorizedRepositoryAccess(self._agent_name, repo_type)
        return repo_type(self._session)
```

---

## Section 13: n8n Integration

### Integration Principle

n8n is an external workflow orchestrator. It should **never access the database directly**. n8n interacts with the system exclusively through the FastAPI application.

### The Wrong Approach

```
┌──────────────┐     ┌──────────┐
│   n8n        │────▶│  DB      │  ❌ n8n connects directly to PostgreSQL
│  (workflow)  │     │          │
└──────────────┘     └──────────┘
```

**Why this is wrong:**
- n8n bypasses all business logic, validation, audit, and security
- n8n workflows become tightly coupled to the database schema
- Schema changes require updating every n8n workflow
- No centralized error handling or logging
- Bypasses the repository layer entirely

### The Right Approach

```
┌──────────────┐     ┌──────────────────┐     ┌────────────────┐     ┌──────────┐
│   n8n        │────▶│  FastAPI          │────▶│  Service +     │────▶│  DB      │
│  (workflow)  │     │  Internal API     │     │  Repository    │     │          │
└──────────────┘     └──────────────────┘     └────────────────┘     └──────────┘
```

n8n calls internal FastAPI endpoints that are:
- Authenticated via API key (not user session)
- Rate-limited per workflow
- Logged for audit
- Backed by the full service + repository stack

### What n8n Should Call

| n8n Workflow | Endpoint to Call | Purpose |
|-------------|-----------------|---------|
| **Daily job scrape** | `POST /internal/agents/job-scout/trigger` | Triggers the Job Scout Agent via the agent runner |
| **Nightly ATS batch** | `POST /internal/agents/ats/run-pending` | Runs ATS evaluations on pending resume versions |
| **Weekly analytics** | `POST /internal/agents/analytics/aggregate` | Triggers the nightly metrics aggregation |
| **Email notifications** | `POST /internal/notifications/send` | Sends application/interview reminders |
| **Company research** | `POST /internal/agents/interview-research/run` | Triggers research for upcoming interviews |

### What n8n Should NOT Call

- **Database directly** (no `postgres://` connections in n8n)
- **Repository methods** (n8n is not a Python runtime)
- **Internal service functions** (n8n cannot import Python modules)

### Repository Exposure for n8n

If n8n needs to query data (e.g., "get all jobs that need ATS evaluation"), it does so through a read-only API endpoint, not by calling a repository:

```python
# FastAPI endpoint that n8n calls — internally uses repositories
@router.get("/internal/jobs/pending-evaluation")
async def get_pending_evaluation_jobs(
    api_key: Annotated[str, Depends(verify_internal_api_key)],
    repo: JobRepository = Depends(get_internal_repo),
):
    """Returns jobs that have been scraped but not yet evaluated."""
    return await repo.list_pending_evaluation()
```

### Recommendation

1. **n8n triggers agents, not databases.** n8n's role is scheduling and orchestration, not data access.
2. **All n8n workflows authenticate** with an internal API key stored in n8n credentials.
3. **n8n workflows call idempotent endpoints** — if a workflow retries, no duplicate data is created.
4. **n8n never has a database connection configured.** The only connection n8n should have is to the FastAPI application.
5. **Repository layer is invisible to n8n.** n8n knows about "trigger ATS evaluation" and "get pending jobs", not about `ATSEvaluationRepository` or `JobRepository`.

---

## Section 14: Scalability Review

### Assumptions

| Metric | Value |
|--------|-------|
| Users | 100,000 |
| Jobs | 10,000,000 |
| Applications | 100,000,000 |
| Agent runs per day | 1,000,000 |
| LLM responses per day | 5,000,000 |
| Resume versions | 50,000,000 |

### Potential Bottlenecks

| Bottleneck | Location | Risk | Mitigation |
|------------|----------|------|------------|
| **Job table size** | `jobs` — 10M rows | Index scan becomes slow | Partition by created_at (monthly); use BRIN indexes for time-range queries; archive jobs > 1 year |
| **Application status history** | `application_status_history` — 500M rows | Every application creates multiple history rows | Partition by created_at (monthly); query with time-range filters; use application_id index prefix |
| **LLM response storage** | `llm_responses` — 5M/day | Prompt text storage grows at ~1GB/day | Partition by created_at (daily); archive raw prompts to S3 after 30 days; store only metadata in DB |
| **Job search** | Full-text search on 10M jobs | tsquery scans degrade as table grows | Use partial index (active jobs only); materialize search results for common queries; consider Elasticsearch in V2 |
| **Keyword analysis** | `keyword_analysis` — billions of rows | Each ATS evaluation creates many keyword rows | Partition by created_at; aggregate keyword stats into metrics tables; purge raw analysis after 90 days |
| **Dashboard queries** | Aggregation across 100M applications | Real-time GROUP BY is expensive | Pre-aggregate into metrics tables; accept 1-hour staleness for dashboard data |
| **Concurrent agent runs** | 1000+ agents writing simultaneously | Transaction contention on hot rows | Minimize lock duration; use async I/O for LLM calls outside transactions; batch writes |

### Repository Complexity at Scale

| Factor | Complexity | Why |
|--------|------------|-----|
| Query planning | **O(log n)** | Index lookups remain fast even at 100M rows with proper indexing |
| Join performance | **O(n)** with index | Joins on indexed FK columns degrade linearly with rows scanned; use selective queries |
| Pagination depth | **O(offset)** | Deep offset pagination is O(n); cursor pagination is O(log n) |
| Bulk operations | **O(n)** | Linear in number of rows; batch chunking keeps per-statement cost low |
| Aggregation | **O(n)** | Full table scans are unavoidable for cross-section analysis; pre-aggregation reduces to O(m) where m << n |

### Optimization Opportunities

| Opportunity | Impact | Effort | When |
|-------------|--------|--------|------|
| **Cursor pagination** for all user-facing lists | Eliminates deep-offset slowdown | Low | Now |
| **Partial indexes** on all soft-delete tables | Reduces index size by 30-50% | Low | Now |
| **BRIN indexes** on time-series columns | 100x smaller than B-tree for time-range scans | Low | Phase 1 |
| **Materialized views** for common dashboard queries | Eliminates repeated aggregations | Medium | Phase 2 |
| **Partitioning** for time-series tables | Enables partition pruning on time-range queries | Medium | Phase 1 (at creation time) |
| **Covering indexes** for frequent queries | Eliminates heap lookups | Medium | Phase 2 (monitor slow queries) |
| **Read replicas** for reporting queries | Offloads analytics from primary | High | Phase 3 (100k+ users) |
| **Connection pooling** tuned per workload type | Prevents connection exhaustion | Low | Now |
| **Batch agent writes** (accumulate, then flush) | Reduces transaction commits by 10x | Medium | Phase 2 |

### Future Partitioning Strategy

| Table | Partition Key | Partition Type | Granularity |
|-------|--------------|----------------|-------------|
| `jobs` | created_at | RANGE | Monthly |
| `applications` | created_at | RANGE | Monthly |
| `application_status_history` | created_at | RANGE | Monthly |
| `llm_responses` | created_at | RANGE | Daily |
| `agent_runs` | created_at | RANGE | Monthly |
| `audit_logs` | created_at | RANGE | Monthly |
| `keyword_analysis` | created_at | RANGE | Monthly |
| `job_matches` | created_at | RANGE | Monthly |

Partitioning is declared at table creation time. The repository layer is **partition-aware** — queries include the partition key in WHERE clauses so the query planner can prune partitions. The repository does not need to know the partition structure; it just includes date-range filters in its queries.

### Repository Layer Impact

At 100M+ rows, the repository layer handles:
1. **Query routing** — ensure all queries include partition key filters
2. **Batch sizing** — adapt batch sizes based on table size (smaller batches for larger tables)
3. **Archive workflows** — provide `archive_before(date)` and `purge_before(date)` methods
4. **Read replicas** — support read-only sessions that connect to replica databases
5. **Circuit breakers** — detect slow queries and fail fast rather than hanging

---

## Section 15: Final Recommendations

### Repository Design Principles

1. **Single Responsibility.** Each repository manages exactly one aggregate root. If a repository has more than 15 methods, it's doing too much.

2. **Session Scoped.** A repository instance is created with a session and lives only as long as that session. Never store repository instances globally.

3. **No Business Logic.** Repositories do not implement business rules. They store and retrieve data. Business logic lives in services.

4. **Explicit Over Implicit.** Repository methods should document what queries they execute, what indexes they use, and what their performance profile is.

5. **Compose, Don't Inherit.** Prefer composition (mixing in `ReadRepository`, `UpdateRepository`) over deep inheritance hierarchies. Use the `GenericRepository` for CRUD and extend with custom methods.

6. **Async Always.** Every repository method is async. The repository layer never blocks.

7. **Return Domain Models.** Repositories return SQLAlchemy mapped instances, not dicts or tuples. Consumers work with domain objects.

8. **Pagination Required.** Every method that returns a list supports pagination. Never return unbounded result sets.

9. **Soft Delete Everywhere.** Business entities use soft deletes. The repository enforces this at the query level.

10. **Audit Transparent.** The repository does not manage audit. Audit is handled by event listeners. The repository only ensures the session context is populated.

### Anti-Patterns to Avoid

| Anti-Pattern | Why It's Harmful | Alternative |
|-------------|-----------------|-------------|
| **Smart repositories** | Repositories that implement business logic become untestable and hard to maintain | Move logic to service layer |
| **Repository per table** | Creates too many repositories; services juggle 10+ repositories | One repository per aggregate root; children accessed through the parent |
| **Generic read/write everywhere** | Every service gets full CRUD access to every entity | Use interface segregation: read-only repositories for analytics, write repositories for agents |
| **Session passing** | Services create sessions and pass them around | Use UnitOfWork; services receive a UoW, not a raw session |
| **N+1 queries** | Loading relationships one at a time | Use explicit eager loading at query time |
| **Giant repository classes** | 50+ methods on a single repository → maintenance nightmare | Split into focused repositories (e.g., `JobReadRepository`, `JobWriteRepository`) |
| **Repository returning raw SQL** | Breaks the domain model abstraction | Always map results back to domain models or typed DTOs |
| **Caching in repositories** | Repositories should not know about caching | Cache at the service layer; invalidate after repository writes |
| **Committing in repositories** | The repository should not own the transaction | The UnitOfWork or caller commits |
| **Repository inheritance for code reuse** | Deep inheritance chains are fragile | Use composition (mixins) or delegation |

### Production Checklist

Before deploying the repository layer to production:

- [ ] All repositories have unit tests for CRUD operations
- [ ] All repositories have integration tests for custom query methods
- [ ] Soft delete filtering is verified for every read method
- [ ] Pagination is verified for boundary conditions (empty, single page, multi-page)
- [ ] Unique constraint violations are tested and return `DuplicateEntityError`
- [ ] Foreign key violations are tested and return `ForeignKeyError`
- [ ] Bulk operations are tested for partial success scenarios
- [ ] `selectinload` queries are verified to emit correct number of SQL statements
- [ ] Audit logs are created for every write operation (verify with test)
- [ ] Repository factory properly restricts agent write access
- [ ] Internal API endpoints (for n8n) are authenticated and rate-limited
- [ ] Session lifecycle is verified (no leaked sessions, no stale data after commit)
- [ ] All queries are reviewed for index usage (EXPLAIN ANALYZE on slow queries)
- [ ] All paginated queries have deterministic ORDER BY
- [ ] Batch sizes are configured per operation type
- [ ] Error handling translates all SQLAlchemy exceptions to RepositoryError types

### Repository Governance Rules

1. **Repository Review Checklist.** Every new repository method must pass this review:
   - Does it belong to the right aggregate root?
   - Is it a data access concern, not business logic?
   - Does it have proper pagination and filtering?
   - Does it handle soft deletes correctly?
   - Is the query profile documented?

2. **No Direct SQLAlchemy in Services.** Services must not import `select`, `Session`, or any SQLAlchemy types. All data access goes through repositories.

3. **Repository Naming Convention.**
   - File: `snake_case.py` matching the model name
   - Class: `PascalCase` matching the aggregate + `Repository`
   - Methods: `snake_case` describing the operation (`get_by_email`, `list_active`, `create_version`)

4. **Method Signature Convention.**
   - Parameters: domain model objects or primitive types (UUID, str, int)
   - Returns: domain model, `list[domain_model]`, `Page[domain_model]`, `None`, or `bool`
   - Never return `Result` objects, `Row` tuples, or raw dicts

5. **Query Documentation.** Every custom query method (non-CRUD) must have:
   - A docstring describing what the query does
   - A comment with the SQL or equivalent (for review)
   - Notation of which indexes it relies on

6. **Dead Repository Detection.** A repository method that is not called by any service for 90 days should be deprecated and removed. Use code coverage tools to detect unused methods.

7. **Cross-Domain Repository Access.** If Repository A needs data from Domain B, it must go through Domain B's service, not directly to Domain B's repository. This prevents circular dependencies.

8. **Read-Only by Default.** All repositories start with read-only capabilities. Write methods are added explicitly when a service requires them. This prevents accidental writes from read-only workflows.

---

*End of Repository Layer Architecture Document*
