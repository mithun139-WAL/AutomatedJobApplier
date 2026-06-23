import uuid

from sqlalchemy import select

from app.domains.interviews.models import InterviewNote
from app.repositories.base.generic import GenericRepository


class InterviewNoteRepository(GenericRepository[InterviewNote]):
    """Manages interview notes."""

    model = InterviewNote

    async def list_by_round(self, interview_round_id: uuid.UUID) -> list[InterviewNote]:
        stmt = select(InterviewNote).where(
            InterviewNote.interview_round_id == interview_round_id
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
