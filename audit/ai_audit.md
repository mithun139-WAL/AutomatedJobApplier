AI System Phase 0 Stabilization Audit
=====================================

Scope
-----
Inspected agent implementations, provider factory, AI execution pipeline, prompt management usage, structured output handling, provider adapters (Ollama), and persistence (AgentRun, LLMResponse).

Components
----------
- Agent implementations: ResumeTailorAgent, ATSEvaluatorAgent, JobMatcherAgent, CoverLetterAgent, JobScraperAgent, InterviewResearcherAgent, InterviewPrepAgent, AnalyticsAgent
  - Location: backend/app/ai/agents/*.py

- Provider Factory and provider: ProviderFactory.get_default() → OllamaProvider
  - Location: backend/app/ai/providers/factory.py, ollama.py

- Execution pipeline: AIExecutionPipeline
  - Location: backend/app/ai/executors/pipeline.py

- Agent service and LLM service: AgentService, LLMService
  - Location: backend/app/services/ai/agent.py, backend/app/services/ai/llm.py

- Prompt templates loader: app/ai/prompts/ (PROMPT_TEMPLATES referenced in BaseAgent._get_template)

Verification Per-Agent
----------------------

Note: All agents subclass BaseAgent which builds prompts via PromptRenderer and then calls AIExecutionPipeline.execute. Therefore many behaviors are shared; differences are in response_schema and variable building.

- ResumeTailorAgent
  - Input Schema: variables built include job_description, master_resume, previous_score, tailoring_notes (see resume_tailor.py:43-56)
  - Output Schema: response_schema requires content_markdown, tailoring_notes, changes_made (resume_tailor.py:17-41)
  - Provider Usage: Uses ProviderFactory.get_default() → OllamaProvider via pipeline (pipeline.py:23, ollama.py)
  - Error Handling: Pipeline records failure in AgentRun via AgentService.fail_run; ollama provider returns AIResponse with success=False on HTTP errors or timeouts (ollama.py:42-62)
  - Logging: AgentRun and LLMResponse persistence plus execution logs provide logging/audit (ai/executors/pipeline.py:40-55, app/domains/ai/models.py)
  - Database Persistence: AgentRun created in pipeline, LLMResponse recorded via LLMService.record_response. No direct persistence of final ResumeVersion in agent class (orchestrator services handle that). Evidence: pipeline.py:40-49, llm.record_response usage: pipeline.py:67-78
  - Status: Partially Working — schema enforced at runtime by pipeline.generate_structured but only best-effort JSON extraction is implemented; provider may return non-JSON and pipeline relies on ollama parsing heuristics.
  - Issues Found: Structured extraction fallback uses regex to extract JSON which is brittle (ollama.py:108-121). Confidence scoring is heuristic.
  - Recommended Fix: Implement stricter prompt wrappers or use provider-supported structured output features if available; persist raw text when JSON parse fails.

- ATSEvaluatorAgent
  - Input Schema: job_description, resume_content (ats_evaluator.py:51-60)
  - Output Schema: detailed numeric scores and arrays (ats_evaluator.py:17-49)
  - Provider Usage: same pipeline/Ollama
  - Error Handling & Logging: same as ResumeTailor
  - Database Persistence: ATSEvaluator orchestrator (app/services/ats/orchestrator.py) handles persisting ATSEvaluation; agent run and LLMResponse recorded by pipeline.
  - Status: Partially Working — numeric constraints present but no post-validate enforcement beyond JSON parse.
  - Issues Found: No schema validation step after JSON parse (relying on AI to follow schema). Consider JSON Schema validation.

- JobMatcherAgent
  - Input Schema: job_description, resume_content
  - Output Schema: match_score, matched_skills, missing_skills, reasoning
  - Status: Partially Working — same structured output caveats.

- CoverLetterAgent
  - Input Schema: job_title, company_name, job_description, candidate_name, resume_summary
  - Output Schema: cover_letter, subject_line
  - Status: Mostly Working

- JobScraperAgent
  - Input Schema: raw_text
  - Output Schema: title, company, description, requirements, source_url
  - Provider Usage: used for parsing/normalizing free text; pipeline treats it like other agents
  - Status: Prototype — scraping logic likely external; agent only formats

- InterviewResearcherAgent / InterviewPrepAgent
  - Input Schema: company_name, company_info, job_description, resume_content, etc.
  - Output Schema: company_profile, tech_stack, culture_notes, likely_questions, suggested_stories
  - Status: Partially Working

- AnalyticsAgent
  - Input Schema: period, application_metrics, interview_metrics, ats_trends
  - Output Schema: summary, key_insights, recommendations
  - Status: Partially Working

Provider Factory and Ollama
-------------------------

- ProviderFactory currently supports only OllamaProvider (factory.py). get_default returns Ollama.
  - Status: Working
  - Issues Found: Only Ollama implemented; planned providers (Groq, NVIDIA) are not present (as expected per Phase planning). Documented in project scope.

- OllamaProvider
  - generate handles httpx errors and returns AIResponse with success flag (ollama.py)
  - generate_structured appends format instructions and attempts to parse JSON; falls back to regex extraction — fragile.
  - embed uses /api/embeddings endpoint on Ollama and returns embeddings list. Health check queries /api/tags (ollama.py:139-143).
  - Status: Partially Working — works if Ollama server is available and conforms to expected endpoints and response shapes. Timeout and HTTP errors are handled.
  - Issues Found: Provider assumes certain response field names (response, prompt_eval_count, eval_count, done_reason). If Ollama returns different fields, parsing fails. No mapping/robust parsing.
  - Recommended Fix: Add adapter tests or defensive parsing; add provider health checks during app startup and fail fast if unreachable when AI endpoints are used.

AIExecutionPipeline
-------------------

- Behavior: Renders prompt via PromptRenderer, creates AgentRun via AgentService.create_run, starts run, builds AIRequest, calls provider.generate or generate_structured, records LLMResponse via LLMService.record_response, and completes/fails the AgentRun.
  - Evidence: app/ai/executors/pipeline.py
  - Status: Working conceptually
  - Issues Found:
    - Cost is recorded as 0.0 in LLMService.record_response calls (pipeline.py:77) — cost accounting placeholder.
    - No retries/backoff for transient provider failures beyond marking run failed.
  - Recommended Fix: Implement cost estimation (provider returns cost) and retry policy with exponential backoff for transient HTTP failures.

Prompt Templates and Structured Output Schemas
--------------------------------------------

- Prompt templates are referenced via PROMPT_TEMPLATES in BaseAgent._get_template and PromptRenderer.render (base.py and pipeline.py). Ensure PROMPT_TEMPLATES is populated during app startup (alembic seeds include prompt_templates seeding). Evidence: app/ai/agents/base.py:59-63 and alembic/seeds/seed_prompt_templates.py

- Structured output schemas are defined in each agent.response_schema property. The pipeline passes schema to provider.generate_structured but relies on provider to return valid JSON and does only heuristic extraction when parsing fails.

Database Persistence
--------------------

- AgentRun and LLMResponse are persisted by AgentService and LLMService. Execution logs and evaluation results are linked to runs. Evidence: app/services/ai/agent.py and app/services/ai/llm.py and app/domains/ai/models.py

- Status: Working — model definitions and repositories exist. Unit tests were not executed in this environment.

Overall AI System Status
------------------------

The AI subsystem is implemented end-to-end for Phase 0 with Ollama as default provider. The execution pipeline, agent registration, prompt templates, and persistence are present. Key stabilization issues are:
1. Structured output parsing is brittle (regex fallback). Use schema validation (jsonschema) and stricter prompt engineering or provider features.
2. Provider-specific response field assumptions in Ollama adapter — make parsing defensive and add mapping layer.
3. Cost accounting stubs (cost_usd set to 0.0) — incomplete billing/analytics.
4. No retry/backoff policy for provider failures.

Recommended Immediate Fixes
--------------------------
1. Add JSON Schema validation step after provider.generate_structured to verify types and required fields; fail gracefully with helpful error messages.
2. Improve OllamaProvider parsing to handle multiple response shapes and surface raw response_text alongside parsed JSON.
3. Wire provider cost metadata into LLMResponse.cost_usd when available.
4. Add provider health checks during FastAPI lifespan and expose AI readiness in /ready endpoint.

Evidence Locations
------------------
- Agent implementations: backend/app/ai/agents/*.py
- Pipeline: backend/app/ai/executors/pipeline.py
- Provider factory: backend/app/ai/providers/factory.py
- Ollama provider: backend/app/ai/providers/ollama.py
- Persistence models: backend/app/domains/ai/models.py
