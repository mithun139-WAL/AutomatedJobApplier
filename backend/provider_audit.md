# Provider System Audit

## Current Provider Flow (Pre-Phase 1)

```
Agent (BaseAgent.execute())
  ↓
AIExecutionPipeline.execute()
  ↓
ProviderFactory.get_default() → OllamaProvider
  ↓
AbstractProvider.generate() / generate_structured()
  ↓
AIResponse
```

## Existing Implementation Analysis

### Base Provider (`app/ai/providers/base.py`)
- **Class**: `AbstractProvider` (ABC)
- **Methods**: `generate()`, `generate_structured()`, `embed()`, `health()`
- **Issues**:
  - `health()` returns `bool` — no latency, metadata, or error detail
  - `embed()` returns `list[list[float]]` — no provider metadata, dimensions tracking
  - `generate()` / `generate_structured()` return `AIResponse` — no raw response capture, provider name embedded
  - No `default_model` property — each provider defines model resolution independently
  - No provider metadata (version, capabilities)

### Ollama Provider (`app/ai/providers/ollama.py`)
- **Protocol**: HTTP (httpx) to `/api/generate`, `/api/embeddings`, `/api/tags`
- **Strengths**: Working retry logic, token counting, timeout handling
- **Issues**:
  - Uses `AIRequest`/`AIResponse` directly
  - No structured output JSON mode (relies on regex fallback)
  - Embedding model name hardcoded as `nomic-embed-text`
  - `health()` returns `bool` only

### Provider Factory (`app/ai/providers/factory.py`)
- **Methods**: `get_ollama()`, `get_default()`, `clear()`
- **Issues**:
  - Only supports Ollama
  - No `get_groq()`, `get_nim()` methods
  - No routing capability
  - No environment-based selection
  - No fallback chain

### Provider Interface (`app/ai/core/types.py`)
- **`AIRequest`**: task_type, system_prompt, user_prompt, model, temperature, max_tokens, response_schema
- **`AIResponse`**: success, text, data, confidence, error, tokens_input, tokens_output, latency_ms, model, finish_reason, cost
- **Issues**:
  - No `provider` field on `AIResponse` — pipelilne manually passes provider name to LLM service
  - No `request_id` for request tracing
  - No `capabilities` field for routing

### Agent Integrations

| Agent | Task Type | Response Schema | Current Model |
|-------|-----------|----------------|---------------|
| ResumeTailorAgent | resume_tailoring | JSON Schema | Ollama default |
| ATSEvaluatorAgent | ats_evaluation | JSON Schema | Ollama default |
| JobMatcherAgent | job_matching | JSON Schema | Ollama default |
| JobScraperAgent | job_scraping | JSON Schema | Ollama default |
| CoverLetterAgent | cover_letter | JSON Schema | Ollama default |
| InterviewResearcherAgent | company_research | JSON Schema | Ollama default |
| InterviewPrepAgent | interview_prep | JSON Schema | Ollama default |
| AnalyticsAgent | analytics | JSON Schema | Ollama default |

All agents use `ProviderFactory.get_default()` → Ollama. No routing exists.

### Model Configuration (`app/config.py`)
- `OLLAMA_BASE_URL`, `OLLAMA_DEFAULT_MODEL`, `OLLAMA_HIGH_QUALITY_MODEL`
- `OLLAMA_TIMEOUT`, `OLLAMA_MAX_CONCURRENCY`
- No Groq or NVIDIA NIM settings

### Pipeline (`app/ai/executors/pipeline.py`)
- Creates `AgentRun` → renders prompts → calls provider → records `LLMResponse` → completes/fails run
- No fallback logic
- No routing integration
- Records provider name from `provider.provider_name`

## Findings

1. **Single-provider bottleneck**: All agents route to Ollama only
2. **No standardized response objects**: Providers return `AIResponse` directly with no separation between provider-level and application-level responses
3. **No health check metadata**: `health()` returns bare boolean
4. **No embedding metadata**: No dimension tracking or model tracking in embeddings
5. **No model routing**: Agents cannot request specific capabilities
6. **No fallback**: Provider failure = pipeline failure
7. **Environment-based selection missing**: No `AI_PROVIDER` env var support
8. **Limited observability**: No provider-level logging decorator, no request ID tracking
9. **Good foundation**: Retry utility, async support, structured output pipeline, prompt rendering
