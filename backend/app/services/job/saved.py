from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class SavedJobService(AbstractService):
    """Manage saved/bookmarked jobs."""

    async def save_job(self, user_id: uuid.UUID, job_id: uuid.UUID, note: str | None = None) -> ServiceResult:
        existing = await self._uow.saved_jobs.get_by_user_and_job(user_id, job_id)
        if existing:
            return ServiceResult.ok(existing)
        from app.domains.jobs.models import SavedJob
        saved = SavedJob(user_id=user_id, job_id=job_id, note=note)
        await self._uow.saved_jobs.create(saved)
        return ServiceResult.ok(saved)

    async def unsave_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> ServiceResult:
        existing = await self._uow.saved_jobs.get_by_user_and_job(user_id, job_id)
        if not existing:
            return ServiceResult.fail("Job not saved")
        await self._uow.saved_jobs.soft_delete(existing.id)
        return ServiceResult.ok({"deleted": True})

    async def list_saved(self, user_id: uuid.UUID, page: int = 0, limit: int = 50) -> ServiceResult:
        from app.repositories.base.pagination import PaginationParams
        pagination = PaginationParams(offset=page * limit, limit=limit)
        result = await self._uow.saved_jobs.list_by_user(user_id, pagination)
        return ServiceResult.ok(result)
