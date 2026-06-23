from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class ResearchService(AbstractService):
    """Coordinates research operations across companies, interviews, and market."""

    async def get_company_research(
        self, company_id: uuid.UUID
    ) -> ServiceResult:
        research = await self._uow.company_research.get_by_company(company_id)
        if not research:
            return ServiceResult.fail("Research not found")
        return ServiceResult.ok(research)

    async def get_market_intelligence(self, industry: str) -> ServiceResult:
        data = await self._uow.market_intelligence.get_latest(industry)
        if not data:
            return ServiceResult.fail("No market intelligence available")
        return ServiceResult.ok(data)
