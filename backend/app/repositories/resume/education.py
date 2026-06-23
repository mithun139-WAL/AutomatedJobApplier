import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeEducation
from app.repositories.base.generic import GenericRepository


class ResumeEducationRepository(GenericRepository[ResumeEducation]):
    """Manages education entries within a resume version."""

    model = ResumeEducation

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeEducation]:
        stmt = (
            select(ResumeEducation)
            .where(ResumeEducation.resume_version_id == resume_version_id)
            .order_by(ResumeEducation.sort_order)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
