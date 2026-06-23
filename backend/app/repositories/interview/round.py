import uuid

from sqlalchemy import select

from app.domains.interviews.models import InterviewRound
from app.repositories.base.generic import GenericRepository


class InterviewRoundRepository(GenericRepository[InterviewRound]):
    """Manages individual interview rounds."""

    model = InterviewRound

    async def list_by_interview(self, interview_id: uuid.UUID) -> list[InterviewRound]:
        stmt = (
            select(InterviewRound)
            .where(InterviewRound.interview_id == interview_id)
            .order_by(InterviewRound.round_number)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def add_round(self, interview_id: uuid.UUID, round_data: dict) -> InterviewRound:
        round = InterviewRound(interview_id=interview_id, **round_data)
        self.session.add(round)
        return round

    async def complete_round(
        self, id: uuid.UUID, outcome: str, feedback_data: dict | None = None
    ) -> InterviewRound | None:
        stmt = select(InterviewRound).where(InterviewRound.id == id)
        result = await self.session.execute(stmt)
        round = result.unique().scalar_one_or_none()
        if not round:
            return None
        round.outcome = outcome
        round.completed_at = func.now()
        return round
