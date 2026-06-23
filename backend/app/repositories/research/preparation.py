import uuid

from sqlalchemy import select

from app.domains.research.models import InterviewPreparation
from app.repositories.base.generic import GenericRepository


class InterviewPreparationRepository(GenericRepository[InterviewPreparation]):
    """Manages AI-generated interview preparation content."""

    model = InterviewPreparation

    async def get_by_interview(self, interview_id: uuid.UUID) -> InterviewPreparation | None:
        stmt = select(InterviewPreparation).where(
            InterviewPreparation.interview_id == interview_id
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()
