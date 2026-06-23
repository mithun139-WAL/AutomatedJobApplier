from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.core.types import AIRequest, AIResponse


class AbstractProvider(ABC):
    @abstractmethod
    async def generate(self, request: AIRequest) -> AIResponse:
        ...

    @abstractmethod
    async def generate_structured(
        self, request: AIRequest, schema: dict
    ) -> AIResponse:
        ...

    @abstractmethod
    async def embed(self, text: str | list[str]) -> list[list[float]]:
        ...

    @abstractmethod
    async def health(self) -> bool:
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        ...
