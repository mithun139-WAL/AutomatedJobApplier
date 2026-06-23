import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeVersionHistory
from app.repositories.base.generic import GenericRepository


class ResumeVersionHistoryRepository(GenericRepository[ResumeVersionHistory]):
    """Manages immutable state transition logs for resume versions."""

    model = ResumeVersionHistory

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeVersionHistory]:
        stmt = (
            select(ResumeVersionHistory)
            .where(ResumeVersionHistory.resume_version_id == resume_version_id)
            .order_by(ResumeVersionHistory.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
