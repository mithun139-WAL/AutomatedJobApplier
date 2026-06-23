import uuid

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.domains.jobs.models import RejectedJob
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class RejectedJobRepository(GenericRepository[RejectedJob]):
    model = RejectedJob

    async def get_by_user_and_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> RejectedJob | None:
        stmt = select(RejectedJob).where(
            RejectedJob.user_id == user_id,
            RejectedJob.job_id == job_id,
            RejectedJob.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_user(
        self, user_id: uuid.UUID, pagination: PaginationParams | None = None
    ) -> Page[RejectedJob]:
        pagination = pagination or PaginationParams()
        count_stmt = select(func.count()).select_from(RejectedJob).where(
            RejectedJob.user_id == user_id, RejectedJob.deleted_at.is_(None)
        )
        total = (await self.session.execute(count_stmt)).scalar() or 0

        stmt = (
            select(RejectedJob)
            .options(selectinload(RejectedJob.job))
            .where(RejectedJob.user_id == user_id, RejectedJob.deleted_at.is_(None))
            .order_by(RejectedJob.created_at.desc())
            .offset(pagination.offset).limit(pagination.limit)
        )
        items = list((await self.session.execute(stmt)).unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def list_rejected_job_ids(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        stmt = select(RejectedJob.job_id).where(
            RejectedJob.user_id == user_id, RejectedJob.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
