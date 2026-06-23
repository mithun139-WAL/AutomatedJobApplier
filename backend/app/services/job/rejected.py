from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class RejectedJobService(AbstractService):
    """Manage rejected/dismissed jobs."""

    async def reject_job(self, user_id: uuid.UUID, job_id: uuid.UUID, reason: str | None = None, note: str | None = None) -> ServiceResult:
        existing = await self._uow.rejected_jobs.get_by_user_and_job(user_id, job_id)
        if existing:
            return ServiceResult.ok(existing)
        from app.domains.jobs.models import RejectedJob
        rejected = RejectedJob(user_id=user_id, job_id=job_id, reason=reason, note=note)
        await self._uow.rejected_jobs.create(rejected)
        return ServiceResult.ok(rejected)

    async def unreject_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> ServiceResult:
        existing = await self._uow.rejected_jobs.get_by_user_and_job(user_id, job_id)
        if not existing:
            return ServiceResult.fail("Job not rejected")
        await self._uow.rejected_jobs.soft_delete(existing.id)
        return ServiceResult.ok({"deleted": True})

    async def list_rejected(self, user_id: uuid.UUID, page: int = 0, limit: int = 50) -> ServiceResult:
        from app.repositories.base.pagination import PaginationParams
        pagination = PaginationParams(offset=page * limit, limit=limit)
        result = await self._uow.rejected_jobs.list_by_user(user_id, pagination)
        return ServiceResult.ok(result)

    async def is_rejected(self, user_id: uuid.UUID, job_id: uuid.UUID) -> ServiceResult:
        existing = await self._uow.rejected_jobs.get_by_user_and_job(user_id, job_id)
        return ServiceResult.ok({"rejected": existing is not None})
