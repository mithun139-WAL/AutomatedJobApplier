Database Phase 0 Stabilization Audit
===================================

Scope
-----
Reviewed SQLAlchemy models, relationships, and alembic migrations to verify persistence for core entities: AgentRun, LLMResponse, Resume, ResumeVersion, ATSEvaluation, Job, JobMatch, Application.

Findings
--------

- AgentRun (app/domains/ai/models.py)
  - Table: agent_runs
  - Relationships: user (FK users.id), agent_ref (Agent.name join), llm_responses, execution_logs, evaluation_results
  - Used By: AI pipeline (creates run), AgentService
  - Status: Present and well-modeled. Indexes: user_id, agent_name, status. Migrations include ai_core tables (alembic/versions/0010_ai_core_tables.py and 0011_ai_detail_tables.py)
  - Missing Integrations: None

- LLMResponse (app/domains/ai/models.py)
  - Table: llm_responses
  - Relationships: agent_run (FK agent_runs.id), user
  - Used By: LLMService.record_response (pipeline persists responses)
  - Status: Present. Fields include system_prompt, user_prompt, response_text, response_json, tokens, cost_usd placeholder
  - Missing Integrations: cost_usd population from provider; migrations include this table

- Resume (MasterResume, ResumeFile, ResumeVersion) (app/domains/resume/models.py)
  - Tables: master_resumes, resume_files, resume_versions, plus sections, experience, education, projects, skills, embeddings
  - Relationships: master_resume -> files, versions; resume_version -> master_resume, job, ats_evaluations, applications, embeddings
  - Used By: ResumeUploadService, ResumeTailorOrchestratorService, Embedding services
  - Status: Present and comprehensive. Embedding points reference Qdrant but Qdrant integration deferred (comment in embedding pipeline).
  - Missing Integrations: Qdrant live storage (Phase 2). Embedding dims and qdrant_point_id may be left null in Phase 0.

- ATSEvaluation (app/domains/ats/models.py)
  - Table: ats_evaluations and related ats_iterations, improvement_suggestions, keyword_analysis
  - Relationships: user, job, resume_version, iterations
  - Used By: ATSOrchestratorService, OptimizationLoopService
  - Status: Present. Good normalization for iterations and suggestions.
  - Missing Integrations: None

- Job (app/domains/jobs/models.py)
  - Table: jobs, job_matches, companies, saved_jobs, rejected_jobs
  - Relationships: job -> user, matches, resume_versions, applications
  - Used By: JobImportService, JobMatchService, JobMatchOrchestratorService
  - Status: Present. Indexing considerations noted in comments. Migrations exist (alembic/versions/0002_jobs_core_tables.py)
  - Missing Integrations: None

- JobMatch (app/domains/jobs/models.py)
  - Table: job_matches
  - Relationships: user, job, master_resume
  - Used By: Job matching services and APIs
  - Status: Present

- Application (app/domains/applications/models.py)
  - Table: applications, application_events, application_status_history, application_documents
  - Relationships: user, job, resume_version, interview, events
  - Used By: ApplicationService
  - Status: Present and normalized; application_events and status_history are append-only audit logs.

Migration Review
----------------
- Alembic migration files present under backend/alembic/versions include core tables for resumes, jobs, AI domain, ATS, interviews, applications, analytics. Example files: 0001_core_tables.py, 0003_resume_core_tables.py, 0010_ai_core_tables.py, 0014_analytics_tables.py.
  - Status: Complete for Phase 0 model set.
  - Issues Found: None in migrations themselves. Ensure alembic env imports models (alembic/env.py references model imports).

Data Integrity Observations
-------------------------
- Many relationships use ondelete="SET NULL" or CASCADE appropriately. Unique constraints exist where needed (e.g., uq_job_source_ext_user, uq_resume_version_per_job, uq_application_user_job).
- Some nullable foreign keys (agent_run.user_id nullable) allow system-level runs.

Missing Integrations
--------------------
1. Qdrant vector DB: ResumeEmbedding table expects qdrant_point_id but actual embedding storage is Phase 2. Ensure queries that expect embeddings check for qdrant presence.
2. Provider cost data: LLMResponse.cost_usd currently not populated by pipeline (set to 0.0). Migrations define columns but application must populate.

Recommendations
---------------
1. Add DB-level health checks in readiness endpoint to verify expected tables exist and migrations applied (alembic/checks/verify_schema.py exists — consider invoking it in CI).
2. Document null semantics for qdrant_point_id and ensure functions gracefully handle missing vectors.
3. Populate LLMResponse.cost_usd when provider returns cost information.

Evidence Locations
------------------
- Models: app/domains/*.models.py (resume, ai, ats, jobs, applications)
- Alembic: backend/alembic/versions/*.py
- Embedding pipeline note: app/services/resume/embedding_pipeline.py (Phase 2 comment)
