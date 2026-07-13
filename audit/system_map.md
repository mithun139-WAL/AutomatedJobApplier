System Map — Phase 0
====================

High-level Components
---------------------
- Frontend: Next.js + React + Tailwind (frontend/) — UI pages call backend API /api/v1/*
- Backend: FastAPI (backend/app) — domain routers under app/domains, services under app/services, AI under app/ai, DB models under app/domains/*/models.py
- Database: PostgreSQL via SQLAlchemy, migrations via Alembic (backend/alembic)
- Storage: MinIO/S3 via aioboto3 (app/services/storage/s3.py)
- AI Provider: Ollama via HTTP adapter (app/ai/providers/ollama.py). ProviderFactory centralizes provider selection.
- Vector DB (Phase 2): Qdrant referenced but not active; ResumeEmbedding stores pointers to Qdrant points.

AI Architecture
---------------
- AgentRegistry registers agent classes (resume_tailor, ats_evaluator, job_matcher, job_scraper, cover_letter, interview_researcher, interview_prep, analytics)
- BaseAgent wraps AgentService and LLMService and calls AIExecutionPipeline
- AIExecutionPipeline: prompt rendering → create AgentRun → provider.generate / generate_structured → record LLMResponse → complete/fail AgentRun

Backend Architecture
--------------------
- Routers grouped by domain under app/domains/*/router.py
- Services implement business logic and use UnitOfWork for repository access. ServiceResult used for standardized return values.
- UnitOfWork pattern centralizes repository instances (app/core/uow.py)

Frontend Architecture
---------------------
- Next.js app uses pages and components in frontend/src. Auth via cookies or token; useAuth hook is present. API client at frontend/src/lib/api.ts

Database Architecture
---------------------
- Normalized domain tables with audit/append-only patterns for events/logs. Key tables: users, master_resumes, resume_versions, jobs, job_matches, applications, agent_runs, llm_responses, ats_evaluations.

Dependency Diagram (textual)
---------------------------
Frontend → FastAPI routers (/api/v1/*) → Services → UnitOfWork → Repositories → Database
AI Flows: Router (/ai) → AgentRegistry → Agent (BaseAgent) → AIExecutionPipeline → Provider (Ollama) → AgentService/LLMService persist AgentRun/LLMResponse → Services persist domain objects

Risk Areas
----------
1. Authentication / user propagation inconsistency — many handlers use uuid.uuid4() causing ownership/tenant issues.
2. External dependencies: Ollama, MinIO, Qdrant are external; health checks and graceful degradation need improvement.
3. Structured output parsing is brittle; risks invalid domain objects stored from malformed AI output.
4. Cost accounting is not implemented; LLMResponse.cost_usd is left at 0.0.

Technical Debt
--------------
- Missing provider abstractions for cost and structured output normalization
- Incomplete Qdrant integration
- Tests for agent classes are missing or rely on integration mocks

Priority Fixes
--------------
High:
 - Fix user propagation (replace uuid.uuid4() with CurrentUser or require auth).
 - Add provider health checks and readiness gating.
 - Add JSON Schema validation step after provider response and before persisting domain objects.

Medium:
 - Populate LLM cost fields and aggregate metrics for billing.
 - Add retry/backoff for provider calls.

Low:
 - Qdrant integration (Phase 2) and embedding-driven search.
