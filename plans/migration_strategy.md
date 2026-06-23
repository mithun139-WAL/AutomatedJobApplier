# Alembic Migration Strategy & Database Evolution Plan
## AI-Powered Job Search Operating System

**Document Type:** Migration Architecture & Governance  
**Version:** 1.0  
**Status:** Production-Grade Reference  
**Precedes:** Migration implementation, CI/CD pipeline configuration

---

## Table of Contents

1. [Migration Philosophy](#section-1-migration-philosophy)
2. [Alembic Architecture](#section-2-alembic-architecture)
3. [Migration Naming Convention](#section-3-migration-naming-convention)
4. [Initial Migration Plan](#section-4-initial-migration-plan)
5. [Domain Migration Strategy](#section-5-domain-migration-strategy)
6. [Database Evolution Strategy](#section-6-database-evolution-strategy)
7. [Rollback Strategy](#section-7-rollback-strategy)
8. [Seed Data Strategy](#section-8-seed-data-strategy)
9. [Environment Strategy](#section-9-environment-strategy)
10. [CI/CD Strategy](#section-10-cicd-strategy)
11. [Alembic Best Practices](#section-11-alembic-best-practices)
12. [Large Scale Considerations](#section-12-large-scale-considerations)
13. [Audit and Compliance](#section-13-audit-and-compliance)
14. [Multi-Tenancy Preparation](#section-14-multi-tenancy-preparation)
15. [Final Recommendations](#section-15-final-recommendations)

---

## SECTION 1: MIGRATION PHILOSOPHY

### 1.1 Forward-Only Principle

All database migrations are forward-only. Once a migration has been applied to any environment (staging, production), it is NEVER modified. No rebasing, no squashing, no rewriting migration history.

**Rationale:**
- The migration chain is an immutable audit trail of every schema change
- A modified migration breaks `alembic current` detection across environments
- Team members with different migration states will diverge irrecoverably
- CI/CD pipelines depend on deterministic migration order

**Rule:** Every schema change is a NEW migration file. Even if the change is a typo fix in a comment from migration 002, a new migration 017 must be created.

### 1.2 Rollback as Recovery, Not Normal Operation

Downgrade migrations (`downgrade()`) exist primarily for local development and emergency recovery. They are NOT part of the standard deployment pipeline.

**Rollback tiers:**

| Tier | Scope | When | Risk |
|---|---|---|---|
| Development | Any migration | Daily work | None — data loss acceptable |
| Staging | Any migration | Testing | Low — data can be reseeded |
| Production | Last migration only | Emergency recovery within minutes of failed deployment | High — data loss possible |

**Principle:** The deployment pipeline applies migrations forward. If a deployment fails, the fix is a NEW migration that corrects the issue — not a rollback to the previous state. Rollback in production is reserved for catastrophic scenarios only.

### 1.3 Production Safety Guarantees

Every migration targeting production must satisfy:

1. **Non-blocking:** Avoid `ACCESS EXCLUSIVE` locks on tables with live traffic
2. **Reversible without data loss:** The `downgrade()` for production-critical migrations must preserve data even when reversing schema
3. **Idempotent at the application level:** The application must handle both old and new schema during zero-downtime deployments
4. **Tested against production-scale data:** Run on a staging copy of production before production deployment
5. **Time-budgeted:** Each migration must have a documented maximum execution time at scale

### 1.4 Schema Evolution Principles

| Principle | Statement | Enforcement |
|---|---|---|
| **Additive first** | Prefer adding columns/tables over modifying existing ones | Code review |
| **Backward compatible** | Application code must work with N-1 schema version | CI with dual-schema testing |
| **Small and focused** | One logical change per migration | Migration naming convention |
| **Data before constraints** | Add column nullable → backfill data → add NOT NULL | Migration sequence |
| **Indexes last** | Create indexes after data is loaded, not before | Migration ordering |
| **No application logic in migrations** | Migrations change schema only. Seed data is separate | Directory separation |
| **Never modify a committed migration** | Forward-only chain | Git hook / CI check |

### 1.5 The Golden Rule of Schema Migrations

> Every migration must have a corresponding application code change that makes the migration safe.
>
> If you add a NOT NULL column, the application must be deployed first (handling the column's absence).
> If you remove a column, the application must stop referencing it before the migration runs.
> If you rename a table, deploy dual-write logic first, then migrate, then remove old writes.

**Deployment order for breaking changes:**

```
Phase 1: Deploy application code that handles BOTH old and new schema
Phase 2: Run migration
Phase 3: Deploy application code that REQUIRES new schema (remove compatibility shims)
```

---

## SECTION 2: ALEMBIC ARCHITECTURE

### 2.1 Directory Structure

```
backend/
├── alembic/
│   ├── env.py                     # Migration environment configuration
│   ├── script.py.mako            # Migration template
│   ├── README                    # Local development instructions
│   │
│   ├── versions/                  # Migration files (one per change)
│   │   ├── 0001_core_tables.py
│   │   ├── 0002_resume_tables.py
│   │   ├── 0003_job_tables.py
│   │   ├── 0004_ats_tables.py
│   │   ├── 0005_application_tables.py
│   │   ├── 0006_interview_tables.py
│   │   ├── 0007_ai_tables.py
│   │   ├── 0008_research_tables.py
│   │   ├── 0009_analytics_tables.py
│   │   ├── 0010_seed_reference_data.py
│   │   └── ...
│   │
│   ├── seeds/                     # Seed data scripts (separate from schema)
│   │   ├── __init__.py
│   │   ├── seed_job_sources.py
│   │   ├── seed_agents.py
│   │   ├── seed_prompt_templates.py
│   │   └── seed_all.py           # Orchestrator
│   │
│   ├── operations/                # Reusable migration helpers
│   │   ├── __init__.py
│   │   ├── soft_delete.py        # Helper for adding soft delete columns
│   │   ├── audit_columns.py      # Helper for adding audit columns
│   │   └── indexes.py            # Helper for concurrent index creation
│   │
│   └── checks/                    # Pre/post migration validation
│       ├── __init__.py
│       └── verify_schema.py      # Schema drift detection
│
├── alembic.ini                    # Alembic configuration
└── app/
    └── core/
        └── base.py                # DeclarativeBase (source of metadata)
```

### 2.2 File Responsibilities

#### `alembic/env.py`

The environment configuration is the single integration point between Alembic and the application's metadata.

**Responsibilities:**
- Import ALL model modules so `Base.metadata` is fully populated
- Configure `target_metadata = Base.metadata`
- Set up synchronous database connection (psycopg2 for migrations, asyncpg for app)
- Configure migration context (including environment-specific settings)
- Register custom migration types (UUID, JSONB, ARRAY for autogeneration)
- Exclude audit_logs table from certain autogeneration passes if needed

**Critical design decision:**
Alembic uses a SYNCHRONOUS connection (`psycopg2`), while the application uses ASYNC (`asyncpg`). The `env.py` must construct a separate synchronous engine URL:

```python
# Conceptual: sync URL for migrations, async URL for application
SYNC_DATABASE_URL = DATABASE_URL.replace("+asyncpg", "")
```

#### `alembic/script.py.mako`

The template for every new migration file.

**Contents:**
```
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision}
Create Date: ${create_date}

Migration Type: ${migration_type}          # schema_change | data_migration | seed_data | index_operation
Risk Level: ${risk_level}                  # low | medium | high | critical
Estimated Duration: ${estimated_duration}  # <1s | <1m | <10m | <30m | <1h | >1h
Tables Affected: ${tables_affected}       # comma-separated table names
Requires Application Change: ${requires_app_change}  # yes | no
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '${up_revision}'
down_revision: Union[str, None] = '${down_revision}'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Disable autocommit for transactional safety
    # op.execute("SET statement_timeout = '30s'")  # Uncomment for critical paths
    pass


def downgrade() -> None:
    pass
```

**Why include metadata in the docstring:**
- `Migration Type` — enables CI to route migrations to appropriate testing
- `Risk Level` — determines code review depth and approval requirements
- `Estimated Duration` — informs deployment scheduling and maintenance windows
- `Tables Affected` — enables impact analysis and lock tracking
- `Requires Application Change` — flags whether deployment must be coordinated

#### `alembic.ini`

Standard Alembic configuration with environment-specific overrides:

```
[alembic]
script_location = alembic
prepend_sys_path = .
sqlalchemy.url = postgresql://user:pass@localhost:5432/job_search_os

# Logging
[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic
```

### 2.3 Static vs. Dynamic Connection Resolution

**Decision:** Use dynamic connection resolution in `env.py` based on environment variable, not static `sqlalchemy.url` in `alembic.ini`.

```python
# Conceptual approach in env.py:
def get_database_url() -> str:
    """Resolve the database URL from environment, not alembic.ini."""
    return os.environ.get(
        "DATABASE_URL_SYNC",  # Set by CI/CD or docker-compose
        "postgresql://postgres:postgres@localhost:5432/job_search_os"
    )
```

This ensures:
- The same `alembic.ini` works across all environments
- No secrets hardcoded in configuration files
- CI/CD pipeline injects the correct URL per environment

### 2.4 Version Table Strategy

Alembic maintains an `alembic_version` table with a single row tracking the current revision. This table:

- Is created automatically on first migration
- Must NEVER be manually modified
- Is checked by CI/CD to verify migration state before deployment
- Is backed up as part of routine database backups

**Additional audit table:** Consider a custom `schema_migration_log` table that records:

```sql
-- Conceptual: not generated as code
schema_migration_log:
  id: UUID PK
  revision_id: VARCHAR(255) NOT NULL
  description: VARCHAR(500)
  applied_by: VARCHAR(255)     -- CI/CD pipeline or engineer
  environment: VARCHAR(50)     -- dev | staging | production
  started_at: TIMESTAMPTZ
  completed_at: TIMESTAMPTZ
  status: VARCHAR(50)          -- running | completed | failed | rolled_back
  duration_ms: INTEGER
  checksum: VARCHAR(64)        -- SHA256 of migration file content
```

This table provides governance-level visibility beyond Alembic's built-in tracking.

---

## SECTION 3: MIGRATION NAMING CONVENTION

### 3.1 File Name Format

```
{sequence_number}_{action_descriptive_name}.py
```

**Components:**

| Component | Format | Example |
|---|---|---|
| Sequence Number | 4-digit zero-padded | `0001` |
| Separator | Underscore | `_` |
| Action | Imperative verb | `create` |
| Target | Domain or table | `core_tables` |

**Examples:**
```
0001_create_core_tables.py
0002_create_resume_tables.py
0003_create_job_tables.py
0011_add_resume_sections_tables.py
0012_add_ats_iterations_tables.py
0023_add_application_status_index.py
0030_rename_job_source_to_source_id.py
0041_add_tenant_id_to_domain_tables.py
```

### 3.2 Revision ID Convention

Alembic generates a 12-character revision ID by default (`hashlib.sha256` prefix). Accept this default. Do NOT override with custom IDs.

**Why:**
- Guaranteed uniqueness across the team
- No manual collision management
- The sequence number in the filename provides ordering — the revision ID is an internal identifier

### 3.3 Message Convention

Every migration's docstring message follows:

```
{domain}: {action} {target}

{details if needed}

Migration Type: {type}
Risk Level: {risk}
Estimated Duration: {duration}
Tables Affected: {tables}
Requires Application Change: {yes|no}
```

**Examples:**
```python
"""resume: create resume_detail tables

Adds resume_sections, resume_experience, resume_projects,
resume_education, and resume_skills tables to support
normalized resume content storage.

Migration Type: schema_change
Risk Level: medium
Estimated Duration: <30s
Tables Affected: resume_sections, resume_experience, resume_projects, resume_education, resume_skills
Requires Application Change: yes (new models + service layer)
"""
```

```python
"""jobs: add application_status index

Adds a composite B-tree partial index on applications(user_id, status)
WHERE deleted_at IS NULL for dashboard query performance.

Migration Type: index_operation
Risk Level: low
Estimated Duration: <1m (CONCURRENTLY)
Tables Affected: applications
Requires Application Change: no
"""
```

### 3.4 Migration Type Classification

| Type | Prefix | Risk | Review Required |
|---|---|---|---|
| `schema_change` | New tables, columns | Medium | Senior engineer |
| `data_migration` | Transform existing data | High | Architect + testing |
| `seed_data` | Reference/seed data | Low | Any engineer |
| `index_operation` | ADD/DROP indexes | Low | Any engineer |
| `constraint_change` | ADD/DROP constraints | Medium | Senior engineer |
| `type_change` | ALTER COLUMN type | High | Architect + staging test |
| `rename_operation` | RENAME table/column | Critical | Architect + dual-deploy plan |
| `remove_operation` | DROP column/table | Critical | Architect + approval |

### 3.5 Rationale for Convention

| Convention | Why |
|---|---|
| Zero-padded sequence | Correct alphabetical sorting across all OS and tools |
| Imperative verb + target | Clear, actionable intent in the filename alone |
| Preserved sequence numbers | Holes in numbering signal rolled-back or deleted migrations (anti-pattern detected) |
| Metadata in docstring | CI/CD can parse and route; reviewers see risk immediately |
| No human revision IDs | The 12-char hash is an internal identifier — let Alembic manage it |

---

## SECTION 4: INITIAL MIGRATION PLAN

### 4.1 Table Dependency Graph

The migration sequence follows PostgreSQL foreign key dependencies. A table cannot be created before the tables it references.

```
Layer 0 (Foundation — no dependencies):
  └── tenants, users, agents, job_sources, prompt_templates

Layer 1 (Depends on Layer 0):
  └── user_profiles, user_preferences, user_skills,
      user_blacklisted_companies, prompt_versions, companies

Layer 2 (Depends on Layer 1):
  └── master_resumes, jobs

Layer 3 (Depends on Layer 2):
  └── resume_files, resume_versions, job_matches,
      saved_jobs, rejected_jobs

Layer 4 (Depends on Layer 3):
  └── resume_sections, resume_experience, resume_projects,
      resume_education, resume_skills, resume_version_history,
      resume_embeddings, ats_optimization_runs, applications

Layer 5 (Depends on Layer 4):
  └── ats_evaluations, ats_iterations, keyword_analysis,
      improvement_suggestions, application_status_history,
      application_events, application_documents,
      interviews

Layer 6 (Depends on Layer 5):
  └── interview_rounds, interview_feedback, interview_notes,
      evaluation_results, execution_logs, llm_responses

Layer 7 (Depends on Layer 6):
  └── company_research, interview_preparation, market_intelligence

Layer 8 (Depends across domains):
  └── application_metrics, resume_metrics, ats_metrics,
      interview_metrics, agent_metrics

Layer 9 (Cross-cutting):
  └── audit_logs
```

### 4.2 Migration Sequence

```
Migration 0001 — Core Tables
  tenants, users, user_profiles, user_preferences

Migration 0002 — Resume Tables (Core)
  master_resumes, resume_files, resume_versions, resume_embeddings

Migration 0003 — Job Tables (Core)
  companies, job_sources, jobs, job_matches, saved_jobs, rejected_jobs

Migration 0004 — ATS Tables
  ats_optimization_runs, ats_evaluations

Migration 0005 — Application Tables
  applications, application_events

Migration 0006 — Interview Tables
  interviews, interview_rounds, interview_feedback

Migration 0007 — AI Tables
  agents, agent_runs, llm_responses, prompt_templates

Migration 0008 — Aggregation Tables
  application_metrics

Migration 0009 — System Tables
  audit_logs

Migration 0010 — Seed Reference Data
  job_sources, agents, prompt_templates seed rows
```

### 4.3 Migration 0001 — Core Tables (Detailed)

**Tables:** `tenants` (future), `users`, `user_profiles`, `user_preferences`

**ENUM types:** None (all enums stored as String columns — see architecture doc)

**Indexes:**
- `users.email` UNIQUE
- `users.tenant_id` WHERE `deleted_at IS NULL` (partial)
- `user_profiles.user_id` UNIQUE

**Considerations:**
- `tenants` table is created in 0001 but seeded with a single default tenant. This enables future multi-tenancy without backward-incompatible migration.
- `users` table is the root of all ownership. Every future table references it.
- `user_profiles` and `user_preferences` are 1:1 with `users` and use UNIQUE constraints on `user_id`.

### 4.4 Migration 0002 — Resume Tables

**Tables:** `master_resumes`, `resume_files`, `resume_versions`, `resume_embeddings`

**Dependencies:** Requires `users` (0001), `jobs` (0003 for FK — resolution: job_id is nullable, migration 0002 creates the FK but it references a table that doesn't exist yet)

**Key decision on cross-migration FK ordering:**
ResumeVersion has `job_id` FK referencing `jobs(id)`. If resume migration (0002) comes before job migration (0003), the FK cannot be created.

**Resolution strategies:**

| Strategy | Approach | Chosen |
|---|---|---|
| A. Reorder migrations | Jobs (0003) comes before Resume (0002) | ✅ Preferred |
| B. Create FK in later migration | ResumeVersion table created without job_id FK in 0002; FK added in 0003 | Acceptable alternative |
| C. Make FK nullable and deferred | FK exists but is deferred; validation happens at commit | Not recommended |

**Recommended ordering:** Jobs (0003) before Resume Detail (0002).

Revised sequence:
```
0001 — Core (users, user_profiles, user_preferences)
0002 — Jobs Core (companies, job_sources, jobs, job_matches)
0003 — Resume Core (master_resumes, resume_files, resume_versions, resume_embeddings)
0004 — Resume Detail (resume_sections, resume_experience, resume_projects, resume_education, resume_skills, resume_version_history)
0005 — ATS (ats_optimization_runs, ats_evaluations)
0006 — ATS Detail (ats_iterations, keyword_analysis, improvement_suggestions)
0007 — Application Core (applications, application_events)
0008 — Application Detail (application_status_history, application_documents)
0009 — Interview (interviews, interview_rounds, interview_feedback, interview_notes)
0010 — AI (agents, agent_runs, llm_responses, prompt_templates, prompt_versions)
0011 — AI Detail (execution_logs, evaluation_results)
0012 — Research (company_research, interview_preparation, market_intelligence)
0013 — Analytics (application_metrics, resume_metrics, ats_metrics, interview_metrics, agent_metrics)
0014 — System (audit_logs)
0015 — Seed Reference Data (job_sources rows, agents rows, prompt_templates rows)
```

### 4.5 Migration Granularity Decision

**Per-table migrations vs. per-domain migrations:**

| Approach | Pros | Cons |
|---|---|---|
| One table per migration | Maximum granularity, easy to understand | 51 migrations for initial schema — tedious |
| One domain per migration | Logical grouping, manageable count (9-14) | Larger migrations, harder to review |

**Decision:** One migration per domain for the INITIAL schema. Future changes get one migration per logical change.

**Exception:** If a domain has 8+ tables (e.g., Resume with sections, experience, education, projects, skills, history), split into two: "Resume Core" and "Resume Detail". This keeps each migration under 200 lines.

### 4.6 Branch Labels for Domain Grouping

Alembic branch labels enable logical grouping of migrations:

```python
# In 0001_core_tables.py:
revision = 'abc123'
branch_labels = {'core'}

# In 0002_job_tables.py:
revision = 'def456'
down_revision = 'abc123'
branch_labels = {'jobs'}
```

Branch labels enable:
- `alembic upgrade jobs` — apply only job-related migrations
- `alembic upgrade analytics` — apply only analytics-related migrations
- CI/CD can target specific domain upgrades for testing

**Branch labels (recommended):**

| Branch Label | Migrations |
|---|---|
| `core` | 0001 |
| `jobs` | 0002 |
| `resume` | 0003, 0004 |
| `ats` | 0005, 0006 |
| `application` | 0007, 0008 |
| `interview` | 0009 |
| `ai` | 0010, 0011 |
| `research` | 0012 |
| `analytics` | 0013 |
| `system` | 0014, 0015 |

---

## SECTION 5: DOMAIN MIGRATION STRATEGY

### 5.1 Domain Migration Groups

Each domain follows a consistent migration lifecycle:

```
Phase 1: Create Core Tables
Phase 2: Create Detail Tables
Phase 3: Create Indexes
Phase 4: Seed Reference Data (if applicable)
Phase 5: Future Evolution (one migration per change)
```

### 5.2 User Domain

**Rollout sequence:**
```
Phase 1: users, user_profiles, user_preferences
Phase 2: user_skills, user_blacklisted_companies (V1.1)
Phase 3: tenants (future — multi-tenancy)
```

**Specific considerations:**
- `users` table is the root FK target. Created first.
- `user_profiles` and `user_preferences` have UNIQUE constraints on `user_id`.
- Password column stores only bcrypt hashes — no plaintext.
- If email format CHECK constraint is added, ensure it's compatible with all valid email formats (RFC 5321).

**Evolution patterns:**
- New auth provider (OAuth): Add `auth_provider`, `auth_provider_id` columns — nullable initially
- MFA: Add `mfa_enabled`, `mfa_secret` columns
- Profile fields: Add to `user_profiles`, never to `users` (keeps auth table lean)

### 5.3 Resume Domain

**Rollout sequence:**
```
Phase 1: master_resumes, resume_files, resume_versions, resume_embeddings
Phase 2: resume_sections, resume_experience, resume_projects, resume_education, resume_skills
Phase 3: resume_version_history
```

**Specific considerations:**
- `master_resumes` stores canonical content. Never auto-modified.
- `resume_versions` has a UNIQUE constraint on `(master_resume_id, job_id, version_number)`.
- `ats_score` is denormalized on `resume_versions` — this is an intentional trade-off.
- `resume_embeddings` references Qdrant — the actual vector is NOT in PostgreSQL.

**Evolution patterns:**
- New content section (e.g., certifications): Add to `resume_sections` via new `section_type` enum value — no schema change needed if using String column
- New file format: Add to existing `resume_files.file_type` — no schema change
- Resume A/B testing: Add `is_champion` column to `resume_versions`

### 5.4 Job Domain

**Rollout sequence:**
```
Phase 1: companies, job_sources, jobs
Phase 2: job_matches, saved_jobs, rejected_jobs
```

**Specific considerations:**
- `jobs` is the largest table (potentially 10M+ rows). Migration planning must account for scale.
- `companies` table enables deduplication. `normalized_name` has UNIQUE constraint.
- `job_sources` is seeded with reference data (LinkedIn, Lever, Greenhouse, etc.).
- `jobs` has GIN indexes on `tech_stack`, `requirements`, and `description_md` — these are expensive to build at scale.

**Evolution patterns:**
- New scraping source: Add row to `job_sources` — no schema change
- Salary normalization: Add `salary_normalized_min`, `salary_normalized_max` columns
- Company enrichment: Add columns to `companies` table
- ML scoring: Add `ml_match_score` column to `job_matches`

### 5.5 ATS Domain

**Rollout sequence:**
```
Phase 1: ats_optimization_runs, ats_evaluations
Phase 2: ats_iterations, keyword_analysis, improvement_suggestions
```

**Specific considerations:**
- `ats_evaluations` is append-only. No UPDATEs, no DELETEs. Physical DELETE is forbidden.
- `keyword_analysis` can have 100+ rows per evaluation — this grows faster than any other table.
- `keyword_analysis` has GIN indexes — expensive to create at scale.

**Evolution patterns:**
- New scoring dimension: Add column to `ats_evaluations` (e.g., `cultural_fit_score`)
- Industry-specific scoring: Add `industry_keywords` JSONB column
- AI model comparison: Add `model_version` column for A/B tracking

### 5.6 Application Domain

**Rollout sequence:**
```
Phase 1: applications, application_events
Phase 2: application_status_history, application_documents
```

**Specific considerations:**
- `applications` has UNIQUE constraint on `(user_id, job_id)` — enforced at DB and application layer.
- `application_events` is append-only. Physical DELETE is forbidden.
- `status` is a materialized current state on `applications`. The authoritative history is in `application_events`.

**Evolution patterns:**
- New status value: Add to ApplicationStatus enum — no schema change (String column)
- Salary negotiation tracking: Add columns to `applications`
- Referral tracking: Add `referral_id` FK to a future `referrals` table

### 5.7 Interview Domain

**Rollout sequence:**
```
Phase 1: interviews, interview_rounds, interview_feedback
Phase 2: interview_notes
```

**Specific considerations:**
- `interviews` has UNIQUE constraint on `application_id` — one interview process per application.
- `interview_rounds` has UNIQUE constraint on `(interview_id, round_number)`.
- `company_research` and `interview_prep` are JSONB — schema changes don't require migrations.

**Evolution patterns:**
- Structured scoring: Add columns for round-specific scores (e.g., `coding_score`, `system_design_score`)
- Calendar integration: Add `calendar_event_id` column
- Video platform: Add `recording_url` column

### 5.8 Research Domain

**Rollout sequence:**
```
Single phase: company_research, interview_preparation, market_intelligence
```

**Specific considerations:**
- Research tables are write-once, read-few. They have the lowest traffic in the system.
- `market_intelligence` is populated by analytics agent, not by user action.
- Freshness scoring enables automatic research regeneration.

**Evolution patterns:**
- Company hierarchy: Add `parent_company_id` FK to `companies`
- Compensation data: Add structured compensation columns
- Community data: Add `user_contributed` flag for crowd-sourced content

### 5.9 AI Domain

**Rollout sequence:**
```
Phase 1: agents, agent_runs, llm_responses, prompt_templates
Phase 2: prompt_versions, execution_logs, evaluation_results
```

**Specific considerations:**
- `agent_runs` and `llm_responses` will be the largest tables at scale (500M+ rows).
- These tables should be PARTITIONED from the start — adding partitioning later on a 500M-row table is a major operation.
- `prompt_templates` is seed data — populated by developers, not users.
- `llm_responses.system_prompt` and `user_prompt` are large TEXT fields — TOAST handles compression automatically.

**Evolution patterns:**
- Tool/function calling: Add `tool_calls` JSONB column to `llm_responses`
- Agent memory: Add `memory_snapshot` JSONB column to `agent_runs`
- Cost budgeting: Add `budget_tier` column to `users` or a new `cost_budgets` table

### 5.10 Analytics Domain

**Rollout sequence:**
```
Phase 1: application_metrics
Phase 2: resume_metrics, ats_metrics, interview_metrics, agent_metrics
```

**Specific considerations:**
- Analytics tables are populated by scheduled agents, not by user interaction.
- Each table has UNIQUE constraint on `(user_id, period_type, period_start)` — prevents duplicate aggregation runs.
- These tables are read-heavy (dashboard) and write-light (nightly aggregation).

**Evolution patterns:**
- New metric: Add column to existing metrics table — easy, no data migration
- New period type: Add to MetricPeriodType enum — no schema change
- Prediction data: Add `predicted_outcome` columns for ML model

---

## SECTION 6: DATABASE EVOLUTION STRATEGY

### 6.1 Adding Columns

**Safe pattern:**

```python
# Step 1: Add column as nullable (non-blocking)
def upgrade():
    op.add_column("users", sa.Column("phone", sa.String(50), nullable=True))

# Step 2: Backfill data in a separate data migration
def upgrade():
    op.execute("UPDATE users SET phone = '' WHERE phone IS NULL")

# Step 3: Add NOT NULL constraint (blocking — use only if necessary)
def upgrade():
    op.alter_column("users", "phone", nullable=False)
```

**Production safety rules:**

| Column Type | Add Nullable | Add NOT NULL | Default Value |
|---|---|---|---|
| Add nullable column | ✅ Safe — no lock | N/A | N/A |
| Add NOT NULL column with default | ❌ Locks table — alternative approach below | | |
| Add NOT NULL column without default | ❌ Impossible — existing rows would violate | | |

**For NOT NULL columns with defaults:**
```python
# SAFE approach for production:
# 1. Add as nullable
op.add_column("users", sa.Column("phone", sa.String(50), nullable=True))
# 2. Set default for existing rows
op.execute("UPDATE users SET phone = 'default' WHERE phone IS NULL")
# 3. Alter to NOT NULL (acquires brief ACCESS EXCLUSIVE lock)
op.alter_column("users", "phone", nullable=False)
```

**Lock risk:** Step 3 acquires `ACCESS EXCLUSIVE` lock. On a table with live traffic, this blocks all reads and writes. Mitigation: Use `CHECK` constraint as a NOT NULL workaround (PostgreSQL 11+):

```python
# Lock-free NOT NULL enforcement approach:
op.add_column("users", sa.Column("phone", sa.String(50), nullable=True))
op.execute("UPDATE users SET phone = 'default' WHERE phone IS NULL")
op.create_check_constraint(
    "ck_users_phone_not_null",
    "users",
    sa.text("phone IS NOT NULL"),
)
# Later: op.alter_column("users", "phone", nullable=False) + drop CHECK
```

### 6.2 Removing Columns

**WARNING:** Dropping a column is IRREVERSIBLE. Data is permanently lost.

**Safe approach:**

```
Phase 1 (Deploy 1): Application code stops reading the column
Phase 2 (Migration): Mark column as unused
Phase 3 (Deploy 2): Application code stops writing the column
Phase 4 (Migration): DROP column (after 1+ week observation)
```

**Implementation pattern:**

```python
# Phase 2: Mark unused — rename to signal deprecation
def upgrade():
    op.alter_column("users", "legacy_field", new_column_name="legacy_field_deprecated")

# Phase 4: Final removal (weeks later)
def upgrade():
    op.drop_column("users", "legacy_field_deprecated")
```

**Risk assessment for column removal:**
- If any running application instance still references the column → crash on read
- If any running agent/n8n workflow references the column → crash
- If any reporting query references the column → broken dashboard
- **Mitigation:** grep the entire codebase + all n8n workflow definitions before any column removal

### 6.3 Renaming Columns

**WARNING:** Renaming a column breaks EVERY query that references the old name. There is no backward compatibility.

**Safe approach:**

```
Phase 1 (Migration): Add new column + dual-write trigger/application logic
Phase 2 (Deploy): Application reads from new column, still writes to both
Phase 3 (Migration): Backfill old column → new column data for any missed rows
Phase 4 (Deploy): Application reads only from new column
Phase 5 (Migration): Drop old column
```

**Implementation pattern:**

```python
# Phase 1: Create new column
def upgrade():
    op.add_column("users", sa.Column("full_name_new", sa.String(255), nullable=True))
    op.execute("UPDATE users SET full_name_new = full_name WHERE full_name_new IS NULL")
    # Dual-write handled at application layer
```

**Alternative: PostgreSQL view-based renaming (zero-downtime):**
```python
def upgrade():
    # Create view with new column name
    op.execute("""
        CREATE VIEW users_v2 AS
        SELECT id, email, full_name AS display_name, ...
        FROM users
    """)
    # Application switches to reading from users_v2
    # Later migration drops old column and renames
```

**Decision rule:** Column renames require an architect review. The cost of renaming in a live system almost always exceeds the benefit. Consider instead: add the new column with the correct name, migrate data, and leave the old column as deprecated.

### 6.4 Splitting Tables

**Pattern: Extract child table from JSONB or TEXT[] column**

Example: Extract `user_profiles.skills` (TEXT[]) into `user_skills` table.

```python
# Migration: Create new table + migrate data
def upgrade():
    op.create_table("user_skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("skill_name", sa.String(255), nullable=False),
        sa.Column("proficiency", sa.String(50), nullable=True),
        sa.UniqueConstraint("user_id", "skill_name"),
    )
    # Data migration (may be large — use batch processing)
    op.execute("""
        INSERT INTO user_skills (id, user_id, skill_name)
        SELECT gen_random_uuid(), user_id, unnest(skills)
        FROM user_profiles
        WHERE skills IS NOT NULL
    """)
```

**Production approach for large tables:**
```python
# Use batch processing to avoid long-running transaction/locks
def upgrade():
    # Use batching via CTE with LIMIT
    op.execute("""
        DO $$
        DECLARE
            batch_size CONSTANT INTEGER := 10000;
        BEGIN
            LOOP
                WITH batch AS (
                    SELECT ... FROM user_profiles
                    WHERE skills IS NOT NULL AND migrated_at IS NULL
                    LIMIT batch_size
                    FOR UPDATE SKIP LOCKED
                )
                INSERT INTO user_skills (...) SELECT ... FROM batch;
                EXIT WHEN NOT FOUND;
                COMMIT;  -- or use savepoint
            END LOOP;
        END $$;
    """)
```

### 6.5 Merging Tables

**Pattern: Consolidate sparse columns into a single table**

Merging tables is HIGH RISK. Prefer keeping tables separate and using a VIEW for unified access.

```python
def upgrade():
    # Create view instead of merging tables
    op.execute("""
        CREATE VIEW unified_profiles AS
        SELECT
            u.id AS user_id,
            u.email,
            up.headline,
            up.bio,
            upref.min_ats_score,
            upref.auto_apply_enabled
        FROM users u
        LEFT JOIN user_profiles up ON up.user_id = u.id
        LEFT JOIN user_preferences upref ON upref.user_id = u.id
    """)
```

**If merge is unavoidable:**
```
Phase 1: Create new merged table + dual-write both old and new
Phase 2: Backfill all data to new table
Phase 3: Application reads from new table only
Phase 4: Drop old tables (after weeks of observation)
```

### 6.6 Changing Constraints

**Adding UNIQUE constraints:**

```python
# SAFE: Requires full table scan but allows CONCURRENTLY option
def upgrade():
    op.create_unique_constraint("uq_users_email", "users", ["email"])
```

**Production concern:** Creating a UNIQUE constraint on a 10M-row table acquires `SHARE ROW EXCLUSIVE` lock (blocks writes, allows reads). For very large tables, pre-validate:

```python
# Pre-validate uniqueness before adding constraint
# Run as separate data migration:
# SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1
# If count > 0, need deduplication FIRST

# Then add constraint (lightweight if data is already clean):
op.create_unique_constraint("uq_users_email", "users", ["email"])
```

**Dropping constraints:**

```python
# SAFE: Lightweight operation
def upgrade():
    op.drop_constraint("uq_users_email", "users", type_="unique")
```

**Adding FOREIGN KEY constraints:**

```python
# SAFE for small tables; requires full table scan for large tables
def upgrade():
    op.create_foreign_key(
        "fk_applications_resume_version",
        "applications", "resume_versions",
        ["resume_version_id"], ["id"],
        ondelete="SET NULL",
    )
```

**Production concern:** On a 100M-row `applications` table, creating a FK constraint with `NOT VALID` + later validation is safer:

```python
def upgrade():
    op.create_foreign_key(
        "fk_applications_resume_version",
        "applications", "resume_versions",
        ["resume_version_id"], ["id"],
        ondelete="SET NULL",
        source="NOT VALID",  # Skip full table scan
    )
    # Validate in background (low lock impact):
    # op.execute("ALTER TABLE applications VALIDATE CONSTRAINT fk_applications_resume_version")
```

### 6.7 Changing Indexes

**Adding indexes:**

```python
# PRODUCTION SAFE: CREATE INDEX CONCURRENTLY
def upgrade():
    op.execute("""
        CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_applications_user_status
        ON applications (user_id, status)
        WHERE deleted_at IS NULL
    """)
```

**Critical rule:** Always use `CREATE INDEX CONCURRENTLY` in production. Without `CONCURRENTLY`, the index creation acquires `ACCESS EXCLUSIVE` lock that blocks all reads and writes.

**Dropping indexes:**

```python
# SAFE: DROP INDEX acquires lightweight lock
def upgrade():
    op.execute("DROP INDEX IF EXISTS idx_old_unused_index")
```

**Adding GIN indexes:**

```python
# GIN indexes on large tables are EXPENSIVE to create
# Strategy: Create during low-traffic window with CONCURRENTLY
def upgrade():
    op.execute("SET maintenance_work_mem = '2GB'")  # Speed up index creation
    op.execute("""
        CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_jobs_tech_stack
        ON jobs USING GIN (tech_stack)
    """)
```

### 6.8 Production Safety Summary

| Operation | Lock Risk | Safe with CONCURRENTLY | Requires Dual Deploy |
|---|---|---|---|
| Add nullable column | None | N/A | No |
| Add NOT NULL column | High | N/A | Yes |
| Drop column | Irreversible | N/A | Yes (3-phase) |
| Rename column | Irreversible | N/A | Yes (5-phase) |
| Add index | High (without CONCURRENTLY) | Yes | No |
| Drop index | Low | N/A | No |
| Add FK constraint | Medium | Use NOT VALID | No |
| Drop FK constraint | Low | N/A | No |
| Add UNIQUE constraint | Medium | N/A | Maybe (dedup check) |
| Create table | None | N/A | No |
| Drop table | Irreversible | N/A | Yes |

---

## SECTION 7: ROLLBACK STRATEGY

### 7.1 Downgrade Design Principles

**Principle 1: Every migration has a downgrade.**

Even if the downgrade simply reverses the upgrade, it must exist:

```python
def upgrade():
    op.add_column("users", sa.Column("phone", sa.String(50), nullable=True))

def downgrade():
    op.drop_column("users", "phone")
```

**Principle 2: Data-destructive downgrades must document data loss.**

If downgrading means losing data, the downgrade function must include a WARNING:

```python
def downgrade():
    # WARNING: This drops the 'phone' column. Any phone numbers stored
    # in this column will be permanently lost. Back up the table first:
    #   CREATE TABLE users_phone_backup AS SELECT id, phone FROM users;
    op.drop_column("users", "phone")
```

**Principle 3: Irreversible migrations do not exist.**

Every schema change must have a reverse. If DROP TABLE is the forward migration, the downgrade must recreate it with the same schema (data loss is acceptable in downgrade, but the schema must be recoverable):

```python
def upgrade():
    op.drop_table("experimental_temp_table")

def downgrade():
    op.create_table("experimental_temp_table",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        # ... recreate exact same schema
    )
```

### 7.2 Rollback Tiers

| Tier | Timeframe | Method | Data Loss | When |
|---|---|---|---|---|
| **Immediate** | < 5 minutes | `alembic downgrade -1` | Schema change reversed; data in new columns lost | Deployment failed within minutes |
| **Scheduled** | < 1 hour | Restore from backup | 0 — full recovery | Data corruption or logical error detected |
| **Emergency** | < 4 hours | Point-in-time recovery | < 5 minutes | Catastrophic: dropped table, corrupted index |

### 7.3 Emergency Rollback Procedure

**Scenario:** Migration `0042_drop_legacy_column.py` dropped a column that the application still needs.

**Step 1: Halt deployment pipeline**
- Stop any running migrations
- Do NOT deploy new application code

**Step 2: Assess damage**
- Is the application crashing? → Rollback immediately
- Is the application degraded but running? → Assess options

**Step 3: Choose recovery path**

| Path | Action | Downtime |
|---|---|---|
| A. Downgrade | `alembic downgrade 0041` | < 1 minute |
| B. Point-in-time recovery | Restore DB to pre-migration state | 15-60 minutes (depends on DB size) |
| C. Forward fix | Write 0043 to re-add the column | 5-10 minutes |

**Path A (downgrade) is preferred when:**
- The migration was applied within the last 5 minutes
- No data has been written to the new schema
- The application deployment can be rolled back simultaneously

**Path B (PITR) is preferred when:**
- The migration was applied hours ago and data has accumulated
- The downgrade would cause data loss
- Multiple migrations were applied in sequence

**Path C (forward fix) is preferred when:**
- The application code is already deployed and cannot be rolled back
- The migration is partially correct (e.g., wrong column type vs. wrong column)
- A simple fix exists

### 7.4 Data Preservation Strategy

**Before any migration that could cause data loss:**

1. **Back up affected tables:**
```python
def upgrade():
    # Create backup table
    op.execute("""
        CREATE TABLE users_backup_before_0042 AS
        SELECT * FROM users
    """)
    # ... destructive operation ...
```

2. **Add a safety check column:**
```python
def upgrade():
    # Add a "migrated safely" marker
    op.add_column("users", sa.Column("_migrated_0042", sa.Boolean(), default=False))
```

3. **Verify before proceeding:**
```python
def upgrade():
    # Verify backup exists before dropping
    # This is a runtime assertion in the migration
    pass  # PostgreSQL doesn't support conditional logic in DDL easily
```

### 7.5 Rollback Testing

**Every migration must be tested in both directions:**
```
alembic upgrade head    # Apply all migrations
alembic downgrade -1     # Rollback last migration
alembic upgrade head    # Re-apply (verify idempotent)
```

**Automated rollback test (CI/CD):**
```
1. Create test database
2. alembic upgrade head
3. Seed reference data
4. alembic downgrade -N (N = number of migrations to test)
5. alembic upgrade head
6. VERIFY: alembic current matches expected revision
```

### 7.6 Rollback Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Data loss on downgrade | High | High | Backup tables before destructive migrations |
| Orphaned data | Medium | Medium | Application code must handle both old and new schema during rollback window |
| FK violations | Low | High | Downgrade must drop dependent FKs before dropping referenced tables |
| Long-running downgrade | Medium | Medium | Timebox: if downgrade takes > 30 min, switch to backup restore plan |
| Partial rollback | Low | Critical | Always downgrade to a specific revision, never skip revisions |
| Concurrent migrations | Low | Critical | Never run parallel migrations — use a distributed lock |

---

## SECTION 8: SEED DATA STRATEGY

### 8.1 Seed Data vs. Migration Data

| Category | Mechanism | When |
|---|---|---|
| **Reference data** (job_sources, agents) | Seed script in `alembic/seeds/` | Initial deployment + new rows added via migration |
| **System configuration** (prompt_templates) | Seed script + migration for version bumps | Initial + when prompt versions change |
| **Enum-like status values** | Application-level (Python enums, String columns) | Never in DB — enums are code |
| **Test data** | pytest fixtures, not migrations | Never in migrations |
| **Demo data** | Management command, not migration | Never in migrations |

### 8.2 Seed Data Architecture

```
alembic/seeds/
├── __init__.py                  # Orchestrator
├── seed_job_sources.py          # LinkedIn, Lever, Greenhouse, etc.
├── seed_agents.py               # resume_tailor, ats_evaluator, etc.
├── seed_prompt_templates.py     # Default prompt templates
└── seed_all.py                  # Run all seeds in dependency order
```

### 8.3 Reference Data That Needs Seeding

#### `job_sources`

| name | display_name | scraper_type | is_active |
|---|---|---|---|
| linkedin | LinkedIn | html | true |
| lever | Lever | api | true |
| greenhouse | Greenhouse | api | true |
| wellfound | Wellfound | html | true |
| naukri | Naukri | html | true |
| indeed | Indeed | html | true |
| manual | Manual Entry | manual | true |

#### `agents`

| name | display_name | category | version |
|---|---|---|---|
| resume_tailor | Resume Tailor | resume | 1.0.0 |
| ats_evaluator | ATS Evaluator | ats | 1.0.0 |
| job_matcher | Job Matcher | matching | 1.0.0 |
| job_scraper | Job Scraper | scraper | 1.0.0 |
| interview_research | Interview Researcher | research | 1.0.0 |
| analytics_agent | Analytics Agent | analytics | 1.0.0 |

#### `prompt_templates`

Seed with initial prompts for:
- `resume_tailoring_v1` — Generate tailored resume from master
- `ats_evaluation_v1` — Score resume against job description
- `job_matching_v1` — Match user profile against job
- `cover_letter_v1` — Generate cover letter
- `interview_prep_v1` — Generate interview prep materials
- `company_research_v1` — Research company

### 8.4 Seed Data as Migrations vs. Separate Scripts

**Decision:** Use SEPARATE seed scripts, not migration `upgrade()` functions.

**Rationale:**
| Concern | Migration-based seed | Separate seed script |
|---|---|---|
| Can re-seed | No — migration already marked as applied | Yes — script can run multiple times |
| Easy to update reference data | No — requires new migration per change | Yes — update script and rerun |
| Environment-specific seeds | No — all environments get same data | Yes — different seeds per env |
| CI/CD integration | Limited — must track migration state | Yes — explicit seed step in pipeline |

**Implementation:**

```python
# alembic/seeds/seed_job_sources.py
JOB_SOURCES = [
    {"name": "linkedin", "display_name": "LinkedIn", "scraper_type": "html"},
    {"name": "lever", "display_name": "Lever", "scraper_type": "api"},
    # ...
]

def seed(connection):
    """Upsert job sources. Safe to run multiple times."""
    for source in JOB_SOURCES:
        connection.execute(
            sa.text("""
                INSERT INTO job_sources (id, name, display_name, scraper_type, is_active)
                VALUES (gen_random_uuid(), :name, :display_name, :scraper_type, TRUE)
                ON CONFLICT (name) DO UPDATE SET
                    display_name = EXCLUDED.display_name,
                    scraper_type = EXCLUDED.scraper_type
            """),
            source,
        )
```

### 8.5 Seed Migration (0015)

Migration 0015 runs all seed scripts:

```python
"""system: seed reference data

Populates job_sources, agents, and prompt_templates tables
with initial system-defined rows.

Migration Type: seed_data
Risk Level: low
Estimated Duration: <5s
"""

from alembic import op
from seeds.seed_all import seed_all

def upgrade():
    conn = op.get_bind()
    seed_all(conn)

def downgrade():
    # WARNING: This removes all seed data. Only run in development.
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM job_sources"))
    conn.execute(sa.text("DELETE FROM agents"))
    conn.execute(sa.text("DELETE FROM prompt_templates"))
```

### 8.6 Seed Data Version Control

Seed data must be version-controlled in git alongside application code:

- Reference data changes (new job source, new agent) → PR with seed update
- Prompt template changes → PR with seed update + prompt evaluation in staging
- Seed data updates require the same code review as application code changes

---

## SECTION 9: ENVIRONMENT STRATEGY

### 9.1 Environment Comparison

| Aspect | Local Development | Docker Environment | Staging | Production |
|---|---|---|---|---|
| Database | Fresh per developer | Fresh per `docker compose up` | Clone of production (anonymized) | The real database |
| Migration state | Applied on `make setup` | Applied in Docker entrypoint | Applied in CI/CD pipeline | Applied in CI/CD pipeline |
| Data | Test fixtures | Test fixtures | Anonymized production copy | Real user data |
| Rollback policy | Free — any migration | Free — any migration | Last 3 migrations | Last migration only |
| Seed data | All seeds applied | All seeds applied | All seeds applied | Seeds applied once |
| Migration testing | `alembic upgrade head && alembic downgrade -1 && alembic upgrade head` | Same as local | Full migration suite | NOT tested on production (tested on staging) |

### 9.2 Local Development Flow

```
1. git pull (get latest migrations)
2. docker compose up -d postgres (start local DB)
3. make db-create (create database if not exists)
4. make db-migrate (alembic upgrade head)
5. make db-seed (seed reference data)
6. make db-fixtures (load test data — optional)
```

**Makefile targets:**

```makefile
db-create:
    createdb job_search_os

db-migrate:
    alembic upgrade head

db-seed:
    python -m alembic.seeds.seed_all

db-fixtures:
    python -m scripts.load_test_fixtures

db-reset:
    dropdb job_search_os
    createdb job_search_os
    make db-migrate
    make db-seed

db-rollback:
    alembic downgrade -1

db-verify:
    alembic check  # Schema drift detection
```

### 9.3 Docker Environment Flow

The Docker entrypoint handles initial setup:

```
docker-compose.yml
  └── postgres service (standard PostgreSQL image)
  └── api service:
        entrypoint:
          1. Wait for postgres health check
          2. alembic upgrade head
          3. python -m alembic.seeds.seed_all
          4. uvicorn app.main:app --host 0.0.0.0
```

**Caveat:** The migration runs in the API container's entrypoint, which means:
- First deploy: migrations run, then API starts (expected)
- Subsequent deploys: migrations check "already at head" and skip (fast)
- If migration fails: container exits, orchestrator restarts (safe — migration is idempotent)

### 9.4 Staging Environment Flow

```
1. CI/CD pipeline triggered (merge to staging branch)
2. Build Docker image
3. Create staging database from latest production backup (anonymized)
4. Run alembic upgrade head
5. Run integration tests against migrated database
6. If tests pass → promote to production
```

**Staging must:**
- Be a full production replica (same schema, same indexes, anonymized data of representative volume)
- Run the EXACT same migrations as production (same files, same order)
- Run pre-migration and post-migration schema verification

### 9.5 Production Environment Flow

**Golden rule:** Migrations are run by the CI/CD pipeline, never manually.

```
1. CI/CD pipeline triggered (merge to main branch)
2. Build Docker image
3. Create production database backup
4. Run pre-migration checks:
   a. alembic current matches expected revision
   b. No concurrent connections blocking migrations
   c. Table sizes within expected bounds
5. Apply migrations:
   a. Run non-blocking operations first (ADD COLUMN, CREATE INDEX CONCURRENTLY)
   b. Run blocking operations in maintenance window if needed
6. Run post-migration checks:
   a. alembic current matches expected revision
   b. Indexes exist (verify)
   c. Constraints exist (verify)
7. Deploy new application code
8. Run smoke tests
```

### 9.6 Postgres Connection String Management

| Environment | URL Source | Example |
|---|---|---|
| Local Dev | `.env` file | `postgresql://postgres:postgres@localhost:5432/job_search_os` |
| Docker | Docker Compose env vars | `postgresql://postgres:postgres@postgres:5432/job_search_os` |
| Staging | CI/CD secrets | `postgresql://deploy:${DB_PASSWORD}@staging-db:5432/job_search_os` |
| Production | CI/CD secrets (managed secrets) | `postgresql://deploy:${DB_PASSWORD}@prod-db.cluster-abc123.us-east-1.rds.amazonaws.com:5432/job_search_os` |

**Security rules:**
- Never hardcode connection strings in code
- Never commit `.env` files to git
- Use environment variables or secrets manager for all non-local environments
- Migrations use a dedicated `DEPLOY` role with limited permissions (schema modification only, no data access beyond what DDL requires)

### 9.7 Environment-Specific Migration Behavior

Some migrations behave differently per environment:

```python
# env.py detects environment and adjusts behavior
def run_migrations_online():
    environment = os.environ.get("APP_ENV", "development")
    connectable = create_engine(get_database_url())

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # Production safety: enable transactional DDL only in dev
            transaction_per_migration=environment != "production",
        )
        with context.begin_transaction():
            context.run_migrations()
```

**Production-specific considerations in env.py:**
- `transaction_per_migration=False` in production (each statement auto-committed)
- `compare_type=False` in production (avoid false positives on type comparison)
- `compare_server_default=False` in production
- Statement timeout set to prevent runaway migrations

---

## SECTION 10: CI/CD STRATEGY

### 10.1 Migration Validation Pipeline

Every PR that includes a migration must pass validation:

```
[PR Created]
    │
    ▼
[Validate Migration File]
    ├── Check naming convention matches {N}_{description}.py
    ├── Check docstring contains required metadata
    ├── Check both upgrade() and downgrade() are implemented
    ├── Check no application logic in migration
    └── Check no absolute imports
    │
    ▼
[Create Test Database]
    ├── Start temporary PostgreSQL instance (Docker)
    ├── alembic upgrade head (from main branch)
    └── Save current revision as "baseline"
    │
    ▼
[Apply PR Migrations]
    ├── alembic upgrade head (apply PR migration on top of baseline)
    ├── VERIFY: alembic current matches expected head revision
    └── VERIFY: All expected tables and columns exist (run schema verification)
    │
    ▼
[Rollback Test]
    ├── alembic downgrade -1 (rollback PR migration)
    ├── VERIFY: Schema matches baseline
    └── alembic upgrade head (re-apply)
    │
    ▼
[Schema Diff Check]
    ├── Generate schema from SQLAlchemy models
    ├── Compare to actual database schema
    └── FAIL if drift detected
    │
    ▼
[✅ PR Validated]
```

### 10.2 CI/CD Steps (GitHub Actions)

```yaml
# .github/workflows/migration-validate.yml (simplified structure)
name: Migration Validation
on: pull_request

jobs:
  validate-migration:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_DB: job_search_os_test
          POSTGRES_PASSWORD: test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s

    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Apply baseline migrations
        run: alembic upgrade head
        env:
          DATABASE_URL_SYNC: postgresql://postgres:test@localhost/job_search_os_test

      - name: Verify rollback
        run: |
          alembic downgrade -1
          alembic upgrade head

      - name: Verify schema matches models
        run: python -m scripts.verify_schema
        env:
          DATABASE_URL_SYNC: postgresql://postgres:test@localhost/job_search_os_test

  seed-data-validate:
    runs-on: ubuntu-latest
    needs: validate-migration
    services:
      postgres: # same as above

    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5

      - name: Apply migrations + seeds
        run: |
          alembic upgrade head
          python -m alembic.seeds.seed_all

      - name: Verify seed data exists
        run: python -m scripts.verify_seed_data
```

### 10.3 Deployment Sequence

```
┌─────────────────────────────────────────────────────────────┐
│                    DEPLOYMENT PIPELINE                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Phase 1: Pre-deployment Checks                              │
│  ├── alembic current (verify expected revision)              │
│  ├── Database connectivity check                             │
│  ├── Disk space check (enough for migration)                 │
│  ├── Connection count check (low enough for migration)       │
│  └── Backup creation (pg_dump or snapshot)                   │
│                                                              │
│  Phase 2: Schema Migration                                   │
│  ├── Run non-blocking migrations (indexes, nullable cols)    │
│  ├── Run blocking migrations (if any, in maintenance window) │
│  ├── Run data migrations (backfill, transform)               │
│  └── Run seed data updates (if applicable)                   │
│                                                              │
│  Phase 3: Post-deployment Verification                       │
│  ├── alembic current (verify new revision)                   │
│  ├── Index health check                                      │
│  ├── Constraint validation                                   │
│  ├── Application smoke tests                                 │
│  └── Rollback plan readiness                                 │
│                                                              │
│  Phase 4: Application Deployment                             │
│  ├── Deploy new application version                          │
│  ├── Health check endpoint                                   │
│  ├── Integration tests                                       │
│  └── Monitoring observation (15 min)                         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 10.4 Zero-Downtime Deployment Strategy

For the API (stateless, horizontally scaled):

```
1. Deploy new application instances (alongside old instances)
2. New instances handle requests with BOTH old and new schema
3. Run migration (schema is backward-compatible)
4. New instances now operate on full new schema
5. Old instances are drained and terminated
```

**Key requirement:** Every migration must be backward compatible. The application must handle both the pre-migration and post-migration schema during the transition window.

### 10.5 Migration Idempotency

Every migration must be idempotent — running it multiple times must produce the same result:

```python
# CORRECT: IF NOT EXISTS / IF EXISTS guards
def upgrade():
    op.execute("CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_name ON table (col)")

# INCORRECT: Will fail on second run
def upgrade():
    op.create_index("idx_name", "table", ["col"])
```

**Alembic operations that are NOT idempotent by default:**
- `op.create_table()` → fails if table exists
- `op.add_column()` → fails if column exists
- `op.create_index()` → fails if index exists
- `op.create_unique_constraint()` → fails if constraint exists

**Mitigation:** Wrap non-idempotent operations in try/except or check-first patterns:

```python
def upgrade():
    try:
        op.create_unique_constraint("uq_name", "table", ["col"])
    except sa.exc.ProgrammingError:
        pass  # Already exists — ignore
```

### 10.6 CI/CD Rollback Procedures

**Automatic rollback triggers (CI/CD):**
- Post-migration health check fails
- Application deployment fails health checks
- Migration takes longer than the documented `Estimated Duration`
- Schema drift detected after migration

**Automatic rollback sequence:**
```
1. Halt deployment pipeline
2. Notify on-call engineer
3. IF migration applied < 5 minutes ago:
     → alembic downgrade -1 (automatic)
   ELSE:
     → Do NOT downgrade (data loss risk)
     → Notify architect to assess
4. Re-deploy previous application version
5. Run smoke tests
6. Escalate if tests fail
```

---

## SECTION 11: ALEMBIC BEST PRACTICES

### 11.1 Autogeneration Rules

`alembic revision --autogenerate` is a STARTING POINT, never the final output.

**When autogeneration works well:**
- Adding new tables
- Adding nullable columns
- Adding indexes (basic B-tree)
- Adding simple constraints

**When autogeneration fails or produces incorrect output:**
- Column type changes (detects as DROP + ADD)
- Index renames (detects as DROP + CREATE)
- Constraint changes
- Custom PostgreSQL types (ENUM, domain)
- Partitioned tables
- Views and materialized views
- Server defaults (often detects changes incorrectly)

**Autogeneration workflow:**

```bash
# Step 1: Generate candidate migration
alembic revision --autogenerate -m "add user timezone column"

# Step 2: REVIEW the generated file
#   - Does it match the intended change?
#   - Are there false positives (indexes dropped/created unnecessarily)?
#   - Is CONCURRENTLY needed?
#   - Is the downgrade correct?

# Step 3: Edit the file if needed
#   - Add CONCURRENTLY for index creation
#   - Add NOT VALID for FK constraints
#   - Add batch processing for data migrations
#   - Add IF NOT EXISTS guards

# Step 4: Test
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

### 11.2 Manual Review Process

**Every migration file must be code-reviewed.**

| Risk Level | Required Reviewers | Additional Requirements |
|---|---|---|
| Low | 1 engineer | Standard PR review |
| Medium | 1 senior engineer | Staging test required |
| High | 1 senior engineer + 1 architect | Staging test + production-scale data test |
| Critical | 1 senior engineer + 1 architect + CTO approval | Staging test + load test + rollback plan |

**Review checklist:**

```
[ ] Migration has correct sequential number and descriptive name
[ ] upgrade() and downgrade() are both implemented
[ ] downgrade() is the exact reverse of upgrade()
[ ] No data loss without documented WARNING in downgrade()
[ ] CONCURRENTLY is used for all production index creation
[ ] NOT VALID is used for FK constraints on large tables
[ ] All add_column for NOT NULL columns follow safe pattern:
    add nullable → backfill → alter NOT NULL
[ ] Seed data uses ON CONFLICT (upsert), not INSERT
[ ] No application logic, API calls, or business rules in migration
[ ] Docstring contains all required metadata
[ ] Migration tested with alembic upgrade head && alembic downgrade -1
```

### 11.3 Schema Drift Prevention

Schema drift occurs when the actual database schema diverges from what the migrations produce.

**Causes of drift:**
- Manual SQL run directly on the database (emergency hotfixes)
- Applying a migration to the wrong environment
- Applying migrations out of order
- Multiple engineers running migrations simultaneously against the same database

**Prevention measures:**

1. **Alembic `check` command** — Compare current database state to expected state:
```bash
alembic check
# Raises error if current database schema doesn't match Base.metadata
```

2. **Schema verification script** — Run in CI/CD:
```bash
python -m alembic.checks.verify_schema
# Connects to database, reads information_schema, compares to models
# Reports any differences: missing tables, extra columns, wrong types
```

3. **Migration guard in application startup:**
```python
# app/main.py — optional safety check
@app.on_event("startup")
async def verify_migration():
    # Check that alembic is at the expected revision
    # If not, log WARNING but don't crash (allows development)
    pass
```

4. **No direct PostgreSQL access in production:** All schema changes must go through Alembic. Grant the deployment role ONLY DDL permissions needed for Alembic.

### 11.4 Version Control Strategy

| Artifact | Git Strategy |
|---|---|
| Migration files (`alembic/versions/*.py`) | Committed to the same repository as application code |
| Seed data (`alembic/seeds/*.py`) | Committed alongside migrations |
| Migration history (`alembic_version` table) | NOT version-controlled (it's in the database) |
| Backup scripts | Committed to repository under `scripts/` |

**Branch strategy:**
- Each migration is developed on a feature branch
- Migration is reviewed as part of the PR
- Migration is merged to `main` with the application code that requires it
- The migration chain is linear on `main` — no branching in migration history

**Merge conflicts in migration files:**
When two PRs each add a migration, the second PR to merge must update its `down_revision` to point to the first PR's revision.

**Resolution workflow:**

```
1. Feature A adds migration 0020 (revision: a1b2c3)
   → down_revision points to 0019

2. Feature B adds migration 0020 (revision: d4e5f6)
   → down_revision also points to 0019

3. Feature A merges first → migration 0020 (a1b2c3) is on main

4. Feature B rebases:
   → Renumbers migration 0020 → 0021
   → Updates down_revision to point to a1b2c3 (not 0019)
   → Updates docstring metadata

5. Feature B merges → migration 0021 on main
```

### 11.5 Migration File Content Rules

```python
# DO:
def upgrade():
    op.add_column("users", sa.Column("phone", sa.String(50), nullable=True))
    op.execute("UPDATE users SET phone = '' WHERE phone IS NULL")

# DO NOT:
def upgrade():
    # Reading from another table involves application logic
    results = op.get_bind().execute(
        sa.text("SELECT id, email FROM users WHERE phone IS NULL")
    ).fetchall()
    for row in results:
        op.get_bind().execute(
            sa.text(f"UPDATE users SET phone = 'unknown' WHERE id = '{row[0]}'")
        )
```

**Rules:**
- No `fetchall()` or row-level iteration in migrations
- No application service calls from migrations
- No `INSERT ... SELECT` that depends on application logic (use `INSERT INTO ... SELECT` in pure SQL)
- No reading from the database to decide what to do
- No logging frameworks — use `op.execute()` for SQL, Alembic handles logging

---

## SECTION 12: LARGE SCALE CONSIDERATIONS

### 12.1 Volume Assumptions

| Table | Rows | Migration Challenge |
|---|---|---|
| users | 100,000 | Small — no challenge |
| master_resumes | 200,000 | Small — no challenge |
| resume_versions | 5,000,000 | Medium — backfills require batching |
| jobs | 10,000,000 | Large — index creation, column adds |
| job_matches | 20,000,000 | Large — index creation |
| ats_evaluations | 50,000,000 | Very large — partitioning consideration |
| applications | 5,000,000 | Large — FK validation |
| application_events | 50,000,000 | Very large — append-only |
| agent_runs | 100,000,000 | Very large — MUST be partitioned |
| llm_responses | 500,000,000 | Extreme — MUST be partitioned |
| keyword_analysis | 500,000,000 | Extreme — MUST be partitioned |
| audit_logs | 500,000,000 | Extreme — MUST be partitioned |

### 12.2 Long-Running Migrations

**Migrations that take > 5 minutes at scale:**

| Operation | Table | Estimated Time at Scale | Mitigation |
|---|---|---|---|
| `CREATE INDEX` (non-concurrently) | jobs | 10-30 min | Use `CREATE INDEX CONCURRENTLY` |
| `CREATE INDEX` on GIN | llm_responses | 30-60 min | CONCURRENTLY + low-traffic window |
| `ALTER TABLE ADD COLUMN NOT NULL` | applications | 5-15 min | Safe pattern: add nullable, backfill, alter |
| `ALTER TABLE VALIDATE CONSTRAINT` | applications | 5-20 min | Run in background |
| `CREATE UNIQUE INDEX` | jobs (source, external_id, user_id) | 5-15 min | Pre-validate uniqueness first |
| `ALTER TABLE ... PARTITION BY` | llm_responses | Hours (rewrites entire table) | Partition FROM THE START |
| Data migration (backfill) | keyword_analysis | Hours | Batch processing with LIMIT |

### 12.3 Table Locking Risks

| Operation | Lock Type | Blocks Reads | Blocks Writes | Blocking Duration |
|---|---|---|---|---|
| `CREATE INDEX` | `SHARE UPDATE EXCLUSIVE` | No | No (but slows down) | Full duration |
| `CREATE INDEX CONCURRENTLY` | `SHARE UPDATE EXCLUSIVE` (minimal) | No | Minimal | Full duration |
| `ADD COLUMN` (nullable) | `ACCESS EXCLUSIVE` (brief) | No | Brief (~1ms) | Metadata only |
| `ALTER COLUMN SET NOT NULL` | `ACCESS EXCLUSIVE` | Yes | Yes | Full scan duration |
| `ADD FOREIGN KEY` (NOT VALID) | `SHARE ROW EXCLUSIVE` | No | Yes (blocks writes) | Brief |
| `VALIDATE CONSTRAINT` | `SHARE UPDATE EXCLUSIVE` | No | No | Full scan duration |
| `DROP COLUMN` | `ACCESS EXCLUSIVE` | Yes | Yes | Brief (metadata) |
| `ADD UNIQUE CONSTRAINT` | `SHARE ROW EXCLUSIVE` | No | Yes | Full scan duration |
| `CREATE TABLE` | `ACCESS EXCLUSIVE` | No | No | Brief |
| `ALTER TABLE PARTITION BY` | `ACCESS EXCLUSIVE` | Yes | Yes | Very long (rewrites table) |

**Production strategy:** All long-running operations use the lowest-lock approach available:

```python
# CORRECT:
def upgrade():
    # CONCURRENTLY: allows reads/writes during index creation
    op.execute("CREATE INDEX CONCURRENTLY IF NOT EXISTS idx ON table (col)")

    # NOT VALID: creates FK without full table scan
    op.execute("""
        ALTER TABLE child
        ADD CONSTRAINT fk_name
        FOREIGN KEY (col) REFERENCES parent (id)
        NOT VALID
    """)
    # Validate later (1-10 min scan, no lock)
    op.execute("ALTER TABLE child VALIDATE CONSTRAINT fk_name")
```

### 12.4 Partitioning Migration

**The absolute rule:** Large append-only tables (`llm_responses`, `agent_runs`, `audit_logs`, `keyword_analysis`) MUST be created as partitioned tables from the start.

**Why:**
- Converting a 500M-row table from non-partitioned to partitioned requires a complete table rewrite
- During the rewrite, the table is locked (ACCESS EXCLUSIVE)
- The rewrite can take HOURS at scale
- Application downtime for the entire rewrite duration

**Partitioning implementation (initial migration):**

```python
def upgrade():
    op.execute("""
        CREATE TABLE llm_responses (
            id UUID NOT NULL,
            agent_run_id UUID,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            -- ... other columns ...
            PRIMARY KEY (id, created_at)  -- Partition key must be in PK
        ) PARTITION BY RANGE (created_at)
    """)

    # Create initial partitions
    op.execute("""
        CREATE TABLE llm_responses_2026_01 PARTITION OF llm_responses
        FOR VALUES FROM ('2026-01-01') TO ('2026-02-01')
    """)
    op.execute("""
        CREATE TABLE llm_responses_2026_02 PARTITION OF llm_responses
        FOR VALUES FROM ('2026-02-01') TO ('2026-03-01')
    """)
```

**Partition management (ongoing):** Use `pg_partman` or a cron job to auto-create future partitions:

```sql
-- Automated via pg_partman (extension):
SELECT partman.create_parent(
    p_parent_table := 'public.llm_responses',
    p_control := 'created_at',
    p_type := 'native',
    p_interval := '1 month',
    p_premake := 3
);
```

### 12.5 Data Migrations at Scale

Data migrations (backfilling a new column, transforming data) must use BATCH processing:

```python
def upgrade():
    conn = op.get_bind()

    # Batch update to avoid long-running transaction
    BATCH_SIZE = 10000

    # Use PostgreSQL anonymous code block for server-side batch processing
    op.execute(f"""
        DO $$
        DECLARE
            batch_size CONSTANT INTEGER := {BATCH_SIZE};
            updated INTEGER;
        BEGIN
            LOOP
                UPDATE applications
                SET normalized_title = LOWER(role_title)
                WHERE normalized_title IS NULL
                  AND deleted_at IS NULL
                LIMIT batch_size;

                GET DIAGNOSTICS updated = ROW_COUNT;
                RAISE NOTICE 'Updated % rows', updated;

                EXIT WHEN updated < batch_size;
                COMMIT;  -- Release locks between batches
            END LOOP;
        END;
        $$;
    """)
```

**Rules for data migrations at scale:**
- Always use `LIMIT` batching — never update 100% of rows in one transaction
- Always `COMMIT` between batches to release locks
- Always include `WHERE` conditions to avoid re-processing
- Always log progress (RAISE NOTICE or equivalent)
- Always test against production-scale data in staging

### 12.6 Index Creation Strategy at Scale

**Order of index operations (by speed and safety):**

1. **B-tree partial indexes** (`WHERE deleted_at IS NULL`) — fastest, create first
2. **B-tree composite indexes** — create after partial indexes
3. **GIN indexes on array columns** — slower, create during low traffic
4. **GIN trigram indexes on text** — slowest, create in dedicated migration

**GIN index creation at scale:**
```python
def upgrade():
    # Increase maintenance work memory for index creation
    op.execute("SET maintenance_work_mem = '2GB'")
    op.execute("SET max_parallel_maintenance_workers = 4")

    # Create concurrently (allows reads/writes during creation)
    op.execute("""
        CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_jobs_tech_stack
        ON jobs USING GIN (tech_stack)
    """)
```

### 12.7 Maintenance Windows

| Migration Type | Requires Maintenance Window | Acceptable Downtime |
|---|---|---|
| Add nullable column | No | 0 |
| Add index (CONCURRENTLY) | No | 0 |
| Drop index | No | 0 |
| Add FK (NOT VALID) | No | 0 |
| Data migration (batch) | No | 0 |
| Add NOT NULL column | Yes (brief) | < 1 minute |
| Add UNIQUE constraint | Yes | < 1 minute |
| Drop column | Yes (architect review) | < 1 minute |
| Convert to partitioned table | Yes (significant) | Hours — NEVER DO THIS |
| Re-index (REINDEX CONCURRENTLY) | No | 0 |

**Maintenance window template:**
```yaml
Window: Sunday 02:00-06:00 UTC
Duration: 4 hours (max)
Approval: Architect + on-call engineer
Rollback limit: 15 minutes from migration start
Communication: #engineering channel + status page
```

---

## SECTION 13: AUDIT AND COMPLIANCE

### 13.1 Schema Change Tracking

Every schema change is tracked by THREE independent systems:

| System | What It Tracks | Retention |
|---|---|---|
| Git (version control) | Migration source code | Forever |
| `alembic_version` table | Current migration state | Forever (single row, updated on each migration) |
| `schema_migration_log` (custom) | Full history of every migration applied | Forever |

### 13.2 Schema Migration Log Table

A custom table that augments Alembic's built-in tracking:

```sql
CREATE TABLE schema_migration_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    revision_id VARCHAR(255) NOT NULL,
    description VARCHAR(500),
    migration_type VARCHAR(50) NOT NULL,
    risk_level VARCHAR(20) NOT NULL,
    tables_affected TEXT[],
    requires_app_change BOOLEAN NOT NULL DEFAULT FALSE,
    applied_by VARCHAR(255) NOT NULL,
    environment VARCHAR(50) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    status VARCHAR(50) NOT NULL DEFAULT 'running',
    duration_ms INTEGER,
    checksum VARCHAR(64),
    error_message TEXT,
    CONSTRAINT ck_migration_status CHECK (
        status IN ('running', 'completed', 'failed', 'rolled_back')
    )
);
```

**Populated by the migration environment:**
```python
# env.py — wrap migration execution with logging
def run_migration_with_audit(revision, description):
    migration_id = uuid.uuid4()
    conn.execute(
        sa.text("""
            INSERT INTO schema_migration_log
                (id, revision_id, description, status, started_at, applied_by, environment)
            VALUES
                (:id, :revision, :description, 'running', NOW(), :applied_by, :environment)
        """),
        {
            "id": migration_id,
            "revision": revision,
            "description": description,
            "applied_by": os.environ.get("GITHUB_ACTOR", "local"),
            "environment": os.environ.get("APP_ENV", "development"),
        },
    )
    try:
        # Run actual migration
        context.run_migrations()
        conn.execute(
            sa.text("""
                UPDATE schema_migration_log
                SET status = 'completed', completed_at = NOW()
                WHERE id = :id
            """),
            {"id": migration_id},
        )
    except Exception:
        conn.execute(
            sa.text("""
                UPDATE schema_migration_log
                SET status = 'failed', completed_at = NOW()
                WHERE id = :id
            """),
            {"id": migration_id},
        )
        raise
```

### 13.3 Database Governance Policies

| Policy | Enforced By | Violation Response |
|---|---|---|
| All schema changes must go through Alembic | CI/CD (rejects SQL that modifies schema) | Block deployment |
| All migrations must have a downgrade | CI/CD (parses migration file) | Block PR merge |
| No direct production database access (read-only except automated) | IAM/network policy + audit | Security incident |
| Migration files must be reviewed by a senior engineer | GitHub branch protection | Block PR merge |
| Seed data must be idempotent | CI/CD (runs seed twice, checks no duplicate errors) | Block deployment |
| Large table migrations must be tested at scale | Staging with production data volume | Block deployment |
| Partitioned tables must have auto-create future partitions | Monitoring + alert | Alert on-call engineer |

### 13.4 Compliance Requirements

| Requirement | Implementation |
|---|---|
| **Audit trail** of all schema changes | `schema_migration_log` table + git history |
| **Change approval** | Code review + branch protection + risk-level gates |
| **Separation of duties** | Deploy role has DDL-only permissions; no data access |
| **Disaster recovery** | Backups before every destructive migration |
| **Data lineage** | Each migration references the PR that introduced it |
| **Retention** | Migration files retained forever in git |

### 13.5 Migration Review Governance

| Risk Level | Approvals Required | Testing Required | Documentation |
|---|---|---|---|
| Low | 1 engineer | Local upgrade/downgrade | None beyond PR |
| Medium | 1 senior engineer | Staging test | PR description with migration summary |
| High | 1 senior + 1 architect | Staging test + scale test | Migration design doc (1 page) |
| Critical | 1 senior + 1 architect + CTO | Full staging suite + load test | Migration design doc + rollback plan |

---

## SECTION 14: MULTI-TENANCY PREPARATION

### 14.1 Migration Strategy Evolution

Multi-tenancy introduces three schema changes:

1. **Add `tenants` table** — root of new ownership hierarchy
2. **Add `tenant_id` column** to every domain table
3. **Add Row-Level Security (RLS)** policies

### 14.2 Phase 1: Add Tenants Table

```python
# Migration: system: create tenants table
def upgrade():
    op.create_table("tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("plan_type", sa.String(50), default="free"),
        sa.Column("is_active", sa.Boolean(), default=True),
        sa.Column("settings", postgresql.JSONB, default=dict),
    )

    # Seed default tenant for existing single-tenant deployment
    op.execute("""
        INSERT INTO tenants (id, name, slug, plan_type)
        VALUES (gen_random_uuid(), 'Default Tenant', 'default', 'self_hosted')
    """)
```

### 14.3 Phase 2: Add Tenant ID to All Tables

```python
# Migration: core: add tenant_id to domain tables
def upgrade():
    # Step 1: Add nullable tenant_id
    op.add_column("users", sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=True))

    # Step 2: Backfill with default tenant
    op.execute("""
        UPDATE users SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
        WHERE tenant_id IS NULL
    """)

    # Step 3: Make NOT NULL
    op.alter_column("users", "tenant_id", nullable=False)

    # Step 4: Add FK
    op.create_foreign_key("fk_users_tenant", "users", "tenants", ["tenant_id"], ["id"])
```

**Scale consideration:** Backfilling `tenant_id` on a 100k-row `users` table is fast (< 1 second). Backfilling on a 10M-row `jobs` table requires batch processing:

```python
def upgrade():
    op.add_column("jobs", sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=True))

    # Batch backfill to avoid long transaction
    BATCH = 50000
    op.execute(f"""
        DO $$
        DECLARE
            default_tenant_id UUID;
        BEGIN
            SELECT id INTO default_tenant_id FROM tenants WHERE slug = 'default';

            LOOP
                UPDATE jobs
                SET tenant_id = default_tenant_id
                WHERE tenant_id IS NULL
                LIMIT {BATCH};

                EXIT WHEN NOT FOUND;
                COMMIT;
            END LOOP;
        END;
        $$;
    """)

    op.alter_column("jobs", "tenant_id", nullable=False)
    op.create_foreign_key("fk_jobs_tenant", "jobs", "tenants", ["tenant_id"], ["id"])
```

### 14.4 Phase 3: Add RLS Policies

```python
# Migration: system: enable row-level security
def upgrade():
    # Enable RLS on all domain tables
    for table in ["users", "user_profiles", "master_resumes", "jobs",
                   "applications", "interviews", "agent_runs"]:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY tenant_isolation_{table} ON {table}
            USING (tenant_id = current_setting('app.tenant_id')::UUID)
        """)
```

### 14.5 Sharing vs. Isolation Decisions

| Table | Multi-Tenant Strategy | Rationale |
|---|---|---|
| tenants | Single table (one row per tenant) | Root of tenancy |
| users | Per-tenant (tenant_id FK) | Core user data |
| user_profiles | Per-tenant (cascade from users) | Belongs to user |
| master_resumes | Per-tenant | Belongs to user |
| resume_versions | Per-tenant | Belongs to user via resume |
| jobs | Per-tenant | Discovered per user |
| companies | SHARED | Deduplication across tenants |
| job_sources | SHARED | System reference data |
| ats_evaluations | Per-tenant | Belongs to user |
| applications | Per-tenant | Belongs to user |
| interviews | Per-tenant | Belongs to user via application |
| agents | SHARED | System definitions |
| agent_runs | Per-tenant | Belongs to user |
| prompt_templates | SHARED | System prompt library |
| llm_responses | Per-tenant | Belongs to user via run |
| audit_logs | Per-tenant with shared view | Compliance |
| application_metrics | Per-tenant | Belongs to user |

### 14.6 Migration Complexity by Sharing Model

| Isolation Model | Migration Complexity | Example |
|---|---|---|
| Per-tenant (tenant_id + RLS) | Medium — add tenant_id, backfill, enforce | users, jobs, applications |
| Shared (no tenant_id) | None — table is already shared | companies, job_sources, prompt_templates |
| Hybrid (tenant_id nullable) | High — selective isolation | audit_logs |

### 14.7 Enterprise Customer Isolation

For enterprise customers requiring physical data separation:

```python
# Migration: system: create tenant-specific schema
def upgrade():
    tenant_slug = "enterprise_customer_a"
    op.execute(f"CREATE SCHEMA IF NOT EXISTS tenant_{tenant_slug}")

    # Create all domain tables in the tenant schema
    # Each table is a partition of the global parent table, or completely independent
    # This enables: SET search_path TO tenant_enterprise_customer_a
```

**Production concern:** Schema-per-tenant at 100+ tenants with 51 tables each = 5100 tables. PostgreSQL handles this efficiently (up to ~10k tables without significant overhead).

---

## SECTION 15: FINAL RECOMMENDATIONS

### 15.1 Migration Checklist

```
Pre-Migration:
[ ] Migration file follows naming convention: {N}_{action_descriptive_name}.py
[ ] Docstring contains all required metadata (type, risk, duration, tables, app_change)
[ ] Both upgrade() and downgrade() are implemented
[ ] downgrade() is the exact reverse of upgrade()
[ ] Data-destructive downgrades have documented WARNING
[ ] CONCURRENTLY used for all index creation on production-scale tables
[ ] NOT VALID used for FK constraints on large tables
[ ] NOT NULL columns follow safe pattern: nullable → backfill → NOT NULL
[ ] No application logic, API calls, or business rules in migration
[ ] Tested with: alembic upgrade head && alembic downgrade -1 && alembic upgrade head

Pre-Deployment:
[ ] Backup created (pg_dump or snapshot)
[ ] Migration tested in staging with production-scale data
[ ] alembic current matches expected revision
[ ] No concurrent long-running transactions
[ ] Maintenance window confirmed (if needed)
[ ] Rollback plan documented
[ ] On-call engineer notified

Post-Deployment:
[ ] alembic current matches expected revision
[ ] Indexes exist (verify)
[ ] Constraints validated
[ ] Application smoke tests pass
[ ] Monitoring dashboards green (no spike in errors/latency)
```

### 15.2 Deployment Checklist

```
Daily Deployments (no schema change):
[ ] Build Docker image
[ ] Run application tests
[ ] Deploy new image
[ ] Health check passes
[ ] Integration tests pass

Schema Change Deployments:
[ ] Migration file reviewed and approved
[ ] Staging test passed (with production-scale data)
[ ] Rollback plan approved
[ ] Backup created
[ ] Pre-migration checks pass
[ ] Migration applied
[ ] Post-migration checks pass
[ ] Application deployed
[ ] Smoke tests pass
[ ] Observation period (15 min)

Emergency Deployments (hotfix):
[ ] Hotfix branch created from main
[ ] Migration approved by senior engineer (expedited review)
[ ] All other deployment steps same as above
[ ] Post-deployment review scheduled
```

### 15.3 Production Checklist

```
Daily:
[ ] alembic current matches expected revision
[ ] schema_migration_log has no failed entries
[ ] Database backups completing successfully
[ ] Connection pool utilization < 80%
[ ] No unusual query latency

Weekly:
[ ] Review slow query log for schema-related issues
[ ] Check index usage statistics
[ ] Review table bloat (pgstattuple)
[ ] Check partition creation for time-series tables

Monthly:
[ ] Review and archive old partitions
[ ] Run REINDEX CONCURRENTLY on high-write indexes
[ ] Update ANALYZE for query planner statistics
[ ] Review migration governance policy

Quarterly:
[ ] Full schema review against documented architecture
[ ] Review and update seed data
[ ] Update migration risk classifications based on actual production impact
[ ] Review and update rollback procedures
```

### 15.4 Database Evolution Checklist

```
Schema Design Phase:
[ ] New tables follow naming convention
[ ] New columns follow naming convention
[ ] UUID PK with app-layer generation
[ ] Audit columns (created_at, updated_at, deleted_at) included
[ ] Soft delete pattern applied (deleted_at)
[ ] Foreign keys defined with correct cascade behavior
[ ] Indexes defined for known query patterns
[ ] Partial indexes for soft-delete filtering
[ ] GIN indexes for array/text search columns
[ ] UNIQUE constraints for business uniqueness
[ ] CHECK constraints for domain integrity

Migration Planning Phase:
[ ] Migration type classified (schema_change, data_migration, etc.)
[ ] Risk level assessed (low, medium, high, critical)
[ ] Estimated duration documented
[ ] Tables affected documented
[ ] Application change requirement documented
[ ] Rollback strategy defined
[ ] Scale impact assessed (will this lock a 10M-row table?)

Production Readiness Phase:
[ ] Non-blocking approach confirmed (CONCURRENTLY, NOT VALID, etc.)
[ ] Batch processing for data migrations at scale
[ ] Tested against production-scale data in staging
[ ] Deployment order confirmed (app first, then migration, or vice versa)
[ ] Maintenance window scheduled (if needed)
[ ] Backup created
[ ] Rollback plan communicated to team

Post-Evolution Phase:
[ ] Schema verified against models
[ ] Indexes verified
[ ] Constraints verified
[ ] Query performance verified (no regression)
[ ] Application smoke tests pass
[ ] Monitoring dashboards reviewed
[ ] Documentation updated
```

### 15.5 Key Principles Summary

| Principle | Why It Matters | Enforcement |
|---|---|---|
| **Forward-only migrations** | Immutable audit trail; deterministic state | Git hook + CI check |
| **Downgrade exists for every upgrade** | Development velocity; emergency recovery | CI validation |
| **CONCURRENTLY for all production indexes** | Zero downtime for index creation | Code review |
| **Batch processing for data migrations** | Avoid long-running transactions at scale | Architect review |
| **Safe NOT NULL pattern** | Prevent table lock on large tables | Code review |
| **Partition from day one for time-series** | Cannot efficiently partition 500M-row table later | Schema review |
| **Application handles N-1 schema** | Zero-downtime deployments | Testing with dual schema |
| **One logical change per migration** | Reviewable; revertible; traceable | Naming convention |
| **Seed data is idempotent** | Safe to re-run; no duplicate errors | ON CONFLICT pattern |
| **Metadata-rich migration docstrings** | CI/CD routing; risk assessment; impact analysis | Template enforcement |

### 15.6 Recommended Tooling

| Tool | Purpose | When |
|---|---|---|
| Alembic | Migration framework | Every schema change |
| `pg_dump`/`pg_restore` | Backup and recovery | Pre-migration; disaster recovery |
| `pg_partman` | Automated partition management | After initial partitioning setup |
| `REINDEX CONCURRENTLY` | Index maintenance without locks | Monthly maintenance |
| `pg_stat_statements` | Query performance monitoring | Continuous |
| `pgstattuple` | Table/index bloat analysis | Weekly |
| GitHub Actions | CI/CD pipeline | Every PR and deployment |
| `sqlauth` | Database access auditing | Production environments |
| `alembic check` | Schema drift detection | CI/CD pipeline |

### 15.7 Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Migration applied to wrong database | Low | Critical | CI/CD pipeline hardcodes target; no manual migration execution |
| Migration conflicts on concurrent deployments | Medium | High | Linear migration history on main; merge discipline |
| Long-running migration during peak traffic | Medium | High | Maintenance windows for blocking operations; CONCURRENTLY for non-blocking |
| Data loss on downgrade | High | High | Backup before every destructive migration; WARNING in downgrade |
| Schema drift between environments | Medium | High | CI/CD verifies schema after every migration; alembic check in pipeline |
| Insufficient test coverage for migration | High | Medium | Mandatory staging test with production-scale data for high/critical migrations |
| Rollback exceeds acceptable downtime | Low | High | Timeboxed rollback; switch to PITR if downgrade exceeds 15 min |

---

*End of Alembic Migration Strategy & Database Evolution Plan v1.0*
