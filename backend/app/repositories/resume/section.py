import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeSection
from app.repositories.base.generic import GenericRepository


class ResumeSectionRepository(GenericRepository[ResumeSection]):
    """Manages normalized sections within a resume version."""

    model = ResumeSection

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeSection]:
        stmt = (
            select(ResumeSection)
            .where(ResumeSection.resume_version_id == resume_version_id)
            .order_by(ResumeSection.sort_order)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_by_type(
        self, resume_version_id: uuid.UUID, section_type: str
    ) -> ResumeSection | None:
        stmt = select(ResumeSection).where(
            ResumeSection.resume_version_id == resume_version_id,
            ResumeSection.section_type == section_type,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()
