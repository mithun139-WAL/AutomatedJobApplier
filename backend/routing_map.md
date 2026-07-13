# Model Routing Map

## Agent-to-Provider Mapping

```
┌──────────────────────────────┬──────────────────┬──────────────────────────────┐
│ Agent                        │ Provider         │ Model                        │
├──────────────────────────────┼──────────────────┼──────────────────────────────┤
│ ResumeTailorAgent            │ Groq             │ llama-3.1-70b-versatile      │
│ ATSEvaluatorAgent            │ Groq             │ llama-3.1-70b-versatile      │
│ CoverLetterAgent             │ Groq             │ llama-3.1-70b-versatile      │
│ JobMatcherAgent              │ Groq             │ llama-3.1-8b-instant         │
│ JobScraperAgent              │ Groq             │ llama-3.1-8b-instant         │
│ InterviewPrepAgent           │ Groq             │ llama-3.1-8b-instant         │
│ AnalyticsAgent               │ Groq             │ llama-3.1-8b-instant         │
│ InterviewResearcherAgent     │ NVIDIA NIM       │ meta/llama-3.1-70b-instruct  │
│ Embeddings                   │ NVIDIA NIM       │ nvidia/nv-embed-qa-4         │
└──────────────────────────────┴──────────────────┴──────────────────────────────┘
```

## Capability-Based Routing

```
┌──────────────┬──────────────────┬──────────────────────────────┐
│ Capability   │ Provider         │ Model                        │
├──────────────┼──────────────────┼──────────────────────────────┤
│ large        │ Groq             │ llama-3.1-70b-versatile      │
│ fast         │ Groq             │ llama-3.1-8b-instant         │
│ research     │ NVIDIA NIM       │ meta/llama-3.1-70b-instruct  │
│ embed        │ NVIDIA NIM       │ nvidia/nv-embed-qa-4         │
│ default      │ ${AI_PROVIDER}   │ ${GROQ_DEFAULT_MODEL}        │
└──────────────┴──────────────────┴──────────────────────────────┘
```

## Fallback Chain

```
┌─────────┐     ┌──────────────┐     ┌────────┐
│  Groq   │ ──▶ │ NVIDIA NIM   │ ──▶ │ Ollama │
└─────────┘     └──────────────┘     └────────┘
  Primary        First Fallback       Last Resort
```

**Behavior**: When the primary provider returns an error or raises an exception, the pipeline attempts each fallback provider in order. If all providers fail, the pipeline returns an error response.

## Environment-Based Selection

Set `AI_PROVIDER` environment variable to select default provider:

```bash
export AI_PROVIDER=groq       # Default: Groq
export AI_PROVIDER=nim        # Default: NVIDIA NIM
export AI_PROVIDER=ollama     # Default: Ollama
```

## Routing Implementation

Configured in `app/ai/core/routing.py`:

- `AGENT_ROUTES`: Maps agent names to provider + model + capabilities
- `CAPABILITY_ROUTES`: Maps capability strings to provider + model
- `FALLBACK_CHAIN`: Ordered list of provider names for fallback
- `ModelRouter`: Singleton class that resolves agent names to route targets

### Resolution Priority

1. Exact agent name match in `AGENT_ROUTES`
2. Capability match in `CAPABILITY_ROUTES`
3. Default route (falls back to `AI_PROVIDER` environment variable)

## How Agents Use Routing

Agents do not specify provider or model. The pipeline resolves them:

```python
# BaseAgent.execute()
return await self._pipeline.execute(
    task_type=self.task_type,
    user_id=user_id,
    agent_name=self.agent_name,  # ← Used for routing
    ...
)

# AIExecutionPipeline._resolve_provider(agent_name)
return ProviderFactory.resolve_for_agent(agent_name)
```
