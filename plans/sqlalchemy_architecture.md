# SQLAlchemy Architecture Document
## AI-Powered Job Search Operating System

**Document Type:** ORM Architecture & Implementation Guide  
**Version:** 1.0  
**Status:** Production-Grade Reference  
**Precedes:** Model implementation, API routes, service layer development

---

## Table of Contents

1. [Base Model Inheritance Strategy](#section-1-base-model-inheritance-strategy)
2. [Domain Model Organization](#section-2-domain-model-organization)
3. [Relationship & Loading Strategy](#section-3-relationship--loading-strategy)
4. [Enum Strategy](#section-4-enum-strategy)
5. [UUID Strategy](#section-5-uuid-strategy)
6. [Audit Implementation](#section-6-audit-implementation)
7. [Soft Delete Strategy](#section-7-soft-delete-strategy)
8. [Multi-Tenancy Design](#section-8-multi-tenancy-design)
9. [File Storage Architecture](#section-9-file-storage-architecture)
10. [AI Domain Models & OS LLM Support](#section-10-ai-domain-models--os-llm-support)
11. [Vector Search Preparation](#section-11-vector-search-preparation)
12. [Session & Connection Management](#section-12-session--connection-management)
13. [Alembic Migration Strategy](#section-13-alembic-migration-strategy)
14. [Testing Strategy](#section-14-testing-strategy)
15. [Scalability & Performance](#section-15-scalability--performance)

---

## SECTION 1: BASE MODEL INHERITANCE STRATEGY

### 1.1 The DeclarativeBase

A single `DeclarativeBase` is shared across the entire application. Every model imports from `app.core.base`, never from `sqlalchemy` directly.

```
backend/app/core/base.py
  ├── Base              → DeclarativeBase (single metadata for Alembic)
  ├── TimestampMixin    → created_at, updated_at (all tables)
  ├── SoftDeleteMixin   → deleted_at (business entities only)
  └── AuditMixin        → TimestampMixin + SoftDeleteMixin (convenience)
```

**Rule:** `Base` is the single source of truth for metadata. Alembic's `env.py` imports `Base.metadata` for autogenerate. Every model in every domain inherits from `Base`.

### 1.2 Mixin Hierarchy

```
            DeclarativeBase (sqlalchemy.orm)
                    │
                 Base
                /     \
   TimestampMixin    SoftDeleteMixin
          \             /
           AuditMixin (TimestampMixin + SoftDeleteMixin)

   TenantMixin (future — adds tenant_id column)
```

**Mixin application rules:**

| Mixin | Tables | Rationale |
|---|---|---|
| `AuditMixin` (created_at, updated_at, deleted_at) | All business entities: users, master_resumes, resume_versions, jobs, applications, interviews | Full lifecycle tracking with soft delete |
| `TimestampMixin` (created_at, updated_at only) | Append-only tables: ats_evaluations, application_events, audit_logs, llm_responses, agent_runs | History must never be deleted |
| `TimestampMixin` only | Lookup tables: prompt_templates, job_sources, agents | Reference data, never deleted |
| Neither | Junction tables with no audit need | Future: user_skills, user_blacklisted_companies |

### 1.3 Current Implementation

The existing `core/base.py` implements:

```python
class Base(DeclarativeBase):
    type_annotation_map: dict[Any, Any] = {
        uuid.UUID: UUID(as_uuid=True),
    }

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False
    )

class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

class AuditMixin(TimestampMixin, SoftDeleteMixin):
    pass
```

**Key decisions:**
- `server_default=func.now()` uses the DB clock, not the app clock — safer in distributed environments.
- `onupdate=func.now()` updates `updated_at` on every row modification via the ORM.
- `DateTime(timezone=True)` stores TIMESTAMPTZ — always UTC in the DB, displayed in client timezone.
- `UUID(as_uuid=True)` in `type_annotation_map` means any `Mapped[uuid.UUID]` column auto-maps to PostgreSQL UUID.

### 1.4 Type Annotation Map Extension

The current `type_annotation_map` only covers `uuid.UUID`. As the schema grows, extend it:

```python
type_annotation_map: dict[Any, Any] = {
    uuid.UUID: UUID(as_uuid=True),
    dict: JSONB,                          # Auto-map dict → JSONB
    list[str]: ARRAY(String),             # Auto-map list[str] → TEXT[]
    Decimal: Numeric(12, 6),              # Auto-map Decimal → NUMERIC(12,6)
}
```

**Caveat:** Some columns need specific precision (e.g., `Numeric(5, 2)` for scores). For those, use explicit `mapped_column(Numeric(5, 2))` rather than relying on the annotation map.

---

## SECTION 2: DOMAIN MODEL ORGANIZATION

### 2.1 Directory Structure

```
backend/app/
├── core/
│   ├── base.py           ← DeclarativeBase + mixins
│   ├── audit.py          ← AuditLog model + event listeners
│   ├── __init__.py
│
├── shared/
│   ├── enums.py          ← All domain enums (single file)
│   ├── __init__.py
│
├── domains/
│   ├── identity/
│   │   ├── __init__.py
│   │   └── models.py     ← User, UserProfile, UserPreferences
│   │
│   ├── resume/
│   │   ├── __init__.py
│   │   └── models.py     ← MasterResume, ResumeFile, ResumeVersion, ResumeEmbedding
│   │
│   ├── jobs/
│   │   ├── __init__.py
│   │   └── models.py     ← Job, JobMatch
│   │
│   ├── ats/
│   │   ├── __init__.py
│   │   └── models.py     ← ATSEvaluation, ATSOptimizationRun
│   │
│   ├── applications/
│   │   ├── __init__.py
│   │   └── models.py     ← Application, ApplicationEvent
│   │
│   ├── interviews/
│   │   ├── __init__.py
│   │   └── models.py     ← Interview, InterviewRound, InterviewFeedback
│   │
│   ├── ai/
│   │   ├── __init__.py
│   │   └── models.py     ← AgentRun, LLMResponse, PromptTemplate
│   │
│   ├── analytics/
│   │   ├── __init__.py
│   │   └── models.py     ← ApplicationMetrics
│   │
│   └── __init__.py
│
├── database.py           ← async engine, session factory, get_db()
├── config.py             ← pydantic-settings configuration
└── main.py               ← FastAPI app factory
```

### 2.2 Model Import Convention

Every domain model file uses `TYPE_CHECKING` guards for cross-domain relationships:

```python
from __future__ import annotations  # not yet used, but recommended for 3.13

from typing import TYPE_CHECKING

from app.core.base import AuditMixin, Base, TimestampMixin

if TYPE_CHECKING:
    from app.domains.identity.models import User
    from app.domains.jobs.models import Job
```

This prevents circular imports at runtime while enabling full type annotations for IDE support.

### 2.3 Schema-Not-yet-Implemented Tracking

The `schema_v2.md` defines 51 tables. The currently implemented models cover approximately 21 tables. The remaining ~30 tables are tracked here:

**Implemented (21 tables):**
- Identity: users, user_profiles, user_preferences
- Resume: master_resumes, resume_files, resume_versions, resume_embeddings
- Jobs: jobs, job_matches
- ATS: ats_evaluations, ats_optimization_runs
- Applications: applications, application_events
- Interviews: interviews, interview_rounds, interview_feedback
- AI: agent_runs, llm_responses, prompt_templates
- Analytics: application_metrics
- System: audit_logs (in core/audit.py)

**Not yet implemented (~30 tables from schema_v2.md):**

| Phase | Tables | Priority |
|---|---|---|
| Identity extensions | user_skills, user_blacklisted_companies | Low (V1.1) |
| Resume detail | resume_sections, resume_experience, resume_projects, resume_education, resume_skills, resume_version_history | Medium (V1.2) |
| Job domain | companies, job_sources, saved_jobs, rejected_jobs | Low (V1.1) |
| ATS detail | ats_iterations, keyword_analysis, improvement_suggestions | Medium (V1.2) |
| Application detail | application_status_history, application_documents | Medium (V1.2) |
| Interview detail | interview_notes | Low (V1.2) |
| AI detail | agents, prompt_versions, execution_logs, evaluation_results | Low (V1.1) |
| Research | company_research, interview_preparation, market_intelligence | Low (V1.3) |
| Analytics | resume_metrics, ats_metrics, interview_metrics, agent_metrics | Low (V1.3) |
| System | tenants | Future (SaaS) |

### 2.4 Cross-Domain Relationship Wiring

Relationships that cross domain boundaries are wired lazily to avoid circular import issues:

```python
# In identity/models.py:
class User(AuditMixin, Base):
    resumes: Mapped[list["MasterResume"]] = relationship(
        "MasterResume", back_populates="user", cascade="all, delete-orphan"
    )
    jobs: Mapped[list["Job"]] = relationship("Job", back_populates="user")
    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="user", cascade="all, delete-orphan"
    )
    agent_runs: Mapped[list["AgentRun"]] = relationship(
        "AgentRun", back_populates="user"
    )
```

The relationship string references (e.g., `"MasterResume"`) are resolved at mapper configuration time, not import time, which avoids circular import problems.

### 2.5 Cascade Strategy

| Cascade | When | Tables |
|---|---|---|
| `all, delete-orphan` | Strong ownership — child cannot exist without parent | User→Resume, MasterResume→ResumeVersion, Application→Event, Interview→Round |
| Default (nothing) | Reference — child survives parent deletion | User→Job, User→AgentRun, Job→ATSEvaluation |
| `SET NULL` at DB level (via FK ondelete) | Historical preservation | ResumeVersion→job_id, Application→resume_version_id |

---

## SECTION 3: RELATIONSHIP & LOADING STRATEGY

### 3.1 Loading Strategy by Relationship Type

| Relationship Type | Default `lazy` | Rationale |
|---|---|---|
| `1:1` (uselist=False) | `lazy="joined"` | The related row is always needed; one extra JOIN is minimal |
| `1:N` small (expected < 20 children) | `lazy="selectin"` | Batch loads children with IN clause; efficient for small sets |
| `1:N` large (expected 100+ children) | `lazy="select"` | Load on demand; use pagination in service layer |
| `N:1` (many-to-one, FK side) | `lazy="selectin"` | Load the parent when needed |
| Cross-domain references | `lazy="select"` (explicit) | Avoid accidental N+1 across domain boundaries |

### 3.2 Current Relationship Configuration Audit

The existing models predominantly use the default `lazy="select"` (SQLAlchemy 2.0 default). For V1, this is acceptable. For V1.1+, add explicit loading strategies:

```python
# 1:1 — use joined load (the related row is always needed)
profile: Mapped["UserProfile"] = relationship(
    "UserProfile", back_populates="user",
    uselist=False, lazy="joined", cascade="all, delete-orphan"
)

# 1:N small — use selectin
versions: Mapped[list["ResumeVersion"]] = relationship(
    "ResumeVersion", back_populates="master_resume",
    lazy="selectin", cascade="all, delete-orphan"
)

# N:1 (FK side of the relationship)
job: Mapped["Job"] = relationship("Job", back_populates="resume_versions", lazy="selectin")
```

### 3.3 Eager Loading in Service Layer

Rather than changing model defaults, use `joinedload()` / `selectinload()` at query time in the service layer:

```python
# Service layer
from sqlalchemy.orm import selectinload

stmt = (
    select(Application)
    .options(selectinload(Application.job))
    .options(selectinload(Application.resume_version))
    .options(selectinload(Application.events))
    .where(Application.user_id == user_id, Application.deleted_at.is_(None))
)
```

This keeps model defaults conservative (avoiding accidental over-fetching) while allowing the service layer to optimize specific query patterns.

### 3.4 N+1 Query Prevention

**Rule:** Every relationship accessed inside a loop must use eager loading or a batch strategy.

**Bad:**
```python
for app in await db.execute(select(Application).where(...)):
    print(app.job.role_title)  # N+1: one query per application
```

**Good:**
```python
stmt = select(Application).options(selectinload(Application.job))
result = await db.execute(stmt)
for app in result.scalars():
    print(app.job.role_title)  # 1 query for all jobs
```

### 3.5 Relationship Direction Convention

The `back_populates` pattern is used everywhere (not `backref`) for explicit bidirectional wiring:

```python
# In parent model:
children: Mapped[list["Child"]] = relationship("Child", back_populates="parent")

# In child model:
parent: Mapped["Parent"] = relationship("Parent", back_populates="children")
```

This ensures both sides are explicitly defined and visible in the codebase.

---

## SECTION 4: ENUM STRATEGY

### 4.1 Single-File Enum Registry

All domain enums live in `backend/app/shared/enums.py`. This single file provides:

1. **Python enum classes** with `str` base for direct JSON serialization
2. **PostgreSQL native ENUM types** via `sa.Enum` in the DDL

```python
class ApplicationStatus(str, enum.Enum):
    SAVED = "saved"
    READY = "ready"
    APPLIED = "applied"
    SCREENING = "screening"
    # ...
```

### 4.2 Enum Mapping in Models

Enums are stored as strings in the database (not native PostgreSQL ENUMs) for maximum flexibility:

```python
# In models.py
from app.shared.enums import ApplicationStatus

class Application(AuditMixin, Base):
    __tablename__ = "applications"

    status: Mapped[str] = mapped_column(
        String(50),
        default=ApplicationStatus.SAVED,
        nullable=False,
        index=True,
    )
```

**Why strings instead of native ENUMs:**

| Concern | String Column | Native ENUM |
|---|---|---|
| Migration cost to add new value | `ALTER COLUMN` with no rewrite | `ALTER TYPE ... ADD VALUE` (requires exclusive lock) |
| Cross-database compatibility | Works everywhere | PostgreSQL-specific |
| Application validation | Pydantic + service layer | DB-level + service layer |
| Readability in DB console | Human-readable | Human-readable |

**Decision:** Use `String(50)` with application-level validation. The CHECK constraints in `schema_v2.md` are implemented as SQLAlchemy `CheckConstraint` on models for defense-in-depth where critical.

### 4.3 Current Enum Inventory

| Enum | Values | Used By |
|---|---|---|
| `JobSourceType` | linkedin, lever, greenhouse, wellfound, naukri, indeed, manual, other | Job.source |
| `JobStatus` | active, expired, filled, unknown | Job.status |
| `EmploymentType` | full_time, part_time, contract, freelance, internship, other | Job.employment_type |
| `WorkMode` | remote, onsite, hybrid | Job.work_mode |
| `ResumeParsingStatus` | pending, processing, completed, failed | MasterResume.parsing_status |
| `ATSOptimizationStatus` | running, completed, failed, max_iterations_reached | ATSOptimizationRun.status |
| `ApplicationStatus` | saved, ready, applied, screening, online_assessment, technical_round, manager_round, hr_round, offer, rejected, withdrawn, accepted | Application.status |
| `ApplicationEventType` | status_change, note_added, document_uploaded, follow_up_sent, interview_scheduled, offer_received, system_update, agent_action | ApplicationEvent.event_type |
| `InterviewRoundType` | recruiter_screening, hr_round, technical_phone, technical_onsite, coding_challenge, system_design, behavioral, manager_round, final_round, offer_discussion, other | InterviewRound.round_type |
| `InterviewRoundStatus` | scheduled, completed, cancelled, rescheduled, no_show | InterviewRound.status |
| `InterviewOutcome` | passed, failed, pending, unknown | InterviewRound.outcome |
| `AgentRunStatus` | pending, running, completed, failed, cancelled | AgentRun.status |
| `AgentTriggerType` | scheduled, manual, event, webhook, api | AgentRun.trigger_type |
| `LLMProvider` | openai, anthropic, deepseek, google, mistral, local, other | LLMResponse.model_provider |
| `PromptCategory` | resume_tailoring, ats_evaluation, job_matching, interview_prep, company_research, cover_letter, analytics, other | PromptTemplate.category |
| `MetricPeriodType` | daily, weekly, monthly, quarterly | ApplicationMetrics.period_type |

### 4.4 Future Enum Migration Pattern

When adding values to an enum:
1. Add the value to the Python enum class
2. Add the value to the CHECK constraint via Alembic migration (if CHECK exists)
3. No DB changes if using plain `String` column (recommended)

---

## SECTION 5: UUID STRATEGY

### 5.1 UUID v4 — Universal Primary Key

All primary keys use UUID v4, generated by the application layer.

```python
class MasterResume(AuditMixin, Base):
    __tablename__ = "master_resumes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
```

### 5.2 Why App-Layer Generation

| Advantage | Explanation |
|---|---|
| Set FK references before INSERT of parent | Create child objects with the parent's UUID before the parent is committed |
| No DB round-trip for ID | The app generates the ID locally without calling `gen_random_uuid()` |
| Distributed safety | Zero collision risk across processes, threads, or machines |
| Predictable object graphs | You know all IDs before any DB interaction |

### 5.3 UUID Type Mapping

The `Base.type_annotation_map` in `core/base.py` automatically maps `uuid.UUID` to PostgreSQL's `UUID` type:

```python
type_annotation_map: dict[Any, Any] = {
    uuid.UUID: UUID(as_uuid=True),  # All Mapped[uuid.UUID] → UUID column
}
```

This means:
```python
# Becomes UUID column automatically via type_annotation_map
id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
```

### 5.4 Future Consideration: UUIDv7

UUIDv7 provides time-ordered values that reduce B-tree page splits in the primary key index:

| UUID Version | Ordering | B-tree Performance | When |
|---|---|---|---|
| UUIDv4 | Random | Page splits on insert (slower at high volume) | V1 |
| UUIDv7 | Time-sorted | Sequential inserts, no page splits | Future (V2) |

**Migration path:** Models use `uuid.uuid4()` as `default`. Switching to UUIDv7 is a code-level change — no DB migration needed because it's still 128 bits.

```python
# Future: switch to uuid7
import uuid6  # or ulid

class MasterResume(AuditMixin, Base):
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid6.uuid7
    )
```

---

## SECTION 6: AUDIT IMPLEMENTATION

### 6.1 Two-Layer Audit Architecture

**Layer 1: Column-level metadata (on every business table)**
- `created_at`, `updated_at` — via `TimestampMixin`
- `deleted_at` — via `SoftDeleteMixin` / `AuditMixin`
- `created_by`, `updated_by` — future addition via `AuditMixin`

**Layer 2: Table-level audit log (append-only)**
- `audit_logs` table in `core/audit.py`
- Captured via SQLAlchemy `after_flush` event listeners
- Records: user_id, table_name, record_id, operation, old_values, new_values, changed_fields, ip_address, request_id

### 6.2 AuditLog Model

Located in `backend/app/core/audit.py`:

```python
class AuditLog(TimestampMixin, Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True
    )
    table_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    operation: Mapped[str] = mapped_column(
        String(20), nullable=False, doc="INSERT | UPDATE | DELETE"
    )
    old_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    new_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    changed_fields: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
```

### 6.3 Event Listener Implementation

The `after_flush` listener in `core/audit.py`:

1. Walks `session.new`, `session.dirty`, `session.deleted`
2. Filters to tables in `AUDITED_TABLES` set
3. Creates `AuditLog` rows with before/after snapshots
4. Adds them to the **same session** (same transaction as the mutation)

```python
AUDITED_TABLES: set[str] = {
    "users", "master_resumes", "resume_versions", "jobs", "applications",
}

def setup_audit_listeners() -> None:
    @event.listens_for(Session, "after_flush")
    def receive_after_flush(session: Session, flush_context: Any) -> None:
        # Capture INSERTs / UPDATEs / DELETEs
        # Create AuditLog entries
        # Add to session
```

### 6.4 Injecting Request Context

The `get_db()` FastAPI dependency injects request context into `session.info`:

```python
async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        session.info["audit_ip"] = request.client.host if request.client else None
        session.info["audit_request_id"] = request.headers.get("X-Request-ID")
        # audit_user_id is set in get_current_user dependency after authentication
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### 6.5 Tables Currently Audited

| Table | Why |
|---|---|
| users | Account lifecycle |
| master_resumes | Canonical resume changes |
| resume_versions | AI-generated version creation |
| jobs | Scraped job lifecycle |
| applications | Application state changes |

**Tables NOT audited** (already append-only or immutable):
- ats_evaluations (immutable append-only)
- application_events (already the event log)
- audit_logs itself (infinite loop prevention)
- prompt_templates (system-managed, low change frequency)

### 6.6 Future: Adding `created_by` / `updated_by`

For V1.1+, add `created_by` and `updated_by` columns to `AuditMixin`:

```python
class AuditMixin(TimestampMixin, SoftDeleteMixin):
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, default=None
    )
```

These are set by the service layer, not automatically by the ORM. The `after_flush` audit listener already captures who made changes — this is a convenience for fast queries like "who created this application?" without joining `audit_logs`.

---

## SECTION 7: SOFT DELETE STRATEGY

### 7.1 Implementation

Soft delete is implemented via `SoftDeleteMixin` (or `AuditMixin` which includes it):

```python
class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
```

### 7.2 Where to Apply

| Mixin | Tables | Delete Behavior |
|---|---|---|
| `AuditMixin` (has deleted_at) | users, master_resumes, resume_versions, jobs, applications, interviews | Soft delete only |
| `TimestampMixin` (no deleted_at) | ats_evaluations, application_events, audit_logs, agent_runs, llm_responses, prompt_templates | Never deleted (append-only) |
| `TimestampMixin` (no deleted_at) | user_profiles, user_preferences, job_matches | Cascade deleted with parent |

### 7.3 Query Patterns

The service layer must filter `deleted_at IS NULL` on all business entity queries:

```python
# Get active applications for a user
stmt = (
    select(Application)
    .where(
        Application.user_id == user_id,
        Application.deleted_at.is_(None),
    )
)
```

### 7.4 Partial Indexes for Soft Delete

As documented in `schema_v2.md`, every index on a soft-deletable table should include `WHERE deleted_at IS NULL`:

```python
Index("idx_applications_active_user", "user_id", "status",
      postgresql_where="deleted_at IS NULL"),
```

This reduces index size by 40-60% because deleted records are excluded from the index.

### 7.5 Future: Global Soft-Delete Filter

For V2, implement a SQLAlchemy `Query`-level or event-listener-level filter that automatically appends `WHERE deleted_at IS NULL` to all queries on soft-deletable tables:

```python
# Conceptual: not implemented yet
@event.listens_for(Query, "before_compile", retval=True)
def add_soft_delete_filter(query: Query) -> Query:
    for entity in query.column_descriptions:
        if hasattr(entity["entity"], "deleted_at"):
            query = query.filter(entity["entity"].deleted_at.is_(None))
    return query
```

**Warning:** This makes it impossible to query deleted records without explicit bypass. Only enable when the application never needs to query deleted records (rare).

---

## SECTION 8: MULTI-TENANCY DESIGN

### 8.1 Current State

V1 is single-tenant (one user). However, every table already has a `user_id` FK that enables future row-level isolation:

```
users (tenant root)
  ├── master_resumes.user_id
  ├── jobs.user_id
  ├── applications.user_id
  ├── ats_evaluations.user_id
  ├── interviews.user_id
  ├── agent_runs.user_id
  └── application_metrics.user_id
```

### 8.2 Future: TenantMixin

When SaaS multi-tenancy is introduced, add a `TenantMixin`:

```python
class TenantMixin:
    """Adds tenant_id to every domain table for multi-tenant isolation."""

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id"),
        nullable=False,
        index=True,
    )
```

Every domain model would then inherit from both `AuditMixin` and `TenantMixin`:

```python
class Job(AuditMixin, TenantMixin, Base):
    __tablename__ = "jobs"
    # ...
```

### 8.3 Implementation Phases

| Phase | Mechanism | When |
|---|---|---|
| V1 | Application-level `WHERE user_id = :current_user` | Current |
| V2 | Row-Level Security (RLS) policies on PostgreSQL | SaaS launch |
| V3 | Schema-per-tenant for enterprise customers | Enterprise tier |

### 8.4 RLS Policy Template (Future)

```sql
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON jobs
    USING (tenant_id = current_setting('app.tenant_id')::UUID);
```

The `tenant_id` is set in `get_db()` from the authenticated token, parallel to how `audit_user_id` is set today.

### 8.5 Shared Resources (Not Tenant-Scoped)

| Resource | Reason |
|---|---|
| prompt_templates | System-managed prompt library |
| agents | Agent definitions are system-wide |
| job_sources | Reference data for all tenants |
| audit_logs | Shared audit trail (tenant filter at query time) |

---

## SECTION 9: FILE STORAGE ARCHITECTURE

### 9.1 Pointer Pattern

Files are stored in S3/MinIO. The database stores the pointer (bucket + key), never the file content:

```python
class ResumeFile(TimestampMixin, Base):
    __tablename__ = "resume_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("master_resumes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    file_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="File format: pdf | docx | md"
    )
    s3_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_key: Mapped[str] = mapped_column(
        String(500), nullable=False,
        doc="S3 object key. Construct download URL via presigned_url(bucket, key, ttl=3600)."
    )
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    checksum: Mapped[str | None] = mapped_column(
        String(64), nullable=True, doc="SHA-256 for integrity verification"
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
```

### 9.2 File Type Table

The existing `ResumeFile` stores:
- Uploaded original files (PDF, DOCX) from the user
- Generated output files (PDF, markdown) from the AI

For generated files, the resume version also stores S3 keys:
```python
class ResumeVersion(AuditMixin, Base):
    s3_pdf_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    s3_markdown_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
```

### 9.3 Application Documents

The `application_documents` table (future implementation) will store cover letters and other application-related files:

```python
class ApplicationDocument(TimestampMixin, Base):
    __tablename__ = "application_documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    document_type: Mapped[str] = mapped_column(
        String(50), nullable=False, doc="cover_letter | resume | portfolio | other"
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_submitted: Mapped[bool] = mapped_column(Boolean, default=False)
    submitted_at: Mapped[datetime | None] = mapped_column(nullable=True)
```

### 9.4 S3 Key Structure Convention

```
{tenant_id}/{entity_type}/{entity_id}/{filename}

Examples:
  default/resumes/abc-123/original.pdf
  default/resumes/abc-123/v3-tailored.pdf
  default/applications/xyz-789/cover-letter.pdf
```

### 9.5 File Storage Service (Future)

A dedicated file service will handle:

```python
class FileStorageService:
    async def upload(self, bucket: str, key: str, content: bytes) -> str:
        """Upload and return checksum."""

    async def download(self, bucket: str, key: str) -> bytes:
        """Download file content."""

    async def presigned_url(self, bucket: str, key: str, ttl: int = 3600) -> str:
        """Generate time-limited download URL."""

    async def delete(self, bucket: str, key: str) -> None:
        """Soft-delete the S3 object."""
```

The model layer stores pointers. The service layer handles file operations. No file content ever reaches the database.

---

## SECTION 10: AI DOMAIN MODELS & OS LLM SUPPORT

### 10.1 AgentRun Model

The complete execution record of one AI agent invocation:

```python
class AgentRun(TimestampMixin, Base):
    __tablename__ = "agent_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    agent_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    agent_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    workflow_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    trigger_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    trigger_source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    input_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    output_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default=AgentRunStatus.PENDING, nullable=False, index=True,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_trace: Mapped[str | None] = mapped_column(Text, nullable=True)
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retries: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
```

### 10.2 LLMResponse Model

The atomic unit of AI computation — one LLM API call:

```python
class LLMResponse(TimestampMixin, Base):
    __tablename__ = "llm_responses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_runs.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    model_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    finish_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
```

### 10.3 OS LLM / Ollama Support

The `LLMProvider` enum already includes `LOCAL`:

```python
class LLMProvider(str, enum.Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    DEEPSEEK = "deepseek"
    GOOGLE = "google"
    MISTRAL = "mistral"
    LOCAL = "local"    # Ollama, vLLM, LocalAI
    OTHER = "other"
```

**Ollama integration patterns:**

1. **Provider routing:** The `model_provider` column stores `"local"` for Ollama calls.
2. **Model naming:** `model_name` stores the full Ollama model tag, e.g., `"llama3:70b"`, `"mistral:7b"`, `"codellama:34b"`.
3. **Cost tracking:** For local models, `cost_usd` is optional — set to 0 or the estimated electricity cost. The field accepts `NULL` for runs where cost is not tracked.
4. **Endpoint configuration:** The Ollama endpoint URL is stored in `app/config.py`, not in the database.

**Future: LLM Provider Configuration Table**

For V2, a `llm_provider_configs` table will store provider-specific settings:

```python
class LLMProviderConfig(TimestampMixin, Base):
    __tablename__ = "llm_provider_configs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)  # openai | anthropic | local
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    endpoint_url: Mapped[str | None] = mapped_column(String(500), nullable=True)  # For Ollama
    api_key_ref: Mapped[str | None] = mapped_column(
        String(255), nullable=True, doc="Reference to secret store (not the actual key)"
    )
    input_price_per_1k: Mapped[Decimal | None] = mapped_column(Numeric(10, 8), nullable=True)
    output_price_per_1k: Mapped[Decimal | None] = mapped_column(Numeric(10, 8), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
```

### 10.4 Execution Lifecycle

```
AgentRun.status flow:
  pending → running → completed | failed | cancelled

LLMResponse is created after each LLM call within an agent run.
One agent run → 1 to N LLM responses.
```

**Rule (IR-36):** Every agent run must be created in "pending" state before execution begins. The record exists before the work starts.

### 10.5 PromptTemplate Model

```python
class PromptTemplate(TimestampMixin, Base):
    __tablename__ = "prompt_templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    model_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
```

Future: `PromptVersion` table for immutable version history.

---

## SECTION 11: VECTOR SEARCH PREPARATION

### 11.1 Bridge Pattern

The vector database (Qdrant) stores the actual float[] vectors. The relational database stores the pointer:

```
PostgreSQL (resume_embeddings)          Qdrant
┌──────────────────────────────┐       ┌──────────────────┐
│ resume_version_id → UUID     │       │ collection: resumes │
│ qdrant_point_id  → UUID ────┼──────→│ point_id: UUID   │
│ embedding_model  → "nomic"   │       │ vector: float[]  │
│ qdrant_collection → "resumes"│       │ payload: {       │
│ embedding_dims  → 768        │       │   resume_version_id,
└──────────────────────────────┘       │   job_id, ... }  │
                                       └──────────────────┘
```

### 11.2 ResumeEmbedding Model

```python
class ResumeEmbedding(TimestampMixin, Base):
    __tablename__ = "resume_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resume_versions.id", ondelete="CASCADE"),
        nullable=False, unique=True, index=True,
    )
    embedding_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qdrant_collection: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qdrant_point_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True,
    )
    embedding_dims: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True, doc="Number of chunks for long documents"
    )
```

### 11.3 Query Pattern

```
1. Embed query text (e.g., job description) into vector
2. Search Qdrant for similar vectors → returns qdrant_point_ids
3. SELECT * FROM resume_embeddings WHERE qdrant_point_id = ANY(:point_ids)
4. JOIN resume_versions for full metadata
5. Return ranked results
```

### 11.4 Future Embedding Tables

When RAG expands, add bridge tables per domain:

| Table | Source Entity | Use Case |
|---|---|---|
| resume_embeddings (existing) | ResumeVersion | Semantic resume search |
| job_embeddings (future) | Job | Semantic job matching |
| company_research_embeddings (future) | Interview.company_research | Q&A over company knowledge |
| interview_qa_embeddings (future) | InterviewRound.actual_questions | Personal interview knowledge base |

---

## SECTION 12: SESSION & CONNECTION MANAGEMENT

### 12.1 Engine Configuration

```python
async_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,        # default: 5
    max_overflow=settings.DATABASE_MAX_OVERFLOW,  # default: 10
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,  # default: 30
    pool_pre_ping=True,   # test connections before use
    echo=settings.DATABASE_ECHO,  # SQL logging in dev
)
```

### 12.2 Session Factory

```python
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,  # prevents lazy-load errors after commit
    autocommit=False,
    autoflush=False,
)
```

**Key settings:**

| Setting | Value | Reason |
|---|---|---|
| `expire_on_commit` | `False` | Without this, accessing an attribute after commit would trigger a new DB query. Since we're async, that's an error if there's no active session. |
| `autoflush` | `False` | Prevents unexpected DB flushes during query execution. Service layer calls `flush()` explicitly when needed. |
| `autocommit` | `False` | Explicit transaction control. Never auto-commit. |

### 12.3 FastAPI Dependency

```python
async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        session.info["audit_ip"] = request.client.host if request.client else None
        session.info["audit_request_id"] = request.headers.get("X-Request-ID")
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

DBSession = Annotated[AsyncSession, Depends(get_db)]
```

### 12.4 Session Lifecycle

```
Request arrives
  → get_db() creates AsyncSession
    → inject audit context into session.info
      → yield session to route handler
        → route uses session for DB operations
      → after handler returns: commit()
    → on exception: rollback()
  → finally: close()
```

### 12.5 Background Task Sessions

For n8n workflows and background agents (not FastAPI request scope):

```python
async def get_background_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        session.info["audit_user_id"] = None  # system operation
        session.info["audit_ip"] = None
        session.info["audit_request_id"] = f"bg_{uuid.uuid4()}"
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

---

## SECTION 13: ALEMBIC MIGRATION STRATEGY

### 13.1 Environment Configuration

The Alembic `env.py` imports `Base.metadata` from `app.core.base`:

```python
# alembic/env.py
from app.core.base import Base
target_metadata = Base.metadata
```

All models in all domains must be imported before `target_metadata` is used:

```python
# alembic/env.py — ensure all models are imported
from app.domains import *  # Each __init__.py imports its models
```

### 13.2 Migration Workflow

```
1. Modify model in app/domains/{domain}/models.py
2. Run: alembic revision --autogenerate -m "description"
3. Review generated migration in alembic/versions/
4. Run: alembic upgrade head
5. Commit both the model change and the migration
```

### 13.3 Async vs. Sync

| Context | Driver | Purpose |
|---|---|---|
| Application | `asyncpg` (via `create_async_engine`) | Runtime queries |
| Migrations | `psycopg2` (via `create_engine`) | Alembic DDL operations |

The Alembic `env.py` uses a synchronous engine (`psycopg2`) because Alembic does not support async engines.

```python
# alembic/env.py
from alembic import context
from sqlalchemy import create_engine

def run_migrations_online() -> None:
    connectable = create_engine(settings.DATABASE_URL_SYNC)  # psycopg2 URL
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
```

### 13.4 Migration Naming Convention

```
{version}_{description}.py

Examples:
  0001_initial_schema.py
  0002_add_resume_sections.py
  0003_add_ats_iterations.py
```

### 13.5 Handling Existing Data

When adding non-nullable columns:

1. Add column as nullable
2. Backfill data for existing rows
3. Alter column to NOT NULL

```python
# Migration steps (manual):
op.add_column("jobs", sa.Column("source_id", sa.Integer(), nullable=True))
op.execute("UPDATE jobs SET source_id = (SELECT id FROM job_sources WHERE ...)")
op.alter_column("jobs", "source_id", nullable=False)
```

---

## SECTION 14: TESTING STRATEGY

### 14.1 Test Database Fixture

```python
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

@pytest.fixture
async def db_session():
    engine = create_async_engine("postgresql+asyncpg://test:test@localhost:5432/test")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession)
    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
```

### 14.2 Model Unit Tests

```python
@pytest.mark.asyncio
async def test_create_user(db_session: AsyncSession):
    user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_password="hashed_pwd",
        full_name="Test User",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    assert user.is_active is True
    assert user.is_verified is False
    assert user.created_at is not None
    assert user.updated_at is not None
```

### 14.3 Relationship Integrity Tests

```python
@pytest.mark.asyncio
async def test_user_resume_cascade(db_session: AsyncSession):
    user = User(id=uuid.uuid4(), email="test@example.com", hashed_password="pwd")
    resume = MasterResume(id=uuid.uuid4(), user_id=user.id, name="Test Resume")
    db_session.add(user)
    db_session.add(resume)
    await db_session.commit()

    # Cascade: deleting user deletes resumes
    await db_session.delete(user)
    await db_session.commit()

    result = await db_session.execute(
        select(MasterResume).where(MasterResume.id == resume.id)
    )
    assert result.scalar_one_or_none() is None
```

### 14.4 Audit Log Tests

```python
@pytest.mark.asyncio
async def test_audit_log_on_create(db_session: AsyncSession):
    # Arrange
    user = User(id=uuid.uuid4(), email="test@example.com", hashed_password="pwd")
    db_session.info["audit_user_id"] = user.id
    db_session.add(user)

    # Act
    await db_session.commit()

    # Assert
    result = await db_session.execute(
        select(AuditLog).where(AuditLog.table_name == "users")
    )
    log = result.scalar_one()
    assert log.operation == "INSERT"
    assert log.new_values["email"] == "test@example.com"
```

---

## SECTION 15: SCALABILITY & PERFORMANCE

### 15.1 Index Strategy

| Index Type | When | Tables |
|---|---|---|
| B-tree partial (`WHERE deleted_at IS NULL`) | Querying active records | All business tables |
| B-tree composite | Known query patterns | (user_id, status), (period_type, period_start) |
| GIN on ARRAY | Array containment queries | jobs.tech_stack, jobs.requirements |
| GIN trigram on TEXT | Full-text search | jobs.description_md |
| BRIN on created_at | Time-series range queries | agent_runs, llm_responses, audit_logs |

### 15.2 Query Optimization Patterns

**Pattern 1: Dashboard queries use pre-aggregated tables**
```python
# Bad: join 5+ tables on every dashboard load
# Good: read from application_metrics (single table, pre-computed)
```

**Pattern 2: Pagination over large result sets**
```python
stmt = (
    select(Job)
    .where(Job.user_id == user_id, Job.deleted_at.is_(None))
    .order_by(Job.posted_at.desc())
    .offset(offset)
    .limit(limit)
)
```

**Pattern 3: Select specific columns for list views**
```python
stmt = select(Job.id, Job.role_title, Job.company_name, Job.posted_at)
```

### 15.3 Connection Pool Sizing

| Environment | Pool Size | max_overflow | Total Connections |
|---|---|---|---|
| Development | 5 | 5 | 10 |
| Production (single user) | 10 | 5 | 15 |
| Production (SaaS, 1k users) | 20 | 10 | 30 |
| Production (SaaS, 10k users) | 50 | 20 | 70 |

### 15.4 Data Volume Readiness

The current model layer supports all volumes described in `schema_v2.md`. Specific readiness:

| Factor | Status | Action Needed |
|---|---|---|
| Soft-delete indexes | Partial | Add `WHERE deleted_at IS NULL` to all model `__table_args__` indexes |
| BRIN indexes | Not implemented | Add when time-series tables reach 1M+ rows |
| Partitioning | Not implemented | Add when tables reach 10M+ rows |
| Connection pooling | Configured | Adjust `pool_size` per deployment |
| Read replicas | Not configured | Future — application must be replica-aware |
| Materialized views | Not configured | Future — for analytics queries |

### 15.5 N+1 Query Checklist

Every time a new route or service is added, verify:

- [ ] All relationships accessed in loops use eager loading
- [ ] Dashboard queries hit pre-aggregated tables, not raw joins
- [ ] List endpoints use pagination (limit/offset or cursor-based)
- [ ] SELECT only the columns needed (no `SELECT *`)
- [ ] Filter by `deleted_at IS NULL` on business entity queries

---

## APPENDIX A: TABLE-TO-MODEL MAPPING

| Table | Model | File | Status |
|---|---|---|---|
| users | User | identity/models.py | ✅ Implemented |
| user_profiles | UserProfile | identity/models.py | ✅ Implemented |
| user_preferences | UserPreferences | identity/models.py | ✅ Implemented |
| master_resumes | MasterResume | resume/models.py | ✅ Implemented |
| resume_files | ResumeFile | resume/models.py | ✅ Implemented |
| resume_versions | ResumeVersion | resume/models.py | ✅ Implemented |
| resume_embeddings | ResumeEmbedding | resume/models.py | ✅ Implemented |
| jobs | Job | jobs/models.py | ✅ Implemented |
| job_matches | JobMatch | jobs/models.py | ✅ Implemented |
| ats_evaluations | ATSEvaluation | ats/models.py | ✅ Implemented |
| ats_optimization_runs | ATSOptimizationRun | ats/models.py | ✅ Implemented |
| applications | Application | applications/models.py | ✅ Implemented |
| application_events | ApplicationEvent | applications/models.py | ✅ Implemented |
| interviews | Interview | interviews/models.py | ✅ Implemented |
| interview_rounds | InterviewRound | interviews/models.py | ✅ Implemented |
| interview_feedback | InterviewFeedback | interviews/models.py | ✅ Implemented |
| agent_runs | AgentRun | ai/models.py | ✅ Implemented |
| llm_responses | LLMResponse | ai/models.py | ✅ Implemented |
| prompt_templates | PromptTemplate | ai/models.py | ✅ Implemented |
| application_metrics | ApplicationMetrics | analytics/models.py | ✅ Implemented |
| audit_logs | AuditLog | core/audit.py | ✅ Implemented |
| user_skills | _UserSkill (future) | identity/models.py | ⏳ Planned |
| user_blacklisted_companies | _UserBlacklistedCompany (future) | identity/models.py | ⏳ Planned |
| resume_sections | _ResumeSection (future) | resume/models.py | ⏳ Planned |
| resume_experience | _ResumeExperience (future) | resume/models.py | ⏳ Planned |
| resume_projects | _ResumeProject (future) | resume/models.py | ⏳ Planned |
| resume_education | _ResumeEducation (future) | resume/models.py | ⏳ Planned |
| resume_skills | _ResumeSkill (future) | resume/models.py | ⏳ Planned |
| resume_version_history | _ResumeVersionHistory (future) | resume/models.py | ⏳ Planned |
| companies | _Company (future) | jobs/models.py | ⏳ Planned |
| job_sources | _JobSource (future) | jobs/models.py | ⏳ Planned |
| saved_jobs | _SavedJob (future) | jobs/models.py | ⏳ Planned |
| rejected_jobs | _RejectedJob (future) | jobs/models.py | ⏳ Planned |
| ats_iterations | _ATSIteration (future) | ats/models.py | ⏳ Planned |
| keyword_analysis | _KeywordAnalysis (future) | ats/models.py | ⏳ Planned |
| improvement_suggestions | _ImprovementSuggestion (future) | ats/models.py | ⏳ Planned |
| application_status_history | _ApplicationStatusHistory (future) | applications/models.py | ⏳ Planned |
| application_documents | _ApplicationDocument (future) | applications/models.py | ⏳ Planned |
| interview_notes | _InterviewNote (future) | interviews/models.py | ⏳ Planned |
| agents | _Agent (future) | ai/models.py | ⏳ Planned |
| prompt_versions | _PromptVersion (future) | ai/models.py | ⏳ Planned |
| execution_logs | _ExecutionLog (future) | ai/models.py | ⏳ Planned |
| evaluation_results | _EvaluationResult (future) | ai/models.py | ⏳ Planned |
| company_research | _CompanyResearch (future) | research/models.py | ⏳ Planned |
| interview_preparation | _InterviewPreparation (future) | research/models.py | ⏳ Planned |
| market_intelligence | _MarketIntelligence (future) | research/models.py | ⏳ Planned |
| resume_metrics | _ResumeMetrics (future) | analytics/models.py | ⏳ Planned |
| ats_metrics | _ATSMetrics (future) | analytics/models.py | ⏳ Planned |
| interview_metrics | _InterviewMetrics (future) | analytics/models.py | ⏳ Planned |
| agent_metrics | _AgentMetrics (future) | analytics/models.py | ⏳ Planned |
| tenants | _Tenant (future) | identity/models.py | ⏳ Planned |

## APPENDIX B: KEY DESIGN DECISIONS REGISTER

| Decision | Rationale | Status |
|---|---|---|
| One DeclarativeBase per app | Single metadata for Alembic; centralized type mapping | ✅ Adopted |
| String columns for enums (not native PG ENUMs) | Easier migrations; cross-DB compatible | ✅ Adopted |
| `expire_on_commit=False` | Prevents async lazy-load errors after commit | ✅ Adopted |
| `autoflush=False` | Explicit flush control; predictable DB interaction | ✅ Adopted |
| `pool_pre_ping=True` | Connection health checks on checkout | ✅ Adopted |
| Application-layer UUID generation | FK assignment before parent insert; distributed safety | ✅ Adopted |
| SQLAlchemy `after_flush` for audit | Richer context (user_id, IP, request_id) than DB triggers | ✅ Adopted |
| Soft delete with partial indexes | Data preservation + query performance | ✅ Adopted |
| JSONB for AI-generated content | Schema flexibility without migrations | ✅ Adopted |
| Separate models per domain file | Modularity; follows bounded context boundaries | ✅ Adopted |
| TYPE_CHECKING guards for cross-domain imports | Prevents circular imports at runtime | ✅ Adopted |
| `back_populates` not `backref` | Explicit bidirectional relationship definition | ✅ Adopted |
| `default=uuid.uuid4` (not DB default) | App-layer generation for distributed safety | ✅ Adopted |
| No cascade on cross-domain references | Data preservation (User→Job, Job→ATSEvaluation) | ✅ Adopted |

---

*End of SQLAlchemy Architecture Document v1.0*
