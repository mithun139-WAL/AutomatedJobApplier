import uuid
from datetime import datetime

from sqlalchemy import func, select, tuple_, update
from sqlalchemy.orm import selectinload

from app.domains.jobs.models import Job
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class JobRepository(GenericRepository[Job]):
    """Manages job postings — the largest table in the system."""

    model = Job

    async def store_from_scraper(self, job_data: dict) -> Job:
        source = job_data["source"]
        external_id = job_data["external_id"]
        user_id = job_data["user_id"]

        existing = await self._find_by_source_ext_user(
            source, external_id, user_id
        )
        if existing:
            for key, value in job_data.items():
                setattr(existing, key, value)
            existing.scraped_at = datetime.utcnow()
            return existing
        job = Job(**job_data)
        self.session.add(job)
        return job

    async def store_batch(
        self, jobs_data: list[dict]
    ) -> tuple[int, int]:
        created = 0
        updated = 0
        for data in jobs_data:
            existing = await self._find_by_source_ext_user(
                data["source"], data["external_id"], data["user_id"]
            )
            if existing:
                for key, value in data.items():
                    setattr(existing, key, value)
                updated += 1
            else:
                self.session.add(Job(**data))
                created += 1
        return created, updated

    async def get_with_details(self, id: uuid.UUID) -> Job | None:
        from app.domains.jobs.models import Company

        stmt = (
            select(Job)
            .options(selectinload(Job.matches))
            .where(Job.id == id, Job.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_active(
        self,
        user_id: uuid.UUID,
        filters: dict | None = None,
        pagination: PaginationParams | None = None,
    ) -> Page[Job]:
        pagination = pagination or PaginationParams()
        count_stmt = (
            select(func.count())
            .select_from(Job)
            .where(
                Job.user_id == user_id,
                Job.status != "draft",
                Job.deleted_at.is_(None)
            )
        )
        data_stmt = (
            select(Job)
            .where(
                Job.user_id == user_id,
                Job.status != "draft",
                Job.deleted_at.is_(None)
            )
            .order_by(Job.created_at.desc())
        )
        if filters:
            for field, value in filters.items():
                col = getattr(Job, field, None)
                if col is not None:
                    count_stmt = count_stmt.where(col == value)
                    data_stmt = data_stmt.where(col == value)

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        data_stmt = data_stmt.offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(data_stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def search(
        self,
        query: str,
        filters: dict | None = None,
        pagination: PaginationParams | None = None,
    ) -> Page[Job]:
        pagination = pagination or PaginationParams()
        if not query or not query.strip():
            user_id = filters.get("user_id") if filters else None
            if user_id:
                return await self.list_active(user_id, filters, pagination)
            
            count_stmt = (
                select(func.count())
                .select_from(Job)
                .where(
                    Job.status != "draft",
                    Job.deleted_at.is_(None)
                )
            )
            data_stmt = (
                select(Job)
                .where(
                    Job.status != "draft",
                    Job.deleted_at.is_(None)
                )
                .order_by(Job.created_at.desc())
            )
        else:
            tsquery = func.plainto_tsquery("english", query)
            tsvector = func.to_tsvector("english", Job.description_md)

            count_stmt = (
                select(func.count())
                .select_from(Job)
                .where(
                    tsvector.op("@@")(tsquery),
                    Job.status != "draft",
                    Job.deleted_at.is_(None),
                )
            )
            data_stmt = (
                select(Job)
                .where(
                    tsvector.op("@@")(tsquery),
                    Job.status != "draft",
                    Job.deleted_at.is_(None),
                )
                .order_by(func.ts_rank(tsvector, tsquery).desc())
            )

        if filters:
            for field, value in filters.items():
                col = getattr(Job, field, None)
                if col is not None:
                    count_stmt = count_stmt.where(col == value)
                    data_stmt = data_stmt.where(col == value)

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        data_stmt = data_stmt.offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(data_stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def count_by_source(self, user_id: uuid.UUID) -> dict[str, int]:
        stmt = (
            select(Job.source, func.count())
            .where(Job.user_id == user_id, Job.deleted_at.is_(None))
            .group_by(Job.source)
        )
        result = await self.session.execute(stmt)
        return dict(result.all())

    async def batch_update_status(
        self, ids: list[uuid.UUID], status: str
    ) -> int:
        stmt = (
            update(Job)
            .where(Job.id.in_(ids), Job.deleted_at.is_(None))
            .values(status=status)
        )
        result = await self.session.execute(stmt)
        return result.rowcount

    async def mark_duplicates(
        self, source: str, external_ids: list[str]
    ) -> int:
        stmt = (
            update(Job)
            .where(Job.source == source, Job.external_id.in_(external_ids))
            .values(is_duplicate=True)
        )
        result = await self.session.execute(stmt)
        return result.rowcount

    async def salary_stats(
        self, user_id: uuid.UUID, filters: dict | None = None
    ) -> dict:
        from sqlalchemy import func as sa_func

        stmt = select(
            sa_func.min(Job.salary_min),
            sa_func.max(Job.salary_max),
            sa_func.avg(Job.salary_min),
        ).where(Job.user_id == user_id, Job.deleted_at.is_(None))
        if filters:
            for field, value in filters.items():
                col = getattr(Job, field, None)
                if col is not None:
                    stmt = stmt.where(col == value)
        result = await self.session.execute(stmt)
        row = result.one()
        return {
            "min": row[0],
            "max": row[1],
            "avg": float(row[2]) if row[2] else None,
        }

    async def _find_by_source_ext_user(
        self, source: str, external_id: str, user_id: uuid.UUID
    ) -> Job | None:
        stmt = select(Job).where(
            Job.source == source,
            Job.external_id == external_id,
            Job.user_id == user_id,
            Job.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()
