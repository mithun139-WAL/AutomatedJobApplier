import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domains.ats.models import ATSIteration
from app.repositories.base.generic import GenericRepository


class ATSIterationRepository(GenericRepository[ATSIteration]):
    """Records individual iterations within an evaluation cycle."""

    model = ATSIteration

    async def list_by_evaluation(self, evaluation_id: uuid.UUID) -> list[ATSIteration]:
        stmt = (
            select(ATSIteration)
            .where(ATSIteration.evaluation_id == evaluation_id)
            .order_by(ATSIteration.iteration_number)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_keyword_analysis(self, iteration_id: uuid.UUID) -> ATSIteration | None:
        stmt = (
            select(ATSIteration)
            .options(selectinload(ATSIteration.keyword_analyses))
            .where(ATSIteration.id == iteration_id)
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_suggestions(
        self, iteration_id: uuid.UUID, was_applied: bool | None = None
    ):
        stmt = (
            select(ATSIteration)
            .options(selectinload(ATSIteration.suggestions))
            .where(ATSIteration.id == iteration_id)
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()
