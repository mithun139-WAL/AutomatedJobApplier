from __future__ import annotations

import uuid

from app.domains.jobs.models import JobMatch
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class JobMatchService(AbstractService):
    """Manages job matching operations."""

    async def upsert_match(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_id: uuid.UUID,
        score: float,
    ) -> ServiceResult[JobMatch]:
        match = await self._uow.job_matches.upsert(
            user_id, job_id, resume_id, score
        )
        event = DomainEvent(
            aggregate_id=str(job_id),
            event_type="JobMatchUpdated",
            payload={
                "user_id": str(user_id),
                "score": score,
            },
        )
        return ServiceResult.ok(match, events=[event])

    async def get_matches(
        self, user_id: uuid.UUID, page: int = 0, limit: int = 50
    ) -> ServiceResult:
        from app.repositories.base.pagination import PaginationParams

        pagination = PaginationParams(offset=page * limit, limit=limit)
        result = await self._uow.job_matches.list_by_user(user_id, pagination)
        return ServiceResult.ok(result)
