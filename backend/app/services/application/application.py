from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.applications.models import (
    Application,
    ApplicationEvent,
    ApplicationStatusHistory,
)
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class ApplicationService(AbstractService):
    """Manages the application lifecycle."""

    async def create_application(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        status: str = "saved",
        cover_letter: str | None = None,
        cover_letter_s3_key: str | None = None,
    ) -> ServiceResult[Application]:
        application = Application(
            user_id=user_id,
            job_id=job_id,
            resume_version_id=resume_version_id,
            status=status,
            cover_letter=cover_letter,
            cover_letter_s3_key=cover_letter_s3_key,
        )
        await self._uow.applications.create(application)

        history = ApplicationStatusHistory(
            application_id=application.id,
            from_status=None,
            to_status=status,
            changed_by="user",
            changed_by_user_id=user_id,
        )
        await self._uow.application_status_history.create(history)

        event = ApplicationEvent(
            application_id=application.id,
            event_type="STATUS_CHANGE",
            from_status=None,
            to_status=status,
            notes=f"Application created with status {status}",
            created_by="user",
        )
        await self._uow.application_events.create(event)

        domain_event = DomainEvent(
            aggregate_id=str(application.id),
            event_type="ApplicationCreated",
            payload={
                "user_id": str(user_id),
                "job_id": str(job_id),
                "status": status,
            },
        )
        return ServiceResult.ok(application, events=[domain_event])

    async def get_application(self, application_id: uuid.UUID) -> ServiceResult:
        app = await self._uow.applications.get_full_application(application_id)
        if not app:
            return ServiceResult.fail("Application not found")
        return ServiceResult.ok(app)

    async def get_pipeline(self, user_id: uuid.UUID) -> ServiceResult:
        pipeline = await self._uow.applications.get_pipeline(user_id)
        return ServiceResult.ok(pipeline)

    async def get_funnel_summary(self, user_id: uuid.UUID) -> ServiceResult:
        summary = await self._uow.applications.get_funnel_summary(user_id)
        return ServiceResult.ok(summary)

    async def update_application(
        self, application_id: uuid.UUID, user_id: uuid.UUID, updates: dict
    ) -> ServiceResult:
        app = await self._uow.applications.get(application_id)
        if not app:
            return ServiceResult.fail("Application not found")
        if str(app.user_id) != str(user_id):
            return ServiceResult.fail("Not authorized")

        allowed = {"notes", "cover_letter", "follow_up_date", "application_url", "applied_via", "ats_score_at_apply"}
        clean = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if not clean:
            return ServiceResult.ok(app)

        updated = await self._uow.applications.update_fields(application_id, clean)
        return ServiceResult.ok(updated)

    async def delete_application(
        self, application_id: uuid.UUID, user_id: uuid.UUID, reason: str | None = None
    ) -> ServiceResult:
        app = await self._uow.applications.get(application_id)
        if not app:
            return ServiceResult.fail("Application not found")
        if str(app.user_id) != str(user_id):
            return ServiceResult.fail("Not authorized")

        deleted = await self._uow.applications.soft_delete(application_id)
        if not deleted:
            return ServiceResult.fail("Failed to delete application")

        event = ApplicationEvent(
            application_id=application_id,
            event_type="STATUS_CHANGE",
            from_status=app.status,
            to_status="withdrawn",
            notes=reason or "Application withdrawn",
            created_by="user",
        )
        await self._uow.application_events.create(event)
        return ServiceResult.ok({"deleted": True})

    async def add_note(
        self, application_id: uuid.UUID, user_id: uuid.UUID, note: str
    ) -> ServiceResult:
        app = await self._uow.applications.get(application_id)
        if not app:
            return ServiceResult.fail("Application not found")

        event = ApplicationEvent(
            application_id=application_id,
            event_type="NOTE_ADDED",
            notes=note,
            created_by="user",
        )
        await self._uow.application_events.create(event)
        return ServiceResult.ok(event)

    async def get_events(self, application_id: uuid.UUID) -> ServiceResult:
        events = await self._uow.application_events.list_by_application(application_id)
        return ServiceResult.ok(events)

    async def get_status_history(self, application_id: uuid.UUID) -> ServiceResult:
        history = await self._uow.application_status_history.list_by_application(application_id)
        return ServiceResult.ok(history)
