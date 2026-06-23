from __future__ import annotations

from app.ai.providers.base import AbstractProvider
from app.ai.providers.ollama import OllamaProvider
from app.config import settings


class ProviderFactory:
    _providers: dict[str, AbstractProvider] = {}

    @classmethod
    def get_ollama(cls) -> OllamaProvider:
        if "ollama" not in cls._providers:
            cls._providers["ollama"] = OllamaProvider(settings.OLLAMA_BASE_URL)
        return cls._providers["ollama"]

    @classmethod
    def get_default(cls) -> AbstractProvider:
        return cls.get_ollama()

    @classmethod
    def clear(cls) -> None:
        cls._providers.clear()
