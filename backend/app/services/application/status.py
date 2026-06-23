from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.applications.models import (
    ApplicationEvent,
    ApplicationStatusHistory,
)
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class ApplicationStatusService(AbstractService):
    """Manages application status transitions."""

    async def update_status(
        self,
        application_id: uuid.UUID,
        new_status: str,
        reason: str | None = None,
        changed_by: uuid.UUID | None = None,
    ) -> ServiceResult:
        app = await self._uow.applications.get(application_id)
        if not app:
            return ServiceResult.fail("Application not found")

        previous = app.status
        app.status = new_status

        history = ApplicationStatusHistory(
            application_id=application_id,
            from_status=previous,
            to_status=new_status,
            reason=reason,
            changed_by="user",
            changed_by_user_id=changed_by,
        )
        await self._uow.application_status_history.create(history)

        event = ApplicationEvent(
            application_id=application_id,
            event_type="STATUS_CHANGE",
            from_status=previous,
            to_status=new_status,
            notes=f"Status changed from {previous} to {new_status}",
        )
        await self._uow.application_events.create(event)

        domain_event = DomainEvent(
            aggregate_id=str(application_id),
            event_type="ApplicationStatusChanged",
            payload={
                "previous_status": previous,
                "new_status": new_status,
                "reason": reason,
            },
        )
        return ServiceResult.ok(app, events=[domain_event])
