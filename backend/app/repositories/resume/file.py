import uuid

from sqlalchemy import select, update

from app.domains.resume.models import ResumeFile
from app.repositories.base.generic import GenericRepository


class ResumeFileRepository(GenericRepository[ResumeFile]):
    """Manages S3 file references for master resumes."""

    model = ResumeFile

    async def list_by_resume(self, resume_id: uuid.UUID) -> list[ResumeFile]:
        stmt = select(ResumeFile).where(ResumeFile.resume_id == resume_id)
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_primary(self, resume_id: uuid.UUID) -> ResumeFile | None:
        stmt = select(ResumeFile).where(
            ResumeFile.resume_id == resume_id,
            ResumeFile.is_primary.is_(True),
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def set_primary(self, file_id: uuid.UUID, resume_id: uuid.UUID) -> ResumeFile | None:
        await self.session.execute(
            update(ResumeFile)
            .where(
                ResumeFile.resume_id == resume_id,
                ResumeFile.is_primary.is_(True),
            )
            .values(is_primary=False)
        )
        stmt = select(ResumeFile).where(ResumeFile.id == file_id)
        result = await self.session.execute(stmt)
        file = result.unique().scalar_one_or_none()
        if file:
            file.is_primary = True
        return file
