from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.repositories.identity.user import UserRepository
from app.repositories.identity.tenant import TenantRepository
from app.repositories.identity.profile import UserProfileRepository
from app.repositories.identity.preferences import UserPreferencesRepository
from app.repositories.identity.skill import UserSkillRepository
from app.repositories.identity.blacklist import UserBlacklistedCompanyRepository
from app.repositories.resume.master import MasterResumeRepository
from app.repositories.resume.file import ResumeFileRepository
from app.repositories.resume.version import ResumeVersionRepository
from app.repositories.resume.section import ResumeSectionRepository
from app.repositories.resume.experience import ResumeExperienceRepository
from app.repositories.resume.education import ResumeEducationRepository
from app.repositories.resume.skill import ResumeSkillRepository
from app.repositories.resume.project import ResumeProjectRepository
from app.repositories.resume.embedding import ResumeEmbeddingRepository
from app.repositories.resume.history import ResumeVersionHistoryRepository
from app.repositories.job.job import JobRepository
from app.repositories.job.match import JobMatchRepository
from app.repositories.job.company import CompanyRepository
from app.repositories.job.source import JobSourceRepository
from app.repositories.ats.evaluation import ATSEvaluationRepository
from app.repositories.ats.iteration import ATSIterationRepository
from app.repositories.ats.keyword import KeywordAnalysisRepository
from app.repositories.ats.suggestion import ImprovementSuggestionRepository
from app.repositories.ats.optimization import ATSOptimizationRunRepository
from app.repositories.application.application import ApplicationRepository
from app.repositories.application.event import ApplicationEventRepository
from app.repositories.application.history import ApplicationStatusHistoryRepository
from app.repositories.application.document import ApplicationDocumentRepository
from app.repositories.interview.interview import InterviewRepository
from app.repositories.interview.round import InterviewRoundRepository
from app.repositories.interview.feedback import InterviewFeedbackRepository
from app.repositories.interview.note import InterviewNoteRepository
from app.repositories.research.company import CompanyResearchRepository
from app.repositories.research.preparation import InterviewPreparationRepository
from app.repositories.research.intelligence import MarketIntelligenceRepository
from app.repositories.ai.agent import AgentRepository
from app.repositories.ai.run import AgentRunRepository
from app.repositories.ai.llm import LLMResponseRepository
from app.repositories.ai.prompt import PromptTemplateRepository
from app.repositories.ai.execution import ExecutionLogRepository
from app.repositories.ai.evaluation import EvaluationResultRepository
from app.repositories.analytics.metrics import (
    ApplicationMetricsRepository,
    ResumeMetricsRepository,
    ATSMetricsRepository,
    InterviewMetricsRepository,
    AgentMetricsRepository,
)

_ALLOWED_WRITE_REPOS = frozenset({
    MasterResumeRepository,
    ResumeVersionRepository,
    ResumeSectionRepository,
    ResumeExperienceRepository,
    ResumeEducationRepository,
    ResumeSkillRepository,
    ResumeProjectRepository,
    ResumeEmbeddingRepository,
    ResumeVersionHistoryRepository,
    ResumeFileRepository,
    JobRepository,
    JobMatchRepository,
    ApplicationRepository,
    ApplicationEventRepository,
    ApplicationStatusHistoryRepository,
    ApplicationDocumentRepository,
    InterviewRepository,
    InterviewRoundRepository,
    InterviewFeedbackRepository,
    InterviewNoteRepository,
    ATSEvaluationRepository,
    ATSIterationRepository,
    KeywordAnalysisRepository,
    ImprovementSuggestionRepository,
    CompanyResearchRepository,
    InterviewPreparationRepository,
    MarketIntelligenceRepository,
    AgentRunRepository,
    LLMResponseRepository,
    ExecutionLogRepository,
    EvaluationResultRepository,
})


class UnauthorizedRepositoryAccess(Exception):
    """Raised when an agent tries to access a repository it's not allowed to."""

    def __init__(self, agent_name: str, repo_type: type) -> None:
        super().__init__(
            f"Agent '{agent_name}' attempted unauthorized access to {repo_type.__name__}"
        )


class AgentRepositoryFactory:
    """
    Creates repository instances for an AI agent.

    Restricts which repositories the agent can access.
    Enforces a transaction boundary per agent operation.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        agent_name: str,
        agent_run_id: uuid.UUID,
    ) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None
        self._agent_name = agent_name
        self._agent_run_id = agent_run_id

    async def __aenter__(self) -> AgentRepositoryFactory:
        self._session = self._session_factory()
        self._session.info["audit_user_id"] = None
        self._session.info["audit_request_id"] = str(self._agent_run_id)
        return self

    async def __aexit__(self, *args: object) -> None:
        if args[0] is None:
            await self._session.commit()
        else:
            await self._session.rollback()
        await self._session.close()

    def _check_write_access(self, repo_type: type) -> None:
        if repo_type not in _ALLOWED_WRITE_REPOS:
            raise UnauthorizedRepositoryAccess(self._agent_name, repo_type)

    # Read-only repositories (available to all agents)

    @property
    def users(self) -> UserRepository:
        return UserRepository(self._session)

    @property
    def profiles(self) -> UserProfileRepository:
        return UserProfileRepository(self._session)

    @property
    def preferences(self) -> UserPreferencesRepository:
        return UserPreferencesRepository(self._session)

    @property
    def master_resumes(self) -> MasterResumeRepository:
        return MasterResumeRepository(self._session)

    @property
    def resume_versions(self) -> ResumeVersionRepository:
        return ResumeVersionRepository(self._session)

    @property
    def jobs(self) -> JobRepository:
        return JobRepository(self._session)

    @property
    def job_matches(self) -> JobMatchRepository:
        return JobMatchRepository(self._session)

    @property
    def companies(self) -> CompanyRepository:
        return CompanyRepository(self._session)

    @property
    def applications(self) -> ApplicationRepository:
        return ApplicationRepository(self._session)

    @property
    def interviews(self) -> InterviewRepository:
        return InterviewRepository(self._session)

    @property
    def ats_evaluations(self) -> ATSEvaluationRepository:
        return ATSEvaluationRepository(self._session)

    @property
    def agent_runs(self) -> AgentRunRepository:
        return AgentRunRepository(self._session)

    def get_write_repository(self, repo_type: type) -> Any:
        """Returns a write-capable repository or raises for unauthorized access."""
        self._check_write_access(repo_type)
        return repo_type(self._session)
