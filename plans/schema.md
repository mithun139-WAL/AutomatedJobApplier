# Job Search OS — Architecture & Database Schema

## 1. System Architecture Overview

```mermaid
graph TB
    subgraph Client["Client Layer"]
        UI[Next.js Frontend]
    end

    subgraph API["API Layer"]
        GW[FastAPI Backend]
    end

    subgraph Workflow["Workflow Engine"]
        N8N[n8n Orchestrator]
    end

    subgraph Storage["Storage Layer"]
        PG[(PostgreSQL)]
        S3[(MinIO / S3)]
        QD[(Qdrant Vector DB)]
    end

    subgraph AI["AI Layer"]
        LLM[OpenAI / DeepSeek / Anthropic]
        EMB[Embedding Models]
    end

    subgraph Scrapers["Data Collection"]
        SC1[Lever Scraper]
        SC2[Greenhouse Scraper]
        SC3[LinkedIn Scraper]
        SC4[Indeed / Naukri Scraper]
    end

    UI -->|REST / WebSocket| GW
    GW -->|Read / Write| PG
    GW -->|Store files| S3
    GW -->|Similarity search| QD
    GW -->|Trigger workflows| N8N
    N8N -->|Scrape jobs| SC1
    N8N -->|Scrape jobs| SC2
    N8N -->|Scrape jobs| SC3
    N8N -->|Scrape jobs| SC4
    N8N -->|AI tasks| LLM
    N8N -->|Embeddings| EMB
    EMB -->|Upsert vectors| QD
    SC1 & SC2 & SC3 & SC4 -->|Raw job data| GW
```

---

## 2. Domain-Driven Design Breakdown

The system is split into 8 bounded contexts. Each domain is independent, with its own models, schemas, services, and routes.

```
┌──────────────────────────────────────────────────────────┐
│                    BOUNDED CONTEXTS                       │
├─────────────────┬────────────────────────────────────────┤
│ Identity        │ Users, Profiles, Preferences            │
│ Resume          │ Master Resumes, Versions, Files         │
│ Jobs            │ Job Postings, Sources, Matches          │
│ ATS             │ Evaluations, Optimization Runs          │
│ Applications    │ Submissions, Events / Status History    │
│ Interviews      │ Process, Rounds, Feedback               │
│ AI              │ Agent Runs, LLM Responses, Prompts      │
│ Analytics       │ Metrics, Performance Stats              │
└─────────────────┴────────────────────────────────────────┘
```

---

## 3. Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ USER_PROFILES : has
    USERS ||--o{ USER_PREFERENCES : has
    USERS ||--o{ MASTER_RESUMES : owns
    USERS ||--o{ JOBS : discovers
    USERS ||--o{ APPLICATIONS : submits
    USERS ||--o{ JOB_MATCHES : receives

    MASTER_RESUMES ||--o{ RESUME_VERSIONS : generates
    MASTER_RESUMES ||--o{ RESUME_FILES : stored_as

    RESUME_VERSIONS ||--o{ RESUME_EMBEDDINGS : vectorized_as
    RESUME_VERSIONS ||--o{ ATS_EVALUATIONS : scored_by
    RESUME_VERSIONS ||--o{ APPLICATIONS : used_in

    JOBS ||--o{ JOB_MATCHES : matched_to
    JOBS ||--o{ APPLICATIONS : applied_to
    JOBS ||--o{ ATS_EVALUATIONS : evaluated_for
    JOBS ||--o{ RESUME_VERSIONS : tailored_for
    JOBS ||--o{ ATS_OPTIMIZATION_RUNS : optimized_for

    APPLICATIONS ||--o{ APPLICATION_EVENTS : tracks
    APPLICATIONS ||--|| INTERVIEWS : triggers

    INTERVIEWS ||--o{ INTERVIEW_ROUNDS : contains
    INTERVIEW_ROUNDS ||--o{ INTERVIEW_FEEDBACK : receives

    AGENT_RUNS ||--o{ LLM_RESPONSES : produces
    USERS ||--o{ AGENT_RUNS : triggered_by

    USERS ||--o{ APPLICATION_METRICS : measured_by
```

---

## 4. Complete PostgreSQL Schema

### 4.1 Identity Domain

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified     BOOLEAN NOT NULL DEFAULT FALSE,
    is_superuser    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ,
    CONSTRAINT users_email_format CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

CREATE TABLE user_profiles (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id              UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    headline             VARCHAR(500),
    bio                  TEXT,
    location             VARCHAR(255),
    target_role          VARCHAR(255),
    target_industries    TEXT[],
    target_locations     TEXT[],
    years_of_experience  INTEGER,
    current_company      VARCHAR(255),
    current_role         VARCHAR(255),
    linkedin_url         VARCHAR(500),
    github_url           VARCHAR(500),
    portfolio_url        VARCHAR(500),
    skills               TEXT[],
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id)
);

CREATE TABLE user_preferences (
    id                        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_alert_frequency       VARCHAR(50) NOT NULL DEFAULT 'daily',
    min_ats_score             INTEGER NOT NULL DEFAULT 75,
    auto_apply_enabled        BOOLEAN NOT NULL DEFAULT FALSE,
    max_daily_applications    INTEGER NOT NULL DEFAULT 10,
    preferred_job_types       TEXT[],
    salary_min                INTEGER,
    salary_max                INTEGER,
    preferred_company_sizes   TEXT[],
    blacklisted_companies     TEXT[],
    notification_channels     JSONB NOT NULL DEFAULT '{}',
    created_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id),
    CONSTRAINT valid_ats_threshold CHECK (min_ats_score BETWEEN 0 AND 100)
);
```

### 4.2 Resume Domain

```sql
CREATE TABLE master_resumes (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name             VARCHAR(255) NOT NULL,
    is_default       BOOLEAN NOT NULL DEFAULT FALSE,
    content_markdown TEXT,
    content_json     JSONB,
    raw_text         TEXT,
    parsing_status   VARCHAR(50) NOT NULL DEFAULT 'pending',
    parsed_at        TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at       TIMESTAMPTZ,
    CONSTRAINT valid_parsing_status CHECK (
        parsing_status IN ('pending', 'processing', 'completed', 'failed')
    )
);

CREATE TABLE resume_files (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_id   UUID NOT NULL REFERENCES master_resumes(id) ON DELETE CASCADE,
    file_type   VARCHAR(50) NOT NULL,
    s3_bucket   VARCHAR(255) NOT NULL,
    s3_key      VARCHAR(500) NOT NULL,
    file_size   INTEGER,
    mime_type   VARCHAR(100),
    is_primary  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE resume_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    master_resume_id    UUID NOT NULL REFERENCES master_resumes(id) ON DELETE CASCADE,
    job_id              UUID REFERENCES jobs(id) ON DELETE SET NULL,
    version_number      INTEGER NOT NULL,
    version_label       VARCHAR(255),
    content_markdown    TEXT,
    content_json        JSONB,
    tailoring_notes     TEXT,
    is_approved         BOOLEAN NOT NULL DEFAULT FALSE,
    approved_at         TIMESTAMPTZ,
    s3_pdf_key          VARCHAR(500),
    s3_markdown_key     VARCHAR(500),
    ats_score           NUMERIC(5,2),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at          TIMESTAMPTZ,
    UNIQUE(master_resume_id, job_id, version_number)
);

CREATE TABLE resume_embeddings (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_version_id   UUID NOT NULL REFERENCES resume_versions(id) ON DELETE CASCADE,
    embedding_model     VARCHAR(255),
    qdrant_collection   VARCHAR(255),
    qdrant_point_id     UUID,
    embedding_dims      INTEGER,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 4.3 Jobs Domain

```sql
CREATE TYPE job_source_type AS ENUM (
    'linkedin', 'lever', 'greenhouse', 'wellfound',
    'naukri', 'indeed', 'manual', 'other'
);
CREATE TYPE job_status AS ENUM ('active', 'expired', 'filled', 'unknown');
CREATE TYPE employment_type AS ENUM (
    'full_time', 'part_time', 'contract', 'freelance', 'internship', 'other'
);
CREATE TYPE work_mode AS ENUM ('remote', 'onsite', 'hybrid');

CREATE TABLE jobs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id),
    external_id         VARCHAR(500),
    source              job_source_type NOT NULL,
    source_url          TEXT NOT NULL,
    company_name        VARCHAR(255) NOT NULL,
    company_website     VARCHAR(500),
    company_logo_url    VARCHAR(500),
    company_size        VARCHAR(100),
    company_industry    VARCHAR(255),
    role_title          VARCHAR(255) NOT NULL,
    role_level          VARCHAR(100),
    department          VARCHAR(255),
    location            VARCHAR(255),
    work_mode           work_mode,
    employment_type     employment_type,
    salary_min          INTEGER,
    salary_max          INTEGER,
    salary_currency     VARCHAR(10) DEFAULT 'USD',
    description_raw     TEXT,
    description_md      TEXT,
    requirements        TEXT[],
    responsibilities    TEXT[],
    tech_stack          TEXT[],
    benefits            TEXT[],
    posted_at           TIMESTAMPTZ,
    expires_at          TIMESTAMPTZ,
    status              job_status NOT NULL DEFAULT 'active',
    is_duplicate        BOOLEAN NOT NULL DEFAULT FALSE,
    duplicate_of        UUID REFERENCES jobs(id),
    scraped_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at          TIMESTAMPTZ,
    UNIQUE(source, external_id, user_id)
);

CREATE TABLE job_matches (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL REFERENCES users(id),
    job_id            UUID NOT NULL REFERENCES jobs(id),
    master_resume_id  UUID REFERENCES master_resumes(id),
    match_score       NUMERIC(5,2),
    match_reasons     JSONB,
    match_gaps        JSONB,
    is_reviewed       BOOLEAN NOT NULL DEFAULT FALSE,
    is_interested     BOOLEAN,
    user_notes        TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, job_id, master_resume_id)
);
```

### 4.4 ATS Domain

```sql
CREATE TABLE ats_evaluations (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id               UUID NOT NULL REFERENCES users(id),
    job_id                UUID NOT NULL REFERENCES jobs(id),
    resume_version_id     UUID NOT NULL REFERENCES resume_versions(id),
    iteration_number      INTEGER NOT NULL DEFAULT 1,
    ats_score             NUMERIC(5,2) NOT NULL,
    keyword_match_score   NUMERIC(5,2),
    format_score          NUMERIC(5,2),
    relevance_score       NUMERIC(5,2),
    matched_keywords      TEXT[],
    missing_keywords      TEXT[],
    strengths             JSONB,
    weaknesses            JSONB,
    recommendations       JSONB,
    raw_llm_response      TEXT,
    model_used            VARCHAR(255),
    passed_threshold      BOOLEAN,
    threshold_score       INTEGER NOT NULL DEFAULT 85,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_ats_score CHECK (ats_score BETWEEN 0 AND 100)
);

CREATE TABLE ats_optimization_runs (
    id                        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                   UUID NOT NULL REFERENCES users(id),
    job_id                    UUID NOT NULL REFERENCES jobs(id),
    master_resume_id          UUID NOT NULL REFERENCES master_resumes(id),
    status                    VARCHAR(50) NOT NULL DEFAULT 'running',
    iterations_completed      INTEGER NOT NULL DEFAULT 0,
    max_iterations            INTEGER NOT NULL DEFAULT 3,
    target_score              INTEGER NOT NULL DEFAULT 85,
    final_score               NUMERIC(5,2),
    final_resume_version_id   UUID REFERENCES resume_versions(id),
    started_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at              TIMESTAMPTZ,
    created_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_run_status CHECK (
        status IN ('running', 'completed', 'failed', 'max_iterations_reached')
    )
);
```

### 4.5 Applications Domain

```sql
CREATE TYPE application_status AS ENUM (
    'saved', 'ready', 'applied', 'screening',
    'online_assessment', 'technical_round',
    'manager_round', 'hr_round', 'offer',
    'rejected', 'withdrawn', 'accepted'
);

CREATE TABLE applications (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id               UUID NOT NULL REFERENCES users(id),
    job_id                UUID NOT NULL REFERENCES jobs(id),
    resume_version_id     UUID REFERENCES resume_versions(id),
    cover_letter          TEXT,
    cover_letter_s3_key   VARCHAR(500),
    status                application_status NOT NULL DEFAULT 'saved',
    applied_at            TIMESTAMPTZ,
    applied_via           VARCHAR(255),
    application_url       TEXT,
    referral_name         VARCHAR(255),
    ats_score_at_apply    NUMERIC(5,2),
    follow_up_date        DATE,
    notes                 TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at            TIMESTAMPTZ,
    UNIQUE(user_id, job_id)
);

CREATE TABLE application_events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id  UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    event_type      VARCHAR(100) NOT NULL,
    from_status     application_status,
    to_status       application_status,
    notes           TEXT,
    metadata        JSONB,
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by      VARCHAR(255) NOT NULL DEFAULT 'user'
);
```

### 4.6 Interviews Domain

```sql
CREATE TYPE interview_round_type AS ENUM (
    'recruiter_screening', 'hr_round', 'technical_phone',
    'technical_onsite', 'coding_challenge', 'system_design',
    'behavioral', 'manager_round', 'final_round',
    'offer_discussion', 'other'
);

CREATE TYPE interview_round_status AS ENUM (
    'scheduled', 'completed', 'cancelled', 'rescheduled', 'no_show'
);

CREATE TABLE interviews (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id      UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id),
    total_rounds        INTEGER,
    current_round       INTEGER NOT NULL DEFAULT 0,
    overall_status      VARCHAR(100),
    company_research    JSONB,
    interview_prep      JSONB,
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(application_id)
);

CREATE TABLE interview_rounds (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interview_id        UUID NOT NULL REFERENCES interviews(id) ON DELETE CASCADE,
    round_number        INTEGER NOT NULL,
    round_type          interview_round_type NOT NULL,
    round_label         VARCHAR(255),
    interviewer_name    VARCHAR(255),
    interviewer_title   VARCHAR(255),
    scheduled_at        TIMESTAMPTZ,
    duration_minutes    INTEGER,
    status              interview_round_status NOT NULL DEFAULT 'scheduled',
    platform            VARCHAR(100),
    meeting_link        TEXT,
    topics_covered      TEXT[],
    prep_notes          TEXT,
    actual_questions    JSONB,
    feedback            TEXT,
    outcome             VARCHAR(100),
    completed_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE interview_feedback (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interview_round_id      UUID NOT NULL REFERENCES interview_rounds(id) ON DELETE CASCADE,
    feedback_source         VARCHAR(100) NOT NULL DEFAULT 'self',
    technical_rating        INTEGER,
    communication_rating    INTEGER,
    cultural_fit_rating     INTEGER,
    overall_rating          INTEGER,
    strengths               JSONB,
    areas_for_improvement   JSONB,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_technical_rating    CHECK (technical_rating BETWEEN 1 AND 5),
    CONSTRAINT valid_communication_rating CHECK (communication_rating BETWEEN 1 AND 5),
    CONSTRAINT valid_cultural_fit_rating  CHECK (cultural_fit_rating BETWEEN 1 AND 5),
    CONSTRAINT valid_overall_rating       CHECK (overall_rating BETWEEN 1 AND 5)
);
```

### 4.7 AI Domain

```sql
CREATE TYPE agent_run_status AS ENUM (
    'pending', 'running', 'completed', 'failed', 'cancelled'
);

CREATE TABLE agent_runs (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID REFERENCES users(id) ON DELETE SET NULL,
    agent_name       VARCHAR(255) NOT NULL,
    agent_version    VARCHAR(50),
    workflow_id      VARCHAR(255),
    trigger_type     VARCHAR(100),
    trigger_source   VARCHAR(255),
    input_payload    JSONB,
    output_payload   JSONB,
    status           agent_run_status NOT NULL DEFAULT 'pending',
    error_message    TEXT,
    error_trace      TEXT,
    tokens_input     INTEGER,
    tokens_output    INTEGER,
    cost_usd         NUMERIC(10,6),
    duration_ms      INTEGER,
    retries          INTEGER NOT NULL DEFAULT 0,
    started_at       TIMESTAMPTZ,
    completed_at     TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE llm_responses (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_run_id    UUID REFERENCES agent_runs(id) ON DELETE SET NULL,
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    model_provider  VARCHAR(100),
    model_name      VARCHAR(255),
    system_prompt   TEXT,
    user_prompt     TEXT,
    response_text   TEXT,
    response_json   JSONB,
    tokens_input    INTEGER,
    tokens_output   INTEGER,
    cost_usd        NUMERIC(10,6),
    latency_ms      INTEGER,
    finish_reason   VARCHAR(100),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE prompt_templates (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name             VARCHAR(255) NOT NULL UNIQUE,
    description      TEXT,
    category         VARCHAR(100),
    template_text    TEXT NOT NULL,
    variables        JSONB,
    model_provider   VARCHAR(100),
    model_name       VARCHAR(255),
    version          INTEGER NOT NULL DEFAULT 1,
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 4.8 Analytics Domain

```sql
CREATE TABLE application_metrics (
    id                            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                       UUID NOT NULL REFERENCES users(id),
    period_type                   VARCHAR(50) NOT NULL,
    period_start                  DATE NOT NULL,
    period_end                    DATE NOT NULL,
    total_jobs_found              INTEGER NOT NULL DEFAULT 0,
    total_jobs_matched            INTEGER NOT NULL DEFAULT 0,
    total_applications            INTEGER NOT NULL DEFAULT 0,
    applications_by_status        JSONB,
    avg_ats_score                 NUMERIC(5,2),
    callbacks_received            INTEGER NOT NULL DEFAULT 0,
    interviews_scheduled          INTEGER NOT NULL DEFAULT 0,
    offers_received               INTEGER NOT NULL DEFAULT 0,
    rejection_count               INTEGER NOT NULL DEFAULT 0,
    response_rate                 NUMERIC(5,2),
    top_keywords                  JSONB,
    best_performing_resume_id     UUID REFERENCES master_resumes(id),
    created_at                    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, period_type, period_start)
);
```

### 4.9 Audit Domain

```sql
CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    table_name      VARCHAR(100) NOT NULL,
    record_id       UUID NOT NULL,
    operation       VARCHAR(20) NOT NULL,
    old_values      JSONB,
    new_values      JSONB,
    changed_fields  TEXT[],
    ip_address      INET,
    user_agent      TEXT,
    request_id      VARCHAR(255),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_operation CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE'))
);
```

---

## 5. Indexing Strategy

```sql
-- Identity
CREATE INDEX idx_users_email ON users(email) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_created_at ON users(created_at DESC);

-- Resume
CREATE INDEX idx_master_resumes_user_id ON master_resumes(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_resume_versions_master_id ON resume_versions(master_resume_id);
CREATE INDEX idx_resume_versions_job_id ON resume_versions(job_id);
CREATE INDEX idx_resume_versions_ats_score ON resume_versions(ats_score DESC);

-- Jobs
CREATE INDEX idx_jobs_user_id ON jobs(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_jobs_source ON jobs(source);
CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_company ON jobs(company_name);
CREATE INDEX idx_jobs_role_title ON jobs(role_title);
CREATE INDEX idx_jobs_posted_at ON jobs(posted_at DESC);
CREATE INDEX idx_jobs_tech_stack ON jobs USING GIN(tech_stack);
CREATE INDEX idx_jobs_description_fts ON jobs USING GIN(
    to_tsvector('english', coalesce(description_md, ''))
);

-- ATS
CREATE INDEX idx_ats_evaluations_job_id ON ats_evaluations(job_id);
CREATE INDEX idx_ats_evaluations_user_id ON ats_evaluations(user_id);
CREATE INDEX idx_ats_evaluations_score ON ats_evaluations(ats_score DESC);

-- Applications
CREATE INDEX idx_applications_user_id ON applications(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_applications_status ON applications(status);
CREATE INDEX idx_applications_applied_at ON applications(applied_at DESC);
CREATE INDEX idx_application_events_app_id ON application_events(application_id);

-- Interviews
CREATE INDEX idx_interview_rounds_interview_id ON interview_rounds(interview_id);
CREATE INDEX idx_interview_rounds_scheduled_at ON interview_rounds(scheduled_at);

-- AI
CREATE INDEX idx_agent_runs_user_id ON agent_runs(user_id);
CREATE INDEX idx_agent_runs_status ON agent_runs(status);
CREATE INDEX idx_agent_runs_created_at ON agent_runs(created_at DESC);
CREATE INDEX idx_llm_responses_agent_run_id ON llm_responses(agent_run_id);

-- Audit
CREATE INDEX idx_audit_logs_table_record ON audit_logs(table_name, record_id);
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
```

---

## 6. Soft Delete Strategy

All primary business entities include a `deleted_at TIMESTAMPTZ` column.

**Rules:**
- Never physically delete records from the DB in application code.
- Set `deleted_at = NOW()` to mark as deleted.
- All queries filter `WHERE deleted_at IS NULL` by default.
- The `SoftDeleteMixin` in `base.py` handles this automatically via SQLAlchemy query events.
- Indexes include `WHERE deleted_at IS NULL` for partial index performance.

Tables with soft delete:
- `users`
- `master_resumes`
- `resume_versions`
- `jobs`
- `applications`

---

## 7. Audit Logging Strategy

All writes to critical tables are captured in `audit_logs`.

**What is captured:**
- `table_name` — which table changed
- `record_id` — primary key of changed record
- `operation` — INSERT / UPDATE / DELETE
- `old_values` — JSON snapshot before change
- `new_values` — JSON snapshot after change
- `changed_fields` — list of fields that changed
- `user_id` — who made the change
- `ip_address` — request IP

Implementation: SQLAlchemy event listeners in `core/audit.py`. The `after_flush` event captures changes and writes to `audit_logs` in the same transaction.

---

## 8. Resume Versioning Strategy

```
master_resumes (1)
    └── resume_versions (many)
            ├── version_number: auto-incremented per master_resume + job combo
            ├── version_label:  human-readable (e.g., "OpenAI_v1", "Anthropic_v2")
            └── ats_score:      score at time of generation

Uniqueness constraint: (master_resume_id, job_id, version_number)
```

Each ATS optimization loop iteration creates a new `resume_version`. The loop:
1. Generate v1 → ATS Score → if < 85, generate v2 → ATS Score → max 3 attempts
2. Each attempt = new row in `resume_versions` + new row in `ats_evaluations`
3. Final version flagged `is_approved = TRUE` after human review

---

## 9. Recommended Folder Structure

```
AutomatedJobApplier/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app factory
│   │   ├── config.py                  # Settings via pydantic-settings
│   │   ├── database.py                # SQLAlchemy engine + session
│   │   │
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # DeclarativeBase + mixins
│   │   │   ├── audit.py               # Audit event listeners
│   │   │   ├── security.py            # JWT, password hashing
│   │   │   ├── exceptions.py          # Custom HTTP exceptions
│   │   │   └── dependencies.py        # FastAPI deps (get_db, get_user)
│   │   │
│   │   ├── shared/
│   │   │   ├── __init__.py
│   │   │   └── enums.py               # All Enum definitions
│   │   │
│   │   └── domains/
│   │       ├── identity/
│   │       │   ├── models.py          # User, UserProfile, UserPreferences
│   │       │   ├── schemas.py         # Pydantic I/O schemas
│   │       │   ├── router.py          # FastAPI routes
│   │       │   └── service.py         # Business logic
│   │       │
│   │       ├── resume/
│   │       │   ├── models.py          # MasterResume, ResumeVersion, etc.
│   │       │   ├── schemas.py
│   │       │   ├── router.py
│   │       │   └── service.py
│   │       │
│   │       ├── jobs/
│   │       │   ├── models.py          # Job, JobMatch
│   │       │   ├── schemas.py
│   │       │   ├── router.py
│   │       │   └── service.py
│   │       │
│   │       ├── ats/
│   │       │   ├── models.py          # ATSEvaluation, ATSOptimizationRun
│   │       │   ├── schemas.py
│   │       │   ├── router.py
│   │       │   └── service.py
│   │       │
│   │       ├── applications/
│   │       │   ├── models.py          # Application, ApplicationEvent
│   │       │   ├── schemas.py
│   │       │   ├── router.py
│   │       │   └── service.py
│   │       │
│   │       ├── interviews/
│   │       │   ├── models.py          # Interview, InterviewRound, Feedback
│   │       │   ├── schemas.py
│   │       │   ├── router.py
│   │       │   └── service.py
│   │       │
│   │       ├── ai/
│   │       │   ├── models.py          # AgentRun, LLMResponse, PromptTemplate
│   │       │   ├── schemas.py
│   │       │   ├── router.py
│   │       │   └── service.py
│   │       │
│   │       └── analytics/
│   │           ├── models.py          # ApplicationMetrics
│   │           ├── schemas.py
│   │           ├── router.py
│   │           └── service.py
│   │
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │
│   ├── tests/
│   │   ├── conftest.py
│   │   └── domains/
│   │
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── requirements.txt
│
├── frontend/                          # Next.js app (Phase 2)
│
├── docker/
│   ├── docker-compose.yml
│   └── docker-compose.prod.yml
│
└── plans/
    ├── plan.md
    └── schema.md                      # This file
```

---

## 10. Migration Strategy

All schema changes go through Alembic migrations.

```bash
# Generate a new migration
alembic revision --autogenerate -m "add_resume_embeddings_table"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# Show current state
alembic current
```

**Rules:**
- Never edit the DB manually.
- Every table change = one migration file.
- Migration files are committed to git.
- CI runs `alembic upgrade head` on every deploy.

---

## 11. Future: Vector Database Integration

When Qdrant is added, the `resume_embeddings` table acts as the bridge:

```
resume_versions.id
       ↓
resume_embeddings
       ├── qdrant_collection  → collection name in Qdrant
       └── qdrant_point_id    → the vector ID in Qdrant

Similarity search:
  1. User query → embed → search Qdrant → get qdrant_point_ids
  2. Look up resume_embeddings by qdrant_point_id
  3. Join to resume_versions → return ranked results
```

Same pattern applies to job embeddings (future `job_embeddings` table).

---

## 12. Scalability Considerations

| Concern | Strategy |
|---|---|
| Connection pooling | PgBouncer in front of PostgreSQL |
| Read scaling | PostgreSQL read replicas for analytics queries |
| JSONB fields | Keep structured data in typed columns; use JSONB only for flexible/unknown schema |
| Large text fields | description_raw, resume content → consider external S3 storage, keep refs in DB |
| Partitioning | Partition `audit_logs` and `llm_responses` by `created_at` monthly |
| Archiving | Move old `jobs` (>6 months, no application) to archive table |
| Multi-tenancy | `user_id` on every table is the tenancy boundary; RLS policies for SaaS |

---

## 13. Security Considerations

- Passwords stored as bcrypt hashes (never plaintext).
- JWTs for auth with short expiry + refresh tokens.
- All S3 keys are private; files served via signed URLs with TTL.
- `user_id` foreign key on every domain table — no cross-user data leaks.
- PostgreSQL Row Level Security (RLS) policies for future SaaS multi-tenancy.
- `audit_logs` table is append-only — no UPDATE or DELETE allowed on it.
- API rate limiting on all routes (especially scraper triggers and AI endpoints).
- JSONB fields sanitized before storage to prevent injection via metadata.
