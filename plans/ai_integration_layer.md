# AI Integration Layer Architecture

**Version:** 1.0  
**Date:** 2026-06-09  
**System:** AI-Powered Job Search Operating System  
**Classification:** Architecture — Pre-Implementation  
**Primary Runtime:** Ollama  
**Supported Models:** Qwen, DeepSeek, Phi, Gemma, Llama  
**Stack:** Python 3.13+, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, Qdrant

---

## Table of Contents

1. [AI Layer Overview](#section-1-ai-layer-overview)
2. [Project Structure](#section-2-project-structure)
3. [Model Provider Architecture](#section-3-model-provider-architecture)
4. [Model Registry](#section-4-model-registry)
5. [Model Selection Strategy](#section-5-model-selection-strategy)
6. [Prompt Management Architecture](#section-6-prompt-management-architecture)
7. [Structured Output Architecture](#section-7-structured-output-architecture)
8. [AI Execution Pipeline](#section-8-ai-execution-pipeline)
9. [Context Management](#section-9-context-management)
10. [Memory Architecture](#section-10-memory-architecture)
11. [Vector Search Preparation](#section-11-vector-search-preparation)
12. [AI Response Validation](#section-12-ai-response-validation)
13. [Evaluation Framework](#section-13-evaluation-framework)
14. [Observability](#section-14-observability)
15. [Security](#section-15-security)
16. [Multi-Model Strategy](#section-16-multi-model-strategy)
17. [Agent Readiness](#section-17-agent-readiness)
18. [Testing Strategy](#section-18-testing-strategy)
19. [Scalability Review](#section-19-scalability-review)
20. [Final Recommendations](#section-20-final-recommendations)

---

## Section 1: AI Layer Overview

### Purpose

The AI Integration Layer is the unified interface between the Job Search Operating System and all AI/LLM capabilities. It abstracts model selection, prompt management, context assembly, execution, validation, observability, and memory into a single, vendor-independent layer. Every AI operation — job matching, resume tailoring, ATS evaluation, company research, interview preparation, analytics, agent workflows — routes through this layer.

### Responsibilities

| Responsibility | Description |
|----------------|-------------|
| Model abstraction | Unified interface for all LLM providers (Ollama primary, others fallback) |
| Model registry | Catalog of available models with capabilities, context length, performance profiles |
| Model selection | Task-to-model routing based on capability, cost, latency, quality requirements |
| Prompt management | Versioned templates with variable resolution and governance |
| Context assembly | Collect and format relevant context (user, resume, job, application, research) |
| Structured output | Enforce JSON schema on all AI responses |
| Validation | Schema validation, content validation, confidence scoring, fallback logic |
| Memory management | Short-term, long-term, session, persistent, and vector memory |
| Vector search | Embedding generation, Qdrant integration for RAG |
| Observability | Token tracking, latency tracking, cost tracking, model performance metrics |
| Security | Prompt injection protection, input sanitization, PII handling |
| Evaluation | Accuracy benchmarking, regression testing, model comparison |
| Agent framework | Foundation for autonomous agent execution |

### Boundaries

| Inside Scope | Outside Scope |
|-------------|---------------|
| LLM provider abstraction | Agent business logic |
| Model registry and selection | Agent orchestration |
| Prompt template management | Resume parsing logic |
| Context assembly | Job matching algorithms |
| Structured output enforcement | Application submission |
| Response validation | Interview scheduling |
| Memory management | Analytics computation |
| Vector search (embeddings + Qdrant) | n8n workflow definitions |
| Observability and cost tracking | API route definitions |
| Evaluation framework | Database operations |

### Interaction With Other Layers

```
┌──────────────────────────────────────────────────────────────────┐
│                      Agent Layer (Future)                         │
│  Job Scout │ Resume Tailor │ ATS │ Application │ Research │ Analytics │
└──────────────────────────┬───────────────────────────────────────┘
                           │ calls
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                       Service Layer                               │
│  Identity │ Resume │ Job │ ATS │ Application │ Interview │ AI     │
│  Research │ Analytics │ Orchestration                             │
└──────────────────────────┬───────────────────────────────────────┘
                           │ calls
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                     AI Integration Layer                           │
│                                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ Execution│  │ Provider │  │ Prompt   │  │ Context  │         │
│  │ Pipeline │  │ Router   │  │ Manager  │  │ Assembler│         │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘         │
│                                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ Validator│  │ Memory   │  │ Vector   │  │ Evaluator│         │
│  │          │  │ Manager  │  │ Search   │  │          │         │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘         │
│                                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                        │
│  │ Observer │  │ Security │  │ Model    │                        │
│  │          │  │ Manager  │  │ Registry │                        │
│  └──────────┘  └──────────┘  └──────────┘                        │
└──────────────────────────┬───────────────────────────────────────┘
                           │ calls
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                      Model Providers                               │
│                                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │  Ollama  │  │  Future  │  │  Future  │  │  Future  │         │
│  │(Primary) │  │  OpenAI  │  │ Anthropic│  │  vLLM    │         │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘         │
│                                                                   │
│  ┌─────────────────────────────────────────────────────┐         │
│  │  Qdrant (Vector Database)                            │         │
│  └─────────────────────────────────────────────────────┘         │
└──────────────────────────────────────────────────────────────────┘
                           │ stores
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                        Data Layer                                  │
│  PostgreSQL (AI Domain: agent_runs, llm_responses)                │
│  MinIO/S3 (Prompt templates, evaluation results)                  │
└──────────────────────────────────────────────────────────────────┘
```

### Benefits

| Benefit | Description |
|---------|-------------|
| Vendor independence | Provider abstraction means zero code changes when switching models |
| Consistent quality | Centralized validation, retry, and fallback logic |
| Full observability | Every AI call tracked: tokens, latency, cost, model, prompt, response |
| Cost control | Model selection strategy routes cheap tasks to cheap models |
| Gradual improvement | Evaluation framework measures accuracy, enables regression testing |
| Agent foundation | Shared context assembly, memory, and execution for all future agents |
| Security by design | Single layer for input sanitization, PII redaction, injection protection |
| Testability | Prompt testing, model comparison, and evaluation are centralized |

---

## Section 2: Project Structure

### Directory Layout

```
backend/app/
├── ai/
│   ├── __init__.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── base.py              # AbstractAIProvider, AIResult, AIContext
│   │   ├── config.py            # AI configuration (provider URLs, model defaults)
│   │   ├── errors.py            # AIError hierarchy (ProviderError, ValidationError, TimeoutError)
│   │   └── types.py             # Common types: ModelCapability, TaskType, PromptCategory
│   │
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py              # AbstractProvider (interface all providers implement)
│   │   ├── ollama.py            # OllamaProvider (HTTP client to Ollama API)
│   │   ├── openai.py            # Future: OpenAI-compatible provider
│   │   ├── anthropic.py         # Future: Anthropic provider
│   │   ├── vllm.py              # Future: vLLM provider
│   │   ├── factory.py           # ProviderFactory (creates provider instances from config)
│   │   └── fallback.py          # FallbackChain (primary → secondary → tertiary)
│   │
│   ├── registry/
│   │   ├── __init__.py
│   │   ├── registry.py          # ModelRegistry (model catalog, capability lookup)
│   │   ├── capabilities.py      # ModelCapability enum, capability matrix
│   │   ├── performance.py       # PerformanceProfile (latency, throughput benchmarks)
│   │   └── selector.py          # ModelSelector (task → optimal model)
│   │
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── manager.py           # PromptManager (CRUD, versioning, activation)
│   │   ├── renderer.py          # PromptRenderer (variable resolution, template composition)
│   │   ├── tester.py            # PromptTester (A/B testing, regression checks)
│   │   └── library/             # Prompt template storage (loaded from DB or files)
│   │       ├── __init__.py
│   │       ├── resume_tailor.py
│   │       ├── ats_evaluation.py
│   │       ├── job_matching.py
│   │       ├── company_research.py
│   │       ├── interview_prep.py
│   │       ├── resume_parsing.py
│   │       └── analytics.py
│   │
│   ├── executors/
│   │   ├── __init__.py
│   │   ├── base.py              # AbstractExecutor (pipeline interface)
│   │   ├── pipeline.py          # AIExecutionPipeline (full orchestration)
│   │   ├── batch.py             # BatchExecutor (parallel AI calls)
│   │   └── streaming.py         # StreamingExecutor (SSE for real-time)
│   │
│   ├── context/
│   │   ├── __init__.py
│   │   ├── assembler.py         # ContextAssembler (collects context from services)
│   │   ├── formatter.py         # ContextFormatter (formats context for prompt injection)
│   │   ├── truncator.py         # ContextTruncator (smart truncation for context window)
│   │   ├── user_context.py      # User context collector
│   │   ├── resume_context.py    # Resume context collector
│   │   ├── job_context.py       # Job context collector
│   │   ├── application_context.py # Application context collector
│   │   └── research_context.py  # Research context collector
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── base.py              # MemoryStore interface
│   │   ├── short_term.py        # ShortTermMemory (in-process dict, TTL-based)
│   │   ├── long_term.py         # LongTermMemory (PostgreSQL-backed)
│   │   ├── session.py           # SessionMemory (per-request or per-agent-run)
│   │   ├── persistent.py        # PersistentMemory (user-level, cross-session)
│   │   └── vector.py            # VectorMemory (Qdrant-backed semantic memory)
│   │
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── base.py              # AbstractParser
│   │   ├── json_parser.py       # JSONParser (extract JSON from LLM response)
│   │   ├── markdown_parser.py   # MarkdownParser (extract structured data from markdown)
│   │   └── fallback_parser.py   # FallbackParser (chain multiple parsers)
│   │
│   ├── validators/
│   │   ├── __init__.py
│   │   ├── base.py              # AbstractValidator
│   │   ├── schema_validator.py  # JsonSchemaValidator (validate against JSON Schema)
│   │   ├── content_validator.py # ContentValidator (check for hallucinations, PII)
│   │   ├── confidence.py        # ConfidenceScorer (compute confidence from signals)
│   │   └── fallback.py          # FallbackHandler (retry, degrade, fail)
│   │
│   ├── vector/
│   │   ├── __init__.py
│   │   ├── embeddings.py        # EmbeddingGenerator (text → vector via Ollama)
│   │   ├── qdrant_client.py     # QdrantClient (collection management, search)
│   │   ├── indexer.py           # VectorIndexer (manage what gets indexed)
│   │   └── retriever.py         # ContextRetriever (RAG retrieval pipeline)
│   │
│   ├── evaluation/
│   │   ├── __init__.py
│   │   ├── base.py              # EvaluationBase
│   │   ├── benchmark.py         # BenchmarkRunner (run evaluation datasets)
│   │   ├── metrics.py           # Metrics (accuracy, precision, recall, F1)
│   │   ├── ats_accuracy.py      # ATS-specific evaluation
│   │   ├── match_accuracy.py    # Job matching evaluation
│   │   ├── research_quality.py  # Research quality evaluation
│   │   └── regression.py        # RegressionDetector (compare against baseline)
│   │
│   ├── observability/
│   │   ├── __init__.py
│   │   ├── tracker.py           # AITracker (central tracking for all AI calls)
│   │   ├── metrics.py           # MetricsCollector (Prometheus metrics)
│   │   ├── logger.py            # Structured AI event logger
│   │   └── dashboard.py         # Dashboard data aggregator
│   │
│   ├── security/
│   │   ├── __init__.py
│   │   ├── sanitizer.py         # InputSanitizer (strip injection patterns)
│   │   ├── inject_detector.py   # PromptInjectionDetector (classify injection attempts)
│   │   ├── pii_redactor.py      # PIIRedactor (detect and redact PII)
│   │   └── auditor.py           # AIAuditor (audit log for all AI operations)
│   │
│   └── agents/
│       ├── __init__.py
│       ├── base.py              # BaseAgent (agent lifecycle: plan → execute → observe)
│       ├── registry.py          # AgentRegistry (available agents, capabilities)
│       └── scheduler.py         # AgentScheduler (trigger management, rate limiting)
```

### Responsibility Breakdown

| Package | Responsibility |
|---------|---------------|
| `core/` | Base types, AI abstractions, configuration, error hierarchy |
| `providers/` | LLM provider implementations (Ollama primary) + provider factory + fallback chain |
| `registry/` | Model catalog, capability matrix, performance profiles, task-to-model selection |
| `prompts/` | Template management, versioning, rendering, testing |
| `executors/` | Execution pipeline orchestration, batch/streaming support |
| `context/` | Context collection from domain services, formatting, truncation |
| `memory/` | Multi-tier memory: short-term, long-term, session, persistent, vector |
| `parsers/` | Response parsing (JSON, markdown, with fallback chains) |
| `validators/` | Schema validation, content validation, confidence scoring, fallback |
| `vector/` | Embeddings, Qdrant integration, indexing, RAG retrieval |
| `evaluation/` | Accuracy benchmarks, model comparison, regression detection |
| `observability/` | Centralized tracking, Prometheus metrics, structured logging |
| `security/` | Prompt injection protection, input sanitization, PII redaction, audit |
| `agents/` | Base agent interface, registry, scheduler for future agents |

---

## Section 3: Model Provider Architecture

### Provider Abstraction

The provider abstraction ensures vendor independence. Every LLM provider implements the same interface, enabling seamless switching without changing any calling code.

```
AbstractProvider
       │
       ├── generate()         # Text completion (primary)
       ├── generate_structured()  # JSON-mode completion
       ├── generate_stream()  # Streaming completion
       ├── embed()            # Text → vector embedding
       ├── health()           # Provider health check
       ├── available_models() # List deployable models
       └── capabilities()     # What this provider supports
```

```python
class AbstractProvider(ABC):
    """
    Interface that every LLM provider must implement.
    
    The calling code (execution pipeline) depends only on this interface.
    New providers can be added by implementing this interface — no other
    code changes required.
    """

    @abstractmethod
    async def generate(
        self,
        request: AIRequest,
    ) -> AIResponse:
        """
        Text completion.
        
        Args:
            request: model, system_prompt, user_prompt, temperature,
                    max_tokens, stop_sequences, format
        Returns: response text, token counts, latency, finish_reason
        """
        ...

    @abstractmethod
    async def generate_structured(
        self,
        request: AIRequest,
        schema: dict,  # JSON Schema
    ) -> AIResponse:
        """
        Structured (JSON) completion.
        
        Some providers support native JSON mode (Ollama, OpenAI).
        For providers without JSON mode, the executor wraps the prompt
        with JSON instructions and validates the output.
        """
        ...

    @abstractmethod
    async def generate_stream(
        self,
        request: AIRequest,
    ) -> AsyncIterator[AIStreamChunk]:
        """Streaming completion. Yields chunks as they arrive."""
        ...

    @abstractmethod
    async def embed(
        self,
        text: str | list[str],
        model: str | None = None,
    ) -> EmbeddingResult:
        """Generate vector embeddings. Returns list of floats per input."""
        ...

    @abstractmethod
    async def health(self) -> ProviderHealth:
        """Returns provider status: available, degraded, unavailable + latency."""
        ...

    @abstractmethod
    async def available_models(self) -> list[ModelInfo]:
        """Returns list of models currently available through this provider."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique provider identifier: 'ollama', 'openai', 'anthropic'."""
        ...
```

### Ollama Provider

The primary provider. Communicates with Ollama's REST API.

| Aspect | Design |
|--------|--------|
| Protocol | HTTP/REST to `http://ollama:11434` (Docker) or `http://localhost:11434` |
| Generation | POST `/api/generate` with model, prompt, options |
| Structured | POST `/api/generate` with `"format": "json"` parameter |
| Streaming | POST `/api/generate` with `"stream": true`, SSE response |
| Embeddings | POST `/api/embeddings` with model and prompt |
| Health | GET `/api/tags` (list models) or POST `/api/generate` with empty prompt |
| Auth | None (localhost-only in production, or mTLS for remote) |
| Timeout | Configurable per model/task (default: 120s generation, 30s embedding) |
| Concurrency | Queue-based, max N concurrent requests per model (configurable) |

### Future Provider Support

The abstraction supports adding providers without changing the execution pipeline:

| Provider | When | Effort | Notes |
|----------|------|--------|-------|
| OpenAI-compatible API | V1.2+ | Low | Many local/self-hosted solutions expose OpenAI-compatible API (vLLM, LocalAI, LiteLLM) |
| Anthropic | V1.2+ | Medium | Different API shape; wrap in AbstractProvider |
| vLLM | V1.3+ | Low | OpenAI-compatible API → reuse OpenAI provider |
| LiteLLM | V1.3+ | Low | Router to 100+ providers; wrap or use directly |
| Custom (self-hosted) | V2+ | Medium | Any HuggingFace model via custom inference server |

### Provider Factory

```python
class ProviderFactory:
    """
    Creates provider instances based on configuration.
    
    Configuration-driven:
      AI_PROVIDERS = {
          "ollama": {
              "type": "ollama",
              "base_url": "http://ollama:11434",
              "timeout": 120,
              "max_concurrency": 4,
          },
          "openai_fallback": {
              "type": "openai",
              "api_key_ref": "secrets/openai-key",  # not in config file
              "base_url": "https://api.openai.com/v1",
          },
      }
    
    The factory reads the config and instantiates the correct provider class.
    Providers are initialized once at startup and reused.
    """

    @staticmethod
    def create(provider_config: dict) -> AbstractProvider: ...
```

### Fallback Chain

```python
class FallbackChain:
    """
    Chains multiple providers in priority order.
    
    Example:
      fallback = FallbackChain([
          (ollama_provider, "llama3.1:70b"),
          (ollama_provider, "deepseek-r1:67b"),
          (ollama_fallback_provider, "gpt-4o-mini"),   # if configured
          (ollama_provider, "qwen2.5:32b"),             # last resort
      ])
    
    On failure:
      1. Try primary (llama3.1:70b)
      2. If timeout/error → try secondary (deepseek-r1:67b)
      3. If all fail → return error with details from each attempt
    """

    async def execute(
        self, request: AIRequest, schema: dict | None = None
    ) -> AIResponse:
        """Try each provider in order until one succeeds."""
        ...
```

---

## Section 4: Model Registry

### Model Registry Architecture

The Model Registry is the authoritative catalog of all available models, their capabilities, and their performance characteristics. It is the source of truth for the Model Selector.

```python
class ModelRegistry:
    """
    Central registry of all available models.
    
    Responsibilities:
      - Register models (from config or provider introspection)
      - Look up models by capability
      - Provide performance profiles for selection
      - Cache model metadata for fast access
    """

    def register(self, model: ModelEntry) -> None: ...
    def get(self, model_id: str) -> ModelEntry | None: ...
    def find_by_capability(self, capability: ModelCapability) -> list[ModelEntry]: ...
    def find_best_for_task(self, task: TaskType, priority: str = "balanced") -> ModelEntry: ...
    def all_models(self) -> list[ModelEntry]: ...
```

### Model Entry Schema

```yaml
ModelEntry:
  id: "ollama/llama3.1:70b"
  provider: "ollama"
  model_name: "llama3.1:70b"
  display_name: "Llama 3.1 70B"
  
  # Capabilities
  capabilities:
    - text_generation
    - json_mode              # native structured output support
    - function_calling
    - streaming
    - embedding              # can be used for embeddings
  
  # Context
  context_length: 131072     # tokens
  max_output_tokens: 8192
  
  # Performance (empirical benchmarks)
  performance:
    tokens_per_second: 45    # on A100 80GB
    latency_p50_ms: 2800
    latency_p99_ms: 8500
    ram_required_gb: 48
    vram_required_gb: 40
    quantization: "Q4_K_M"
  
  # Task suitability (0.0 - 1.0)
  suitability:
    resume_parsing: 0.90
    resume_tailoring: 0.95
    ats_evaluation: 0.92
    job_matching: 0.88
    company_research: 0.85
    interview_prep: 0.90
    analytics: 0.82
    agent_planning: 0.93
    summarization: 0.88
    classification: 0.85
    extraction: 0.90
  
  # Cost
  cost:
    type: infrastructure      # inference_cost | api_cost | infrastructure
    cost_per_1m_tokens_input: 0.00    # $0 for self-hosted
    cost_per_1m_tokens_output: 0.00
    infrastructure_cost_per_hour: 1.50  # GPU rental approximation
  
  # Metadata
  size: "70B"
  family: "llama"
  quantization: "Q4_K_M"
  license: "llama3.1"
  released: "2024-07-23"
```

### Capability Matrix

```yaml
ModelCapability:
  - text_generation         # Core text completion
  - json_mode               # Native structured JSON output
  - function_calling        # Tool/function calling support
  - streaming               # Token-by-token streaming
  - embedding               # Text embedding generation
  - vision                  # Image understanding
  - code_generation         # Specialized for code
  - reasoning               # Chain-of-thought / reasoning
  - multilingual            # Non-English language support
  - large_context           # >64K context window
  - instruction_following   # High instruction adherence
```

### Capability-to-Model Mapping (V1)

| Model | Context | JSON Mode | Embeddings | Streaming | Quality | Speed | RAM/VRAM |
|-------|---------|-----------|------------|-----------|---------|-------|----------|
| Llama 3.1 70B | 128K | Yes | No | Yes | Highest | Slow | 40GB VRAM |
| Llama 3.1 8B | 128K | Yes | No | Yes | High | Fast | 8GB VRAM |
| DeepSeek-R1 67B | 128K | Yes | No | Yes | Highest | Slow | 40GB VRAM |
| DeepSeek-R1 7B | 128K | Yes | No | Yes | High | Fast | 8GB VRAM |
| Qwen 2.5 32B | 128K | Yes | No | Yes | High | Medium | 20GB VRAM |
| Qwen 2.5 7B | 128K | Yes | Yes | Yes | Medium | Fast | 6GB VRAM |
| Phi-4 14B | 128K | Yes | No | Yes | High | Medium | 10GB VRAM |
| Gemma 2 27B | 8K | No | No | Yes | Medium | Medium | 18GB VRAM |
| Gemma 2 9B | 8K | No | No | Yes | Medium | Fast | 6GB VRAM |
| Nomic Embed Text | N/A | N/A | Yes | N/A | High | Fast | 2GB VRAM |
| BGE-M3 | N/A | N/A | Yes | N/A | Highest | Moderate | 4GB VRAM |

### Model Selection Logic

```python
class ModelSelector:
    """
    Selects the optimal model for a given task based on:
      - Task requirements (quality, context, structure)
      - Available models (from registry)
      - Priority (quality, balanced, cost)
      - Current provider health
    """

    def select(
        self,
        task: TaskType,
        priority: str = "balanced",   # quality | balanced | cost
        required_capabilities: set[ModelCapability] | None = None,
        context_size: int | None = None,
    ) -> ModelEntry:
        """
        Selection algorithm:
          1. Filter models by required capabilities
          2. Filter models by context size (must be >= task context * 1.5)
          3. Filter models by provider health (degraded providers deprioritized)
          4. Score remaining models by task suitability × priority weight
          5. Return highest-scoring model
        
        Priority weights:
          quality:   suitability * 1.0 + speed * 0.3
          balanced:  suitability * 1.0 + speed * 0.6
          cost:      suitability * 0.7 + speed * 0.8 + cost * 1.0
        """
        ...
```

---

## Section 5: Model Selection Strategy

### Task-to-Model Recommendations

| Task | Primary Model | Fallback Model | Rationale |
|------|---------------|----------------|-----------|
| Resume Parsing | Llama 3.1 8B | Qwen 2.5 7B | Fast, sufficient quality for extraction. Structured output. |
| Resume Tailoring | Llama 3.1 70B | DeepSeek-R1 67B | Highest quality needed. Must preserve truth, optimize phrasing. |
| ATS Evaluation | DeepSeek-R1 67B | Llama 3.1 70B | Reasoning-heavy (simulate ATS). DeepSeek excels at scoring. |
| Job Matching | Llama 3.1 8B | Qwen 2.5 7B | Classification task. 8B is sufficient for structured matching. |
| Company Research | Llama 3.1 70B | Qwen 2.5 32B | Long context, multi-source synthesis. Needs large model. |
| Interview Prep | Llama 3.1 70B | DeepSeek-R1 67B | Creative generation + reasoning. Quality critical. |
| Analytics/NLP | Phi-4 14B | Qwen 2.5 7B | Lightweight tasks: classification, extraction, summarization. |
| Agent Planning | Llama 3.1 70B | DeepSeek-R1 67B | Multi-step reasoning, tool selection. Needs strong reasoning. |
| Embeddings | Nomic Embed Text | BGE-M3 | Dedicated embedding models outperform LLM-based. |
| RAG Retrieval | BGE-M3 | Nomic Embed Text | Higher accuracy for retrieval. |

### Model Comparison

| Criterion | Llama 3.1 70B | DeepSeek-R1 67B | Qwen 2.5 32B | Phi-4 14B | Gemma 2 27B |
|-----------|---------------|-----------------|---------------|-----------|-------------|
| **Reasoning** | Excellent | Excellent | Very Good | Good | Good |
| **Instruction following** | Excellent | Very Good | Excellent | Excellent | Good |
| **JSON compliance** | Excellent | Good | Excellent | Excellent | Poor |
| **Creative writing** | Excellent | Good | Very Good | Good | Good |
| **Factual accuracy** | Very Good | Very Good | Very Good | Excellent | Good |
| **Context handling (128K)** | Excellent | Excellent | Excellent | Excellent | 8K only |
| **Speed** | Slow | Slow | Medium | Medium-Fast | Medium |
| **VRAM requirement** | 40GB | 40GB | 20GB | 10GB | 18GB |
| **Quantization support** | Excellent | Good | Excellent | Excellent | Good |
| **License** | Llama 3.1 | MIT | Apache 2.0 | MIT | Gemma |
| **Maturity** | High | High | High | Medium | Medium |

### Tradeoff Analysis

**Quality vs. Speed:**
- Critical tasks (tailoring, evaluation, interview prep) use 70B-class models — 10-30s per call but highest quality
- High-volume tasks (parsing, classification, analytics) use 7B-14B models — 1-5s per call, sufficient quality
- Agent planning uses 70B for complex reasoning, 8B for simple tool selection

**Model Specialization:**
- DeepSeek-R1 excels at evaluation/scoring tasks due to its strong reasoning capabilities
- Llama 3.1 excels at creative generation (tailoring, interview prep, research)
- Phi-4 excels at factual precision (analytics, classification)
- Qwen 2.5 provides the best balance of quality, speed, and context handling

**Context Window:**
- Company research and interview prep benefit from 128K context (ingest job descriptions, company history)
- Resume tailoring needs 32K+ context (full resume + job description + evaluation feedback)
- Embedding models don't need large context (single text chunk at a time)

**Hardware Strategy:**

| GPU | Models It Can Run | Recommended For |
|-----|-------------------|-----------------|
| None (CPU) | 7B-14B quantized models | Development, light workloads |
| 8GB VRAM | 7B-8B (Q4), 14B (Q3) | Light production |
| 24GB VRAM | 32B (Q4), 70B (Q2) | Medium production |
| 48GB VRAM (RTX 6000) | 70B (Q4), 2× 32B | Medium-heavy production |
| 80GB VRAM (A100) | 70B (Q8), 2× 70B (Q4) | Heavy production |
| 2× A100 | 70B (FP16), multiple models | Heavy production with redundancy |

### V1 Recommendation

**Minimum viable production hardware: 24GB VRAM GPU (RTX 3090/4090)**

| Model | Purpose | Quantization | VRAM |
|-------|---------|-------------|------|
| Llama 3.1 8B | Parsing, matching, classification | Q4_K_M | 6GB |
| Qwen 2.5 32B | Tailoring, evaluation, research | Q4_K_M | 18GB |
| Llama 3.1 70B | Complex reasoning (fallback) | Q2_K | 24GB (swap) |
| Nomic Embed Text | Embeddings | FP16 | 2GB |

**Budget production hardware: 48GB VRAM (RTX 6000 Ada)**

| Model | Purpose | Quantization | VRAM |
|-------|---------|-------------|------|
| Llama 3.1 70B | All high-quality tasks | Q4_K_M | 40GB |
| Llama 3.1 8B | Fast tasks, embeddings | Q8_0 | 8GB |

---

## Section 6: Prompt Management Architecture

### Prompt Manager

```python
class PromptManager:
    """
    Central management of all prompt templates.
    
    Responsibilities:
      - CRUD for prompt templates
      - Version management (new version on each edit)
      - Activation/deactivation (rollback mechanism)
      - Category-based organization
      - Template testing (dry-run rendering)
    """

    async def get_active(self, name: str) -> PromptTemplate: ...
    async def get_version(self, name: str, version: int) -> PromptTemplate: ...
    async def create(self, name: str, category: str, template: str) -> PromptTemplate: ...
    async def update(self, name: str, template: str) -> PromptTemplate:
        """Creates new version, sets is_active=True, deactivates old."""
        ...
    async def deactivate(self, name: str) -> None:
        """Rollback: set is_active=False. Agent must not use (IR-38)."""
        ...
    async def list_by_category(self, category: str) -> list[PromptTemplate]: ...
```

### Prompt Template Structure

```yaml
PromptTemplate:
  id: UUID
  name: "ats_evaluation_v2"
  category: "ats_evaluation"      # resume_tailor | ats_evaluation | job_matching | ...
  description: "Evaluates a tailored resume against a job description"
  
  # Template content (Jinja2 or similar)
  system_template: "You are an ATS evaluator. Evaluate the resume against the job..."
  user_template: |
    Job Description:
    {{ job_description }}
    
    Resume:
    {{ resume_content }}
    
    Provide a structured evaluation in JSON format with scores...
  
  # Template variables
  variables:
    - name: "job_description"
      type: "text"
      required: true
      max_length: 32000
    - name: "resume_content"
      type: "text"
      required: true
      max_length: 16000
    - name: "target_score"
      type: "integer"
      required: false
      default: 85
  
  # Versioning
  version: 3
  previous_version: 2
  is_active: true
  change_log: "Updated scoring rubric to weight keyword matches higher"
  
  # Metadata
  created_by: "system"
  created_at: "2026-01-15"
  updated_at: "2026-06-01"
  estimated_input_tokens: 4200
  estimated_output_tokens: 800
```

### Prompt Storage Strategy

| Aspect | Design |
|--------|--------|
| Primary storage | PostgreSQL `prompt_templates` table + `prompt_versions` table |
| Caching | In-memory cache (Redis or local dict) with TTL, invalidated on version change |
| Template syntax | Jinja2 (Python-native, well-known, secure sandbox available) |
| Variable resolution | Template variables are resolved by the PromptRenderer at execution time |
| Binary assets | Large system prompts or few-shot examples stored in MinIO with version reference |
| Export/Import | Prompt templates exportable as JSON for backup and cross-environment migration |

### Prompt Renderer

```python
class PromptRenderer:
    """
    Resolves prompt templates into final prompt strings.
    
    Steps:
      1. Load template (from cache or DB)
      2. Validate all required variables are provided
      3. Apply variable values from context
      4. Truncate variables that exceed max_length
      5. Compose system + user prompt
      6. Estimate token count (for model selection)
      7. Return rendered prompt + metadata
    """

    async def render(
        self,
        template_name: str,
        variables: dict,
        template_version: int | None = None,  # None = active version
    ) -> RenderedPrompt: ...
```

### Prompt Versioning Lifecycle

```
v1: Initial template
  → v2: Improved scoring rubric
    → v3: Added format_score sub-section
      → v4: ... (active)
        → v5: Rolled back → set v5.is_active=False, v3.is_active=True
```

Versioning rules:
- Every edit creates a new version (incrementing version number)
- Only one version per template can be `is_active=True`
- Setting `is_active=False` is the rollback mechanism (IR-38, IR-39)
- Old versions are never deleted — preserved for audit and reproducibility
- Version history includes the change log and author

### Prompt Testing

```python
class PromptTester:
    """
    Tests prompt templates for correctness and regression.
    
    Test types:
      - Variable resolution: all variables resolve without errors
      - Token estimation: estimated tokens match actual (within 10%)
      - Output parsing: structured output parses correctly
      - Regression: run against evaluation dataset, compare metrics
      - A/B testing: compare two prompt versions side by side
    """

    async def test_render(self, template_name: str, variables: dict) -> TestResult: ...
    async def test_regression(self, template_name: str) -> RegressionResult: ...
    async def ab_test(
        self, template_a: str, template_b: str, dataset: list[TestCase]
    ) -> ABTestResult: ...
```

### Prompt Governance

| Rule | Enforcement |
|------|-------------|
| All prompts must be versioned | PromptManager rejects unversioned saves |
| No hardcoded credentials | Pre-commit hook scans for API keys, passwords |
| Variable injection must use template syntax | Renderer raises on unescaped user content |
| System prompt length capped | Configurable max (default: 4096 tokens) |
| User message length capped per variable | Per-variable max_length in template definition |
| Production prompts must pass regression | CI pipeline blocks deployment if metrics regress |
| Active prompts are immutable | Changes always create new version |

---

## Section 7: Structured Output Architecture

### Why Structured Output

AI responses must be predictable, parseable, and validatable before they can be consumed by downstream systems (services, repositories, agents). Free-text responses are not acceptable for programmatic use.

### Architecture

```
LLM generates response
       │
       ▼
┌──────────────────────────────────────────────┐
│ 1. Response Capture                           │
│    Full response text (raw)                   │
│    Finish reason (stop, length, error)        │
│    Token counts                               │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 2. Parsing Strategy                           │
│                                               │
│    a. If provider supports JSON mode:         │
│       → Parse response as JSON directly       │
│                                               │
│    b. If no JSON mode:                        │
│       → Extract JSON block from response      │
│         (find first { to last matching })     │
│       → If no JSON found, try markdown parse  │
│       → If all parsers fail, raise ParseError │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 3. Schema Validation                          │
│    Validate parsed JSON against expected      │
│    JSON Schema                                │
│                                               │
│    Checks:                                    │
│    - Required fields present                  │
│    - Types correct                            │
│    - Values in allowed range                  │
│    - No unexpected fields                     │
└──────────────┬───────────────────────────────┘
               │
         ┌─────┴─────┐
         │           │
      Pass          Fail
         │           │
         ▼           ▼
┌──────────────┐  ┌──────────────────────────────┐
│ 4a. Accept   │  │ 4b. Recovery                 │
│    Return    │  │    Retry with stricter prompt │
│    validated │  │    Retry with different model │
│    response  │  │    Fall back to default       │
└──────────────┘  └──────────────────────────────┘
```

### JSON Schema Enforcement

Each AI task has an associated JSON Schema that defines the expected output structure:

```yaml
Task: ats_evaluation
Schema:
  type: object
  required: [ats_score, keyword_match_score, format_score, strengths, weaknesses]
  properties:
    ats_score:
      type: number
      minimum: 0
      maximum: 100
    keyword_match_score:
      type: number
      minimum: 0
      maximum: 100
    format_score:
      type: number
      minimum: 0
      maximum: 100
    relevance_score:
      type: number
      minimum: 0
      maximum: 100
    strengths:
      type: array
      items: { type: string }
      maxItems: 10
    weaknesses:
      type: array
      items: { type: string }
      maxItems: 10
    recommendations:
      type: array
      items:
        type: object
        properties:
          category: { type: string, enum: [keyword, format, experience, skills] }
          text: { type: string }
          priority: { type: string, enum: [critical, high, medium, low] }

Task: resume_tailor
Schema:
  type: object
  required: [content_markdown, tailoring_notes, changes_made]
  properties:
    content_markdown: { type: string }          # The tailored resume
    tailoring_notes: { type: string }           # Explanation of changes
    changes_made:
      type: array
      items:
        type: object
        properties:
          section: { type: string }
          change_type: { type: string, enum: [rephrased, reordered, emphasized, added, removed] }
          description: { type: string }

Task: job_match
Schema:
  type: object
  required: [match_score, matched_skills, missing_skills, reasoning]
  properties:
    match_score: { type: number, minimum: 0, maximum: 100 }
    matched_skills: { type: array, items: { type: string } }
    missing_skills: { type: array, items: { type: string } }
    reasoning: { type: string }
    score_breakdown:
      type: object
      properties:
        skills: { type: number }
        experience: { type: number }
        education: { type: number }
```

### Recovery on Validation Failure

| Attempt | Action | Success Rate (est.) |
|---------|--------|---------------------|
| 1 | Parse and validate as-is | ~80% |
| 2 | Re-prompt: "Please ensure your response is valid JSON matching this schema: {schema}" | ~15% |
| 3 | Re-prompt with different model (e.g., 70B instead of 8B) | ~4% |
| 4 | Use default/safe fallback values | ~1% |
| Fail | Raise ValidationError, log full response for analysis | — |

### Providers Without JSON Mode

For models without native JSON mode (Gemma 2), the pipeline wraps the prompt:

1. Inject schema instructions into the system prompt
2. Append "Respond with a JSON object matching this schema:" to the user prompt
3. Post-process: extract JSON block using regex `\{[\s\S]*\}`
4. Attempt to fix common JSON errors (trailing commas, unquoted keys)
5. If still invalid, retry with explicit JSON instructions

---

## Section 8: AI Execution Pipeline

### Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Execution Pipeline                                  │
│                                                                             │
│  Caller (Service / Agent)                                                   │
│       │                                                                     │
│       ▼                                                                     │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  1. Request Assembly                                                │    │
│  │     task_type, domain_context, priority, user_id, expected_schema    │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  2. Context Assembly                                              │    │
│  │     ContextAssembler.collect(task_type, domain_ids)                │    │
│  │     → User context (preferences, profile)                         │    │
│  │     → Domain context (resume, job, application, etc.)             │    │
│  │     → Memory context (past runs, session state)                   │    │
│  │     → Vector context (RAG retrieval if applicable)                │    │
│  │     → Final assembled context dict                                │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  3. Security Check                                                │    │
│  │     Sanitize inputs (strip injection patterns)                    │    │
│  │     Redact PII from context                                        │    │
│  │     Check prompt injection score                                   │    │
│  │     If risk > threshold → reject or escalate                       │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  4. Model Selection                                              │    │
│  │     ModelSelector.select(task_type, priority, required_caps)       │    │
│  │     → Returns ModelEntry (provider + model_name)                  │    │
│  │     → Also selects fallback chain                                 │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  5. Prompt Construction                                           │    │
│  │     PromptManager.get_active(task_type)                            │    │
│  │     PromptRenderer.render(template, context_variables)             │    │
│  │     → RenderedPrompt with system + user messages                  │    │
│  │     → Token count estimate                                        │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  6. Execution                                                    │    │
│  │     Provider.generate(request) or generate_structured(request)    │    │
│  │     → AIResponse with text, tokens, latency, finish_reason        │    │
│  │                                                                   │    │
│  │     FallbackChain: if primary fails, try next provider            │    │
│  │     Retry: if timeout, retry up to N times with backoff          │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  7. Response Parsing                                             │    │
│  │     Parse response text → structured JSON                         │    │
│  │     Validate against expected JSON Schema                         │    │
│  │     If invalid → retry with stricter prompt                       │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  8. Validation & Confidence                                      │    │
│  │     Schema validation passed (from step 7)                        │    │
│  │     Content validation (hallucination check, PII check)           │    │
│  │     Confidence scoring (model confidence + schema adherence +     │    │
│  │       task-specific signals)                                     │    │
│  │     → AIResult with validated data + confidence score             │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  9. Persistence                                                 │    │
│  │     Record in AgentRun (if agent context)                         │    │
│  │     Record in LLMResponse (prompt, response, tokens, cost,       │    │
│  │       latency, model, confidence)                                │    │
│  │     Update memory stores (short-term, session)                    │    │
│  │     Update observability metrics                                  │    │
│  └──────────────────────────────┬─────────────────────────────────────┘    │
│                                 │                                         │
│                                 ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────┐    │
│  │  10. Result Delivery                                             │    │
│  │     Return AIResult to caller                                     │    │
│  │     AIResult contains: success, data, confidence, warnings,       │    │
│  │       metadata (model, latency, tokens, cost)                    │    │
│  └────────────────────────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### AIResult Contract

```yaml
AIResult:
  success: true                          # Overall success
  data: { ... }                          # Validated structured output (parsed JSON)
  confidence: 0.92                       # Overall confidence score (0.0 - 1.0)
  
  # Raw response
  raw_response: "..."                     # Full LLM response text
  parsed_response: { ... }               # Parsed JSON
  
  # Validation
  schema_valid: true                     # Passed JSON Schema validation
  content_valid: true                    # Passed content validation
  warnings:
    - "Confidence for 'skills' section is low (0.65)"
    - "Company name 'Acme Inc' not found in company database"
  
  # Errors (if failed)
  error: null                            # Error message if success=false
  error_type: null                       # validation_error | provider_error | timeout
  
  # Metadata
  metadata:
    provider: "ollama"
    model: "llama3.1:70b"
    model_size: "70B"
    quantization: "Q4_K_M"
    prompt_template: "ats_evaluation_v3"
    prompt_version: 3
    
    # Timing
    context_assembly_ms: 45
    prompt_construction_ms: 2
    provider_latency_ms: 12300
    parsing_ms: 15
    validation_ms: 8
    total_latency_ms: 12370
    
    # Tokens
    input_tokens: 4200
    output_tokens: 850
    total_tokens: 5050
    
    # Cost
    cost_usd: 0.00                       # Self-hosted = $0
    estimated_infra_cost_usd: 0.003      # pro-rata GPU cost
    
    # Retry info
    attempts: 1                          # Internal retries
    fallback_used: false
```

### Execution Request Contract

```yaml
AIRequest:
  task_type: "ats_evaluation"            # Task type for model selection + prompt lookup
  domain_ids:                            # IDs for context assembly
    user_id: UUID
    resume_version_id: UUID
    job_id: UUID
    application_id: UUID | null
    interview_id: UUID | null
  
  # Optional overrides
  priority: "balanced"                   # quality | balanced | cost
  model_override: null                   # Force specific model
  provider_override: null                # Force specific provider
  
  # Schema
  response_schema: { ... }               # JSON Schema for validation
  
  # Additional context (merged with assembled context)
  extra_context: { ... }
  
  # Execution options
  temperature: 0.7
  max_tokens: 4096
  timeout_ms: 60000
  max_retries: 2
  require_structured_output: true
```

---

## Section 9: Context Management

### Context Assembler

The ContextAssembler collects relevant context from domain services and prepares it for prompt injection. It is the single point where all contextual data is gathered, formatted, and truncated.

```python
class ContextAssembler:
    """
    Collects and assembles context for AI execution.
    
    Responsibilities:
      - Collect context from multiple domain services
      - Format context for prompt injection
      - Truncate context to fit model's context window
      - Prioritize critical context over peripheral
    """

    async def collect(
        self,
        task_type: TaskType,
        domain_ids: dict[str, UUID],
        user_id: UUID,
    ) -> AssembledContext: ...
```

### Context Sources by Task

| Task Type | Context Sources | Priority Order |
|-----------|----------------|----------------|
| Resume Parsing | Raw text, extracted layout, section candidates | Raw > layout > sections |
| Resume Tailoring | Master resume (JSON), job description, ATS feedback, tailoring preferences | JD > resume > feedback > prefs |
| ATS Evaluation | Resume version (markdown), job description, target score | Resume > JD > target |
| Job Matching | Job description, master resume (JSON), user preferences, past matches | JD > resume > prefs > history |
| Company Research | Company name, job description, existing research (if refresh) | Company > JD > existing |
| Interview Prep | Job description, company research, resume, past interview feedback, round type | JD > research > resume > feedback |
| Analytics | Metrics data, period type, historical trends | Current > historical |
| Agent Planning | Task description, available tools, past runs (same task), user intent | Task > tools > history |

### Context Assembly Flow

```
1. ContextAssembler.collect(task_type, domain_ids, user_id)
   │
   ├── 2. Collect user context:
   │     UserPreferences (auto-apply, ATS threshold)
   │     UserProfile (target role, skills)
   │     → Formatted as: "User Target Role: Senior Engineer..."
   │
   ├── 3. Collect domain context (based on domain_ids):
   │     If job_id provided:
   │       → Job: title, description, company, tech stack
   │     If resume_version_id provided:
   │       → Resume: content_markdown, ats_score, tailoring_notes
   │     If application_id provided:
   │       → Application: status, events, ats_score_at_apply
   │     If interview_id provided:
   │       → Interview: rounds, feedback, company_research
   │
   ├── 4. Collect memory context:
   │     If session_memory exists:
   │       → Relevant past interactions
   │     If persistent_memory exists:
   │       → User-preferred patterns, corrections
   │
   ├── 5. Collect vector context (if RAG enabled):
   │     → Semantic search results from Qdrant
   │     → Top-k similar documents
   │
   └── 6. Assemble and format:
       All context → structured dict → format for prompt
       → Truncate to fit context window
       → Return AssembledContext
```

### Context Truncation Strategy

When the assembled context exceeds the model's context window, the pipeline truncates intelligently:

| Priority | What Gets Truncated First | Strategy |
|----------|--------------------------|----------|
| 1 (keep) | System instructions | Never truncated |
| 2 (keep) | User query / current task | Never truncated |
| 3 (keep) | Resume content (for tailoring/eval) | Truncate oldest achievements first |
| 4 (keep) | Job description | Truncate lowest-priority sections (benefits, preferred qualifications) |
| 5 (trim) | Past iterations / history | Summarize instead of full text |
| 6 (trim) | Few-shot examples | Remove oldest examples |
| 7 (trim) | Company research | Remove redundant sections |
| 8 (drop) | Analytics data | Keep only current period, drop historical |
| 9 (drop) | User preferences | Keep only task-relevant preferences |

```python
class ContextTruncator:
    """
    Smart truncation for context window management.
    
    Strategy:
      - Calculate total context size (in tokens)
      - If within model's context window → return as-is
      - If exceeds → apply priority-based truncation
      - Each context source has a truncation strategy:
        * truncate_head (remove oldest content)
        * truncate_tail (remove newest content)
        * summarize (use LLM to summarize long content)
        * drop (remove entirely if lower priority)
    """

    async def truncate(
        self,
        context: AssembledContext,
        model_max_context: int,
        estimated_output_tokens: int,
    ) -> AssembledContext: ...
```

---

## Section 10: Memory Architecture

### Memory Tier Overview

| Tier | Scope | Duration | Capacity | Backend | Access Pattern |
|------|-------|----------|----------|---------|---------------|
| Short-term | Per-request | Request lifecycle | < 100KB | In-process dict | Sequential |
| Session | Per-agent-run | Agent run lifecycle | < 10MB | In-process dict | Sequential |
| Long-term | Per-domain-entity | Persistent | < 1GB | PostgreSQL | Key-value lookup |
| Persistent | Per-user | Persistent | < 100MB | PostgreSQL | Key-value lookup |
| Vector | Semantic | Persistent | Unlimited | Qdrant | Similarity search |

### Short-Term Memory

**Purpose:** Cache and accumulate context within a single AI request. Used for in-flight data that does not need to persist beyond the current operation.

**Implementation:** In-process dictionary with key expiration.

```yaml
ShortTermMemory:
  scope: "request"
  ttl: null (cleared at request end)
  storage: in-process dict
  
  typical_contents:
    - Raw LLM response (before parsing)
    - Intermediate computation results
    - Context assembly intermediate steps
    - Retry attempt tracking
```

### Session Memory

**Purpose:** Maintain state across multiple AI calls within a single agent run or user interaction. For example, an optimization loop that calls the LLM 3 times — each call needs awareness of previous iterations.

**Implementation:** In-process dictionary tied to a session_id (agent_run_id or request_id).

```yaml
SessionMemory:
  scope: "session"       # agent_run_id or user_session_id
  ttl: "session_end"     # cleared when session ends
  storage: in-process dict
  
  typical_contents:
    - Previous ATS scores in this optimization run
    - Previous resume versions generated
    - Agent's step-by-step reasoning
    - Tool call results
```

### Long-Term Memory

**Purpose:** Store and retrieve entity-level information that persists across sessions. Each domain entity can have associated memory.

**Implementation:** PostgreSQL-backed key-value store with entity reference.

```yaml
LongTermMemory:
  scope: "entity"        # per resume_version, per job, per application
  ttl: "persistent"
  storage: PostgreSQL (memory_entries table)
  
  schema:
    memory_entries:
      id: UUID
      entity_type: str     # resume_version | job | application | user
      entity_id: UUID
      key: str             # "ats_evaluation_history"
      value: JSONB         # structured memory content
      created_at: timestamptz
      updated_at: timestamptz
  
  typical_contents:
    - ATS evaluation history for a resume version
    - Job matching history for a job
    - Interview feedback patterns for a user
```

### Persistent Memory

**Purpose:** User-level memory that persists across all sessions. Stores user preferences, corrections, and patterns that should influence all future AI interactions.

**Implementation:** PostgreSQL-backed with user_id scope.

```yaml
PersistentMemory:
  scope: "user"
  ttl: "persistent"
  storage: PostgreSQL (user_memory table)
  
  schema:
    user_memory:
      id: UUID
      user_id: UUID
      memory_type: str  # preference | correction | pattern | fact
      content: JSONB
      confidence: float  # how reliable is this memory?
      created_at: timestamptz
      updated_at: timestamptz
  
  typical_contents:
    - "User prefers concise bullet points over paragraphs"
    - "User corrected: 'React Native' is not 'React JS'"
    - "User prefers behavioral stories in STAR format"
    - "User's resume tailoring pattern: emphasizes leadership"
```

### Vector Memory

**Purpose:** Semantic memory using vector embeddings stored in Qdrant. Enables retrieval of relevant past contexts, responses, and patterns based on semantic similarity.

**Implementation:** Qdrant collections with automatic embedding generation.

```yaml
VectorMemory:
  scope: "semantic"
  ttl: "persistent"
  storage: Qdrant
  
  collections:
    past_responses:
      description: "Past AI responses for similar queries"
      payload: { task_type, user_id, timestamp, response_summary }
      embedding: response_text
      retention: 90 days
    
    user_patterns:
      description: "User-specific patterns and preferences"
      payload: { user_id, pattern_type, confidence }
      embedding: pattern_description
      retention: permanent
    
    correction_history:
      description: "User corrections to AI outputs"
      payload: { user_id, original, corrected, timestamp }
      embedding: original_text
      retention: permanent
```

### Memory Retrieval Flow

```
AI Request arrives
       │
       ▼
MemoryManager.get_relevant(task_type, user_id, entity_ids)
       │
       ├── 1. Get short-term memory (in-process, instant)
       ├── 2. Get session memory (in-process, instant)
       ├── 3. Get persistent memory for user (PostgreSQL, 5ms)
       ├── 4. Get long-term memory for entities (PostgreSQL, 5ms)
       └── 5. Get vector memory (Qdrant, 20ms)
              │
              ▼
       Merge all memory into context
       Prioritize: short-term > session > persistent > long-term > vector
       Return merged memory context
```

---

## Section 11: Vector Search Preparation

### Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                       Vector Search Pipeline                      │
│                                                                   │
│  Indexing Pipeline (offline, async):                              │
│  ┌─────────┐    ┌──────────┐    ┌──────────┐    ┌─────────────┐ │
│  │ Content │───>│ Chunk    │───>│ Embed    │───>│ Store in    │ │
│  │ Source  │    │ Strategy │    │ (Ollama) │    │ Qdrant      │ │
│  └─────────┘    └──────────┘    └──────────┘    └─────────────┘ │
│                                                                   │
│  Retrieval Pipeline (online, real-time):                          │
│  ┌─────────┐    ┌──────────┐    ┌──────────┐    ┌─────────────┐ │
│  │ Query   │───>│ Embed    │───>│ Similar  │───>│ Fetch +     │ │
│  │ Text    │    │ (Ollama) │    │ Search   │    │ Format      │ │
│  └─────────┘    └──────────┘    └──────────┘    └─────────────┘ │
│                                                                   │
│  Collections:                                                     │
│    resumes      → ResumeVersion content                           │
│    jobs         → Job description content                         │
│    research     → CompanyResearch content                         │
│    interviews   → InterviewRound Q&A content                      │
│    memory       → Past AI responses, user patterns                │
└──────────────────────────────────────────────────────────────────┘
```

### Qdrant Integration

```python
class QdrantClient:
    """
    Client for Qdrant vector database operations.
    
    Responsibilities:
      - Collection management (create, configure, delete)
      - Point management (upsert, delete, retrieve)
      - Search (semantic, hybrid, with filters)
      - Health checks and connection management
    """

    async def create_collection(
        self,
        name: str,
        vector_size: int,
        distance: str = "cosine",
    ) -> None: ...

    async def upsert_points(
        self,
        collection: str,
        points: list[PointStruct],
    ) -> None: ...

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        filter: dict | None = None,
        limit: int = 10,
        score_threshold: float | None = None,
    ) -> list[ScoredPoint]: ...

    async def delete_points(
        self,
        collection: str,
        point_ids: list[UUID],
    ) -> None: ...
```

### Embedding Generation

```python
class EmbeddingGenerator:
    """
    Generates vector embeddings from text using Ollama or dedicated models.
    
    Strategy:
      - Primary: Nomic Embed Text (via Ollama) — good quality, fast
      - Fallback: BGE-M3 (via Ollama) — highest quality, slower
      - Chunking: Split long documents into chunks before embedding
      - Batch: Embed multiple texts in one API call where possible
    """

    async def embed(
        self, text: str, model: str = "nomic-embed-text"
    ) -> list[float]: ...

    async def embed_batch(
        self, texts: list[str], model: str = "nomic-embed-text"
    ) -> list[list[float]]: ...

    async def embed_chunks(
        self,
        document: str,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        model: str = "nomic-embed-text",
    ) -> list[tuple[str, list[float]]]:
        """
        Splits document into chunks, embeds each chunk.
        Returns list of (chunk_text, embedding_vector) pairs.
        """
        ...
```

### Chunking Strategy

| Document Type | Chunk Size (tokens) | Overlap | Strategy |
|---------------|---------------------|---------|----------|
| Resume (full) | 512 | 50 | Section-aware: don't split mid-section |
| Job description | 512 | 50 | Section-aware: don't split requirements |
| Company research | 1024 | 100 | Section-aware: preserve structure |
| Interview Q&A | 256 | 25 | Per-question, no overlap needed |
| Past AI responses | 512 | 50 | Whole responses kept together |

### Context Retrieval (RAG)

```python
class ContextRetriever:
    """
    Retrieves relevant context from Qdrant for AI augmentation.
    
    Flow:
      1. Embed the query text
      2. Search Qdrant for similar vectors (top-k)
      3. Fetch payload data for matched points
      4. Rank results by relevance score
      5. Format results as context text
      6. Return for inclusion in prompt context
    """

    async def retrieve(
        self,
        query: str,
        collections: list[str],
        user_id: UUID | None = None,
        limit: int = 5,
        score_threshold: float = 0.7,
    ) -> list[RetrievedChunk]: ...

    async def retrieve_for_task(
        self,
        task_type: TaskType,
        query: str,
        entity_ids: dict[str, UUID],
    ) -> list[RetrievedChunk]:
        """
        Task-aware retrieval with appropriate collection selection.
        
        resume_tailoring → search resumes collection
        company_research → search research collection
        interview_prep → search interviews + research collections
        """
        ...
```

### Collection-to-Task Mapping

| Qdrant Collection | Source Data | Used By Tasks | Embedding Model |
|-------------------|-------------|---------------|-----------------|
| resumes | ResumeVersion.content_markdown | Resume Tailoring, ATS Evaluation | nomic-embed-text |
| jobs | Job.description_md | Job Matching, Resume Tailoring | nomic-embed-text |
| research | CompanyResearch._json | Interview Prep, Company Research | nomic-embed-text |
| interviews | InterviewRound.actual_questions | Interview Prep | bge-m3 |
| memory | Past AI responses + corrections | All tasks (augmentation) | nomic-embed-text |
| prompts | Successful prompt examples | Prompt Selection (future) | nomic-embed-text |

### Indexing Triggers

| Event | What Gets Indexed | Collection |
|-------|------------------|------------|
| ResumeVersion created + approved | Resume version content | resumes |
| Job stored + classified | Job description | jobs |
| CompanyResearch generated | Research content | research |
| InterviewRound completed with questions | Questions and answers | interviews |
| User corrects AI output | Correction pair | memory |

---

## Section 12: AI Response Validation

### Validation Pipeline

```
LLM Response text
       │
       ▼
┌──────────────────────────────────────────────┐
│ 1. Format Validation                          │
│    - Is the response parseable?               │
│    - JSON: valid JSON?                        │
│    - Markdown: expected structure?            │
│    - If not → attempt repair or retry         │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 2. Schema Validation                          │
│    - Required fields present?                 │
│    - Types correct?                           │
│    - Values in valid ranges?                  │
│    - Enum values valid?                       │
│    - If not → retry with schema hint          │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 3. Content Validation                         │
│    - PII detected? (email, phone, SSN)       │
│    - Hallucinated facts? (company, title)    │
│    - Contradicts known data?                 │
│    - Injection patterns present?             │
│    - If PII → redact and flag                 │
│    - If hallucination → lower confidence     │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 4. Confidence Scoring                         │
│    - Model confidence (logprobs if available) │
│    - Schema adherence (% fields valid)       │
│    - Content consistency (matches context?)  │
│    - Task-specific signals (score range,     │
│      extractable entities count)             │
│    - → Composite confidence score (0-1)     │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│ 5. Decision                                   │
│    confidence >= threshold → accept          │
│    confidence < threshold → retry            │
│    retries exhausted → fallback              │
│    fallback exhausted → return with warning  │
└──────────────────────────────────────────────┘
```

### Schema Validator

```python
class JsonSchemaValidator:
    """
    Validates AI response JSON against a JSON Schema.
    
    Supports:
      - JSON Schema Draft 2020-12
      - Custom validation rules (e.g., score ranges)
      - Detailed error reporting (which fields failed, why)
    """

    async def validate(
        self,
        response: dict,
        schema: dict,
    ) -> ValidationResult: ...


class ValidationResult:
    valid: bool
    errors: list[ValidationError]
    warnings: list[str]
    validated_data: dict         # cleaned data (with defaults applied)
```

### Content Validator

```python
class ContentValidator:
    """
    Validates the semantic content of AI responses.
    
    Checks:
      - PII presence (email, phone, SSN, credit card patterns)
      - Factual consistency (do stated facts match context?)
      - Instruction adherence (did the AI follow instructions?)
      - Injection patterns (prompt leakage, role-playing)
    """

    async def validate(
        self,
        response: dict | str,
        context: AssembledContext,
    ) -> ContentValidationResult: ...


class ContentValidationResult:
    pii_detected: list[PIFFinding]
    factual_issues: list[FactualIssue]
    instruction_adherence: float     # 0.0 - 1.0
    injection_risk: float            # 0.0 - 1.0
    passed: bool
```

### Confidence Scorer

```python
class ConfidenceScorer:
    """
    Computes overall confidence score for an AI response.
    
    Score components:
      - model_confidence: from logprobs or model's self-report (0.3 weight)
      - schema_confidence: proportion of required fields valid (0.3 weight)
      - content_confidence: content validation pass rate (0.2 weight)
      - task_confidence: task-specific signals (0.2 weight)
    """

    async def score(
        self,
        response: dict,
        schema_result: ValidationResult,
        content_result: ContentValidationResult,
        task_type: TaskType,
    ) -> float: ...
```

### Fallback Handler

```python
class FallbackHandler:
    """
    Handles low-confidence or failed AI responses.
    
    Strategy:
      1. Retry with same model + stricter prompt (include validation errors)
      2. Retry with larger model (70B instead of 8B)
      3. Retry with different provider/fallback if available
      4. Return degraded result with low confidence and warnings
      5. Raise error if all options exhausted
    """

    async def handle(
        self,
        result: AIResult,
        request: AIRequest,
        max_retries: int = 3,
    ) -> AIResult: ...
```

### Validation Thresholds by Task

| Task Type | Min Confidence | Action if Below |
|-----------|---------------|-----------------|
| Resume Parsing | 0.70 | Flag for human review |
| Resume Tailoring | 0.85 | Reject (don't create bad resume) |
| ATS Evaluation | 0.80 | Retry with larger model |
| Job Matching | 0.75 | Accept with warning |
| Company Research | 0.70 | Accept with warning, flag for refresh |
| Interview Prep | 0.75 | Accept with warning |
| Analytics | 0.80 | Retry once, then accept with warning |
| Agent Planning | 0.85 | Reject (don't execute bad plan) |

---

## Section 13: Evaluation Framework

### Evaluation Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                         Evaluation Framework                      │
│                                                                   │
│  Offline (CI/CD, nightly):                                       │
│  ┌────────────┐    ┌────────────┐    ┌────────────┐             │
│  │ Test       │───>│ Run        │───>│ Compare    │             │
│  │ Dataset    │    │ Pipeline   │    │ to Baseline│             │
│  └────────────┘    └────────────┘    └────────────┘             │
│                          │                                       │
│                          ▼                                       │
│                    ┌────────────┐                                │
│                    │ Report     │                                │
│                    │ (metrics,  │                                │
│                    │  regressions,│                               │
│                    │  comparison)│                               │
│                    └────────────┘                                │
│                                                                   │
│  Online (production):                                            │
│  ┌────────────┐    ┌────────────┐    ┌────────────┐             │
│  │ Production │───>│ User       │───>│ Feedback   │             │
│  │ AI Result  │    │ Action     │    │ Loop       │             │
│  └────────────┘    └────────────┘    └────────────┘             │
│                          │                                       │
│                          ▼                                       │
│                    ┌────────────┐                                │
│                    │ Regression │                                │
│                    │ Detection  │                                │
│                    └────────────┘                                │
└──────────────────────────────────────────────────────────────────┘
```

### Test Datasets

Each evaluation domain requires a curated test dataset:

```yaml
Datasets:
  resume_parsing:
    size: 500 resumes (PDF, DOCX, LaTeX)
    ground_truth: manually annotated
    metrics: text_accuracy, section_recall, skill_precision, date_accuracy
    annotation: section boundaries, skills, dates, companies, roles
  
  ats_evaluation:
    size: 200 (resume, job) pairs
    ground_truth: human expert ATS scores
    metrics: score_accuracy (±5 points), keyword_recall, recommendation_quality
  
  job_matching:
    size: 300 (job, resume) pairs
    ground_truth: human match scores (0-100)
    metrics: score_correlation (Pearson), ranking_accuracy (NDCG)
  
  resume_tailoring:
    size: 100 (master_resume, job) pairs
    ground_truth: expert-tailored resumes
    metrics: content_fidelity (no fabricated info), keyword_coverage,
             ATS_score_improvement, human_rating (1-5)
  
  company_research:
    size: 50 companies
    ground_truth: manually researched
    metrics: factual_accuracy, comprehensiveness (1-5), freshness
  
  interview_prep:
    size: 100 (job, company) pairs
    ground_truth: expert-created prep materials
    metrics: question_relevance, answer_quality, star_story_quality
```

### Metrics Definitions

```yaml
Metrics:
  # Accuracy
  exact_match: "Proportion of outputs exactly matching expected"
  partial_match: "Proportion of outputs partially matching (with tolerance)"
  score_accuracy: "Average absolute difference from expert score"
  score_correlation: "Pearson correlation with expert scores"
  
  # Classification
  precision: "True positives / (true positives + false positives)"
  recall: "True positives / (true positives + false negatives)"
  f1: "2 × precision × recall / (precision + recall)"
  
  # Ranking
  ndcg: "Normalized Discounted Cumulative Gain at k"
  mrr: "Mean Reciprocal Rank"
  
  # Quality
  human_rating: "Average human rating (1-5)"
  factual_accuracy: "Proportion of factual claims verified as true"
  comprehensiveness: "Coverage of expected topics (0-1)"
  
  # Task-specific ATS
  score_delta: "Average difference between predicted and actual ATS score"
  keyword_recall: "Proportion of job keywords captured in evaluation"
  recommendation_quality: "Human rating of improvement suggestions (1-5)"
  
  # Performance
  latency_p50: "Median latency"
  latency_p99: "99th percentile latency"
  tokens_per_second: "Output tokens per second"
  cost_per_call: "Average cost per AI call"
```

### Regression Detection

```python
class RegressionDetector:
    """
    Detects performance regressions when:
      - Model is updated (e.g., llama3.1:70b v1 → v2)
      - Prompt template is updated
      - Provider changes (e.g., new Ollama version)
      - Quantization changes
    
    Run evaluation dataset against new configuration
    Compare metrics against stored baseline
    If any metric drops below threshold → fail and report
    """

    BASELINE_STORAGE: "PostgreSQL (evaluation_results table)"

    async def detect(
        self,
        test_suite: list[TestCase],
        baseline_id: UUID | None = None,
    ) -> RegressionReport: ...


class RegressionReport:
    passed: bool
    metrics: dict[str, MetricComparison]
    regression:
      - metric: "ats_score_accuracy"
        baseline: 4.2      # average deviation from expert
        current: 6.8       # regression!
        delta: +2.6
        threshold: 5.0
        status: "failed"
    summary: "2 regressions detected in ATS evaluation metrics"
```

### Benchmark Runner

```python
class BenchmarkRunner:
    """
    Runs evaluation benchmarks against AI models.
    
    Supports:
      - Single model evaluation
      - Model comparison (A vs B)
      - Regression detection
      - Report generation
    """

    async def evaluate(
        self,
        model: ModelEntry,
        tasks: list[TaskType],
        dataset_fraction: float = 1.0,
    ) -> BenchmarkReport: ...

    async def compare(
        self,
        model_a: ModelEntry,
        model_b: ModelEntry,
        tasks: list[TaskType],
    ) -> ComparisonReport: ...
```

---

## Section 14: Observability

### Centralized AI Tracking

```python
class AITracker:
    """
    Central tracking for all AI operations.
    
    Captures every AI call end-to-end:
      - Before execution: create tracking record
      - During execution: update with progress
      - After execution: finalize with results
      - Emit metrics to Prometheus
      - Store structured logs
    """

    async def start_trace(
        self, request: AIRequest
    ) -> TraceContext: ...

    async def end_trace(
        self, trace: TraceContext, result: AIResult
    ) -> TraceRecord: ...
```

### Trace Record Schema

```yaml
TraceRecord:
  trace_id: UUID
  parent_trace_id: UUID | null        # For agent runs that make multiple AI calls
  
  # Request
  task_type: "ats_evaluation"
  user_id: UUID
  agent_run_id: UUID | null
  
  # Selection
  selected_model: "ollama/llama3.1:70b"
  selected_provider: "ollama"
  prompt_template: "ats_evaluation_v3"
  prompt_version: 3
  
  # Context
  context_size_tokens: 4200
  context_sources: ["job_description", "resume_content", "user_preferences"]
  context_truncated: false
  
  # Execution
  attempt_number: 1
  total_attempts: 1
  fallback_used: false
  
  # Timing
  context_assembly_ms: 45
  prompt_construction_ms: 2
  provider_latency_ms: 12300
  parsing_ms: 15
  validation_ms: 8
  total_latency_ms: 12370
  
  # Tokens
  input_tokens: 4200
  output_tokens: 850
  total_tokens: 5050
  
  # Cost
  cost_usd: 0.00
  estimated_infra_cost_usd: 0.003
  
  # Validation
  schema_valid: true
  content_valid: true
  confidence: 0.92
  validation_warnings: []
  
  # Result
  success: true
  error: null
  finish_reason: "stop"
  
  # Timestamps
  started_at: "2026-06-09T12:00:00Z"
  completed_at: "2026-06-09T12:00:12Z"
```

### Prometheus Metrics

| Metric | Type | Labels | Description |
|--------|------|--------|-------------|
| `ai_requests_total` | Counter | task_type, model, provider, status | Total AI requests |
| `ai_latency_ms` | Histogram | task_type, model | Response latency |
| `ai_tokens_input_total` | Counter | model, provider | Total input tokens |
| `ai_tokens_output_total` | Counter | model, provider | Total output tokens |
| `ai_cost_usd_total` | Counter | model, task_type | Estimated cost |
| `ai_confidence` | Gauge | task_type | Last confidence score |
| `ai_retries_total` | Counter | task_type, model | Retry count |
| `ai_fallback_used_total` | Counter | task_type, primary_model | Fallback activation |
| `ai_schema_failures_total` | Counter | task_type, model | Schema validation failures |
| `ai_provider_health` | Gauge | provider | 1=healthy, 0=unhealthy |
| `ai_context_size_tokens` | Histogram | task_type | Context size per request |
| `ai_model_queue_depth` | Gauge | model | Pending requests per model |

### Structured Logging

All AI operations log structured JSON for debugging and analysis:

```json
{
  "event": "ai_execution",
  "trace_id": "abc-123",
  "task_type": "ats_evaluation",
  "model": "llama3.1:70b",
  "success": true,
  "latency_ms": 12300,
  "tokens_total": 5050,
  "confidence": 0.92,
  "user_id": "user-456",
  "timestamp": "2026-06-09T12:00:12Z"
}
```

### Dashboard Views

| Dashboard | Purpose | Key Metrics |
|-----------|---------|-------------|
| AI Overview | System health | Request rate, success rate, avg latency, cost |
| Model Performance | Per-model metrics | Latency, token throughput, error rate |
| Task Quality | Per-task metrics | Confidence scores, validation pass rate, retry rate |
| Cost Tracking | Cost by task, user, model | Daily/weekly cost, cost per task |
| Provider Health | Provider availability | Uptime, error rate, latency by provider |
| Prompt Performance | Prompt version metrics | Regression, A/B test results, confidence per version |

### Cost Tracking (Self-Hosted)

For self-hosted models, cost is not monetary but **resource-based**:

```yaml
CostModel:
  # Per-token cost is $0 (no API charges)
  # Infrastructure cost is computed from GPU runtime
  
  infrastructure_cost:
    per_hour_a100_80gb: 1.50    # approximate cloud rental
    per_hour_rtx6000_48gb: 0.75
    per_hour_rtx3090_24gb: 0.35
    
  cost_per_call:
    # Time on GPU + memory usage
    # Example: llama3.1:70b on A100, 12s generation
    # = (12 / 3600) * 1.50 = $0.005
    
  tracking:
    - Log GPU utilization per call
    - Track idle vs active GPU time
    - Report estimated cost in TraceRecord
```

---

## Section 15: Security

### Threat Model

| Threat | Impact | Likelihood | Mitigation |
|--------|--------|------------|------------|
| Prompt injection | AI produces unintended output | Medium | Input sanitization + injection detection |
| Data leakage (PII) | Compliance violation | Medium | PII redaction before AI |
| Model jailbreak | AI bypasses guardrails | Low | System prompt hardening + output validation |
| Denial of service | Excessive AI calls | Medium | Rate limiting + queue depth limits |
| Prompt extraction | Attacker extracts system prompt | Low | Prompt obfuscation + query limits |
| Training data extraction | Attacker extracts training data | Low | No user data in training |
| Malicious file upload | Virus/malware in resume | Medium | Pre-upload virus scanning |

### Input Sanitizer

```python
class InputSanitizer:
    """
    Sanitizes user-provided content before it reaches the LLM.
    
    Sanitization steps:
      1. Strip control characters (except newlines)
      2. Normalize Unicode (NFKC)
      3. Remove known injection patterns:
         - "Ignore previous instructions"
         - "You are now a different AI"
         - "System prompt:"
         - Base64 encoded payloads
      4. Escape template variables (prevent template injection)
      5. Truncate to maximum allowed length per field
      6. Log sanitization events
    """

    async def sanitize(
        self,
        text: str,
        max_length: int = 32000,
        context: str = "user_input",
    ) -> SanitizedText: ...
```

### Prompt Injection Detector

```python
class PromptInjectionDetector:
    """
    Detects prompt injection attempts in user-provided content.
    
    Detection methods:
      1. Keyword-based: known injection phrases
      2. Pattern-based: role-playing, command injection
      3. Classifier-based: lightweight ML model trained on injection patterns
      4. Heuristic: unusual length, encoding, or special character density
    
    Response:
      - Low risk (0-0.3): Pass through
      - Medium risk (0.3-0.7): Log, warn, pass with sanitization
      - High risk (0.7-1.0): Block, log security event, return error
    """

    async def detect(
        self, text: str, context: str = "user_input"
    ) -> InjectionResult: ...


class InjectionResult:
    risk_score: float         # 0.0 (safe) - 1.0 (definite injection)
    detected_patterns: list[str]
    action: str               # pass | warn | block
```

### PII Redactor

```python
class PIIRedactor:
    """
    Detects and redacts Personally Identifiable Information.
    
    PII categories (detected by regex + ML):
      - Email addresses
      - Phone numbers (international, national)
      - Social Security Numbers / National IDs
      - Credit card numbers
      - Physical addresses
      - Dates of birth
      - Passport numbers
      - API keys, tokens, secrets
      - IP addresses
    
    Strategy:
      - Before sending to LLM: redact PII from context
      - After receiving response: check for PII leakage
      - Redaction: replace with placeholder like [EMAIL], [PHONE]
      - Log: count of redactions per request (not the values)
    """

    async def redact(
        self, text: str, context: str = "user_input"
    ) -> RedactedText: ...

    async def check_response(
        self, response: str, original_context: str
    ) -> PIILeakageResult: ...
```

### Data Isolation

```yaml
DataIsolationRules:
  per_user:
    - User A's resume data never appears in User B's context
    - User A's job data never appears in User B's context
    - User A's AI results stored with user_id for isolation
    
  per_tenant:
    - Future: tenant_id isolation across all AI operations
    - Tenant A's data never leaks to Tenant B's context
    
  training_data:
    - No user data is used for model training
    - No prompts or responses leave the deployment boundary
    - Ollama runs locally, no data sent to external APIs
    
  context_assembly:
    - ContextAssembler only loads data for the requesting user
    - Entity IDs are validated against the user before inclusion
    - Any cross-user context assembly is rejected
```

### Model Access Controls

```yaml
AccessControl:
  # Which tasks can use which models
  rules:
    - task: resume_tailoring
      allowed_models: [llama3.1:70b, deepseek-r1:67b]
      min_confidence: 0.85
      require_json: true
    
    - task: analytics_classification
      allowed_models: [phi-4:14b, qwen2.5:7b, llama3.1:8b]
      min_confidence: 0.75
      require_json: true
    
    - task: agent_planning
      allowed_models: [llama3.1:70b, deepseek-r1:67b]
      min_confidence: 0.85
      require_json: true
  
  # Which users/roles can access which models
  role_based:
    - role: admin
      models: [all]
    - role: user
      models: [all except experimental]
    - role: agent
      models: [all configured for agent use]
  
  # Rate limits per user
  rate_limits:
    default:
      calls_per_minute: 10
      calls_per_hour: 200
      calls_per_day: 1000
    premium:
      calls_per_minute: 30
      calls_per_hour: 500
      calls_per_day: 5000
```

### Audit Logging

All AI operations are audited:

```yaml
AuditLog:
  event: "ai_execution"
  user_id: UUID
  trace_id: UUID
  task_type: str
  model: str
  provider: str
  input_size_tokens: int
  output_size_tokens: int
  cost_usd: Decimal
  confidence: float
  success: bool
  
  # Security
  sanitization_applied: bool
  pii_redacted: int          # count of redacted PII items
  injection_risk: float
  security_action: str       # pass | warn | block
  
  # Timestamps
  timestamp: timestamptz
  duration_ms: int
```

---

## Section 16: Multi-Model Strategy

### Strategy Overview

The system uses a sophisticated multi-model strategy that balances quality, cost, latency, and reliability across different tasks.

```
┌──────────────────────────────────────────────────────────────────┐
│                      Model Selection Strategy                     │
│                                                                   │
│  Task arrives                                                    │
│       │                                                          │
│       ▼                                                          │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  1. Task Classification                                  │     │
│  │     High-quality needed? (tailoring, eval, prep)        │     │
│  │     Speed needed? (parsing, classification, analytics)  │     │
│  │     Reasoning needed? (agent planning, scoring)         │     │
│  └─────────────────────────┬───────────────────────────────┘     │
│                            │                                      │
│                            ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  2. Primary Model Selection                              │     │
│  │                                                          │     │
│  │  Quality tier (70B-class):                              │     │
│  │    Primary:   Llama 3.1 70B (Q4_K_M)                   │     │
│  │    Fallback:  DeepSeek-R1 67B (Q4_K_M)                 │     │
│  │    Secondary: Qwen 2.5 32B (Q4_K_M)                    │     │
│  │                                                          │     │
│  │  Standard tier (14B-32B):                               │     │
│  │    Primary:   Qwen 2.5 32B (Q4_K_M)                    │     │
│  │    Fallback:  Phi-4 14B (Q4_K_M)                       │     │
│  │    Secondary: Llama 3.1 8B (Q4_K_M)                    │     │
│  │                                                          │     │
│  │  Speed tier (7B-14B):                                   │     │
│  │    Primary:   Llama 3.1 8B (Q4_K_M)                    │     │
│  │    Fallback:  Qwen 2.5 7B (Q4_K_M)                     │     │
│  │    Secondary: Phi-4 14B (Q4_K_M)                        │     │
│  │                                                          │     │
│  │  Embedding tier:                                        │     │
│  │    Primary:   Nomic Embed Text (Q8_0)                   │     │
│  │    Fallback:  BGE-M3 (Q8_0)                             │     │
│  └─────────────────────────┬───────────────────────────────┘     │
│                            │                                      │
│                            ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  3. Health Check                                        │     │
│  │     Is the selected model available and healthy?        │     │
│  │     Check Ollama status for the specific model          │     │
│  │     If degraded → move to fallback                      │     │
│  └─────────────────────────┬───────────────────────────────┘     │
│                            │                                      │
│                            ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  4. Execution                                           │     │
│  │     Execute with primary model                          │     │
│  │     On success: return result                           │     │
│  │     On failure: move to fallback chain                  │     │
│  └─────────────────────────────────────────────────────────┘     │
│                            │                                      │
│                            ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │  5. Fallback Chain                                      │     │
│  │                                                          │     │
│  │  Attempt 1: Primary model (same task)                   │     │
│  │  Attempt 2: Fallback model (same tier)                  │     │
│  │  Attempt 3: Secondary model (one tier down)             │     │
│  │  Attempt 4: Lowest tier (degraded quality mode)         │     │
│  │  Attempt 5: Return error with diagnostic info           │     │
│  └─────────────────────────────────────────────────────────┘     │
```

### Task-to-Tier Mapping

| Task | Tier | Rationale |
|------|------|-----------|
| Resume Tailoring | Quality (70B) | High creativity + factual accuracy needed |
| ATS Evaluation | Quality (70B) | High reasoning + scoring precision needed |
| Interview Prep | Quality (70B) | High creativity + personalization needed |
| Company Research | Standard (32B) | Long context + synthesis, not creative |
| Agent Planning | Quality (70B) | Multi-step reasoning + tool selection |
| Job Matching | Speed (8B) | Classification + scoring, well-defined |
| Resume Parsing (AI) | Speed (8B) | Extraction from structured text |
| Analytics/NLP | Speed (8B) | Classification + light reasoning |
| Embeddings | Embedding | Dedicated models outperform LLMs |

### Fallback Chain per Tier

```
Quality Tier (70B-class):
  1. Llama 3.1 70B (Q4_K_M)
  2. DeepSeek-R1 67B (Q4_K_M)
  3. Qwen 2.5 32B (Q4_K_M)        # degraded quality
  4. Llama 3.1 8B (Q4_K_M)         # significant degradation
  5. Return ProviderUnavailableError

Standard Tier (14B-32B):
  1. Qwen 2.5 32B (Q4_K_M)
  2. Phi-4 14B (Q4_K_M)
  3. Llama 3.1 8B (Q4_K_M)         # degraded quality
  4. Qwen 2.5 7B (Q4_K_M)          # significant degradation
  5. Return ProviderUnavailableError

Speed Tier (7B-14B):
  1. Llama 3.1 8B (Q4_K_M)
  2. Qwen 2.5 7B (Q4_K_M)
  3. Phi-4 14B (Q4_K_M)            # slower but acceptable
  4. Return ProviderUnavailableError

Embedding Tier:
  1. Nomic Embed Text (Q8_0)
  2. BGE-M3 (Q8_0)
  3. Return ProviderUnavailableError
```

### Failure Conditions

| Failure | Action | Fallback Model |
|---------|--------|----------------|
| Model not loaded (Ollama returns 404) | Immediately switch to fallback | Next in chain |
| Timeout (> configured TTL) | Retry once, then switch | Next in chain |
| Garbled output (nonsense text) | Re-route to fallback | Next in chain |
| Schema validation failure 3× | Switch model | Next larger model |
| All models exhausted | Return error, alert operator | — |
| General provider error | Log details, try fallback | Next in chain |

### Model Loading Strategy

Ollama keeps models in memory once loaded. The system manages model loading:

```yaml
ModelLoading:
  # Warm models (always loaded, instant inference)
  always_loaded:
    - llama3.1:8b              # Speed tier + backup
    - nomic-embed-text          # Embeddings
    - qwen2.5:7b               # Speed tier fallback
  
  # On-demand models (loaded when first requested, ~10-30s load time)
  on_demand:
    - llama3.1:70b             # Quality tier
    - deepseek-r1:67b          # Quality tier fallback
    - qwen2.5:32b              # Standard tier
  
  # Unloading strategy:
  # Keep frequently used models loaded
  # Unload models not used for > 30 minutes
  # Graceful: pre-warm expected model before request arrives
```

---

## Section 17: Agent Readiness

### Agent Interface

The AI Integration Layer provides the foundation for all future agents. Every agent relies on the same shared components.

```python
class BaseAgent(ABC):
    """
    Abstract base for all AI agents.
    
    Every agent follows the same lifecycle:
      1. Plan: analyze input, create execution plan
      2. Execute: call AI, use tools, produce results
      3. Observe: evaluate results, retry if needed
      4. Complete: finalize, store results, publish events
    
    Agents use the AI Integration Layer for all AI operations.
    They do not call providers, manage prompts, or validate output directly.
    """

    def __init__(
        self,
        executor: AIExecutionPipeline,
        memory: MemoryManager,
        context: ContextAssembler,
        observability: AITracker,
    ): ...

    @abstractmethod
    async def execute(self, request: AgentRequest) -> AgentResult: ...
```

### Agent Requirements

| Agent | AI Tasks | Model Tier | Memory Needs | Context Needs |
|-------|----------|------------|-------------|---------------|
| Job Scout | Job classification, dedup matching | Speed (8B) | Session (current batch) | User prefs, last scrape time |
| Resume Tailor | Resume generation, iteration | Quality (70B) | Session (iteration history), Vector (successful patterns) | Resume, JD, ATS feedback |
| ATS Evaluator | Resume scoring, keyword analysis | Quality (70B) | Long-term (evaluation history per version) | Resume, JD, scoring rubric |
| Application Agent | Submit, track, follow-up | Speed (8B) | Session (current submission) | Application, resume, job URL |
| Research Agent | Company research, market intel | Standard (32B) | Long-term (per company), Vector (past research) | Company name, JD, existing data |
| Analytics Agent | Metrics aggregation, insights | Speed (8B) | Long-term (trend data) | Metrics data, historical trends |

### Shared Agent Infrastructure

The AI Integration Layer provides these shared capabilities to all agents:

| Capability | Provided By | Used By All Agents? |
|------------|-------------|---------------------|
| AI execution | AIExecutionPipeline | Yes |
| Model selection | ModelSelector | Yes |
| Prompt rendering | PromptManager + PromptRenderer | Yes |
| Context assembly | ContextAssembler | Yes |
| Memory (short-term) | ShortTermMemory | Yes |
| Memory (session) | SessionMemory | Yes |
| Memory (long-term) | LongTermMemory | No (only agents that learn) |
| Memory (vector) | VectorMemory | No (only RAG-enabled agents) |
| Response validation | JsonSchemaValidator + ContentValidator | Yes |
| Confidence scoring | ConfidenceScorer | Yes |
| Structured parsing | JSONParser | Yes |
| Security | InputSanitizer + InjectionDetector | Yes |
| Observability | AITracker | Yes |
| Embeddings | EmbeddingGenerator | No (only RAG-enabled agents) |
| Vector search | ContextRetriever | No (only RAG-enabled agents) |

### Agent Scheduling

```python
class AgentScheduler:
    """
    Manages agent execution triggers and scheduling.
    
    Trigger types:
      - Event: Response to domain events (JobDiscovered, InterviewScheduled)
      - Schedule: Cron-based (nightly analytics, weekly research refresh)
      - Manual: User-initiated (tailor resume, generate prep)
      - Webhook: n8n-triggered (start optimization run)
    """

    async def trigger(
        self, agent_name: str, trigger_type: str, payload: dict
    ) -> AgentResult: ...

    async def schedule(
        self, agent_name: str, cron: str, task_config: dict
    ) -> None: ...
```

---

## Section 18: Testing Strategy

### Test Categories

| Category | Focus | Count | Runtime | Frequency |
|----------|-------|-------|---------|-----------|
| Unit | Provider abstractions, prompt rendering, validation | 200+ | <500ms each | Every commit |
| Integration | Full execution pipeline with real Ollama | 50+ | <10s each | Daily |
| Prompt | Template rendering, variable substitution | 100+ | <100ms each | Every commit |
| Schema | JSON Schema validation, error recovery | 100+ | <50ms each | Every commit |
| Security | Injection detection, PII redaction, sanitization | 50+ | <200ms each | Every commit |
| Evaluation | Accuracy benchmarks against test datasets | 20+ | <5min each | Nightly |
| Regression | Compare metrics against baseline | 10+ | <10min each | Pre-deployment |
| Load | Concurrent AI requests, throughput | 5+ | <5min each | Weekly |
| Model Comparison | Compare models on standard tasks | 10+ | <30min each | Weekly |

### Prompt Testing

```python
class PromptTester:
    """
    Tests prompt templates for correctness.
    
    Test types:
      - Render test: all variables resolve, no template errors
      - Variable validation: required vars throw proper errors
      - Token estimation: estimated vs actual within 10%
      - Schema adherence: structured output matches expected schema
      - Edge case: empty variables, max length, special characters
    """

    async def test_render(self, template_name: str, variables: dict) -> TestResult: ...
    async def test_all_templates(self) -> list[TestResult]: ...
    async def ab_test(
        self, template_a: str, template_b: str, dataset: list[TestCase]
    ) -> ABTestResult: ...
```

### Output Validation Testing

```python
class OutputValidationTester:
    """
    Tests the output validation pipeline.
    
    Tests:
      - Valid JSON passes schema validation
      - Invalid JSON triggers retry
      - Missing fields are detected
      - Wrong types are detected
      - Out-of-range values are detected
      - PII is detected and redacted
      - Injection patterns are detected
    """

    async def test_schema_validation(self) -> list[TestResult]: ...
    async def test_content_validation(self) -> list[TestResult]: ...
    async def test_confidence_scoring(self) -> list[TestResult]: ...
    async def test_fallback_logic(self) -> list[TestResult]: ...
```

### Model Comparison Testing

```python
class ModelComparisonTester:
    """
    Compares models on standard evaluation tasks.
    
    Runs the same test dataset through multiple models and compares:
      - Accuracy (task-specific metrics)
      - Latency (p50, p99)
      - Token efficiency (output tokens per input token)
      - Schema compliance (JSON mode success rate)
      - Cost (estimated infrastructure cost)
    """

    async def compare(
        self,
        models: list[ModelEntry],
        tasks: list[TaskType],
        dataset: EvaluationDataset,
    ) -> ComparisonReport: ...
```

### Evaluation Benchmarks

| Benchmark | Task | Metrics | Dataset Size | Baseline Expected |
|-----------|------|---------|-------------|-------------------|
| ATS Score Accuracy | ATS Evaluation | score_delta < 5 | 200 pairs | 4.5 avg delta |
| Skill Extraction | Resume Parsing | precision > 0.85, recall > 0.80 | 500 resumes | 0.88 / 0.82 |
| Section Detection | Resume Parsing | f1 > 0.85 | 500 resumes | 0.90 |
| Job Match Correlation | Job Matching | Pearson r > 0.80 | 300 pairs | 0.82 |
| Tailoring Fidelity | Resume Tailoring | no_confabulations = 100% | 100 pairs | 100% |
| Research Accuracy | Company Research | factual_accuracy > 0.85 | 50 companies | 0.88 |
| Prep Relevance | Interview Prep | human_rating > 3.5 | 100 pairs | 3.7 |
| Injection Detection | Security | precision > 0.95, recall > 0.90 | 500 attempts | 0.97 / 0.93 |
| PII Redaction | Security | recall > 0.99 | 1000 samples | 0.995 |

### CI/CD Integration

```yaml
CI Pipeline (GitHub Actions):
  on: [push, pull_request]
  
  jobs:
    unit_tests:
      - Run all unit tests (no model required)
      - Run prompt rendering tests
      - Run schema validation tests
      - Run security detection tests
      
    integration_tests:
      - Needs: [unit_tests]
      - Run with Ollama (small models only, 7B-8B)
      - Run full pipeline on test dataset subset
      - Verify provider abstraction works
      
    evaluation:
      - Needs: [integration_tests]
      - Run nightly (not on every commit)
      - Run evaluation benchmarks on all models
      - Compare against stored baseline
      - Alert on regression
      
    regression_detection:
      - Needs: [evaluation]
      - Compare metrics against baseline
      - If regression detected: block deployment, notify team
```

---

## Section 19: Scalability Review

### Assumptions

| Parameter | Value | Basis |
|-----------|-------|-------|
| Total users | 100,000 | SaaS V1 target |
| AI requests per user per month | 200 | Resumes + matches + evals + interviews |
| Total monthly AI requests | 20,000,000 | 100K × 200 |
| Daily AI requests | ~667,000 | 20M / 30 |
| Peak AI requests per second | ~50 | 2× average rate |
| Average tokens per request (input) | 4,000 | Context assembly averages |
| Average tokens per request (output) | 800 | Structured JSON outputs |
| Average latency per request | 5s (8B), 15s (70B) | Varies by model |
| Request distribution | 60% speed tier, 30% standard, 10% quality | Task distribution |

### Throughput Calculation

**Single GPU (24GB VRAM, RTX 3090):**

| Model | Max Concurrency | Tokens/sec | Requests/sec (4000+800) | Daily Capacity |
|-------|----------------|------------|------------------------|----------------|
| Llama 3.1 8B (Q4) | 4 | 120 | 25 | 2,160,000 |
| Qwen 2.5 7B (Q4) | 4 | 150 | 31 | 2,678,000 |
| Phi-4 14B (Q4) | 2 | 60 | 12 | 1,036,000 |
| Llama 3.1 70B (Q4) | 1 | 20 | 4 | 345,600 |
| **Combined** | — | — | ~50 total | ~4,000,000 (limited by 70B) |

**Required GPU capacity for 667K daily requests:**

With 60% speed tier (8B), 30% standard (32B), 10% quality (70B):
- Speed tier: 400K requests/day → 2× 3090 (24GB) or 1× 6000 (48GB)
- Standard tier: 200K requests/day → 1× 6000 (48GB) or 1× A100 (80GB)
- Quality tier: 67K requests/day → 1× A100 (80GB) or 2× 6000 (48GB)

**Total recommended: 2× RTX 6000 (48GB) or 1× A100 (80GB) + 1× RTX 3090 (24GB)**

### Concurrency Management

```yaml
ConcurrencyModel:
  # Queue-based concurrency per model
  per_model_queues:
    - model: "llama3.1:8b"
      max_concurrent: 4
      queue_length: 100
      queue_timeout_ms: 30000
    
    - model: "llama3.1:70b"
      max_concurrent: 1
      queue_length: 20
      queue_timeout_ms: 120000
    
    - model: "nomic-embed-text"
      max_concurrent: 8
      queue_length: 200
      queue_timeout_ms: 15000
  
  # Global rate limiting
  global:
    requests_per_second: 100
    burst: 50
  
  # Per-user rate limiting
  per_user:
    requests_per_minute: 30
    requests_per_hour: 500
    requests_per_day: 5000
```

### Caching Strategy

| Cache | Key | Value | TTL | Hit Rate (est.) | Benefit |
|-------|-----|-------|-----|-----------------|---------|
| Prompt template | template_name + version | RenderedPrompt | 1 hour | 95% | Avoids DB lookup per request |
| Model selection | task + priority + context_size | ModelEntry | 5 min | 99% | Avoids registry lookup |
| Embedding cache | text hash | vector | 24 hours | 70% | Avoids re-embedding identical text |
| LLM response cache | prompt_hash + model | AIResponse | 7 days | 20% | Duplicate requests (rare) |
| Skill normalization | raw_skill | canonical_skill | 1 hour | 85% | Avoids DB lookup per skill |
| Provider health | provider_name | ProviderHealth | 30 sec | 99% | Avoids health check per request |

### Memory Requirements

| Component | Estimated Memory | Notes |
|-----------|-----------------|-------|
| Ollama (70B Q4, loaded) | 40GB VRAM | Largest consumer |
| Ollama (8B Q4, loaded) | 6GB VRAM | Always loaded |
| Ollama (embedding, loaded) | 2GB VRAM | Always loaded |
| Short-term memory pool | 500MB RAM | Per-process dict |
| Session memory pool | 2GB RAM | Max concurrent sessions × 100KB |
| Cache (Redis, optional) | 4GB RAM | Prompt cache + model cache |
| AI Integration Layer | 500MB RAM | Python process |
| **Total RAM (excluding VRAM)** | ~7GB | Application + Cache |
| **Total VRAM** | ~48GB | All models loaded simultaneously |

### Optimization Strategies

| Strategy | Impact | Complexity | When |
|----------|--------|------------|------|
| Model quantization (Q4_K_M) | -60% VRAM, +10% latency | Low | Always |
| Request batching | +3× throughput | Medium | High-load periods |
| Response caching | -20% AI calls | Low | Common queries |
| Prompt optimization | -40% input tokens | Medium | Continuous |
| Context window management | -30% input tokens | Medium | Continuous |
| Speculative decoding | +2× generation speed | High | Future (Ollama supports) |
| Flash attention | -50% memory for attention | Low | Already in Ollama |
| GPU tensor parallel | +2× throughput (2 GPUs) | Medium | Scale-up phase |
| Request prioritization | Better UX for quality tasks | Medium | Always |

### Queue Architecture (High Load)

```
Requests arrive
       │
       ▼
┌──────────────────────────────┐
│ Rate Limiter                 │
│ Per-user + global limits     │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ Priority Queue                │
│   queue.task_type -> priority │
│   quality:  high priority    │
│   standard: medium priority  │
│   speed:    low priority     │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ Model Router                  │
│ Routes to per-model queues   │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ Per-Model Queue               │
│   llama3.1:70b: [req1, req2] │
│   llama3.1:8b:  [req3, req4] │
│   nomic-embed: [req5, req6]  │
│                               │
│   + executor worker pool     │
│   (N workers per model)      │
└──────────┬───────────────────┘
           │
           ▼
┌──────────────────────────────┐
│ Ollama Instance               │
│ Handles N concurrent requests│
└──────────────────────────────┘
```

---

## Section 20: Final Recommendations

### Architecture Decisions

| Decision | Choice | Rationale | Risk | Mitigation |
|----------|--------|-----------|------|------------|
| Primary AI runtime | Ollama | Self-hosted, open source, vendor-independent, JSON mode, embedding support | Lower quality than GPT-4 | Use 70B models for critical tasks |
| Provider abstraction | AbstractProvider interface | Add new providers without code changes | Extra abstraction layer | Thin interface, easy to understand |
| Model registry | In-memory cache + config | Fast lookups, no DB dependency for model metadata | Config drift | Auto-sync from Ollama on startup |
| Prompt storage | PostgreSQL | Versioned, auditable, consistent with domain model | Slower than file-based | In-memory cache with invalidation |
| Context assembly | Service-layer integration | Context is assembled from the same data services use | Service coupling | Clear interface boundaries |
| Structured output | JSON Schema validation | Predictable, parseable, enforceable | LLMs may not comply | Retry with schema hint + fallback model |
| Memory | 5-tier architecture | Short/long-term separation enables appropriate retention | Complexity | Clear documentation + usage guidelines |
| Vector search | Qdrant | Open source, self-hosted, high performance, FastAPI-compatible | Operational overhead | Managed Qdrant or use built-in Docker |
| Evaluation | Offline datasets + online feedback | Comprehensive quality assurance | Dataset maintenance | CI/CD pipeline auto-runs evaluations |
| Observability | Prometheus + structured logs | Industry standard, open source, Grafana dashboards | Setup effort | Pre-built dashboards from day one |
| Security | Multi-layer (sanitize + detect + redact + audit) | Defense in depth | False positives | Configurable thresholds |
| Multi-model | Tiered (quality/standard/speed/embedding) | Right model for each task | Resource management | Pre-warm + on-demand loading |

### Production Checklist

- [ ] Ollama deployed with required models (llama3.1:70b, llama3.1:8b, qwen2.5:7b, nomic-embed-text)
- [ ] Model quantization verified (Q4_K_M for generation, Q8_0 for embeddings)
- [ ] Provider health checks configured and alerting
- [ ] All prompt templates loaded into database with version 1
- [ ] JSON Schemas defined for all task types
- [ ] Context assemblers implemented for all task types
- [ ] PII redactor configured with all relevant PII patterns
- [ ] Prompt injection detector configured with baseline patterns
- [ ] Rate limiting configured per-user and globally
- [ ] Prometheus metrics endpoint configured and scraping
- [ ] Grafana dashboards created for AI Layer Overview, Model Performance, Cost
- [ ] All AI calls logged to structured log sink
- [ ] Evaluation datasets loaded and baseline metrics recorded
- [ ] CI/CD pipeline includes prompt rendering tests and schema tests
- [ ] Regression detection baseline established for all task types
- [ ] Queue configuration tuned for expected throughput
- [ ] Model pre-warming configured (keep speed tier loaded at all times)
- [ ] Fallback chains configured for all tiers
- [ ] Audit logging enabled and tested
- [ ] Agent run recording wired to AI Domain (agent_runs + llm_responses tables)

### Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Ollama service disruption | Medium | High | Fallback chain to secondary models; health check alerts |
| Model quality regression | Low | High | Evaluation framework catches regression; pin model versions |
| GPU resource exhaustion | Medium | High | Queue with backpressure; priority queuing for quality tasks |
| Prompt injection bypass | Low | High | Multi-layer security; audit log for forensic analysis |
| PII leakage in AI output | Low | High | PII redactor on input + output; regular security audits |
| Context window exceeded | Medium | Medium | Smart truncation; context budget per task type |
| Schema compliance degrades | Medium | Medium | Automatic retry with schema hint; monitor schema fail rate |
| JSON mode not available | Low | Medium | Fallback parser extracts JSON from text; works for most cases |
| Model too slow for real-time | Medium | Low | Queue + async processing; user sees "processing" state |
| Cost overrun (infra) | Low | Low | Self-hosted = fixed cost; monitor GPU utilization |

### Future Improvements

| Feature | Priority | Description | Timeline |
|---------|----------|-------------|----------|
| Speculative decoding | High | 2× throughput with same hardware (Ollama supports this) | V1.2 |
| Multi-GPU tensor parallel | High | Distribute 70B across 2 GPUs for lower latency | V1.2 |
| A/B prompt testing platform | Medium | Web UI for prompt engineers to compare versions | V1.3 |
| Reinforcement learning from feedback | Medium | Learn from user corrections to improve extraction | V1.3 |
| Automated prompt optimization | Low | Use LLM to iteratively improve prompts based on eval metrics | V2.0 |
| Fine-tuned small models | Low | Fine-tune 7B models on resume-specific tasks for speed | V2.0 |
| Streaming agent responses | Medium | Real-time agent progress via SSE for user visibility | V1.3 |
| Multi-modal (vision) support | Medium | Image understanding for resume screenshots, diagrams | V2.0 |
| Agent-to-agent communication | Low | Agents collaborate via event bus for complex workflows | V2.1 |
| Self-hosted embedding model fine-tuning | Low | Improve retrieval accuracy with domain-specific embeddings | V2.1 |
| Dynamic model loading | Medium | Load/unload models based on demand patterns | V1.2 |
| Quantization-aware model selection | Medium | Route to lower quantization when latency is critical | V1.3 |

---

*End of AI Integration Layer Architecture (v1.0)*
