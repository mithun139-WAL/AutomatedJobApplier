import uuid

from sqlalchemy import select

from app.domains.interviews.models import InterviewFeedback
from app.repositories.base.generic import GenericRepository


class InterviewFeedbackRepository(GenericRepository[InterviewFeedback]):
    """Manages feedback records for interview rounds."""

    model = InterviewFeedback

    async def get_by_round(self, interview_round_id: uuid.UUID) -> InterviewFeedback | None:
        stmt = select(InterviewFeedback).where(
            InterviewFeedback.interview_round_id == interview_round_id
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()
