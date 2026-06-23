import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domains.interviews.models import Interview
from app.repositories.base.generic import GenericRepository


class InterviewRepository(GenericRepository[Interview]):
    """Manages the interview process for an application."""

    model = Interview

    async def get_with_rounds(self, id: uuid.UUID) -> Interview | None:
        stmt = (
            select(Interview)
            .options(
                selectinload(Interview.rounds)
                .selectinload(InterviewRound.feedback_record)
            )
            .where(Interview.id == id, Interview.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_by_application(self, application_id: uuid.UUID) -> Interview | None:
        stmt = (
            select(Interview)
            .where(
                Interview.application_id == application_id,
                Interview.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def update_current_round(
        self, id: uuid.UUID, round_number: int
    ) -> Interview | None:
        stmt = select(Interview).where(
            Interview.id == id, Interview.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        interview = result.unique().scalar_one_or_none()
        if interview:
            interview.current_round = round_number
        return interview

    async def add_preparation_content(
        self, id: uuid.UUID, prep_data: dict
    ) -> Interview | None:
        stmt = select(Interview).where(
            Interview.id == id, Interview.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        interview = result.unique().scalar_one_or_none()
        if interview:
            interview.preparation_notes = prep_data
        return interview
