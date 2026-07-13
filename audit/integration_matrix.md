Integration Matrix (Phase 0)
===========================

Matrix columns: Frontend Component → API Endpoint → Service → Agent → Database

- Dashboard UI → GET /api/v1/analytics/dashboard → PerformanceInsightService → AnalyticsAgent (optional) → agent_metrics, application_metrics tables

- Resumes list page → GET /api/v1/resumes → MasterResumeService → N/A → master_resumes, resume_files

- Resume upload component → POST /api/v1/resumes/upload → ResumeUploadService → N/A → master_resumes, resume_files, resume_versions

- Resume tailor button (job page) → POST /api/v1/jobs/{job_id}/tailor → ResumeTailorOrchestratorService → ResumeTailorAgent → resume_versions, agent_runs, llm_responses

- Job match UI → POST /api/v1/jobs/{job_id}/match → JobMatchOrchestratorService → JobMatcherAgent → job_matches, agent_runs, llm_responses

- Cover letter generator → POST /api/v1/cover-letters/generate → CoverLetterService → CoverLetterAgent → cover_letters table, s3 keys

- ATS evaluate (manual) → POST /api/v1/ats/evaluate-ai → ATSOrchestratorService → ATSEvaluatorAgent → ats_evaluations, agent_runs, llm_responses

- Applications UI → /api/v1/applications endpoints → ApplicationService → N/A → applications, application_events

Missing / Broken Connections
---------------------------
- Frontend expects authenticated user context for many endpoints. Backend handlers often create uuid.uuid4() for user_id which breaks ownership mapping.
- AI provider health checks missing — frontend may call AI endpoints while provider is down and receive generic errors.
- Qdrant embedding search flow missing (Phase 2). Any frontend features relying on embedding search are non-functional.

Unused Endpoints
----------------
- create_agent_run (POST /api/v1/ai/agent-runs) appears to be for internal/testing and is not used by frontend.

Recommendation
--------------
 - Reconcile authentication and user id propagation across matrix rows.
 - Add provider health and feature flags for embedding-backed features.
