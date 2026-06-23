import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeProject
from app.repositories.base.generic import GenericRepository


class ResumeProjectRepository(GenericRepository[ResumeProject]):
    """Manages project entries within a resume version."""

    model = ResumeProject

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeProject]:
        stmt = (
            select(ResumeProject)
            .where(ResumeProject.resume_version_id == resume_version_id)
            .order_by(ResumeProject.sort_order)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
