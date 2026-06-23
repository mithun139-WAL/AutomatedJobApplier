# ERD & Data Modeling Document
## AI-Powered Job Search Operating System

**Document Type:** Conceptual & Logical Data Model  
**Version:** 1.0  
**Status:** Canonical Reference  
**Precedes:** Physical schema design, SQL DDL, ORM mapping, API contracts

---

## Table of Contents

1. [Entity Catalog](#section-1-entity-catalog)
2. [Attribute Modeling](#section-2-attribute-modeling)
3. [Primary Key Strategy](#section-3-primary-key-strategy)
4. [Relationship Modeling](#section-4-relationship-modeling)
5. [Normalization Analysis](#section-5-normalization-analysis)
6. [Resume Data Model](#section-6-resume-data-model)
7. [Job Data Model](#section-7-job-data-model)
8. [ATS Data Model](#section-8-ats-data-model)
9. [Application Data Model](#section-9-application-data-model)
10. [Interview Data Model](#section-10-interview-data-model)
11. [AI Domain Model](#section-11-ai-domain-model)
12. [Research Domain Model](#section-12-research-domain-model)
13. [Analytics Domain Model](#section-13-analytics-domain-model)
14. [Multi-Tenancy Design](#section-14-multi-tenancy-design)
15. [RAG Readiness](#section-15-rag-readiness)
16. [Audit & Versioning](#section-16-audit--versioning)
17. [ER Diagrams](#section-17-er-diagrams)
18. [Scalability Review](#section-18-scalability-review)

---

## SECTION 1: ENTITY CATALOG

### 1.1 Identity Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **User** | A registered platform user with authentication credentials and account state | Root identity for all system access; owns every other entity | Identity |
| **UserProfile** | Professional profile data (skills, experience, targets) used by matching and tailoring engines | Feeds all AI-driven matching and resume optimization; kept separate from auth to keep `users` table lean | Identity |
| **UserPreferences** | Behavioral configuration controlling automation thresholds, notification channels, filters, and blacklists | Governs agent behavior: ATS thresholds, auto-apply, daily limits, company blacklists | Identity |

### 1.2 Resume Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **MasterResume** | The user's human-authored canonical resume. The source of truth for all resume content. Never auto-modified. | Single authoritative document from which all tailored versions derive | Resume |
| **ResumeFile** | An S3 file reference for a master resume (PDF, DOCX, or markdown) | Bridges object storage to the relational model; stores bucket, key, mime-type metadata | Resume |
| **ResumeVersion** | An AI-generated tailored resume derived from a master resume for a specific job | The operational artifact evaluated by ATS and submitted in applications; versioned per (master_resume, job) pair | Resume |
| **ResumeEmbedding** | A pointer record into the Qdrant vector database mapping a resume version to its vector representation | Bridges relational and vector worlds; enables semantic search across resume versions | Resume |

### 1.3 Job Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **Job** | A single job posting collected from an external source, containing all metadata | The raw material for matching, tailoring, evaluating, and applying | Jobs |
| **JobMatch** | The result of running the matching algorithm comparing a user's master resume against a job | Records the AI's assessment of role fit; drives the "matched jobs" queue | Jobs |
| **JobSource** (Value Object) | Enumeration of source platforms (LinkedIn, Lever, Greenhouse, etc.) | Standardizes where jobs come from; used for deduplication and analytics | Jobs |

### 1.4 ATS Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **ATSEvaluation** | An immutable single evaluation of a resume version against a job description | Records quantitative scores, keyword analysis, strengths, weaknesses, recommendations; append-only | ATS |
| **ATSOptimizationRun** | The parent record for an iterative resume optimization session (generate → evaluate → improve → repeat) | Tracks the full optimization lifecycle; owns the evaluations; records final outcome and winner | ATS |

### 1.5 Application Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **Application** | The single authoritative record of a user's application to a specific job | Central operational record tying together User + Job + ResumeVersion → outcome | Applications |
| **ApplicationEvent** | An immutable event in the life of an application (status change, note, document, follow-up, agent action) | The append-only event log; authoritative history for analytics and time-in-stage computation | Applications |

### 1.6 Interview Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **Interview** | The complete interview process for one application; created when an application reaches screening | Owns all rounds, prep materials, company research, and feedback for one hiring pipeline | Interviews |
| **InterviewRound** | A single interview session within a process; captures scheduling, type, topics, outcome | Tracks each individual interaction (recruiter screen, technical, behavioral, etc.) | Interviews |
| **InterviewFeedback** | Structured self-assessment and received feedback for a completed interview round | Records ratings (1-5), strengths, areas for improvement; feeds the self-learning agent | Interviews |

### 1.7 AI Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **AgentRun** | A single execution record of an AI agent; created before execution begins, updated on completion | The audit trail for every automated action; tracks status, cost, duration, errors | AI |
| **LLMResponse** | A single LLM API call; the atomic unit of AI computation | Stores complete prompt/response pair, tokens, cost, latency; enables debugging and cost attribution | AI |
| **PromptTemplate** | A versioned, reusable prompt definition; the library of AI instructions | Central prompt registry with version control; enables rollback and A/B testing | AI |

### 1.8 Analytics Domain

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **ApplicationMetrics** | Pre-aggregated job search performance data for one user over one time period | Materialized view of search health; enables fast dashboard queries without scanning raw tables | Analytics |

### 1.9 Cross-Cutting (Shared Infrastructure)

| Entity | Description | Purpose | Owner Domain |
|---|---|---|---|
| **AuditLog** | Immutable record of every INSERT, UPDATE, or DELETE on audited business entities | Append-only audit trail for compliance, debugging, and change tracking | Shared |

---

## SECTION 2: ATTRIBUTE MODELING

### 2.1 User

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, email, hashed_password, is_active, is_verified, is_superuser | email has uniqueness constraint across the system |
| **Optional** | full_name | May be null if user hasn't provided it |
| **Computed** | None | All fields are authoritatively stored |
| **Metadata** | created_at, updated_at, deleted_at | Inherited from AuditMixin |

### 2.2 UserProfile

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id | FK to users |
| **Optional** | headline, bio, location, target_role, target_industries (TEXT[]), target_locations (TEXT[]), years_of_experience, current_company, current_role, linkedin_url, github_url, portfolio_url, skills (TEXT[]) | All professional data is optional; system degrades gracefully |
| **Computed** | None | Profile completeness is a domain service calculation, not stored |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.3 UserPreferences

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, job_alert_frequency, min_ats_score, auto_apply_enabled, max_daily_applications, notification_channels (JSONB) | Defaults provided for all |
| **Optional** | preferred_job_types (TEXT[]), salary_min, salary_max, preferred_company_sizes (TEXT[]), blacklisted_companies (TEXT[]) | Filters are entirely user-configurable |
| **Computed** | None | All fields are directly configured |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.4 MasterResume

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, name, is_default, parsing_status | Default resume flag constrains at most one per user |
| **Optional** | content_markdown (TEXT), content_json (JSONB), raw_text (TEXT), parsed_at | Content populated after AI parsing completes |
| **Computed** | None | Content is stored, not computed |
| **Metadata** | created_at, updated_at, deleted_at | Inherited from AuditMixin |

### 2.5 ResumeFile

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, resume_id, file_type, s3_bucket, s3_key, is_primary | At most one primary per MasterResume |
| **Optional** | file_size, mime_type | File metadata from S3 |
| **Computed** | None | |
| **Metadata** | created_at | Inherited from TimestampMixin |

### 2.6 ResumeVersion

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, master_resume_id, version_number, is_approved | Version scoped to (master_resume_id, job_id) |
| **Optional** | job_id (nullable for generic versions), version_label, content_markdown (TEXT), content_json (JSONB), tailoring_notes (TEXT), approved_at, s3_pdf_key, s3_markdown_key, ats_score (NUMERIC(5,2)) | job_id is SET NULL if job is deleted |
| **Computed** | ats_score is *denormalized* from ATSEvaluation for dashboard performance | Updated by ATS domain when a new evaluation completes |
| **Metadata** | created_at, updated_at, deleted_at | Inherited from AuditMixin |

### 2.7 ResumeEmbedding

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, resume_version_id | FK to resume_version |
| **Optional** | embedding_model, qdrant_collection, qdrant_point_id, embedding_dims | Populated after vector embedding completes |
| **Computed** | None | Stores pointer to Qdrant, not the vector itself |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.8 Job

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, source, source_url, company_name, role_title, salary_currency, status, is_duplicate | Source URL must be present for traceability |
| **Optional** | external_id, company_website, company_logo_url, company_size, company_industry, role_level, department, location, work_mode, employment_type, salary_min, salary_max, description_raw (TEXT), description_md (TEXT), requirements (TEXT[]), responsibilities (TEXT[]), tech_stack (TEXT[]), benefits (TEXT[]), posted_at, expires_at, duplicate_of, scraped_at | Bulk of the schema is optional — external sources provide varying data quality |
| **Computed** | None | is_duplicate is set by dedup service; descriptions are cleaned (md) but stored, not computed |
| **Metadata** | created_at, updated_at, deleted_at | Inherited from AuditMixin |

### 2.9 JobMatch

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, job_id, is_reviewed | Created by matching agent |
| **Optional** | master_resume_id, match_score (NUMERIC(5,2)), match_reasons (JSONB), match_gaps (JSONB), is_interested (nullable boolean), user_notes (TEXT) | Match data populated by AI agent; user decision is tri-state |
| **Computed** | None | Score is AI-generated, not computed from formula |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.10 ATSEvaluation

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, job_id, resume_version_id, iteration_number, ats_score (NUMERIC(5,2)), threshold_score | Score must be 0-100 |
| **Optional** | keyword_match_score (NUMERIC(5,2)), format_score (NUMERIC(5,2)), relevance_score (NUMERIC(5,2)), matched_keywords (TEXT[]), missing_keywords (TEXT[]), strengths (JSONB), weaknesses (JSONB), recommendations (JSONB), raw_llm_response (TEXT), model_used, passed_threshold | AI-generated qualitative data may be null if evaluation fails mid-way |
| **Computed** | passed_threshold = ats_score >= threshold_score | Simple boolean derived from two stored fields |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.11 ATSOptimizationRun

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, job_id, master_resume_id, status, iterations_completed, max_iterations, target_score | Status constrained to enum values |
| **Optional** | final_score (NUMERIC(5,2)), final_resume_version_id, started_at, completed_at | Results populated on run completion |
| **Computed** | None | All fields are recorded, not derived |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.12 Application

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, job_id, status | Status defaults to "saved" |
| **Optional** | resume_version_id, cover_letter (TEXT), cover_letter_s3_key, applied_at, applied_via, application_url (TEXT), referral_name, ats_score_at_apply (NUMERIC(5,2)), follow_up_date, notes (TEXT) | Many fields populated as the application progresses |
| **Computed** | ats_score_at_apply is a *frozen snapshot* of the ResumeVersion's ATS score at submission time | Must not change after submission; enforced at application layer |
| **Metadata** | created_at, updated_at, deleted_at | Inherited from AuditMixin |

### 2.13 ApplicationEvent

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, application_id, event_type, created_by, occurred_at | Append-only; all fields recorded at insert |
| **Optional** | from_status, to_status, notes (TEXT), metadata (JSONB) | from/to_status present only for status_change events |
| **Computed** | None | Pure log; no derived fields |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.14 Interview

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, application_id, user_id, current_round | Created when application reaches screening |
| **Optional** | total_rounds, overall_status, company_research (JSONB), interview_prep (JSONB), notes (TEXT) | AI-generated research and prep populated on demand |
| **Computed** | None | Research/prep are AI-generated, not computed from other fields |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.15 InterviewRound

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, interview_id, round_number, round_type, status | Round number must be sequential |
| **Optional** | round_label, interviewer_name, interviewer_title, scheduled_at, duration_minutes, platform, meeting_link (TEXT), topics_covered (TEXT[]), prep_notes (TEXT), actual_questions (JSONB), feedback (TEXT), outcome, completed_at | Most data populated as round progresses and completes |
| **Computed** | None | |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.16 InterviewFeedback

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, interview_round_id, feedback_source | Source: self, interviewer, or recruiter |
| **Optional** | technical_rating (1-5), communication_rating (1-5), cultural_fit_rating (1-5), overall_rating (1-5), strengths (JSONB), areas_for_improvement (JSONB), notes (TEXT) | Ratings are nullable (not all dimensions apply to all rounds) |
| **Computed** | None | |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.17 AgentRun

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, agent_name, status, retries | Record exists before execution begins |
| **Optional** | user_id (nullable for system runs), agent_version, workflow_id, trigger_type, trigger_source, input_payload (JSONB), output_payload (JSONB), error_message (TEXT), error_trace (TEXT), tokens_input, tokens_output, cost_usd (NUMERIC(10,6)), duration_ms, started_at, completed_at | Cost/perf fields populated on completion |
| **Computed** | None | Cost is calculated from token counts and model pricing, then stored |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.18 LLMResponse

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id | Standalone identity; all other attributes are technically nullable for partial failures |
| **Optional** | agent_run_id (nullable for ad-hoc calls), user_id, model_provider, model_name, system_prompt (TEXT), user_prompt (TEXT), response_text (TEXT), response_json (JSONB), tokens_input, tokens_output, cost_usd (NUMERIC(10,6)), latency_ms, finish_reason | Prompts and responses can be large; S3 offloading is a future optimization |
| **Computed** | cost_usd = tokens * model_pricing | Computed by LLMCostCalculator service, then stored |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.19 PromptTemplate

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, name (unique), template_text (TEXT), version, is_active | Name serves as logical key |
| **Optional** | description (TEXT), category, variables (JSONB), model_provider, model_name | Metadata for prompt management UI |
| **Computed** | None | |
| **Metadata** | created_at, updated_at | Inherited from TimestampMixin |

### 2.20 ApplicationMetrics

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, user_id, period_type, period_start, period_end, total_jobs_found, total_jobs_matched, total_applications, callbacks_received, interviews_scheduled, offers_received, rejection_count | All counts default to 0 |
| **Optional** | applications_by_status (JSONB), avg_ats_score (NUMERIC(5,2)), response_rate (NUMERIC(5,2)), top_keywords (JSONB), best_performing_resume_id | Computed during aggregation run |
| **Computed** | response_rate = callbacks_received / total_applications × 100 | Computed by Analytics Agent; stored for fast dashboard reads |
| **Metadata** | created_at | Inherited from TimestampMixin |

### 2.21 AuditLog

| Category | Attributes | Type Notes |
|---|---|---|
| **Required** | id, table_name, record_id, operation, created_at | Operation constrained to INSERT, UPDATE, DELETE |
| **Optional** | user_id, old_values (JSONB), new_values (JSONB), changed_fields (TEXT[]), ip_address, user_agent, request_id | Context populated from request/session when available |
| **Computed** | None | Pure log; no derived fields |
| **Metadata** | created_at | Inherited from TimestampMixin |

---

## SECTION 3: PRIMARY KEY STRATEGY

### 3.1 UUID v4 — Universal Primary Key

Every table uses UUID v4 as its primary key, generated by the application layer (not the database).

**Rationale:**

| Concern | UUID v4 | Integer SERIAL |
|---|---|---|
| Distributed generation | Safe — no sequence coordination needed | Requires sequence synchronization across replicas |
| Security | Unpredictable — no information leakage | Sequential IDs reveal record count and insertion rate |
| Merging | Zero collision risk across databases | Collisions guaranteed on merge |
| Client-side generation | Supported — create before insert, use in FKs immediately | Requires DB round-trip for nextval() |
| Sharding | Natural shard key (hash of UUID) | Requires global sequences or range partitioning |
| Storage | 16 bytes per PK + 16 bytes per FK reference | 4-8 bytes per PK + 4-8 bytes per FK reference |

**Trade-off accepted:** Storage cost. At the projected scale (20+ tables × 100M+ rows), UUIDs add ~1-2 GB of index overhead compared to integers. This is an acceptable cost given the operational benefits.

### 3.2 Composite Keys (Business Uniqueness)

Composite uniqueness constraints enforce business rules without composite primary keys:

| Table | Composite Unique Constraint | Business Rule |
|---|---|---|
| user_profiles | (user_id) | One profile per user |
| user_preferences | (user_id) | One preferences record per user |
| resume_versions | (master_resume_id, job_id, version_number) | Version numbering per (resume, job) pair |
| jobs | (source, external_id, user_id) | Deduplication: same job from same source for same user |
| job_matches | (user_id, job_id, master_resume_id) | One match per (user, job, resume) triple |
| applications | (user_id, job_id) | One application per user per job |
| interviews | (application_id) | One interview process per application |
| application_metrics | (user_id, period_type, period_start) | One metrics record per period |
| prompt_templates | (name) | Unique template names |

### 3.3 External Identifiers

| Attribute | Purpose | Strategy |
|---|---|---|
| `jobs.external_id` | Source platform's job ID (e.g., Greenhouse job ID) | Stored as VARCHAR(500); used in deduplication; null for manually entered jobs |
| `jobs.source_url` | Direct URL to the job posting | Stored as TEXT; enables user to navigate to original posting |
| `agent_runs.workflow_id` | n8n workflow execution ID | Stored as VARCHAR(255); enables cross-system tracing |
| `resume_embeddings.qdrant_point_id` | Qdrant vector database point ID | Stored as UUID; enables mapping Qdrant search results back to resume versions |

---

## SECTION 4: RELATIONSHIP MODELING

### 4.1 Complete Relationship Inventory

| Parent | Child | Cardinality | Ownership | Cascade | FK Nullable | Business Reasoning |
|---|---|---|---|---|---|---|
| User | UserProfile | 1:1 | Strong | CASCADE | Not-null | Every user gets a profile on registration; PK of child is unique |
| User | UserPreferences | 1:1 | Strong | CASCADE | Not-null | Every user gets default preferences on registration |
| User | MasterResume | 1:N | Strong | CASCADE | Not-null | User owns resumes; deleting user removes their resumes |
| User | Job | 1:N | Reference | NO ACTION | Not-null | User discovers jobs; jobs preserved if user is removed (analytics) |
| User | JobMatch | 1:N | Reference | NO ACTION | Not-null | Match records preserved for analytics |
| User | Application | 1:N | Strong | CASCADE | Not-null | User owns applications |
| User | AgentRun | 1:N | Reference | SET NULL | Nullable | System runs may not belong to user; user deletion sets FK null |
| User | ApplicationMetrics | 1:N | Reference | NO ACTION | Not-null | Metrics preserved for historical reporting |
| User | ATSEvaluation | 1:N | Reference | NO ACTION | Not-null | Evaluations preserved for analytics |
| User | ATSOptimizationRun | 1:N | Reference | NO ACTION | Not-null | Runs preserved for analytics |
| User | Interview | 1:N | Reference | NO ACTION | Not-null | Interview data preserved |
| User | AuditLog | 1:N | Reference | SET NULL | Nullable | Audit trail preserved even if user is deleted |
| MasterResume | ResumeFile | 1:N | Strong | CASCADE | Not-null | Files belong to resume; deletion cascades |
| MasterResume | ResumeVersion | 1:N | Strong | CASCADE | Not-null | Versions derived from master; cascading delete is correct |
| MasterResume | ATSOptimizationRun | 1:N | Reference | NO ACTION | Not-null | Runs reference the master resume used |
| MasterResume | ApplicationMetrics | 1:N | Reference | SET NULL | Nullable | Metrics reference best-performing resume; null if resume deleted |
| ResumeVersion | ResumeEmbedding | 1:1 | Strong | CASCADE | Not-null | Embedding belongs to version |
| ResumeVersion | ATSEvaluation | 1:N | Reference | NO ACTION | Not-null | Evaluations preserved even if version is deleted (append-only) |
| ResumeVersion | Application | 1:N | Reference | SET NULL | Nullable | Application can exist without a version reference if version deleted |
| Job | JobMatch | 1:N | Strong | CASCADE | Not-null | Match records belong to job |
| Job | ResumeVersion | 1:N | Reference | SET NULL | Nullable | Resume versions survive job deletion (SET NULL preserves them) |
| Job | Application | 1:N | Reference | NO ACTION | Not-null | Applications survive job deletion (historical record) |
| Job | ATSEvaluation | 1:N | Reference | NO ACTION | Not-null | Evaluations preserved for audit |
| Job | ATSOptimizationRun | 1:N | Reference | NO ACTION | Not-null | Run records preserved |
| Application | ApplicationEvent | 1:N | Strong | CASCADE | Not-null | Event log belongs to application |
| Application | Interview | 1:1 | Strong | CASCADE | Not-null | Interview process belongs to application |
| Interview | InterviewRound | 1:N | Strong | CASCADE | Not-null | Rounds belong to interview |
| InterviewRound | InterviewFeedback | 1:1 | Strong | CASCADE | Not-null | Feedback belongs to round |
| AgentRun | LLMResponse | 1:N | Strong | CASCADE | Nullable | LLM responses survive agent run deletion (audit) |
| ATSOptimizationRun | ResumeVersion (final) | 1:1 | Reference | SET NULL | Nullable | Final version reference; nulled if version deleted |

### 4.2 Cascade Behavior Summary

| Cascade Type | Tables | Rationale |
|---|---|---|
| **CASCADE** (delete child when parent deleted) | Strong ownership: User→Profile, User→Preferences, User→MasterResume, MasterResume→ResumeFile/ResumeVersion, Application→Event/Interview, Interview→Round, Round→Feedback | Child cannot exist meaningfully without parent |
| **SET NULL** (nullify FK when parent deleted) | ResumeVersion→Job, AgentRun→User, LLMResponse→AgentRun, Application→ResumeVersion, ATSOptimizationRun→final_resume_version | Child should survive parent deletion; historical/audit value |
| **NO ACTION** (prevent parent deletion if children exist) | Job→Application, Job→ATSEvaluation, User→Job, User→Application, User→Interview | Protects against accidental cascading data loss; applications and evaluations are critical historical records |

### 4.3 Ownership Hierarchy (Full Path)

```
User (root aggregate)
 ├── UserProfile (1:1, CASCADE)
 ├── UserPreferences (1:1, CASCADE)
 ├── MasterResume (1:N, CASCADE)
 │     ├── ResumeFile (1:N, CASCADE)
 │     ├── ResumeVersion (1:N, CASCADE)
 │     │     ├── ResumeEmbedding (1:1, CASCADE)
 │     │     ├── ATSEvaluation (1:N, NO ACTION — preserved)
 │     │     └── Application (referenced by, SET NULL)
 │     └── ATSOptimizationRun (references, NO ACTION)
 ├── Job (1:N, NO ACTION)
 │     ├── JobMatch (1:N, CASCADE)
 │     ├── ResumeVersion (referenced by, SET NULL)
 │     ├── Application (1:N, NO ACTION)
 │     ├── ATSEvaluation (1:N, NO ACTION)
 │     └── ATSOptimizationRun (1:N, NO ACTION)
 ├── Application (1:N, CASCADE)
 │     ├── ApplicationEvent (1:N, CASCADE)
 │     └── Interview (1:1, CASCADE)
 │           └── InterviewRound (1:N, CASCADE)
 │                 └── InterviewFeedback (1:1, CASCADE)
 ├── AgentRun (1:N, SET NULL)
 │     └── LLMResponse (1:N, SET NULL)
 └── ApplicationMetrics (1:N, NO ACTION)
```

---

## SECTION 5: NORMALIZATION ANALYSIS

### 5.1 First Normal Form (1NF)

**Requirement:** Atomic columns, no repeating groups, each row uniquely identified.

**Satisfied by:**
- Every table has a single-column UUID primary key → rows are uniquely identified
- Multi-valued attributes use PostgreSQL ARRAY types (TEXT[]) rather than comma-separated strings or nested tables:
  - `user_profiles.skills` → TEXT[]
  - `user_profiles.target_industries` → TEXT[]
  - `jobs.tech_stack` → TEXT[]
  - `jobs.requirements` → TEXT[]
  - `ats_evaluations.matched_keywords` → TEXT[]
- Complex nested data uses JSONB where the schema is genuinely variable:
  - `user_preferences.notification_channels` → JSONB (channel config varies per user)
  - `interview.company_research` → JSONB (research structure varies per company)
  - `application_events.metadata` → JSONB (event-specific payload)
- JSONB usage is intentional and limited — not a dumping ground:
  - Used only where schema polymorphism is required
  - All core queryable attributes have dedicated typed columns
  - JSONB fields are secondary metadata, not primary data

### 5.2 Second Normal Form (2NF)

**Requirement:** Every non-key attribute must depend on the entire primary key (no partial dependencies).

**Satisfied by:**
- All tables use single-column UUID primary keys → 2NF is trivially satisfied
- Composite unique constraints (`UNIQUE(master_resume_id, job_id, version_number)` on `resume_versions`) are *business keys*, not primary keys. The PK is still a single UUID column.
- No table has a composite primary key where partial dependencies could exist

### 5.3 Third Normal Form (3NF)

**Requirement:** Every non-key attribute must depend only on the primary key (no transitive dependencies).

**Satisfied by:**
- `resume_versions.ats_score` is the **only intentional transitive dependency** in the entire model:
  - `ats_score` → depends on `resume_version_id` (via ATSEvaluation), not directly on the PK
  - This is a **deliberate denormalization** for dashboard query performance
  - Canonical score still lives in `ats_evaluations.ats_score`
  - Application layer ensures consistency at write time
- All other attributes are directly dependent on their table's PK
- Company-level attributes (company_name, company_website, etc.) are stored on the `jobs` table rather than a normalized `companies` table:
  - This is **intentional denormalization** (see below)
  - Avoids a `companies` junction table for what is fundamentally job-scraping data

### 5.4 Intentional Denormalization Opportunities

| Denormalization | Location | Justification | Consistency Strategy |
|---|---|---|---|
| ats_score on ResumeVersion | resume_versions.ats_score | Avoids JOIN to ATSEvaluation on every dashboard load. The score is read much more often than written. | Updated transactionally within the same flush that creates the ATSEvaluation. Bound to be consistent by application logic. |
| application_status on Application | applications.status | Redundant with application_events (the event log records every transition). | The status is the authoritative current state; the events are the history. Both exist: status is the materialized current value, events are the append-only log. |
| ats_score_at_apply on Application | applications.ats_score_at_apply | Frozen snapshot that must not change even if the resume is re-evaluated later. | Set once at submission time; never updated after. |
| Company data on Job | jobs.company_name, company_website, etc. | Jobs are scraped, not curated. A normalized `companies` table would require deduplication without clear benefit. Company data is denormalized per job intentionally. | None needed — this is a feature, not a bug. Company-level analytics is done via GROUP BY company_name. |
| completed_at on InterviewRound | interview_rounds.completed_at | Can be derived from the event log but is needed for sorting and display. | Set when status transitions to COMPLETED. |

### 5.5 Future Reporting Considerations

| Reporting Need | Current Strategy | Future Optimization |
|---|---|---|
| Funnel conversion rates | Computed from application status queries | Materialized view or incrementally refreshed cube |
| Time-in-stage metrics | Computed from application_events timestamps | Pre-computed stage durations in application_metrics |
| Keyword frequency analysis | Computed from ats_evaluations.matched_keywords | Keyword dimension table for OLAP-style analysis |
| Agent cost trends | Computed from agent_runs and llm_responses | Pre-aggregated cost metrics table |
| Resume performance comparison | Computed from application callbacks grouped by resume_version | Dedicated resume_performance fact table |

---

## SECTION 6: RESUME DATA MODEL

### 6.1 Logical Relationships

```
User (1)
 └── MasterResume (1:N)
       ├── name: "Senior Backend Resume"
       ├── is_default: boolean
       ├── content_markdown: TEXT (human-readable)
       ├── content_json: JSONB (AI-editable sections)
       ├── raw_text: TEXT (full-text search)
       │
       ├── ResumeFile (1:N)
       │     ├── file_type: pdf | docx | md
       │     ├── s3_bucket + s3_key → actual file in MinIO/S3
       │     └── is_primary: at most one per MasterResume
       │
       ├── ResumeVersion (1:N) — scoped per (master_resume, job)
       │     ├── version_number: auto-increment per (master_id, job_id)
       │     ├── job_id: FK to Job (nullable = generic version)
       │     ├── content_markdown / content_json: tailored content
       │     ├── tailoring_notes: AI explanation of changes
       │     ├── is_approved: after human or auto-approval
       │     ├── ats_score: denormalized from ATSEvaluation
       │     │
       │     ├── ResumeEmbedding (1:1) → Qdrant vector pointer
       │     └── ATSEvaluation (1:N) → all scores for this version
       │
       └── ATSOptimizationRun (1:N)
             └── references MasterResume + Job → produces ResumeVersions
```

### 6.2 Resume Evolution Tracking Strategy

**Problem:** How do we track every change to a user's resume across time, jobs, and ATS iterations?

**Solution: Three-layer versioning:**

```
Layer 1: MasterResume (human edits)
  │  version? No — MasterResume is not internally versioned.
  │  Change is tracked via audit_logs (before/after JSON snapshot).
  │  If the user edits their master resume, audit_logs captures the diff.
  │
Layer 2: ResumeVersion (AI outputs)
  │  version_number: INTEGER scoped to (master_resume_id, job_id)
  │    - Job A: v1, v2, v3 (three ATS iterations)
  │    - Job B: v1 (first iteration for different job)
  │    - Generic version (job_id=NULL): v1, v2, ...
  │  UNIQUE(master_resume_id, job_id, version_number) enforces scoping.
  │  is_approved: boolean (set after human review or auto-threshold)
  │
Layer 3: ATSEvaluation (scores per version)
  │  iteration_number: INTEGER within an optimization run
  │  One ResumeVersion can have multiple ATSEvaluations
  │  (but typically: one version → one evaluation → decision to approve/iterate)
```

**Key design decisions:**
- MasterResume is NOT internally versioned. Changes are tracked by audit log.
- ResumeVersion is the core versioning unit. Each iteration creates a new row.
- The UNIQUE constraint on (master_resume_id, job_id, version_number) prevents duplicates.
- A version can be "generic" (job_id=NULL) for untailored versions.
- Once a ResumeVersion is used in an Application, it becomes immutable by business rule (IR-11).
- ats_score is denormalized on ResumeVersion for fast sorting/filtering in the dashboard.

### 6.3 ResumeContent Structure

```json
{
  "sections": [
    {
      "type": "summary",
      "content": "Senior backend engineer with 8+ years..."
    },
    {
      "type": "experience",
      "items": [
        {
          "company": "Acme Corp",
          "role": "Senior Engineer",
          "start_date": "2021-03",
          "end_date": "present",
          "bullets": ["Led migration to microservices..."]
        }
      ]
    },
    {
      "type": "education",
      "items": [
        {
          "institution": "MIT",
          "degree": "B.S. Computer Science",
          "year": 2016
        }
      ]
    },
    {
      "type": "skills",
      "items": ["Python", "FastAPI", "PostgreSQL", "Kubernetes"]
    },
    {
      "type": "projects",
      "items": [
        {
          "name": "Distributed Cache",
          "description": "...",
          "technologies": ["Go", "Redis"]
        }
      ]
    }
  ]
}
```

---

## SECTION 7: JOB DATA MODEL

### 7.1 Logical Relationships

```
User (1)
 └── Job (1:N)
       ├── external_id: VARCHAR(500) (source platform's ID)
       ├── source: JobSourceType enum
       ├── source_url: TEXT (direct link to posting)
       │
       ├── Company data (denormalized):
       │     ├── company_name, company_website, company_logo_url
       │     ├── company_size, company_industry
       │
       ├── Role data:
       │     ├── role_title, role_level, department
       │     ├── location, work_mode, employment_type
       │     ├── salary_min, salary_max, salary_currency
       │
       ├── Description (both formats):
       │     ├── description_raw: TEXT (original HTML/text)
       │     ├── description_md: TEXT (cleaned markdown)
       │
       ├── Structured lists:
       │     ├── requirements: TEXT[] (GIN indexed)
       │     ├── responsibilities: TEXT[]
       │     ├── tech_stack: TEXT[] (GIN indexed — WHERE 'Python' = ANY(tech_stack))
       │     ├── benefits: TEXT[]
       │
       ├── Status: active | expired | filled | unknown
       ├── is_duplicate: boolean
       ├── duplicate_of: FK → jobs.id (self-referential)
       │
       ├── JobMatch (1:N per resume)
       │     ├── match_score: NUMERIC(5,2)
       │     ├── match_reasons / match_gaps: JSONB
       │     ├── is_interested: tri-state boolean
       │     └── UNIQUE(user_id, job_id, master_resume_id)
       │
       ├── Application (1 per user)
       ├── ResumeVersion (1:N)
       ├── ATSEvaluation (1:N)
       └── ATSOptimizationRun (1:N)
```

### 7.2 Deduplication Strategy

**Problem:** The same job may appear on LinkedIn, the company's Greenhouse portal, and Indeed simultaneously. We must detect and suppress duplicates without losing data.

**Solution: Two-phase deduplication:**

```
Phase 1: Exact Match (at insert time)
  UNIQUE(source, external_id, user_id)
  
  If the same source reports the same external ID for the same user:
    → The new row is marked is_duplicate = TRUE
    → The existing row is the canonical record
    → The new row's duplicate_of FK points to the canonical job
    → The new row is excluded from active job lists by default

Phase 2: Fuzzy Match (background job)
  For jobs without external_id (manual entries, or sources that don't provide one):
    → Compare on (company_name_normalized, role_title_normalized, location)
    → Use trigram similarity (pg_trgm) on description_md
    → Above threshold → mark as duplicate
    → Below threshold → keep as separate job

    SELECT j1.id, j2.id
    FROM jobs j1, jobs j2
    WHERE j1.user_id = j2.user_id
      AND j1.id < j2.id
      AND similarity(j1.description_md, j2.description_md) > 0.85
      AND j1.external_id IS NULL  -- fuzzy check only for manual/no-ID jobs
```

**Rules:**
- Duplicates are **marked**, never deleted. The `is_duplicate` flag + `deleted_at` filter hide them from the UI.
- Manual entries (source='manual') always have `external_id = NULL` → always treated as unique by the UNIQUE constraint.
- The self-referential `duplicate_of` FK preserves the deduplication graph for analytics.

### 7.3 Job Sources Enum

| Source | Type | External ID Provided | Notes |
|---|---|---|---|
| LinkedIn | Scraper | Yes (URL-based) | Requires anti-bot measures |
| Lever | Scraper/API | Yes (Lever job ID) | Clean API structure |
| Greenhouse | Scraper/API | Yes (Greenhouse job ID) | Clean API structure |
| Wellfound | Scraper | Yes | Formerly AngelList |
| Naukri | Scraper | Yes | Indian market focus |
| Indeed | Scraper | Yes | Largest volume source |
| Manual | User-entered | No | Always treated as unique |
| Other | Unknown | Unknown | Catch-all |

---

## SECTION 8: ATS DATA MODEL

### 8.1 Logical Relationships

```
ATSOptimizationRun (1 per optimization session)
 ├── user_id → User
 ├── job_id → Job
 ├── master_resume_id → MasterResume
 ├── status: running | completed | failed | max_iterations_reached
 ├── iterations_completed: INTEGER
 ├── max_iterations: INTEGER (default 3, hard cap 5)
 ├── target_score: INTEGER (default 85)
 ├── final_score: NUMERIC(5,2) (best score achieved)
 ├── final_resume_version_id → ResumeVersion (the winner)
 │
 └── ATSEvaluation (1:N, one per iteration)
       ├── resume_version_id → ResumeVersion
       ├── iteration_number: INTEGER (1, 2, 3)
       ├── ats_score: NUMERIC(5,2) (overall, 0-100)
       ├── keyword_match_score: NUMERIC(5,2) (% of keywords matched)
       ├── format_score: NUMERIC(5,2) (ATS format compliance)
       ├── relevance_score: NUMERIC(5,2) (experience relevance)
       ├── matched_keywords: TEXT[] (from JD found in resume)
       ├── missing_keywords: TEXT[] (from JD NOT found in resume)
       ├── strengths: JSONB [{"category": "...", "point": "..."}]
       ├── weaknesses: JSONB
       ├── recommendations: JSONB (for next iteration)
       ├── passed_threshold: BOOLEAN
       ├── threshold_score: INTEGER (configured threshold)
       ├── raw_llm_response: TEXT (debugging)
       └── model_used: VARCHAR(255)
```

### 8.2 Iterative Optimization Storage

**The loop:**

```
ATSOptimizationRun (status=running)
  │
  ├── Iteration 1:
  │     ├── AI generates ResumeVersion v1 (tailored for job)
  │     ├── AI evaluates → creates ATSEvaluation (score=72)
  │     ├── score < target (85) AND iterations_left > 0 → CONTINUE
  │
  ├── Iteration 2:
  │     ├── AI generates ResumeVersion v2 (improved)
  │     ├── AI evaluates → creates ATSEvaluation (score=81)
  │     ├── score < target AND iterations_left > 0 → CONTINUE
  │
  ├── Iteration 3:
  │     ├── AI generates ResumeVersion v3 (further improved)
  │     ├── AI evaluates → creates ATSEvaluation (score=88)
  │     ├── score >= target → RUN COMPLETED
  │
  └── Result:
        ├── ATSOptimizationRun.status = 'completed'
        ├── ATSOptimizationRun.final_score = 88
        ├── ATSOptimizationRun.final_resume_version_id = v3
        └── ResumeVersion v3.is_approved = TRUE
```

**Data model mapping:**

| Conceptual Step | Rows Created |
|---|---|
| Start optimization | 1 × ATSOptimizationRun (status=running) |
| Generate v1 | 1 × ResumeVersion (v1) |
| Evaluate v1 | 1 × ATSEvaluation (iteration=1) |
| Generate v2 | 1 × ResumeVersion (v2) |
| Evaluate v2 | 1 × ATSEvaluation (iteration=2) |
| Generate v3 | 1 × ResumeVersion (v3) |
| Evaluate v3 | 1 × ATSEvaluation (iteration=3) |
| Complete run | 1 × ATSOptimizationRun UPDATE (status, final_score) |
| **Total per run:** | **8 rows created maximum** |

### 8.3 Immutability Guarantee

ATSEvaluation is **append-only**. No UPDATE or DELETE operations are ever performed on this table. This guarantees:
- Every evaluation is preserved for audit and analysis
- Score trends can be computed over time
- The exact state of the AI's assessment at each point in time is frozen
- If re-evaluation is needed (e.g., improved LLM model), a new row is created

### 8.4 ATS Score Structure

```
ATSScore {
  overall: Numeric(0-100)       # Primary metric
  keyword_match: Numeric(0-100)  # % of critical JD keywords present
  format: Numeric(0-100)         # ATS parseability (no tables, proper section headers)
  relevance: Numeric(0-100)      # Experience relevance to the role
}

Threshold check:
  passed = overall >= configured_threshold  # default threshold = 85
```

---

## SECTION 9: APPLICATION DATA MODEL

### 9.1 Logical Relationships

```
Application (1 per user per job)
 ├── user_id → User
 ├── job_id → Job
 ├── resume_version_id → ResumeVersion (nullable; must be set before apply)
 ├── status: ApplicationStatus enum (funnel from saved → accepted/rejected/withdrawn)
 ├── applied_at: TIMESTAMPTZ (set once on submission)
 ├── applied_via: company_portal | email | referral | linkedin_easy_apply | agent
 ├── application_url: TEXT (confirmation page URL)
 ├── referral_name: VARCHAR(255)
 ├── cover_letter: TEXT
 ├── cover_letter_s3_key: VARCHAR(500)
 ├── ats_score_at_apply: NUMERIC(5,2) (frozen snapshot)
 ├── follow_up_date: DATE
 ├── notes: TEXT
 │
 └── ApplicationEvent (1:N, append-only)
       ├── event_type: status_change | note_added | document_uploaded | follow_up_sent | interview_scheduled | offer_received | system_update | agent_action
       ├── from_status: previous status (null for first event)
       ├── to_status: new status (null for non-status events)
       ├── notes: TEXT (context)
       ├── metadata: JSONB (event-specific payload)
       ├── occurred_at: TIMESTAMPTZ (default NOW())
       └── created_by: user | system | agent
```

### 9.2 Full Application Lifecycle Storage

**State machine + event log:**

```
SAVED ──────────────→ READY ──────────────→ APPLIED ──────────────→ SCREENING ─────→ ...
  │                     │                     │                       │
  └──→ WITHDRAWN        └──→ WITHDRAWN        ├──→ REJECTED           ├──→ REJECTED
                                               └──→ (30 days no response)
                                                     → follow-up triggered

Every transition → 1 × ApplicationEvent INSERT:
  {event_type: "status_change", from_status: "applied", to_status: "screening",
   metadata: {trigger: "recruiter_outreach", details: "..."}, created_by: "user"}

Non-transition events also logged:
  {event_type: "note_added", notes: "Spoke to recruiter, seems positive", created_by: "user"}
  {event_type: "agent_action", metadata: {agent: "resume_tailor", run_id: "abc123", action: "regenerated_v2"}, created_by: "agent"}
```

**Storage rules:**
- `applications` row is UPDATEd as status changes (status is the materialized current state)
- Every status change atomically produces a corresponding `ApplicationEvent`
- `ApplicationEvent` is append-only — never updated, never deleted
- The event log is the authoritative history; the application status is a materialized optimization

### 9.3 Application Documents

Cover letters are stored in two forms:
1. **Inline TEXT** in `applications.cover_letter` for AI re-generation and quick display
2. **S3 reference** in `applications.cover_letter_s3_key` for the formatted PDF used in the actual application

This dual storage ensures:
- AI can read and regenerate cover letters without S3 access
- The actual submitted document is preserved in S3 for audit

---

## SECTION 10: INTERVIEW DATA MODEL

### 10.1 Logical Relationships

```
Application (1)
 └── Interview (1) — created when application reaches SCREENING
       ├── total_rounds: INTEGER (expected, can be updated)
       ├── current_round: INTEGER (0 = not started)
       ├── overall_status: 'in_progress' | 'completed' | 'withdrawn'
       ├── company_research: JSONB (AI-generated)
       │     ├── mission, products, tech_stack, culture
       │     ├── recent_news
       │     ├── glassdoor_rating
       │     └── typical_interview_process
       ├── interview_prep: JSONB (AI-generated)
       │     ├── key_topics
       │     ├── expected_questions + suggested_answers
       │     ├── behavioral_stories (from user's experience)
       │     └── questions_to_ask
       ├── notes: TEXT
       │
       ├── InterviewRound (1:N, ordered by round_number)
       │     ├── round_number: INTEGER (1, 2, 3...)
       │     ├── round_type: InterviewRoundType enum
       │     ├── round_label: VARCHAR (custom, e.g., "VP Engineering Chat")
       │     ├── interviewer_name + interviewer_title
       │     ├── scheduled_at + duration_minutes
       │     ├── status: scheduled | completed | cancelled | rescheduled | no_show
       │     ├── platform + meeting_link
       │     ├── topics_covered: TEXT[] (pre-planned)
       │     ├── prep_notes: TEXT (pre-round preparation)
       │     ├── actual_questions: JSONB (post-round recall)
       │     ├── feedback: TEXT (post-round notes)
       │     ├── outcome: passed | failed | pending | unknown
       │     └── completed_at: TIMESTAMPTZ
       │
       └── InterviewFeedback (1:1 per round)
             ├── feedback_source: 'self' | 'interviewer' | 'recruiter'
             ├── technical_rating: INTEGER 1-5
             ├── communication_rating: INTEGER 1-5
             ├── cultural_fit_rating: INTEGER 1-5
             ├── overall_rating: INTEGER 1-5
             ├── strengths: JSONB
             ├── areas_for_improvement: JSONB
             └── notes: TEXT
```

### 10.2 Round Tracking Strategy

| Stage | Interview State | Rounds | Feedback |
|---|---|---|---|
| Application reaches SCREENING | Interview created (current_round=0) | 0 rounds | None |
| Round 1 scheduled | InterviewRound created (status=scheduled) | 1 round pending | None |
| Round 1 completed | InterviewRound status=completed, outcome=passed | 1 round done | InterviewFeedback created |
| Round 2 scheduled | InterviewRound created (status=scheduled) | 1 done, 1 pending | 1 feedback record |
| ... | ... | ... | ... |
| All rounds complete | Interview.overall_status='completed' | N rounds done | N feedback records |

**Key rules:**
- Interview is created when Application reaches SCREENING status — not earlier (IR-31)
- One Application → at most one Interview (IR-32)
- Rounds are ordered; round N+1 cannot be created before round N is scheduled (IR-33)
- Feedback can only be created for COMPLETED rounds (IR-34)
- Company research is attached to Interview (not individual rounds) because it applies to the entire process (IR-35)

---

## SECTION 11: AI DOMAIN MODEL

### 11.1 Logical Relationships

```
AgentRun (1 per agent execution)
 ├── user_id → User (nullable for system-level runs)
 ├── agent_name: VARCHAR (e.g., 'resume_tailor', 'ats_evaluator', 'job_scraper')
 ├── agent_version: VARCHAR (e.g., 'v1.2.0')
 ├── workflow_id: VARCHAR (n8n workflow ID for cross-system tracing)
 ├── trigger_type: scheduled | manual | event | webhook | api
 ├── trigger_source: VARCHAR (e.g., 'job_id:abc123', 'cron:daily_scrape')
 ├── input_payload: JSONB
 ├── output_payload: JSONB
 ├── status: pending → running → completed | failed | cancelled
 ├── error_message + error_trace: TEXT
 ├── tokens_input + tokens_output: INTEGER
 ├── cost_usd: NUMERIC(10,6)
 ├── duration_ms: INTEGER
 ├── retries: INTEGER
 │
 ├── LLMResponse (1:N, one per LLM API call)
 │     ├── model_provider + model_name
 │     ├── system_prompt + user_prompt: TEXT (full input)
 │     ├── response_text: TEXT (raw output)
 │     ├── response_json: JSONB (parsed structured output)
 │     ├── tokens_input + tokens_output: INTEGER
 │     ├── cost_usd: NUMERIC(10,6)
 │     ├── latency_ms: INTEGER
 │     └── finish_reason: stop | length | content_filter | tool_calls
 │
 └── PromptTemplate (referenced, not owned globally)
       ├── name: VARCHAR UNIQUE
       ├── template_text: TEXT
       ├── version: INTEGER
       ├── is_active: BOOLEAN
       ├── category: PromptCategory enum
       └── variables: JSONB (placeholder definitions)
```

### 11.2 AI Execution History Tracking

**Execution flow:**

```
1. TRIGGER  →   2. AgentRun        →   3. LLM calls       →   4. Complete
                  (INSERT)               (INSERTs)              (UPDATE)
                  
status: pending   status: running   1+ LLMResponse rows    status: completed/failed
                                          ↑                    cost + tokens recorded
                                     Each call tracked
                                     independently
```

**Why two tables (AgentRun + LLMResponse):**
- One agent run may involve 1-10+ LLM calls (e.g., ATS evaluation calls LLM once per resume section)
- Tracking at the LLM call level enables:
  - Per-call cost attribution (which section evaluation is most expensive?)
  - Per-call latency analysis (which model/provider is fastest?)
  - Debugging (which specific call produced garbage output?)
- The AgentRun aggregates all LLM calls for cost/summary at the workflow level

**Prompt version tracing:**
- `PromptTemplate` is versioned (v1, v2, v3...)
- When an agent run completes, the prompt version used is recorded in the referenced PromptTemplate
- This enables A/B testing: run v1 vs v2, compare ATS scores, determine which prompt produces better results

### 11.3 Cost Tracking Model

```
Cost granularity levels:
  Level 1: Per LLM call  → llm_responses.cost_usd (NUMERIC(10,6))
  Level 2: Per agent run → agent_runs.cost_usd (SUM of children)
  Level 3: Per user      → SELECT SUM(cost_usd) FROM agent_runs WHERE user_id = ?
  Level 4: Per feature   → SELECT SUM(cost_usd) FROM agent_runs WHERE agent_name = 'ats_evaluator'

Token tracking:
  tokens_input  → prompt tokens
  tokens_output → completion tokens
  cost_usd      = (tokens_input / 1000 * input_price_per_1k) 
                 + (tokens_output / 1000 * output_price_per_1k)
```

---

## SECTION 12: RESEARCH DOMAIN MODEL

### 12.1 Current State (V1 — Embedded in Interview Domain)

In V1, research data lives as JSONB fields on the `Interview` entity. This is intentional — research is currently generated per-interview-process, and there's no need for a separate domain yet.

```
Interview.company_research (JSONB):
{
  "company": "Acme Corp",
  "mission": "Democratizing...",
  "products": ["Product A", "Product B"],
  "tech_stack": ["Python", "Go", "Kubernetes", "PostgreSQL"],
  "culture": "Remote-first, async communication...",
  "recent_news": [
    {"title": "Series B raised $50M", "date": "2025-11-01"},
    {"title": "New CTO appointed", "date": "2025-09-15"}
  ],
  "glassdoor_rating": 4.2,
  "typical_interview_process": "Recruiter screen → Technical phone → System design → Behavioral → Offer"
}

Interview.interview_prep (JSONB):
{
  "key_topics": ["Distributed systems", "System design", "Python internals"],
  "expected_questions": [
    {"question": "Design a URL shortener", "topic": "system_design"},
    {"question": "Describe a conflict at work", "topic": "behavioral"}
  ],
  "suggested_answers": [
    {"question": "Design a URL shortener", "approach": "...", "key_points": ["..."]}
  ],
  "behavioral_stories": [
    {"situation": "...", "task": "...", "action": "...", "result": "..."}
  ],
  "questions_to_ask": ["What does success look like in 6 months?", "How is the team structured?"]
}
```

### 12.2 Future State (Post-V1 — Extracted Domain)

When research data accumulates enough to warrant its own bounded context:

```
Company (new aggregate root)
 ├── name, website, logo_url, industry
 ├── scrapped metadata (glassdoor, linkedin)
 │
 ├── CompanyResearch (1:N, one per research session)
 │     ├── research_depth: basic | deep
 │     ├── content: JSONB (full research)
 │     ├── freshness_score: computed
 │     └── generated_by: agent_run_id
 │
 ├── InterviewExperience (1:N, community-sourced)
 │     ├── role, seniority
 │     ├── interview_date
 │     ├── rounds_experience: JSONB
 │     ├── offer_received: boolean
 │     └── anonymized: boolean
 │
 ├── PreparationNote (1:N, user's own prep)
 │     ├── linked to interview round type
 │     └── content: TEXT
 │
 └── MarketIntelligence (1:N, aggregated)
       ├── role_type
       ├── salary_range
       ├── difficulty_score
       └── data_freshness
```

**Extraction trigger:** When users have conducted 1000+ interviews and the research JSONB queries become slow or complex enough to warrant normalization.

---

## SECTION 13: ANALYTICS DATA MODEL

### 13.1 Logical Relationships

```
ApplicationMetrics (1 per user per period)
 ├── user_id → User
 ├── period_type: daily | weekly | monthly | quarterly
 ├── period_start + period_end: DATE
 │
 ├── Discovery Funnel:
 │     ├── total_jobs_found: INTEGER
 │     └── total_jobs_matched: INTEGER
 │
 ├── Application Funnel:
 │     ├── total_applications: INTEGER
 │     ├── applications_by_status: JSONB {"applied": 42, "screening": 8, ...}
 │     ├── callbacks_received: INTEGER (status >= screening)
 │     ├── interviews_scheduled: INTEGER
 │     ├── offers_received: INTEGER
 │     └── rejection_count: INTEGER
 │
 ├── Quality Metrics:
 │     ├── avg_ats_score: NUMERIC(5,2)
 │     └── response_rate: NUMERIC(5,2) (callbacks / applications * 100)
 │
 ├── Intelligence:
 │     ├── top_keywords: JSONB [{"keyword": "Python", "frequency": 38, "match_rate": 0.92}]
 │     └── best_performing_resume_id → MasterResume
```

### 13.2 Aggregation Strategy

**Approach:** Scheduled batch aggregation (nightly cron), not real-time computation.

```
Steps:
  1. Analytics Agent runs nightly via n8n cron
  2. For each user:
       a. Compute DAILY period (yesterday)
       b. Recompute WEEKLY period if day is Sunday
       c. Recompute MONTHLY period if day is last day of month
       d. Recompute QUARTERLY period if day is last day of quarter
  3. UPSERT into application_metrics (ON CONFLICT on (user_id, period_type, period_start) → UPDATE)
```

**Why pre-aggregation?**
- Raw queries require JOINING applications + events + interviews + resume_versions + ats_evaluations
- At 10k+ applications per user, these queries are slow for real-time dashboard loading
- Pre-aggregation reduces dashboard queries to single-table reads
- Raw data remains available for ad-hoc analysis via the analytics service

**Source queries (aggregation logic):**

```sql
-- Applications by status (for period)
SELECT status, COUNT(*) as count
FROM applications
WHERE user_id = :uid
  AND created_at BETWEEN :period_start AND :period_end
  AND deleted_at IS NULL
GROUP BY status;

-- Response rate
SELECT
  COUNT(*) FILTER (WHERE status IN ('screening','technical_round','manager_round','hr_round','offer')) as callbacks,
  COUNT(*) FILTER (WHERE status = 'applied') as applied_count
FROM applications
WHERE user_id = :uid
  AND applied_at BETWEEN :period_start AND :period_end;

-- Top keywords from ATS evaluations
SELECT unmatched_keyword as keyword, COUNT(*) as frequency
FROM ats_evaluations, unnest(missing_keywords) as unmatched_keyword
WHERE user_id = :uid
  AND created_at BETWEEN :period_start AND :period_end
GROUP BY keyword
ORDER BY frequency DESC
LIMIT 20;
```

### 13.3 Future Metrics

| Metric | Source | Method |
|---|---|---|
| Avg time-to-first-response | ApplicationEvent: applied → screening | Event timestamp diff |
| Avg time-in-stage | ApplicationEvent: from/to status | Event timestamp diff per stage |
| Resume conversion rate | Application → ResumeVersion → callbacks | Join applications + events |
| Agent cost per application | AgentRun → Application (via trigger_source) | SUM cost where agent_run.trigger_source references the application |
| Best prompt version | PromptTemplate → AgentRun → ATSEvaluation score | Join across AI + ATS domains |

---

## SECTION 14: MULTI-TENANCY DESIGN

### 14.1 Tenant Ownership Model

The system is designed for **single-tenant-per-user** architecture. Each User is a tenant:

```
User (tenant root)
 ├── Owns all job data (discovered jobs)
 ├── Owns all resume data (master + versions)
 ├── Owns all application data
 ├── Owns all agent execution data
 └── Owns all analytics data
```

**Data boundary:** `user_id` FK on every domain table.

### 14.2 Data Isolation Strategy

```
┌──────────────────────────────────────────────────────────────┐
│                        PostgreSQL Instance                    │
│                                                               │
│  User A's data:          User B's data:    Shared data:      │
│  users.id = A            users.id = B      prompt_templates   │
│  jobs.user_id = A        jobs.user_id = B  (system-level)    │
│  applications.user_id=A  applications...   audit_logs        │
│  agent_runs.user_id=A    agent_runs...     (no user_id)      │
│  ...                     ...                                  │
│                                                               │
│  Isolation mechanism: WHERE user_id = :current_user           │
└──────────────────────────────────────────────────────────────┘
```

**Isolation layers (in order of implementation):**

| Layer | Mechanism | When |
|---|---|---|
| 1. Query filtering | All queries include `WHERE user_id = :current_user` | V1 |
| 2. Row-Level Security (RLS) | PostgreSQL RLS policies on every table | V2 (SaaS launch) |
| 3. Physical separation | Separate database per customer (extreme cases) | Future enterprise |

**RLS policy template (for V2):**

```sql
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;

CREATE POLICY user_isolation_jobs ON jobs
    USING (user_id = current_setting('app.current_user_id')::UUID);
```

### 14.3 Shared Resources

The following resources are **not user-scoped** — they are shared across all tenants:

| Entity | Sharing Model | Rationale |
|---|---|---|
| PromptTemplate | All users see all active templates | Prompt library is system-managed; users don't own prompts |
| AuditLog | Shared (audit trail spans all users) | Audit is system-wide; tenant filtering happens at query time via user_id |
| ApplicationMetrics | User-scoped (one row per user per period) | Analytics data is per-user |

### 14.4 SaaS Scaling Considerations

| Concern | Strategy |
|---|---|
| User onboarding | New row in `users` + default `user_profile` + default `user_preferences` |
| Billing integration | TBD — billing will reference `users.id` |
| Feature gating | `user_preferences` or a new `subscription_tier` column on `users` |
| Rate limiting | Per-user API rate limits; agent execution quotas |
| Storage limits | Per-user job count, resume file size, S3 usage tracked via cron |

---

## SECTION 15: RAG READINESS

### 15.1 Entities Requiring Embeddings

| Entity | Embedding Target | Vector Store | Use Case |
|---|---|---|---|
| ResumeVersion | Full resume content (markdown) | Qdrant | Semantic search across resume versions; find resumes with specific experience |
| Job | Description + requirements | Qdrant | Semantic job matching; find jobs similar to known-good jobs |
| ApplicationEvent | Notes + metadata | Qdrant | Semantic search across application history; "find all applications where I mentioned Kubernetes" |
| InterviewPrep | Questions + answers | Qdrant | Semantic question bank; find relevant prep material for similar roles |
| InterviewFeedback | Notes + areas_for_improvement | Qdrant | Pattern mining across feedback; "what topics do I consistently need to improve?" |
| CompanyResearch | Research content | Qdrant | Reuse research across applications to same company |

### 15.2 Embedding Storage Pattern

```
ResumeEmbedding table (already implemented):
  ├── resume_version_id → ResumeVersion (the source entity)
  ├── embedding_model: VARCHAR (which model produced this vector)
  ├── qdrant_collection: VARCHAR (which Qdrant collection)
  ├── qdrant_point_id: UUID (the point ID in Qdrant)
  └── embedding_dims: INTEGER (vector dimensionality)

Query pattern:
  1. Embed query text → search Qdrant → get qdrant_point_ids
  2. SELECT * FROM resume_embeddings WHERE qdrant_point_id = ANY(:point_ids)
  3. JOIN resume_versions → return ranked results with full metadata
```

### 15.3 Future Embedding Tables

When RAG is fully implemented, add embedding pointer tables for other entities:

```sql
-- Future tables to add:
CREATE TABLE job_embeddings (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(id),
    embedding_model VARCHAR(255),
    qdrant_collection VARCHAR(255),
    qdrant_point_id UUID,
    embedding_dims INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE interview_prep_embeddings (
    id UUID PRIMARY KEY,
    interview_id UUID NOT NULL REFERENCES interviews(id),
    embedding_model VARCHAR(255),
    qdrant_collection VARCHAR(255),
    qdrant_point_id UUID,
    embedding_dims INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 15.4 Why Vector Search Matters

| Use Case | Current Approach | Future RAG Approach |
|---|---|---|
| Find similar jobs | `WHERE tech_stack && ARRAY['Python']` AND `role_title ILIKE '%engineer%'` | Semantic: "Find jobs similar to the one I got an offer for" |
| Find relevant resume | Filter by master_resume_id + job_id | Semantic: "Which of my past resumes best matches a Staff Data role?" |
| Interview prep | Fixed prompt on company research | Semantic: "Find interview questions from similar roles that I answered well" |
| Keyword discovery | Extract missing_keywords from ATS evaluation | Semantic: "What keywords do successful applications for this role type share?" |

---

## SECTION 16: AUDIT & VERSIONING

### 16.1 Audit Log Architecture

```
AuditLog (append-only, no UPDATE/DELETE)
 ├── user_id: who did it (nullable for system actions)
 ├── table_name: which table changed
 ├── record_id: which row (UUID PK)
 ├── operation: INSERT | UPDATE | DELETE
 ├── old_values: JSONB (before snapshot)
 ├── new_values: JSONB (after snapshot)
 ├── changed_fields: TEXT[] (which columns)
 ├── ip_address: request origin
 ├── user_agent: client identification
 └── request_id: correlation ID
```

**Capture method:** SQLAlchemy `after_flush` event listeners.

**Advantages over DB triggers:**
- Same transaction as the mutation — atomicity guaranteed
- Rich context (user_id, IP, request_id) not available at DB trigger level
- Application-aware (can skip logging for specific fields like `updated_at`)

**Tables currently audited:**
- `users`
- `master_resumes`
- `resume_versions`
- `jobs`
- `applications`

**Tables NOT audited (append-only or lookup):**
- `application_events` (already append-only; auditing would be redundant)
- `ats_evaluations` (already immutable)
- `audit_logs` (infinite loop prevention)
- `prompt_templates` (system-managed, low change frequency)
- `application_metrics` (derived data, overwritten on recompute)

### 16.2 Change History by Domain

| Domain | History Mechanism | Retention |
|---|---|---|
| User | AuditLog (INSERT/UPDATE on users + user_profiles + user_preferences) | Indefinite |
| Resume | ResumeVersion version_number + AuditLog on MasterResume edits | Indefinite |
| ATS | Append-only ATSEvaluation (never updated/deleted) | Indefinite |
| Application | ApplicationEvent append-only log + AuditLog on status changes | Indefinite |
| Interview | InterviewRound + InterviewFeedback (updatable, but history preserved via status transitions) | Indefinite |
| AI | AgentRun + LLMResponse (append-only, never deleted) | Indefinite |
| Analytics | ApplicationMetrics (upserted on recompute; old value overwritten, no per-metric audit) | Rolling — most recent period only |

### 16.3 Resume Versioning Summary

```
MasterResume (canonical)
  │  Changes tracked via AuditLog (old_values/new_values diff)
  │  User edits → AuditLog INSERT with full before/after snapshot
  │
  └── ResumeVersion.v1 (job A, first attempt)
        └── ATSEvaluation (score 72)
  └── ResumeVersion.v2 (job A, improved)
        └── ATSEvaluation (score 81)
  └── ResumeVersion.v3 (job A, final)
        └── ATSEvaluation (score 88)
        └── is_approved = TRUE
        └── Application references this version

  Audit trail: v1, v2, v3 all preserved. ats_evaluations preserve every score.
  Rollback possible: set is_approved on v1 instead of v3.
```

### 16.4 Application History Summary

```
Application (current state materialized)
  ├── status = 'screening'  (updated as application progresses)
  │
  └── ApplicationEvents:
        1. {type: "status_change", from: "saved", to: "ready"}
        2. {type: "status_change", from: "ready", to: "applied", applied_at: "..."}
        3. {type: "agent_action", metadata: {agent: "resume_tailor", run_id: "xyz"}}
        4. {type: "status_change", from: "applied", to: "screening"}
        5. {type: "note_added", notes: "Recruiter seems interested"}
        6. {type: "status_change", from: "screening", to: "technical_round"}

  Query: "How long was this application in 'applied' stage?"
    SELECT e1.occurred_at - e2.occurred_at
    FROM application_events e1, application_events e2
    WHERE e1.application_id = :app_id
      AND e1.from_status = 'applied' AND e1.to_status = 'screening'
      AND e2.application_id = :app_id
      AND e2.from_status IS NULL AND e2.to_status = 'applied';
```

---

## SECTION 17: ER DIAGRAMS

### 17.1 High-Level ER Diagram

```mermaid
erDiagram
    USER ||--o{ MASTER_RESUME : owns
    USER ||--o{ JOB : discovers
    USER ||--o{ APPLICATION : submits
    USER ||--o{ AGENT_RUN : triggers
    USER ||--o{ APPLICATION_METRICS : measured_by
    USER ||--|| USER_PROFILE : has
    USER ||--|| USER_PREFERENCES : configures

    MASTER_RESUME ||--o{ RESUME_VERSION : generates
    MASTER_RESUME ||--o{ RESUME_FILE : stored_as

    RESUME_VERSION ||--o{ ATS_EVALUATION : scored_by
    RESUME_VERSION ||--o{ RESUME_EMBEDDING : vectorized_as
    RESUME_VERSION ||--o{ APPLICATION : used_in

    JOB ||--o{ JOB_MATCH : matched_to
    JOB ||--o{ APPLICATION : applied_to
    JOB ||--o{ RESUME_VERSION : tailored_for
    JOB ||--o{ ATS_EVALUATION : evaluated_for
    JOB ||--o{ ATS_OPTIMIZATION_RUN : optimized_via

    ATS_OPTIMIZATION_RUN ||--o{ ATS_EVALUATION : produces
    ATS_OPTIMIMIZATION_RUN ||--|| RESUME_VERSION : selects

    APPLICATION ||--o{ APPLICATION_EVENT : tracks
    APPLICATION ||--|| INTERVIEW : triggers

    INTERVIEW ||--o{ INTERVIEW_ROUND : contains
    INTERVIEW_ROUND ||--|| INTERVIEW_FEEDBACK : receives

    AGENT_RUN ||--o{ LLM_RESPONSE : produces
    AGENT_RUN }o--|| PROMPT_TEMPLATE : uses
```

### 17.2 Detailed ER Diagram

```mermaid
erDiagram
    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        boolean is_active
        boolean is_verified
        boolean is_superuser
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    USER_PROFILES {
        uuid id PK
        uuid user_id FK UK
        string headline
        text bio
        string location
        string target_role
        string[] target_industries
        string[] target_locations
        int years_of_experience
        string current_company
        string current_role
        string linkedin_url
        string github_url
        string portfolio_url
        string[] skills
        datetime created_at
        datetime updated_at
    }

    USER_PREFERENCES {
        uuid id PK
        uuid user_id FK UK
        string job_alert_frequency
        int min_ats_score
        boolean auto_apply_enabled
        int max_daily_applications
        string[] preferred_job_types
        int salary_min
        int salary_max
        string[] preferred_company_sizes
        string[] blacklisted_companies
        jsonb notification_channels
        datetime created_at
        datetime updated_at
    }

    MASTER_RESUMES {
        uuid id PK
        uuid user_id FK
        string name
        boolean is_default
        text content_markdown
        jsonb content_json
        text raw_text
        string parsing_status
        uuid parsed_at
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    RESUME_FILES {
        uuid id PK
        uuid resume_id FK
        string file_type
        string s3_bucket
        string s3_key
        int file_size
        string mime_type
        boolean is_primary
        datetime created_at
    }

    RESUME_VERSIONS {
        uuid id PK
        uuid master_resume_id FK
        uuid job_id FK "nullable"
        int version_number
        string version_label
        text content_markdown
        jsonb content_json
        text tailoring_notes
        boolean is_approved
        uuid approved_at
        string s3_pdf_key
        string s3_markdown_key
        numeric ats_score "denormalized"
        datetime created_at
        datetime updated_at
        datetime deleted_at
        UK(master_resume_id, job_id, version_number)
    }

    RESUME_EMBEDDINGS {
        uuid id PK
        uuid resume_version_id FK UK
        string embedding_model
        string qdrant_collection
        uuid qdrant_point_id
        int embedding_dims
        datetime created_at
        datetime updated_at
    }

    JOBS {
        uuid id PK
        uuid user_id FK
        string external_id
        string source
        text source_url
        string company_name
        string company_website
        string company_logo_url
        string company_size
        string company_industry
        string role_title
        string role_level
        string department
        string location
        string work_mode
        string employment_type
        int salary_min
        int salary_max
        string salary_currency
        text description_raw
        text description_md
        string[] requirements
        string[] responsibilities
        string[] tech_stack "GIN indexed"
        string[] benefits
        uuid posted_at
        uuid expires_at
        string status
        boolean is_duplicate
        uuid duplicate_of FK
        uuid scraped_at
        datetime created_at
        datetime updated_at
        datetime deleted_at
        UK(source, external_id, user_id)
    }

    JOB_MATCHES {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid master_resume_id FK
        numeric match_score
        jsonb match_reasons
        jsonb match_gaps
        boolean is_reviewed
        boolean is_interested
        text user_notes
        datetime created_at
        datetime updated_at
        UK(user_id, job_id, master_resume_id)
    }

    ATS_EVALUATIONS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid resume_version_id FK
        int iteration_number
        numeric ats_score
        numeric keyword_match_score
        numeric format_score
        numeric relevance_score
        string[] matched_keywords
        string[] missing_keywords
        jsonb strengths
        jsonb weaknesses
        jsonb recommendations
        text raw_llm_response
        string model_used
        boolean passed_threshold
        int threshold_score
        datetime created_at
        datetime updated_at
    }

    ATS_OPTIMIZATION_RUNS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid master_resume_id FK
        string status
        int iterations_completed
        int max_iterations
        int target_score
        numeric final_score
        uuid final_resume_version_id FK
        uuid started_at
        uuid completed_at
        datetime created_at
        datetime updated_at
    }

    APPLICATIONS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid resume_version_id FK "nullable"
        text cover_letter
        string cover_letter_s3_key
        string status
        uuid applied_at
        string applied_via
        text application_url
        string referral_name
        numeric ats_score_at_apply "frozen snapshot"
        uuid follow_up_date
        text notes
        datetime created_at
        datetime updated_at
        datetime deleted_at
        UK(user_id, job_id)
    }

    APPLICATION_EVENTS {
        uuid id PK
        uuid application_id FK
        string event_type
        string from_status
        string to_status
        text notes
        jsonb metadata
        uuid occurred_at
        string created_by
        datetime created_at
        datetime updated_at
    }

    INTERVIEWS {
        uuid id PK
        uuid application_id FK UK
        uuid user_id FK
        int total_rounds
        int current_round
        string overall_status
        jsonb company_research
        jsonb interview_prep
        text notes
        datetime created_at
        datetime updated_at
    }

    INTERVIEW_ROUNDS {
        uuid id PK
        uuid interview_id FK
        int round_number
        string round_type
        string round_label
        string interviewer_name
        string interviewer_title
        uuid scheduled_at
        int duration_minutes
        string status
        string platform
        text meeting_link
        string[] topics_covered
        text prep_notes
        jsonb actual_questions
        text feedback
        string outcome
        uuid completed_at
        datetime created_at
        datetime updated_at
    }

    INTERVIEW_FEEDBACK {
        uuid id PK
        uuid interview_round_id FK UK
        string feedback_source
        int technical_rating
        int communication_rating
        int cultural_fit_rating
        int overall_rating
        jsonb strengths
        jsonb areas_for_improvement
        text notes
        datetime created_at
        datetime updated_at
    }

    AGENT_RUNS {
        uuid id PK
        uuid user_id FK "nullable"
        string agent_name
        string agent_version
        string workflow_id
        string trigger_type
        string trigger_source
        jsonb input_payload
        jsonb output_payload
        string status
        text error_message
        text error_trace
        int tokens_input
        int tokens_output
        numeric cost_usd
        int duration_ms
        int retries
        uuid started_at
        uuid completed_at
        datetime created_at
        datetime updated_at
    }

    LLM_RESPONSES {
        uuid id PK
        uuid agent_run_id FK "nullable"
        uuid user_id FK "nullable"
        string model_provider
        string model_name
        text system_prompt
        text user_prompt
        text response_text
        jsonb response_json
        int tokens_input
        int tokens_output
        numeric cost_usd
        int latency_ms
        string finish_reason
        datetime created_at
        datetime updated_at
    }

    PROMPT_TEMPLATES {
        uuid id PK
        string name UK
        text description
        string category
        text template_text
        jsonb variables
        string model_provider
        string model_name
        int version
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    APPLICATION_METRICS {
        uuid id PK
        uuid user_id FK
        string period_type
        date period_start
        date period_end
        int total_jobs_found
        int total_jobs_matched
        int total_applications
        jsonb applications_by_status
        numeric avg_ats_score
        int callbacks_received
        int interviews_scheduled
        int offers_received
        int rejection_count
        numeric response_rate
        jsonb top_keywords
        uuid best_performing_resume_id FK
        datetime created_at
        UK(user_id, period_type, period_start)
    }

    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK "nullable"
        string table_name
        uuid record_id
        string operation
        jsonb old_values
        jsonb new_values
        string[] changed_fields
        string ip_address
        text user_agent
        string request_id
        datetime created_at
    }
```

### 17.3 Resume Domain ER Diagram

```mermaid
erDiagram
    USERS ||--o{ MASTER_RESUMES : owns
    MASTER_RESUMES ||--o{ RESUME_FILES : stored_as
    MASTER_RESUMES ||--o{ RESUME_VERSIONS : generates
    MASTER_RESUMES ||--o{ ATS_OPTIMIZATION_RUNS : used_in

    RESUME_VERSIONS ||--o{ RESUME_EMBEDDINGS : vectorized_as
    RESUME_VERSIONS ||--o{ ATS_EVALUATIONS : scored_by
    RESUME_VERSIONS ||--o{ APPLICATIONS : submitted_as

    JOBS ||--o{ RESUME_VERSIONS : tailored_for
    JOBS ||--o{ ATS_EVALUATIONS : evaluated_against

    ATS_OPTIMIZATION_RUNS ||--o{ ATS_EVALUATIONS : produces
    ATS_OPTIMIZATION_RUNS ||--|| RESUME_VERSIONS : selects_final

    USERS {
        uuid id PK
    }

    MASTER_RESUMES {
        uuid id PK
        uuid user_id FK
        string name
        boolean is_default
        text content_markdown
        jsonb content_json
        text raw_text
        string parsing_status
    }

    RESUME_FILES {
        uuid id PK
        uuid resume_id FK
        string file_type
        string s3_bucket
        string s3_key
        boolean is_primary
    }

    RESUME_VERSIONS {
        uuid id PK
        uuid master_resume_id FK
        uuid job_id FK "nullable"
        int version_number "per(master,job)"
        text content_markdown
        jsonb content_json
        boolean is_approved
        numeric ats_score "denormalized"
        UK(master_resume_id, job_id, version_number)
    }

    RESUME_EMBEDDINGS {
        uuid id PK
        uuid resume_version_id FK
        string qdrant_collection
        uuid qdrant_point_id
    }

    ATS_EVALUATIONS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid resume_version_id FK
        int iteration_number
        numeric ats_score
    }

    ATS_OPTIMIZATION_RUNS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid master_resume_id FK
        string status
        int iterations_completed
        int max_iterations
        numeric final_score
        uuid final_resume_version_id FK
    }

    JOBS {
        uuid id PK
        uuid user_id FK
        string company_name
        string role_title
        text description_md
    }

    APPLICATIONS {
        uuid id PK
        uuid resume_version_id FK
        uuid job_id FK
        string status
    }
```

### 17.4 Application Domain ER Diagram

```mermaid
erDiagram
    USERS ||--o{ APPLICATIONS : submits
    JOBS ||--o{ APPLICATIONS : applied_to
    RESUME_VERSIONS ||--o{ APPLICATIONS : submitted_with

    APPLICATIONS ||--o{ APPLICATION_EVENTS : tracks
    APPLICATIONS ||--|| INTERVIEWS : generates

    INTERVIEWS ||--o{ INTERVIEW_ROUNDS : contains
    INTERVIEW_ROUNDS ||--|| INTERVIEW_FEEDBACK : receives

    USERS {
        uuid id PK
    }

    JOBS {
        uuid id PK
        string company_name
        string role_title
        string status
    }

    RESUME_VERSIONS {
        uuid id PK
        int version_number
        numeric ats_score
        boolean is_approved
    }

    APPLICATIONS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        uuid resume_version_id FK "nullable"
        string status "current state"
        uuid applied_at "set once"
        string applied_via
        text cover_letter
        numeric ats_score_at_apply "frozen"
        text notes
        datetime deleted_at
        UK(user_id, job_id)
    }

    APPLICATION_EVENTS {
        uuid id PK
        uuid application_id FK
        string event_type
        string from_status
        string to_status
        text notes
        jsonb metadata
        string created_by
        uuid occurred_at
    }

    INTERVIEWS {
        uuid id PK
        uuid application_id FK UK
        uuid user_id FK
        int current_round
        jsonb company_research
        jsonb interview_prep
    }

    INTERVIEW_ROUNDS {
        uuid id PK
        uuid interview_id FK
        int round_number
        string round_type
        string status
        string outcome
    }

    INTERVIEW_FEEDBACK {
        uuid id PK
        uuid interview_round_id FK UK
        string feedback_source
        int overall_rating
        jsonb strengths
        jsonb areas_for_improvement
    }
```

### 17.5 AI Domain ER Diagram

```mermaid
erDiagram
    USERS ||--o{ AGENT_RUNS : triggers

    AGENT_RUNS ||--o{ LLM_RESPONSES : produces
    AGENT_RUNS }o--|| PROMPT_TEMPLATES : uses

    USERS {
        uuid id PK
    }

    AGENT_RUNS {
        uuid id PK
        uuid user_id FK "nullable"
        string agent_name
        string agent_version
        string workflow_id
        string trigger_type
        string trigger_source
        jsonb input_payload
        jsonb output_payload
        string status "pending|running|completed|failed|cancelled"
        text error_message
        text error_trace
        int tokens_input
        int tokens_output
        numeric cost_usd
        int duration_ms
        int retries
        uuid started_at
        uuid completed_at
    }

    LLM_RESPONSES {
        uuid id PK
        uuid agent_run_id FK
        uuid user_id FK "nullable"
        string model_provider
        string model_name
        text system_prompt
        text user_prompt
        text response_text
        jsonb response_json
        int tokens_input
        int tokens_output
        numeric cost_usd
        int latency_ms
        string finish_reason
    }

    PROMPT_TEMPLATES {
        uuid id PK
        string name UK
        text description
        string category
        text template_text
        jsonb variables
        int version
        boolean is_active
    }
```

---

## SECTION 18: SCALABILITY REVIEW

### 18.1 Volume Projections

| Entity | Current Estimate | 12-Month Projection | 36-Month Projection |
|---|---|---|---|
| Users | 1 (V1) | 1,000 | 100,000 |
| Jobs | 10,000 | 1,000,000 | 10,000,000 |
| MasterResumes | 2 | 2,000 | 200,000 |
| ResumeVersions | 100 | 50,000 | 5,000,000 |
| ATSEvaluations | 300 | 150,000 | 50,000,000 |
| Applications | 100 | 50,000 | 5,000,000 |
| ApplicationEvents | 1,000 | 500,000 | 50,000,000 |
| Interviews | 20 | 10,000 | 1,000,000 |
| InterviewRounds | 60 | 30,000 | 3,000,000 |
| AgentRuns | 500 | 500,000 | 100,000,000 |
| LLMResponses | 2,000 | 2,000,000 | 500,000,000 |
| AuditLogs | 2,000 | 2,000,000 | 500,000,000 |
| ApplicationMetrics | 50 | 100,000 | 50,000,000 |

### 18.2 Bottleneck Analysis

| Bottleneck | Risk Level | Primary Tables | Mitigation |
|---|---|---|---|
| **Write throughput** | HIGH | llm_responses, agent_runs, audit_logs | Partition by time; batch inserts |
| **Job table size** | HIGH | jobs (10M rows) | Partition by source or created_at; archive old records |
| **ATS evaluation queries** | MEDIUM | ats_evaluations, resume_versions | Index on (user_id, job_id, created_at DESC); materialized view for dashboard |
| **Application event queries** | MEDIUM | application_events, applications | Index on (application_id, occurred_at) for time-in-stage queries |
| **Full-text search** | MEDIUM | jobs (description_md) | GIN trigram index sufficient for 10M; dedicated search service at 100M+ |
| **Dashboard loading** | MEDIUM | Cross-domain JOINs | ApplicationMetrics pre-aggregation eliminates need for real-time JOINs |
| **Vector search** | LOW | Qdrant (external) | Horizontally scalable; handle at the Qdrant layer, not PostgreSQL |
| **Cost aggregation** | LOW | llm_responses | Pre-aggregate cost by user/period in ApplicationMetrics |

### 18.3 Partitioning Strategy

**Tables to partition by time:**

| Table | Partition Key | Partition Type | Retention |
|---|---|---|---|
| `llm_responses` | `created_at` | Monthly range | 24 months online, then archive |
| `agent_runs` | `created_at` | Monthly range | 24 months online, then archive |
| `audit_logs` | `created_at` | Monthly range | Indefinite (legal/compliance — archive after 12 months) |
| `application_events` | `occurred_at` | Monthly range | Indefinite (application lifecycle — keep online during active application) |
| `application_metrics` | `period_start` | Monthly range | Indefinite (aggregated data is small) |

**Tables to partition by business key:**

| Table | Partition Key | Reason |
|---|---|---|
| `jobs` | `user_id` hash (16 partitions) | Distribute write load across partitions; each user's jobs in one partition |
| `ats_evaluations` | `user_id` hash (16 partitions) | Most queries are per-user; hash partitioning enables partition pruning |

**Partitioning template (LLM Responses):**

```sql
CREATE TABLE llm_responses (
    id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- ... other columns ...
) PARTITION BY RANGE (created_at);

CREATE TABLE llm_responses_2026_01 PARTITION OF llm_responses
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');

CREATE TABLE llm_responses_2026_02 PARTITION OF llm_responses
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
```

### 18.4 Archival Strategy

| Data | Archival Trigger | Archive Destination | Recovery |
|---|---|---|---|
| Inactive jobs (no application for 6+ months) | Monthly cron | `jobs_archive` table (same schema) | Manual restore — job posting is stale anyway |
| Old LLM responses (>12 months) | Monthly cron | Cold storage (S3 as Parquet) | Queries to archived data via Athena/Trino |
| Old agent runs (>12 months) | Monthly cron | Cold storage (S3 as Parquet) | Queries to archived data via Athena/Trino |
| Old audit logs (>12 months) | Monthly cron | Cold storage (S3 as Parquet) | Compliance queries via Athena/Trino |
| Closed applications (>6 months past terminal state) | Monthly cron | `applications_archive` table (same schema) | Straightforward — restore from archive table |

**Archival does not mean deletion.**
- Archived jobs: `deleted_at = NOW()`, moved to `jobs_archive`
- Archived applications: `deleted_at = NOW()`, moved to `applications_archive`
- All associated events, evaluations, and versions remain accessible via archive tables

### 18.5 Indexing Recommendations

**Critical indexes (must exist for production):**

| Table | Index | Type | Justification |
|---|---|---|---|
| applications | (user_id, status) WHERE deleted_at IS NULL | B-tree partial | Dashboard: "show my active applications" |
| applications | (user_id, applied_at DESC) WHERE deleted_at IS NULL | B-tree partial | Dashboard: "show recent applications" |
| application_events | (application_id, occurred_at) | B-tree | Time-in-stage queries |
| jobs | (user_id, status) WHERE deleted_at IS NULL | B-tree partial | Job list queries |
| jobs | (user_id, is_duplicate) WHERE deleted_at IS NULL | B-tree partial | Active (non-duplicate) job queries |
| jobs | (source, external_id, user_id) | B-tree unique | Deduplication on insert |
| jobs | tech_stack | GIN | Array containment queries |
| jobs | description_md | GIN trigram | Full-text search |
| ats_evaluations | (user_id, job_id, created_at DESC) | B-tree | "All evaluations for this job" |
| ats_evaluations | (resume_version_id) | B-tree | "All evaluations of this version" |
| resume_versions | (master_resume_id, job_id, version_number) | B-tree unique | Version scoping |
| resume_versions | ats_score DESC | B-tree | "Best performing resumes" |
| agent_runs | (user_id, created_at DESC) | B-tree | Agent execution history |
| agent_runs | (agent_name, status) | B-tree | Agent monitoring dashboard |
| llm_responses | (agent_run_id) | B-tree | "All LLM calls for this run" |
| llm_responses | (user_id, created_at DESC) | B-tree | Per-user cost queries |
| audit_logs | (table_name, record_id) | B-tree | "Full history of this record" |
| audit_logs | (user_id, created_at DESC) | B-tree | "What did this user do?" |
| application_metrics | (user_id, period_type, period_start) | B-tree unique | Metrics lookup |

**Estimated index storage at scale (100M+ rows):**
- Each B-tree index: ~30% of table size
- GIN index on TEXT[]: ~10% of total array data
- GIN trigram on TEXT: ~50% of column size
- At 100M jobs × 1KB each = ~100GB table; indexes ~50GB
- At 500M llm_responses × 500B each = ~250GB table; indexes ~75GB
- **Total index storage: ~200GB for all indexes at peak scale**

### 18.6 Connection Pooling

| Environment | Pool Size | Notes |
|---|---|---|
| Development | 10 | Single developer |
| Production (single-user V1) | 20 | FastAPI + n8n sharing the pool |
| Production (SaaS, 1000 users) | 50-100 | Behind PgBouncer for connection pooling |
| Production (SaaS, 100k users) | 200 | PgBouncer + read replicas for analytics |

**PgBouncer configuration:** Transaction-level pooling is appropriate. Session-level pooling only needed if using `LISTEN/NOTIFY` or advisory locks.

### 18.7 Read Replica Strategy

| Query Type | Target | Rationale |
|---|---|---|
| User-facing dashboard reads | Read replica | Offload from primary; can tolerate seconds-old data |
| Job scraping writes | Primary | Must be immediately consistent for deduplication |
| AI agent writes | Primary | Must be immediately consistent for optimization loop |
| Analytics aggregation | Read replica | Heavy queries; full table scans acceptable on replica |
| Audit log writes | Primary | Same transaction as the mutation |
| Vector search | Qdrant (external) | Completely offloaded from PostgreSQL |

---

## APPENDIX A: ENTITY COUNT SUMMARY

| Domain | Entity Count | Table Names |
|---|---|---|
| Identity | 3 | users, user_profiles, user_preferences |
| Resume | 4 | master_resumes, resume_files, resume_versions, resume_embeddings |
| Jobs | 2 | jobs, job_matches |
| ATS | 2 | ats_evaluations, ats_optimization_runs |
| Applications | 2 | applications, application_events |
| Interviews | 3 | interviews, interview_rounds, interview_feedback |
| AI | 3 | agent_runs, llm_responses, prompt_templates |
| Analytics | 1 | application_metrics |
| Shared | 1 | audit_logs |
| **TOTAL** | **21** | |

## APPENDIX B: KEY DESIGN DECISIONS REGISTER

| Decision | Rationale | Alternatives Considered | Status |
|---|---|---|---|
| UUID primary keys | Distributed generation, security, merge-friendly | Integer SERIAL | Adopted |
| App-layer UUID generation | Avoid DB round-trip for PK; enable client-side FK assignment | DB gen_random_uuid() | Adopted |
| Soft deletes with AuditMixin | Compliance, data recovery, analytics | Physical deletion | Adopted |
| JSONB for polymorphic data | Schema flexibility for AI-generated content | EAV pattern, separate tables | Adopted |
| TEXT[] instead of junction tables | Simpler queries for small arrays; revisit at scale | skill_user junction table | Adopted (V1) |
| Denormalized ats_score on ResumeVersion | Dashboard performance; JOIN avoidance | Always JOIN to ATSEvaluation | Adopted |
| Company data on Job (not separate Companies table) | Scraped data quality doesn't warrant normalization | Normalized companies table | Adopted (V1) |
| Pre-aggregated metrics | Dashboard performance; avoids per-query aggregation | Real-time aggregation | Adopted |
| AgentRun before LLMResponse | Record exists before execution begins (IR-36) | Create on completion | Adopted |
| Append-only ATSEvaluation | Immutable audit trail for all evaluations | In-place update | Adopted |
| Append-only ApplicationEvent | Authoritative application history | In-place status updates only | Adopted |
| Partitioning at scale | Query performance on time-series tables | Single large tables | Future |
| RLS for multi-tenancy | Defense in depth for data isolation | Application-layer filtering only | Future |

---

*End of ERD & Data Modeling Document*
