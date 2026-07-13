from __future__ import annotations

import pytest

from app.ai.providers.base import BaseProvider
from app.ai.providers.factory import ProviderFactory, PROVIDER_MAP
from app.ai.providers.groq import GroqProvider
from app.ai.providers.nim import NvidiaNIMProvider
from app.ai.providers.ollama import OllamaProvider


class TestProviderFactory:
    def setup_method(self):
        ProviderFactory.clear()

    def test_get_groq(self):
        provider = ProviderFactory.get_groq()
        assert isinstance(provider, GroqProvider)
        assert provider.provider_name == "groq"

    def test_get_nim(self):
        provider = ProviderFactory.get_nim()
        assert isinstance(provider, NvidiaNIMProvider)
        assert provider.provider_name == "nvidia_nim"

    def test_get_ollama(self):
        provider = ProviderFactory.get_ollama()
        assert isinstance(provider, OllamaProvider)
        assert provider.provider_name == "ollama"

    def test_get_by_name_groq(self):
        provider = ProviderFactory.get("groq")
        assert isinstance(provider, GroqProvider)

    def test_get_by_name_nim(self):
        provider = ProviderFactory.get("nvidia_nim")
        assert isinstance(provider, NvidiaNIMProvider)

    def test_get_by_name_ollama(self):
        provider = ProviderFactory.get("ollama")
        assert isinstance(provider, OllamaProvider)

    def test_get_unknown_provider(self):
        with pytest.raises(ValueError, match="Unknown provider"):
            ProviderFactory.get("nonexistent")

    def test_get_default(self):
        provider = ProviderFactory.get_default()
        assert isinstance(provider, BaseProvider)

    def test_list_available(self):
        available = ProviderFactory.list_available()
        assert "groq" in available
        assert "nvidia_nim" in available
        assert "ollama" in available

    def test_clear(self):
        ProviderFactory.get_groq()
        assert len(ProviderFactory._providers) == 1
        ProviderFactory.clear()
        assert len(ProviderFactory._providers) == 0

    def test_singleton_behavior(self):
        p1 = ProviderFactory.get_groq()
        p2 = ProviderFactory.get_groq()
        assert p1 is p2

    def test_provider_map_completeness(self):
        assert "groq" in PROVIDER_MAP
        assert "nvidia_nim" in PROVIDER_MAP
        assert "ollama" in PROVIDER_MAP

    def test_resolve_for_agent(self):
        provider = ProviderFactory.resolve_for_agent("resume_tailor")
        assert isinstance(provider, BaseProvider)

    def test_fallback_chain(self):
        ProviderFactory.get_groq()
        ProviderFactory.get_nim()
        ProviderFactory.get_ollama()

        chain = ProviderFactory.fallback_chain("groq")
        assert len(chain) > 0
        assert all(isinstance(p, BaseProvider) for p in chain)

    def test_fallback_chain_last_provider(self):
        ProviderFactory.get_groq()
        ProviderFactory.get_nim()
        ProviderFactory.get_ollama()

        chain = ProviderFactory.fallback_chain("ollama")
        assert len(chain) == 0 or all(p.provider_name != "ollama" for p in chain)
