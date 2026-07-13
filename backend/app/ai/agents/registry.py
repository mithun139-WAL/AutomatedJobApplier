from __future__ import annotations

from app.ai.agents.analytics import AnalyticsAgent
from app.ai.agents.ats_evaluator import ATSEvaluatorAgent
from app.ai.agents.base import BaseAgent
from app.ai.agents.cover_letter import CoverLetterAgent
from app.ai.agents.interview_researcher import (
    InterviewPrepAgent,
    InterviewResearcherAgent,
)
from app.ai.agents.job_matcher import JobMatcherAgent
from app.ai.agents.job_scraper import JobScraperAgent
from app.ai.agents.hiring_agent_evaluator import HiringAgentEvaluatorAgent
from app.ai.agents.resume_tailor import ResumeTailorAgent
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService


class AgentRegistry:
    _agents: dict[str, type[BaseAgent]] = {}

    @classmethod
    def register(cls, name: str, agent_cls: type[BaseAgent]) -> None:
        cls._agents[name] = agent_cls

    @classmethod
    def get(cls, name: str, agent_svc: AgentService, llm_svc: LLMService) -> BaseAgent | None:
        agent_cls = cls._agents.get(name)
        if not agent_cls:
            return None
        return agent_cls(agent_svc, llm_svc)

    @classmethod
    def list_agents(cls) -> list[str]:
        return list(cls._agents.keys())


AgentRegistry.register("resume_tailor", ResumeTailorAgent)
AgentRegistry.register("ats_evaluator", ATSEvaluatorAgent)
AgentRegistry.register("job_matcher", JobMatcherAgent)
AgentRegistry.register("job_scraper", JobScraperAgent)
AgentRegistry.register("cover_letter_generator", CoverLetterAgent)
AgentRegistry.register("interview_researcher", InterviewResearcherAgent)
AgentRegistry.register("interview_prep", InterviewPrepAgent)
AgentRegistry.register("analytics_agent", AnalyticsAgent)
AgentRegistry.register("hiring_agent_evaluator", HiringAgentEvaluatorAgent)
