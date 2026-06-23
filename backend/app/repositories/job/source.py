from sqlalchemy import select

from app.domains.jobs.models import JobSource
from app.repositories.base.generic import GenericRepository


class JobSourceRepository(GenericRepository[JobSource]):
    """Reference data for job source platforms."""

    model = JobSource

    async def get_by_name(self, name: str) -> JobSource | None:
        stmt = select(JobSource).where(JobSource.name == name)
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_active(self) -> list[JobSource]:
        stmt = select(JobSource).where(JobSource.is_active.is_(True))
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
