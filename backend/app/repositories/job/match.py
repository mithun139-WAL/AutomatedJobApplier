import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.domains.jobs.models import JobMatch
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class JobMatchRepository(GenericRepository[JobMatch]):
    """Stores the result of matching a resume against a job."""

    model = JobMatch

    async def get_by_user_and_job(
        self, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> JobMatch | None:
        stmt = select(JobMatch).where(
            JobMatch.user_id == user_id,
            JobMatch.job_id == job_id,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_user(
        self,
        user_id: uuid.UUID,
        pagination: PaginationParams | None = None,
    ) -> Page[JobMatch]:
        pagination = pagination or PaginationParams()
        count_stmt = (
            select(func.count())
            .select_from(JobMatch)
            .where(JobMatch.user_id == user_id)
        )
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        data_stmt = (
            select(JobMatch)
            .options(selectinload(JobMatch.job))
            .where(JobMatch.user_id == user_id)
            .order_by(JobMatch.match_score.desc().nullslast())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.execute(data_stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def list_matches_with_jobs(
        self,
        user_id: uuid.UUID,
        pagination: PaginationParams | None = None,
    ) -> Page[JobMatch]:
        return await self.list_by_user(user_id, pagination)

    async def upsert(
        self, user_id: uuid.UUID, job_id: uuid.UUID, resume_id: uuid.UUID, score
    ) -> JobMatch:
        existing = await self.get_by_user_and_job(user_id, job_id)
        if existing:
            existing.match_score = score
            existing.resume_version_id = resume_id
            return existing
        match = JobMatch(
            user_id=user_id,
            job_id=job_id,
            resume_version_id=resume_id,
            match_score=score,
        )
        self.session.add(match)
        return match
