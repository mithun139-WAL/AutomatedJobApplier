Backend Phase 0 Stabilization Audit
=================

Summary
-------
This document lists every backend API endpoint discovered, its purpose, dependencies, status (Working / Partially Working / Broken), issues found, and recommended fixes. All claims are traced to code references.

Method
------
Inspected router files under backend/app/domains and app/main.py to identify endpoints. Reviewed service calls, unit-of-work usage, dependency injection, and error handling patterns.

Endpoints
---------

- /api/v1/health (GET)
  - Purpose: Basic health check
  - Dependencies: app.config.settings, app.core.redis (optional)
  - Status: Working
  - Issues Found: None. Uses redis ping if available; returns status. Evidence: app/main.py:150-160
  - Recommended Fix: None

- /api/v1/ready (GET)
  - Purpose: Readiness - verifies DB connectivity
  - Dependencies: app.database.async_engine
  - Status: Working (subject to DB availability)
  - Issues Found: Returns exception string on DB errors (may leak internals).
  - Recommended Fix: Return sanitized error; log detail instead. Evidence: app/main.py:162-171

- /api/v1/auth/* (identity)
  - Purpose: User signup/login/refresh/logout/profile management
  - Dependencies: UnitOfWork, get_db, cookie helpers, JWT helpers
  - Status: Partially Working
  - Issues Found:
    - Many endpoints create uuid.uuid4() for user_id where auth should provide user (e.g., agent runs, job creation). This indicates test/dummy behavior in handlers (e.g., jobs.create_job uses random user) — potential multi-tenant/auth mismatch.
    - Evidence: app/domains/jobs/router.py:35-38 (user_id = uuid.uuid4()) and many services use uuid.uuid4() in place of authenticated user (app/domains/applications/router.py etc.).
  - Recommended Fix: Ensure endpoints require authentication (Depends(get_current_user)) or explicitly document public behavior; replace uuid.uuid4() with current_user.id where appropriate.

- /api/v1/resumes/*
  - Purpose: Resume upload, management, versions
  - Dependencies: CurrentUser, UnitOfWork, S3 service (MinIO), Resume services
  - Status: Partially Working
  - Issues Found:
    - Upload endpoint requires CurrentUser but many services still expect uuid.uuid4() elsewhere; overall flow seems implemented. S3/MinIO use present and implemented via aioboto3. Qdrant embedding is deferred to Phase 2 (no live Qdrant integration) — code contains placeholders.
    - Evidence: app/domains/resume/router.py (upload_resume), app/services/resume/upload.py (MinIO calls), app/services/resume/embedding_pipeline.py (Phase 2 comment).
  - Recommended Fix: Validate S3 credentials in startup; document that Qdrant is not active in Phase 0 and ensure graceful degradation.

- /api/v1/jobs/*
  - Purpose: Job CRUD, import, match, tailor, save/reject flows
  - Dependencies: UnitOfWork, Job services, JobImportService, JobMatchOrchestratorService
  - Status: Partially Working
  - Issues Found:
    - Several endpoints create uuid.uuid4() user IDs rather than using authenticated user. This will cause data to be created under ephemeral users in real use.
    - match_job_with_ai and tailor_resume_for_job orchestrate AI flows but pass uuid.uuid4() as user_id (jobs.router:120-156). AI agent orchestration will create AgentRun with that random user, causing ownership mismatch.
  - Recommended Fix: Require authentication or propagate current_user consistently. Add explicit ownership checks for created resources.

- /api/v1/ats/*
  - Purpose: Create ATSEvaluation records, start optimization runs, run AI evaluation
  - Dependencies: ATSEvaluationService, ATSOrchestratorService, OptimizationLoopService
  - Status: Partially Working
  - Issues Found:
    - evaluate_with_ai accepts user_id optional; default uses uuid.uuid4() inside service (ats.router:64). This can be okay for system runs but must be explicit.
  - Recommended Fix: Clarify API contract: require authenticated user or add admin/system token paths.

- /api/v1/ai/* (Agent endpoints)
  - Purpose: Create/list agent runs; execute agents (resume-tailor, ats-evaluate, job-match, cover-letter, company-research, interview-prep, job-scrape, analytics)
  - Dependencies: AgentRegistry, AgentService, LLMService, DBSession, ProviderFactory (Ollama), AIExecutionPipeline
  - Status: Partially Working
  - Issues Found:
    - Execution uses AgentRegistry to instantiate agents. Registry registers agents in app/ai/agents/registry.py. Agents rely on AI provider Ollama; if Ollama not reachable, generate() handles errors and pipeline records failed runs.
    - create_agent_run uses uuid.uuid4() as user_id (ai.router:77-81) — no authenticated user used.
    - list_agent_runs uses Depends(get_current_user) but DBSession may be None — function signature passes db: DBSession = None which will be a dependency; but list_agent_runs sets current_user via dependency; mixed optional usage may lead to confusion.
    - _execute_agent uses AgentRegistry.get which returns agent or raises 404; pipeline handles errors and records LLMResponse with cost 0.0 (placeholder). Cost accounting is incomplete.
  - Recommended Fix:
    - Ensure authentication is consistently required for agent execution endpoints or explicitly accept user_id and document rationale.
    - Implement provider health checks at startup and return clear diagnostics.

- /api/v1/cover-letters/*
  - Purpose: Generate/create/manage cover letters
  - Dependencies: CoverLetterService, UnitOfWork
  - Status: Partially Working
  - Issues Found: Uses uuid.uuid4() for user_id in many service calls (cover_letter.router:28-36). Should use authenticated user.
  - Recommended Fix: Require authentication or accept explicit user param consistently.

- /api/v1/applications/*
  - Purpose: Application lifecycle
  - Dependencies: ApplicationService
  - Status: Partially Working
  - Issues Found: Uses uuid.uuid4() for user_id in create_application etc. (applications.router:35-39). Many endpoints accept DBSession optional (db: DBSession = None) — dependencies are present but optional default signatures may confuse FastAPI dependency injection.
  - Recommended Fix: Use explicit dependency injection for DBSession and require CurrentUser where appropriate.

- /api/v1/interviews/*
  - Purpose: Interview scheduling and management
  - Dependencies: InterviewService
  - Status: Working (basic CRUD)
  - Issues Found: No major issues; appears consistent. Evidence: app/domains/interviews/router.py
  - Recommended Fix: Add authentication enforcement as needed.

- /api/v1/observability/*
  - Purpose: Dashboard, agent runs, jobs queue
  - Dependencies: ObservabilityService, optional job queue
  - Status: Partially Working
  - Issues Found: get_background_jobs imports job_queue dynamically and may raise exceptions; endpoints generally handle service failures by returning HTTP 500 with exception text which can leak internals.
  - Recommended Fix: Sanitize error messages and add health checks for optional dependencies.


Cross-cutting Observations
-------------------------

- Dependency Injection
  - DB session is exposed as DBSession = Annotated[AsyncSession, Depends(get_db)] in app/shared/dependencies.py — this is used across routers. Many handlers declare db: DBSession = None which still triggers dependency injection (FastAPI resolves). However the inconsistent defaulting to None makes intent unclear.

- Service Layer and Repositories
  - The codebase uses UnitOfWork pattern and services (AbstractService, ServiceResult). Services return ServiceResult and routers unwrap them; error handling is consistent (HTTPException on failure). Evidence: app/services/base/service.py and many routers.

- Error Handling
  - Services return structured errors via ServiceResult.fail and routers translate to HTTPException. However some endpoints return raw exception strings in readiness check and other places — potential information leak.

- Logging
  - Structlog is configured and used in app/main lifespan. Agent/AI pipeline logs are recorded via AgentRun and LLMResponse models. No missing logging was detected, though levels vary.


Conclusions
-----------

Overall the backend codebase is comprehensive and implements the required endpoints and domain models. Primary stabilization issues are around authentication/user propagation (use of uuid.uuid4() in many router handlers), inconsistent dependency defaulting, and incomplete third-party integration assumptions (Ollama provider, MinIO, Qdrant deferred). Error messages occasionally leak internals.

Next Steps (prioritized)
------------------------
1. Replace ephemeral uuid.uuid4() user IDs in routers with proper CurrentUser dependency or document that endpoints are intentionally system-scoped. Search for "uuid.uuid4()" occurrences in routers and address.
2. Sanitize readiness/health endpoint error responses; log details instead of returning exception strings.
3. Add provider health checks at startup and return useful readiness state for AI provider and S3.
4. Standardize DBSession dependency signatures (remove = None defaults unless intentional).

Appendix: Evidence Locations
---------------------------
- Router registration: app/main.py:133-148
- Auth dependency: app/core/auth.py
- AI pipeline: app/ai/executors/pipeline.py
- Providers: app/ai/providers/factory.py, app/ai/providers/ollama.py
- S3 storage: app/services/storage/s3.py
