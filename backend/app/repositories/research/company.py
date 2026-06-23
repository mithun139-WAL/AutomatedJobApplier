import uuid

from sqlalchemy import select

from app.domains.research.models import CompanyResearch
from app.repositories.base.generic import GenericRepository


class CompanyResearchRepository(GenericRepository[CompanyResearch]):
    """Cached AI-generated research on companies."""

    model = CompanyResearch

    async def get_by_company(self, company_id: uuid.UUID) -> CompanyResearch | None:
        stmt = select(CompanyResearch).where(
            CompanyResearch.company_id == company_id
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_stale(self, threshold: int = 50) -> list[CompanyResearch]:
        stmt = select(CompanyResearch).where(
            CompanyResearch.freshness_score < threshold
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def list_by_user(self, user_id: uuid.UUID) -> list[CompanyResearch]:
        stmt = (
            select(CompanyResearch)
            .join(CompanyResearch.company)
            .where(CompanyResearch.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
