from __future__ import annotations

from app.ai.core.routing import (
    AGENT_ROUTES,
    CAPABILITY_ROUTES,
    FALLBACK_CHAIN,
    ModelRouter,
    RouteTarget,
)


class TestModelRouter:
    def setup_method(self):
        ModelRouter._agent_routes.clear()
        ModelRouter._capability_routes.clear()
        from app.ai.core.routing import _build_routes
        _build_routes()

    def test_resolve_by_agent_name(self):
        target = ModelRouter.resolve(agent_name="resume_tailor")
        assert target is not None
        assert target.provider == "groq"
        assert "large" in target.capabilities

    def test_resolve_by_capability(self):
        target = ModelRouter.resolve(capability="fast")
        assert target is not None
        assert target.provider == "groq"

    def test_resolve_unknown(self):
        target = ModelRouter.resolve(agent_name="nonexistent")
        assert target is None

    def test_get_provider_for_agent_resume_tailor(self):
        target = ModelRouter.get_provider_for_agent("resume_tailor")
        assert target.provider == "groq"

    def test_get_provider_for_agent_interview_researcher(self):
        target = ModelRouter.get_provider_for_agent("interview_researcher")
        assert target.provider == "nvidia_nim"

    def test_get_provider_for_agent_embeddings(self):
        target = ModelRouter.get_provider_for_agent("embeddings")
        assert target.provider == "nvidia_nim"

    def test_get_provider_for_agent_unknown(self):
        target = ModelRouter.get_provider_for_agent("unknown_agent")
        assert target is not None
        assert target.provider in ("groq", "nvidia_nim", "ollama")


class TestAgentRoutes:
    def test_all_agents_have_routes(self):
        known_agents = [
            "resume_tailor",
            "ats_evaluator",
            "cover_letter_generator",
            "job_matcher",
            "job_scraper",
            "interview_prep",
            "analytics_agent",
            "interview_researcher",
            "embeddings",
        ]
        for agent in known_agents:
            assert agent in AGENT_ROUTES, f"Missing route for {agent}"

    def test_resume_tailor_large_model(self):
        route = AGENT_ROUTES["resume_tailor"]
        assert route["model"] == "llama-3.1-70b-versatile"

    def test_job_matcher_fast_model(self):
        route = AGENT_ROUTES["job_matcher"]
        assert route["model"] == "llama-3.1-8b-instant"

    def test_interview_researcher_nim(self):
        route = AGENT_ROUTES["interview_researcher"]
        assert route["provider"] == "nvidia_nim"


class TestCapabilityRoutes:
    def test_large_capability(self):
        route = CAPABILITY_ROUTES["large"]
        assert route["provider"] == "groq"
        assert "70b" in route["model"]

    def test_fast_capability(self):
        route = CAPABILITY_ROUTES["fast"]
        assert route["provider"] == "groq"
        assert "8b" in route["model"]

    def test_research_capability(self):
        route = CAPABILITY_ROUTES["research"]
        assert route["provider"] == "nvidia_nim"

    def test_embed_capability(self):
        route = CAPABILITY_ROUTES["embed"]
        assert route["provider"] == "nvidia_nim"


class TestFallbackChain:
    def test_fallback_chain_order(self):
        assert FALLBACK_CHAIN == ["groq", "nvidia_nim", "ollama"]

    def test_fallback_chain_contains_all(self):
        assert "groq" in FALLBACK_CHAIN
        assert "nvidia_nim" in FALLBACK_CHAIN
        assert "ollama" in FALLBACK_CHAIN
