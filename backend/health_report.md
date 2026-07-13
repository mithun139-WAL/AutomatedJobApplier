# Provider Health Report

## System Overview

The Provider Health Service (`app/ai/core/health.py`) provides unified health checking across all configured AI providers.

## How It Works

```
ProviderHealthService
  ├── check_provider(name) → ProviderHealthReport
  ├── check_all() → FullHealthReport
  └── check_markdown() → str (formatted report)
```

Each health check:
1. Retrieves the provider instance from `ProviderFactory`
2. Calls `provider.health()` method
3. Measures latency
4. Returns structured `HealthStatus` → converted to `ProviderHealthReport`

## Provider Health Endpoints

| Provider    | Endpoint                                      | Expected Status |
|-------------|-----------------------------------------------|-----------------|
| Groq        | `GET /v1/models` (OpenAI-compatible)          | 200             |
| NVIDIA NIM  | `GET /v1/models` (OpenAI-compatible)          | 200             |
| Ollama      | `GET /api/tags`                               | 200             |

## Health Response Format

### ProviderHealthReport
```python
@dataclass
class ProviderHealthReport:
    provider: str       # Provider name
    healthy: bool       # Is the provider available?
    latency_ms: int     # Response time
    error: str | None   # Error message if unhealthy
    model: str | None   # Default model name
    version: str | None # Provider/API version
```

### FullHealthReport
```python
@dataclass
class FullHealthReport:
    overall: bool                    # All providers healthy?
    reports: list[ProviderHealthReport]
    total_latency_ms: int            # Sum of all provider latencies
```

## Generated Report Format

```markdown
# Provider Health Report

**Overall Status:** ✅ Healthy / ❌ Degraded
**Total Latency:** 150ms
**Providers Checked:** 3

| Provider    | Status | Latency | Model                  | Error |
|-------------|--------|---------|------------------------|-------|
| groq        | ✅     | 45ms    | llama-3.1-70b-versatile | -     |
| nvidia_nim  | ✅     | 60ms    | meta/llama-3.1-70b-instruct | - |
| ollama      | ❌     | 5000ms  | -                      | connection refused |
```

## Implementation Details

- Timeout per provider: 10 seconds
- Uses `asyncio.gather` for concurrent health checks
- Providers not configured (missing API key) return healthy=False with `provider_not_configured`
- All exceptions caught and reported as unhealthy
