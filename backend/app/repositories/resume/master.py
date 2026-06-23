import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from app.domains.resume.models import MasterResume
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class MasterResumeRepository(GenericRepository[MasterResume]):
    """Manages the master resume — the user's canonical resume document."""

    model = MasterResume

    async def get_with_files(self, id: uuid.UUID) -> MasterResume | None:
        stmt = (
            select(MasterResume)
            .options(selectinload(MasterResume.files))
            .where(MasterResume.id == id, MasterResume.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_default(self, user_id: uuid.UUID) -> MasterResume | None:
        stmt = select(MasterResume).where(
            MasterResume.user_id == user_id,
            MasterResume.is_default.is_(True),
            MasterResume.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_user(
        self, user_id: uuid.UUID, pagination: PaginationParams | None = None
    ) -> Page[MasterResume]:
        stmt = (
            select(MasterResume)
            .options(selectinload(MasterResume.versions))
            .where(MasterResume.user_id == user_id, MasterResume.deleted_at.is_(None))
        )
        pagination = pagination or PaginationParams()

        from sqlalchemy import func

        count_stmt = (
            select(func.count())
            .select_from(MasterResume)
            .where(MasterResume.user_id == user_id, MasterResume.deleted_at.is_(None))
        )
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        stmt = stmt.offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def set_default(self, id: uuid.UUID, user_id: uuid.UUID) -> MasterResume | None:
        await self.session.execute(
            update(MasterResume)
            .where(
                MasterResume.user_id == user_id,
                MasterResume.is_default.is_(True),
                MasterResume.deleted_at.is_(None),
            )
            .values(is_default=False)
        )
        stmt = (
            select(MasterResume)
            .where(MasterResume.id == id, MasterResume.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        resume = result.unique().scalar_one_or_none()
        if resume:
            resume.is_default = True
        return resume

    async def search_content(
        self, user_id: uuid.UUID, query: str
    ) -> list[MasterResume]:
        from sqlalchemy import func as sa_func

        tsquery = sa_func.plainto_tsquery("english", query)
        tsvector = sa_func.to_tsvector("english", MasterResume.raw_text)
        stmt = (
            select(MasterResume)
            .where(
                MasterResume.user_id == user_id,
                tsvector.op("@@")(tsquery),
                MasterResume.deleted_at.is_(None),
            )
            .order_by(sa_func.ts_rank(tsvector, tsquery).desc())
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
