from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class JobService(AbstractService):
    """Manages job posting lifecycle."""

    async def store_jobs(self, jobs_data: list[dict]) -> ServiceResult[dict]:
        created, updated = await self._uow.jobs.store_batch(jobs_data)
        return ServiceResult.ok({"created": created, "updated": updated})

    async def get_job(self, job_id: uuid.UUID) -> ServiceResult:
        job = await self._uow.jobs.get_with_details(job_id)
        if not job:
            return ServiceResult.fail("Job not found")
        return ServiceResult.ok(job)

    async def search_jobs(
        self,
        query: str,
        filters: dict | None = None,
        page: int = 0,
        limit: int = 50,
    ) -> ServiceResult:
        from app.repositories.base.pagination import PaginationParams

        pagination = PaginationParams(offset=page * limit, limit=limit)
        result = await self._uow.jobs.search(query, filters, pagination)
        return ServiceResult.ok(result)

    async def batch_update_status(
        self, ids: list[uuid.UUID], status: str
    ) -> ServiceResult:
        count = await self._uow.jobs.batch_update_status(ids, status)
        return ServiceResult.ok({"updated": count})
