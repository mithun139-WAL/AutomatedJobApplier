# Provider Architecture

## Design Overview

Multi-provider AI infrastructure supporting Groq, NVIDIA NIM, and Ollama through a unified interface with capability-based routing, automatic fallback, and standardized response objects.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Agent Layer                          │
│  BaseAgent                                                  │
│  ├── ResumeTailorAgent                                      │
│  ├── ATSEvaluatorAgent                                      │
│  ├── JobMatcherAgent                                        │
│  ├── JobScraperAgent                                        │
│  ├── CoverLetterAgent                                       │
│  ├── InterviewResearcherAgent                               │
│  ├── InterviewPrepAgent                                     │
│  └── AnalyticsAgent                                         │
└──────────────────────┬──────────────────────────────────────┘
                       │ execute()
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                      Pipeline Layer                          │
│  AIExecutionPipeline                                        │
│  ├── Creates AgentRun (observability)                       │
│  ├── Resolves provider via Router                           │
│  ├── Executes with fallback chain                           │
│  ├── Validates structured output (JSON Schema)              │
│  └── Records LLMResponse (audit trail)                      │
└──────────────────────┬──────────────────────────────────────┘
                       │
            ┌──────────┴──────────┐
            ▼                     ▼
┌──────────────────────┐ ┌──────────────────────────────┐
│   ProviderFactory    │ │       ModelRouter             │
│   ├── get("groq")    │ │   ├── resolve(agent_name)     │
│   ├── get("nim")     │ │   ├── resolve(capability)     │
│   ├── get("ollama")  │ │   └── get_provider_for_agent()│
│   ├── get_default()  │ └──────────────────────────────┘
│   └── fallback_chain()│
└──────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Provider Interface                        │
│  BaseProvider (ABC)                                         │
│  ├── generate(request) → ProviderResponse                   │
│  ├── generate_structured(request, schema) → ProviderResponse│
│  ├── health() → HealthStatus                                │
│  └── embed(text) → list[EmbeddingResponse]                  │
└──────────────────────┬──────────────────────────────────────┘
            │
    ┌───────┼───────────────┐
    ▼       ▼               ▼
┌──────┐ ┌──────┐     ┌────────┐
│ Groq │ │ NIM  │     │ Ollama │
└──────┘ └──────┘     └────────┘
```

## Response Objects

### ProviderResponse (all providers must return)
```
ProviderResponse
├── content: str              # Generated text
├── model: str                # Model name used
├── provider: str             # Provider name
├── latency_ms: int           # Request duration
├── token_usage: TokenUsage   # Token counts
│   ├── input_tokens: int
│   ├── output_tokens: int
│   └── total_tokens: int
├── raw_response: dict | None # Raw provider response
├── finish_reason: str        # stop / length / error
└── cost: float | None        # Cost in USD
```

### EmbeddingResponse
```
EmbeddingResponse
├── vector: list[float]       # Embedding vector
├── dimensions: int           # Vector dimensionality
├── provider: str             # Provider name
└── model: str                # Model name
```

### HealthStatus
```
HealthStatus
├── healthy: bool
├── provider: str
├── latency_ms: int
├── error: str | None
├── model: str | None
└── version: str | None
```

## Provider Mapping

| Provider | Protocol | Auth | Structured Output | Embeddings |
|----------|----------|------|-------------------|------------|
| Groq | OpenAI-compatible | API Key | response_format="json_object" | No |
| NVIDIA NIM | OpenAI-compatible | API Key | response_format="json_object" | Yes |
| Ollama | Native HTTP | None | Regex extraction | Yes |

## Configuration

All providers configured via environment variables in `app/config.py`:

```
AI_PROVIDER=groq                    # Default provider selection

# Groq
GROQ_API_KEY=                       # Required
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_DEFAULT_MODEL=llama-3.1-70b-versatile
GROQ_FAST_MODEL=llama-3.1-8b-instant
GROQ_TIMEOUT=60

# NVIDIA NIM
NVIDIA_NIM_API_KEY=                 # Required
NVIDIA_NIM_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_NIM_DEFAULT_MODEL=meta/llama-3.1-70b-instruct
NVIDIA_NIM_EMBED_MODEL=nvidia/nv-embed-qa-4
NVIDIA_NIM_TIMEOUT=60

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=llama3.1:8b
OLLAMA_HIGH_QUALITY_MODEL=qwen2.5:32b
OLLAMA_TIMEOUT=120
OLLAMA_MAX_CONCURRENCY=4
```

## Retry Strategy

All providers use exponential backoff retry (via `app/ai/utils/retry.py`):
- Max 2 retries
- Base delay: 0.5s
- Backoff factor: 2x
- Jitter: ±10%

## Logging

All provider methods decorated with `@log_provider_call` for automatic observability:
- request_id (UUID, 8-char prefix)
- provider name
- method name
- latency_ms
- model
- token_usage
- error details on failure
