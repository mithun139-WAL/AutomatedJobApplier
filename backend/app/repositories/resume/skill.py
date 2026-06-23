import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeSkill
from app.repositories.base.generic import GenericRepository


class ResumeSkillRepository(GenericRepository[ResumeSkill]):
    """Manages skill entries within a resume version."""

    model = ResumeSkill

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeSkill]:
        stmt = (
            select(ResumeSkill)
            .where(ResumeSkill.resume_version_id == resume_version_id)
            .order_by(ResumeSkill.sort_order)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
