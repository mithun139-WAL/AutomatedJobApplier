from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.utils.tracking import track_agent_execution
from app.core.uow import UnitOfWork
from app.schemas.ai.responses import (
    CompanyResearchResponse,
    ExecutionMetadata,
    InterviewPrepResponse,
)
from app.services.ai.errors import AgentExecutionError, PersistenceError
from app.services.base.service import AbstractService, ServiceResult

logger = logging.getLogger("app.services.interview_service")


class InterviewService(AbstractService):
    async def prepare_interview(
        self,
        user_id: uuid.UUID,
        job_title: str,
        company_name: str,
        round_type: str,
        job_description: str,
        company_research: str = "",
        resume_content: str = "",
        interview_id: uuid.UUID | None = None,
        model_override: str | None = None,
    ) -> ServiceResult[InterviewPrepResponse]:
        try:
            agent_result = await track_agent_execution(
                self._uow,
                "interview_prep",
                user_id,
                job_title=job_title,
                company_name=company_name,
                round_type=round_type,
                job_description=job_description,
                company_research=company_research,
                resume_content=resume_content,
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError("interview_prep", "Interview prep failed")

        data: dict[str, Any] = agent_result["data"] or {}

        if interview_id:
            try:
                await self._uow.interviews.add_preparation_content(
                    interview_id,
                    {
                        "likely_questions": data.get("likely_questions", []),
                        "preparation_tips": data.get("preparation_tips", ""),
                        "topics_to_review": data.get("topics_to_review", []),
                        "suggested_stories": data.get("suggested_stories", []),
                        "provider": "ai",
                        "model": agent_result["model"],
                    },
                )
            except Exception as e:
                raise PersistenceError("Interview", str(e))

        return ServiceResult.ok(
            InterviewPrepResponse(
                interview_prep_id=interview_id,
                likely_questions=data.get("likely_questions", []),
                preparation_tips=data.get("preparation_tips", ""),
                topics_to_review=data.get("topics_to_review", []),
                suggested_stories=data.get("suggested_stories", []),
                execution=ExecutionMetadata(
                    provider="ai",
                    model=agent_result["model"],
                    latency_ms=agent_result["latency_ms"],
                    tokens_input=agent_result["tokens_input"],
                    tokens_output=agent_result["tokens_output"],
                    finish_reason=agent_result.get("finish_reason", ""),
                ),
            )
        )

    async def research_company(
        self,
        user_id: uuid.UUID,
        company_name: str,
        company_info: str = "",
        job_description: str = "",
        model_override: str | None = None,
    ) -> ServiceResult[CompanyResearchResponse]:
        try:
            agent_result = await track_agent_execution(
                self._uow,
                "interview_researcher",
                user_id,
                company_name=company_name,
                company_info=company_info,
                job_description=job_description,
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError(
                "interview_researcher", "Company research failed"
            )

        data: dict[str, Any] = agent_result["data"] or {}

        try:
            from app.domains.research.models import CompanyResearch

            company = await self._uow.companies.find_or_create(company_name)
            existing = await self._uow.company_research.get_by_company(company.id)
            if existing:
                existing.company_overview = data.get("company_profile")
                existing.tech_stack = data.get("tech_stack")
                existing.culture = data.get("culture_notes")
                existing.recent_news = {"notes": data.get("recent_news")}
                existing.freshness_score = 100
            else:
                research = CompanyResearch(
                    company_id=company.id,
                    company_overview=data.get("company_profile"),
                    tech_stack=data.get("tech_stack"),
                    culture=data.get("culture_notes"),
                    recent_news={"notes": data.get("recent_news")},
                    freshness_score=100,
                )
                await self._uow.company_research.create(research)
        except Exception as e:
            raise PersistenceError("CompanyResearch", str(e))

        return ServiceResult.ok(
            CompanyResearchResponse(
                company_name=company_name,
                company_profile=data.get("company_profile", ""),
                tech_stack=data.get("tech_stack", []),
                culture_notes=data.get("culture_notes", ""),
                recent_news=data.get("recent_news", ""),
                interview_tips=data.get("interview_tips", ""),
                preparation_questions=data.get("preparation_questions", []),
                execution=ExecutionMetadata(
                    provider="ai",
                    model=agent_result["model"],
                    latency_ms=agent_result["latency_ms"],
                    tokens_input=agent_result["tokens_input"],
                    tokens_output=agent_result["tokens_output"],
                    finish_reason=agent_result.get("finish_reason", ""),
                ),
            )
        )
