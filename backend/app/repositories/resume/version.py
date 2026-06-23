import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import selectinload

from app.domains.resume.models import ResumeVersion
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class ResumeVersionRepository(GenericRepository[ResumeVersion]):
    """Manages tailored resume versions — one per (master_resume, job) pair."""

    model = ResumeVersion

    async def create_version(
        self, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> ResumeVersion:
        max_v = await self._get_max_version(master_resume_id, job_id)
        version = ResumeVersion(
            master_resume_id=master_resume_id,
            job_id=job_id,
            version_number=(max_v or 0) + 1,
        )
        self.session.add(version)
        return version

    async def get_latest(
        self, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> ResumeVersion | None:
        stmt = (
            select(ResumeVersion)
            .where(
                ResumeVersion.master_resume_id == master_resume_id,
                ResumeVersion.job_id == job_id,
                ResumeVersion.deleted_at.is_(None),
            )
            .order_by(ResumeVersion.version_number.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_with_content(self, id: uuid.UUID) -> ResumeVersion | None:
        stmt = (
            select(ResumeVersion)
            .options(
                selectinload(ResumeVersion.sections),
                selectinload(ResumeVersion.experience_entries),
                selectinload(ResumeVersion.education_entries),
                selectinload(ResumeVersion.skill_entries),
                selectinload(ResumeVersion.projects),
            )
            .where(ResumeVersion.id == id, ResumeVersion.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_master(
        self, master_resume_id: uuid.UUID, pagination: PaginationParams | None = None
    ) -> Page[ResumeVersion]:
        pagination = pagination or PaginationParams()
        count_stmt = (
            select(func.count())
            .select_from(ResumeVersion)
            .where(
                ResumeVersion.master_resume_id == master_resume_id,
                ResumeVersion.deleted_at.is_(None),
            )
        )
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        stmt = (
            select(ResumeVersion)
            .where(
                ResumeVersion.master_resume_id == master_resume_id,
                ResumeVersion.deleted_at.is_(None),
            )
            .order_by(ResumeVersion.version_number.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.execute(stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def list_by_job(self, job_id: uuid.UUID) -> list[ResumeVersion]:
        stmt = (
            select(ResumeVersion)
            .where(ResumeVersion.job_id == job_id, ResumeVersion.deleted_at.is_(None))
            .order_by(ResumeVersion.version_number.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def approve_version(
        self, id: uuid.UUID, user_id: uuid.UUID
    ) -> ResumeVersion | None:
        stmt = select(ResumeVersion).where(
            ResumeVersion.id == id, ResumeVersion.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        version = result.unique().scalar_one_or_none()
        if version:
            from datetime import datetime, timezone

            version.is_approved = True
            version.approved_by = user_id
            version.approved_at = datetime.now(timezone.utc)
        return version

    async def update_ats_score(
        self, id: uuid.UUID, score
    ) -> ResumeVersion | None:
        stmt = select(ResumeVersion).where(
            ResumeVersion.id == id, ResumeVersion.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        version = result.unique().scalar_one_or_none()
        if version:
            version.ats_score = score
        return version

    async def _get_max_version(
        self, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> int | None:
        stmt = select(func.max(ResumeVersion.version_number)).where(
            ResumeVersion.master_resume_id == master_resume_id,
            ResumeVersion.job_id == job_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar()
