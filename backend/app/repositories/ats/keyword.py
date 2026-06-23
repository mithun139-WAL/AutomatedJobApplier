import uuid

from sqlalchemy import select

from app.domains.ats.models import KeywordAnalysis
from app.repositories.base.generic import GenericRepository


class KeywordAnalysisRepository(GenericRepository[KeywordAnalysis]):
    """Stores keyword analysis for ATS iterations."""

    model = KeywordAnalysis

    async def list_by_iteration(self, iteration_id: uuid.UUID) -> list[KeywordAnalysis]:
        stmt = select(KeywordAnalysis).where(
            KeywordAnalysis.ats_iteration_id == iteration_id
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
