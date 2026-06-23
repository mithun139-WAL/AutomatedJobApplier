import uuid

from sqlalchemy import select

from app.domains.ats.models import ImprovementSuggestion
from app.repositories.base.generic import GenericRepository


class ImprovementSuggestionRepository(GenericRepository[ImprovementSuggestion]):
    """Stores improvement suggestions for ATS iterations."""

    model = ImprovementSuggestion

    async def list_by_iteration(
        self, iteration_id: uuid.UUID, was_applied: bool | None = None
    ) -> list[ImprovementSuggestion]:
        stmt = select(ImprovementSuggestion).where(
            ImprovementSuggestion.ats_iteration_id == iteration_id
        )
        if was_applied is not None:
            stmt = stmt.where(
                ImprovementSuggestion.was_applied.is_(was_applied)
            )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
