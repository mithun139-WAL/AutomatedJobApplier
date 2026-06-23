import uuid

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.domains.jobs.models import SavedJob
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class SavedJobRepository(GenericRepository[SavedJob]):
    model = SavedJob

    async def get_by_user_and_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> SavedJob | None:
        stmt = select(SavedJob).where(
            SavedJob.user_id == user_id,
            SavedJob.job_id == job_id,
            SavedJob.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_user(
        self, user_id: uuid.UUID, pagination: PaginationParams | None = None
    ) -> Page[SavedJob]:
        pagination = pagination or PaginationParams()
        count_stmt = select(func.count()).select_from(SavedJob).where(
            SavedJob.user_id == user_id, SavedJob.deleted_at.is_(None)
        )
        total = (await self.session.execute(count_stmt)).scalar() or 0

        stmt = (
            select(SavedJob)
            .options(selectinload(SavedJob.job))
            .where(SavedJob.user_id == user_id, SavedJob.deleted_at.is_(None))
            .order_by(SavedJob.created_at.desc())
            .offset(pagination.offset).limit(pagination.limit)
        )
        items = list((await self.session.execute(stmt)).unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def list_saved_job_ids(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        stmt = select(SavedJob.job_id).where(
            SavedJob.user_id == user_id, SavedJob.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
