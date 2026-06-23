from __future__ import annotations

import uuid

from app.domains.interviews.models import Interview, InterviewRound
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class InterviewService(AbstractService):
    """Manages the interview process."""

    async def create_for_application(
        self,
        application_id: uuid.UUID,
        user_id: uuid.UUID,
        scheduled_at=None,
    ) -> ServiceResult[Interview]:
        interview = Interview(
            application_id=application_id,
            status="scheduled",
            scheduled_at=scheduled_at,
        )
        await self._uow.interviews.create(interview)

        event = DomainEvent(
            aggregate_id=str(interview.id),
            event_type="InterviewScheduled",
            payload={"application_id": str(application_id)},
        )
        return ServiceResult.ok(interview, events=[event])

    async def get_with_rounds(self, interview_id: uuid.UUID) -> ServiceResult:
        interview = await self._uow.interviews.get_with_rounds(interview_id)
        if not interview:
            return ServiceResult.fail("Interview not found")
        return ServiceResult.ok(interview)
