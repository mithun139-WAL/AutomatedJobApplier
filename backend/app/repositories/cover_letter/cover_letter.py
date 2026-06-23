import uuid

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.domains.cover_letter.models import CoverLetter
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class CoverLetterRepository(GenericRepository[CoverLetter]):
    model = CoverLetter

    async def list_by_user(
        self, user_id: uuid.UUID, pagination: PaginationParams | None = None
    ) -> Page[CoverLetter]:
        pagination = pagination or PaginationParams()
        count_stmt = select(func.count()).select_from(CoverLetter).where(
            CoverLetter.user_id == user_id, CoverLetter.deleted_at.is_(None)
        )
        total = (await self.session.execute(count_stmt)).scalar() or 0

        stmt = (
            select(CoverLetter)
            .where(CoverLetter.user_id == user_id, CoverLetter.deleted_at.is_(None))
            .order_by(CoverLetter.created_at.desc())
            .offset(pagination.offset).limit(pagination.limit)
        )
        items = list((await self.session.execute(stmt)).unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def list_by_job(self, job_id: uuid.UUID) -> list[CoverLetter]:
        stmt = (
            select(CoverLetter)
            .where(CoverLetter.job_id == job_id, CoverLetter.deleted_at.is_(None))
            .order_by(CoverLetter.version_number.desc())
        )
        return list((await self.session.execute(stmt)).unique().scalars().all())

    async def get_active_for_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> CoverLetter | None:
        stmt = (
            select(CoverLetter)
            .where(
                CoverLetter.user_id == user_id,
                CoverLetter.job_id == job_id,
                CoverLetter.is_active == True,
                CoverLetter.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_max_version(self, user_id: uuid.UUID, job_id: uuid.UUID) -> int:
        stmt = select(func.max(CoverLetter.version_number)).where(
            CoverLetter.user_id == user_id,
            CoverLetter.job_id == job_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def deactivate_others(self, user_id: uuid.UUID, job_id: uuid.UUID, exclude_id: uuid.UUID) -> None:
        from sqlalchemy import update
        stmt = (
            update(CoverLetter)
            .where(
                CoverLetter.user_id == user_id,
                CoverLetter.job_id == job_id,
                CoverLetter.id != exclude_id,
                CoverLetter.deleted_at.is_(None),
            )
            .values(is_active=False)
        )
        await self.session.execute(stmt)
