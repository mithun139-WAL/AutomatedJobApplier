from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


@dataclass
class ProviderResponse:
    content: str
    model: str
    provider: str
    latency_ms: int
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    raw_response: dict | None = None
    finish_reason: str = ""
    cost: float | None = None


@dataclass
class EmbeddingResponse:
    vector: list[float]
    dimensions: int
    provider: str
    model: str


@dataclass
class HealthStatus:
    healthy: bool
    provider: str
    latency_ms: int
    error: str | None = None
    model: str | None = None
    version: str | None = None
