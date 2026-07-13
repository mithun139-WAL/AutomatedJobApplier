from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.ai.core.response import (
    EmbeddingResponse,
    HealthStatus,
    ProviderResponse,
)
from app.ai.core.types import AIRequest


class BaseProvider(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @property
    @abstractmethod
    def default_model(self) -> str: ...

    @abstractmethod
    async def generate(self, request: AIRequest) -> ProviderResponse: ...

    @abstractmethod
    async def generate_structured(
        self, request: AIRequest, schema: dict[str, Any]
    ) -> ProviderResponse: ...

    @abstractmethod
    async def health(self) -> HealthStatus: ...

    async def embed(
        self, text: str | list[str]
    ) -> list[EmbeddingResponse]:
        raise NotImplementedError(
            f"{self.provider_name} does not support embedding"
        )

    def __repr__(self) -> str:
        return f"<{type(self).__name__} provider={self.provider_name}>"
