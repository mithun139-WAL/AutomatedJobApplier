from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class InterviewPrepService(AbstractService):
    """Manages interview preparation content."""

    async def add_preparation(
        self, interview_id: uuid.UUID, prep_data: dict
    ) -> ServiceResult:
        interview = await self._uow.interviews.add_preparation_content(
            interview_id, prep_data
        )
        if not interview:
            return ServiceResult.fail("Interview not found")
        return ServiceResult.ok(interview)
