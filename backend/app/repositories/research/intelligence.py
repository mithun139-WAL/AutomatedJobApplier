import uuid

from sqlalchemy import select

from app.domains.research.models import MarketIntelligence
from app.repositories.base.generic import GenericRepository


class MarketIntelligenceRepository(GenericRepository[MarketIntelligence]):
    """Manages market intelligence data."""

    model = MarketIntelligence

    async def list_by_industry(self, industry: str) -> list[MarketIntelligence]:
        stmt = select(MarketIntelligence).where(
            MarketIntelligence.industry == industry
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_latest(self, industry: str) -> MarketIntelligence | None:
        stmt = (
            select(MarketIntelligence)
            .where(MarketIntelligence.industry == industry)
            .order_by(MarketIntelligence.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()
