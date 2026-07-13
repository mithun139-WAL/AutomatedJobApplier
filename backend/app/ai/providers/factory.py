from __future__ import annotations

import logging
from typing import Any

from app.ai.core.routing import FALLBACK_CHAIN, ModelRouter
from app.ai.providers.base import BaseProvider
from app.ai.providers.groq import GroqProvider
from app.ai.providers.nim import NvidiaNIMProvider
from app.ai.providers.ollama import OllamaProvider
from app.config import settings

logger = logging.getLogger("app.ai.providers.factory")

PROVIDER_MAP: dict[str, type[BaseProvider]] = {
    "groq": GroqProvider,
    "nvidia_nim": NvidiaNIMProvider,
    "ollama": OllamaProvider,
}


class ProviderFactory:
    _providers: dict[str, BaseProvider] = {}

    @classmethod
    def get_groq(cls) -> GroqProvider:
        if "groq" not in cls._providers:
            cls._providers["groq"] = GroqProvider()
        provider = cls._providers["groq"]
        assert isinstance(provider, GroqProvider)
        return provider

    @classmethod
    def get_nim(cls) -> NvidiaNIMProvider:
        if "nvidia_nim" not in cls._providers:
            cls._providers["nvidia_nim"] = NvidiaNIMProvider()
        provider = cls._providers["nvidia_nim"]
        assert isinstance(provider, NvidiaNIMProvider)
        return provider

    @classmethod
    def get_ollama(cls) -> OllamaProvider:
        if "ollama" not in cls._providers:
            cls._providers["ollama"] = OllamaProvider()
        provider = cls._providers["ollama"]
        assert isinstance(provider, OllamaProvider)
        return provider

    @classmethod
    def get(cls, name: str) -> BaseProvider:
        name = name.lower().replace("-", "_")
        if name == "groq":
            return cls.get_groq()
        if name == "nvidia_nim":
            return cls.get_nim()
        if name == "ollama":
            return cls.get_ollama()
        raise ValueError(f"Unknown provider: {name}")

    @classmethod
    def get_default(cls) -> BaseProvider:
        provider_name = settings.AI_PROVIDER.lower().replace("-", "_")
        try:
            return cls.get(provider_name)
        except ValueError:
            logger.warning(
                "Unknown AI_PROVIDER=%s, falling back to groq",
                settings.AI_PROVIDER,
            )
            return cls.get_groq()

    @classmethod
    def resolve_for_agent(cls, agent_name: str) -> BaseProvider:
        target = ModelRouter.get_provider_for_agent(agent_name)
        return cls.get(target.provider)

    @classmethod
    def fallback_chain(
        cls, failed_provider: str
    ) -> list[BaseProvider]:
        chain: list[BaseProvider] = []
        started = False
        for name in FALLBACK_CHAIN:
            if not started and name != failed_provider:
                continue
            if name == failed_provider:
                started = True
                continue
            if started:
                try:
                    chain.append(cls.get(name))
                except ValueError:
                    continue
        return chain

    @classmethod
    def list_available(cls) -> dict[str, str]:
        return {
            name: pcls.__name__
            for name, pcls in PROVIDER_MAP.items()
        }

    @classmethod
    def clear(cls) -> None:
        cls._providers.clear()
