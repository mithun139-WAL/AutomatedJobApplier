import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeExperience
from app.repositories.base.generic import GenericRepository


class ResumeExperienceRepository(GenericRepository[ResumeExperience]):
    """Manages work experience entries within a resume version."""

    model = ResumeExperience

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeExperience]:
        stmt = (
            select(ResumeExperience)
            .where(ResumeExperience.resume_version_id == resume_version_id)
            .order_by(ResumeExperience.sort_order)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
