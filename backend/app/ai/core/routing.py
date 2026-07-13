from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.config import settings


@dataclass
class RouteTarget:
    provider: str
    model: str
    capabilities: list[str] = field(default_factory=list)


class ModelRouter:
    _agent_routes: dict[str, RouteTarget] = {}
    _capability_routes: dict[str, RouteTarget] = {}

    @classmethod
    def register_agent(cls, agent_name: str, target: RouteTarget) -> None:
        cls._agent_routes[agent_name] = target

    @classmethod
    def register_capability(cls, capability: str, target: RouteTarget) -> None:
        cls._capability_routes[capability] = target

    @classmethod
    def resolve(cls, agent_name: str | None = None, capability: str | None = None) -> RouteTarget | None:
        if agent_name and agent_name in cls._agent_routes:
            return cls._agent_routes[agent_name]
        if capability and capability in cls._capability_routes:
            return cls._capability_routes[capability]
        return None

    @classmethod
    def get_provider_for_agent(cls, agent_name: str) -> RouteTarget:
        target = cls.resolve(agent_name=agent_name)
        if target is None:
            target = cls.resolve(capability="default")
        if target is None:
            target = RouteTarget(
                provider=settings.AI_PROVIDER,
                model=settings.GROQ_DEFAULT_MODEL,
            )
        return target

    @classmethod
    def get_model(cls, agent_name: str, capability: str | None = None) -> str:
        target = cls.resolve(agent_name=agent_name)
        if target is None and capability:
            target = cls.resolve(capability=capability)
        if target is None:
            target = cls.get_provider_for_agent(agent_name)
        return target.model

    @classmethod
    def get_provider_name(cls, agent_name: str) -> str:
        target = cls.get_provider_for_agent(agent_name)
        return target.provider


AGENT_ROUTES: dict[str, dict[str, Any]] = {
    "resume_tailor": {
        "provider": "groq",
        "model": "llama-3.1-70b-versatile",
        "capabilities": ["large", "reasoning"],
    },
    "ats_evaluator": {
        "provider": "groq",
        "model": "llama-3.1-70b-versatile",
        "capabilities": ["large", "reasoning"],
    },
    "cover_letter_generator": {
        "provider": "groq",
        "model": "llama-3.1-70b-versatile",
        "capabilities": ["large", "creative"],
    },
    "job_matcher": {
        "provider": "groq",
        "model": "llama-3.1-8b-instant",
        "capabilities": ["fast", "classification"],
    },
    "job_scraper": {
        "provider": "groq",
        "model": "llama-3.1-8b-instant",
        "capabilities": ["fast", "extraction"],
    },
    "interview_prep": {
        "provider": "groq",
        "model": "llama-3.1-8b-instant",
        "capabilities": ["fast", "creative"],
    },
    "analytics_agent": {
        "provider": "groq",
        "model": "llama-3.1-8b-instant",
        "capabilities": ["fast", "analysis"],
    },
    "interview_researcher": {
        "provider": "nvidia_nim",
        "model": "meta/llama-3.1-70b-instruct",
        "capabilities": ["research", "reasoning"],
    },
    "embeddings": {
        "provider": "nvidia_nim",
        "model": "nvidia/nv-embed-qa-4",
        "capabilities": ["embed"],
    },
}

CAPABILITY_ROUTES: dict[str, dict[str, Any]] = {
    "large": {
        "provider": "groq",
        "model": "llama-3.1-70b-versatile",
    },
    "fast": {
        "provider": "groq",
        "model": "llama-3.1-8b-instant",
    },
    "research": {
        "provider": "nvidia_nim",
        "model": "meta/llama-3.1-70b-instruct",
    },
    "embed": {
        "provider": "nvidia_nim",
        "model": "nvidia/nv-embed-qa-4",
    },
    "default": {
        "provider": settings.AI_PROVIDER,
        "model": settings.GROQ_DEFAULT_MODEL,
    },
}

FALLBACK_CHAIN: list[str] = ["groq", "nvidia_nim", "ollama"]


def _build_routes() -> None:
    for agent_name, config in AGENT_ROUTES.items():
        ModelRouter.register_agent(
            agent_name,
            RouteTarget(
                provider=config["provider"],
                model=config["model"],
                capabilities=config.get("capabilities", []),
            ),
        )
    for capability, config in CAPABILITY_ROUTES.items():
        ModelRouter.register_capability(
            capability,
            RouteTarget(
                provider=config["provider"],
                model=config["model"],
            ),
        )


_build_routes()
