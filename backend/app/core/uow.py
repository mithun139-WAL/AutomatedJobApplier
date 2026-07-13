from __future__ import annotations

from typing import Self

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
from app.repositories.job.saved import SavedJobRepository
from app.repositories.job.rejected import RejectedJobRepository
from app.repositories.cover_letter.cover_letter import CoverLetterRepository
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


class UnitOfWork:
    """
    Transaction coordinator for service layer operations.

    Provides access to all domain repositories bound to a single session.
    Manages commit/rollback at the service method boundary.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        session: AsyncSession | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._session = session

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError("UnitOfWork session not initialized")
        return self._session

    @classmethod
    def from_session(cls, session: AsyncSession) -> UnitOfWork:
        uow = cls(session_factory=None, session=session)
        uow._init_repositories()
        return uow

    async def __aenter__(self) -> Self:
        if self._session is None:
            self._session = self._session_factory()
        self._init_repositories()
        return self

    async def __aexit__(self, *args: object) -> None:
        if args[0] is None:
            await self._session.commit()
        else:
            await self._session.rollback()
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def flush(self) -> None:
        await self._session.flush()

    async def refresh(self, instance: object) -> None:
        await self._session.refresh(instance)

    def _init_repositories(self) -> None:
        session = self._session

        # Identity
        self.users = UserRepository(session)
        self.tenants = TenantRepository(session)
        self.profiles = UserProfileRepository(session)
        self.preferences = UserPreferencesRepository(session)
        self.user_skills = UserSkillRepository(session)
        self.user_blacklisted_companies = UserBlacklistedCompanyRepository(session)

        # Resume
        self.master_resumes = MasterResumeRepository(session)
        self.resume_files = ResumeFileRepository(session)
        self.resume_versions = ResumeVersionRepository(session)
        self.resume_sections = ResumeSectionRepository(session)
        self.resume_experience = ResumeExperienceRepository(session)
        self.resume_education = ResumeEducationRepository(session)
        self.resume_skills = ResumeSkillRepository(session)
        self.resume_projects = ResumeProjectRepository(session)
        self.resume_embeddings = ResumeEmbeddingRepository(session)
        self.resume_version_history = ResumeVersionHistoryRepository(session)

        # Job
        self.jobs = JobRepository(session)
        self.job_matches = JobMatchRepository(session)
        self.companies = CompanyRepository(session)
        self.job_sources = JobSourceRepository(session)
        self.saved_jobs = SavedJobRepository(session)
        self.rejected_jobs = RejectedJobRepository(session)

        # Cover Letter
        self.cover_letters = CoverLetterRepository(session)

        # ATS
        self.ats_evaluations = ATSEvaluationRepository(session)
        self.ats_iterations = ATSIterationRepository(session)
        self.ats_optimization_runs = ATSOptimizationRunRepository(session)
        self.keyword_analysis = KeywordAnalysisRepository(session)
        self.improvement_suggestions = ImprovementSuggestionRepository(session)

        # Application
        self.applications = ApplicationRepository(session)
        self.application_events = ApplicationEventRepository(session)
        self.application_status_history = ApplicationStatusHistoryRepository(session)
        self.application_documents = ApplicationDocumentRepository(session)

        # Interview
        self.interviews = InterviewRepository(session)
        self.interview_rounds = InterviewRoundRepository(session)
        self.interview_feedback = InterviewFeedbackRepository(session)
        self.interview_notes = InterviewNoteRepository(session)

        # Research
        self.company_research = CompanyResearchRepository(session)
        self.interview_preparation = InterviewPreparationRepository(session)
        self.market_intelligence = MarketIntelligenceRepository(session)

        # AI
        self.agents = AgentRepository(session)
        self.agent_runs = AgentRunRepository(session)
        self.llm_responses = LLMResponseRepository(session)
        self.prompt_templates = PromptTemplateRepository(session)
        self.execution_logs = ExecutionLogRepository(session)
        self.evaluation_results = EvaluationResultRepository(session)

        # Analytics
        self.application_metrics = ApplicationMetricsRepository(session)
        self.resume_metrics = ResumeMetricsRepository(session)
        self.ats_metrics = ATSMetricsRepository(session)
        self.interview_metrics = InterviewMetricsRepository(session)
        self.agent_metrics = AgentMetricsRepository(session)
