from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class InterviewResearchService(AbstractService):
    """Generates company research and interview preparation materials."""

    async def get_company_research(
        self, company_id: uuid.UUID
    ) -> ServiceResult:
        research = await self._uow.company_research.get_by_company(company_id)
        if not research:
            return ServiceResult.fail("No research found for this company")
        return ServiceResult.ok(research)

    async def refresh_research(
        self, company_id: uuid.UUID, content: dict
    ) -> ServiceResult:
        from app.domains.research.models import CompanyResearch

        existing = await self._uow.company_research.get_by_company(company_id)
        if existing:
            existing.research_data = content
            existing.freshness_score = 100
            return ServiceResult.ok(existing)

        research = CompanyResearch(
            company_id=company_id,
            research_data=content,
            freshness_score=100,
        )
        await self._uow.company_research.create(research)
        return ServiceResult.ok(research)
