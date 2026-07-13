End-To-End Flow Phase 0 Audit
=============================

For each flow we produce a simple sequence description and mark status (Working / Broken / Missing Step). Diagrams are textual sequence steps.

1) Resume Upload → Resume Processing → ATS Evaluation

Sequence:
 - Frontend uploads file → /api/v1/resumes/upload (ResumeUploadService)
 - UploadService: extract text → upload to MinIO → create MasterResume + ResumeFile → parse structured data → create base ResumeVersion
 - Optional: Trigger ATS evaluation via POST /api/v1/ats/evaluate-ai

Status: Partially Working
Issues:
 - MinIO integration implemented (S3StorageService) but requires correct S3_ENDPOINT_URL and credentials
 - Qdrant embeddings deferred (Phase 2) so embedding-based ATS matching is not available
 - ATS evaluation can be executed manually but pipeline uses uuid.uuid4() user ids unless called via authenticated flow

2) Resume → Tailoring → Resume Version

Sequence:
 - POST /api/v1/ai/agents/resume-tailor or POST /api/v1/jobs/{job_id}/tailor
 - AgentRegistry resolves resume_tailor agent → pipeline executes → AgentRun created → LLMResponse recorded → ResumeTailorOrchestratorService creates ResumeVersion (via service calls)

Status: Partially Working
Issues:
 - Agent execution persists AgentRun and LLMResponse; ResumeVersion creation occurs in ResumeTailorOrchestratorService. User context often uses uuid.uuid4() leading to ownership mismatch.
 - Response schema parsing brittle; may produce invalid content_json for ResumeVersion

3) Job → Matching → Job Match Record

Sequence:
 - POST /api/v1/agents/job-match or POST /api/v1/jobs/{job_id}/match
 - JobMatchOrchestratorService uses JobMatcherAgent via AgentRegistry → AgentRun/LLMResponse created → JobMatch record persisted by orchestrator/service

Status: Partially Working
Issues:
 - Same structured output parsing caveats
 - User IDs created via uuid.uuid4() in many service calls

4) Job → Cover Letter

Sequence:
 - POST /api/v1/agents/cover-letter or POST /api/v1/cover-letters/generate
 - CoverLetterAgent executed → LLMResponse persisted → CoverLetterService generates CoverLetter record and S3 key for PDF

Status: Partially Working
Issues:
 - S3 PDF generation assumed; ensure worker or sync PDF generation exists. cover_letter.service uses S3 keys but actual PDF renderers may be external.

5) Interview → Preparation

Sequence:
 - POST /api/v1/agents/interview-prep or GET /api/v1/research/companies/{company_id}
 - InterviewPrepAgent / InterviewResearcherAgent executed → InterviewPreparation persisted via services

Status: Partially Working
Issues:
 - Structured parsing and data linking present but dependent on provider reliability

Common Missing Steps
--------------------
- User authentication propagation in AI flows (uuid.uuid4() usage)
- Provider health gating and retries
- Qdrant integration for embedding-based flows
- Cost reporting (LLMResponse.cost_usd)

Recommendation
--------------
 - Add sequence tests (integration tests) for each flow that mock providers and S3 to validate orchestration and DB persistence. Many tests exist in backend/tests but pytest not executed here.
