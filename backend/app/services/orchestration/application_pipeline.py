from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from app.domains.applications.models import Application, ApplicationEvent, ApplicationStatusHistory
from app.domains.interviews.models import Interview
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class ApplicationPipelineOrchestrator(AbstractService):
    """
    Orchestrates: Verify -> Submit -> Track -> Follow-up

    Called by:
      - User approves an application for submission
      - Auto-apply agent (if auto-apply is enabled)

    Flow:
      1. Verify application is in READY state
      2. Verify resume version is APPROVED
      3. Capture frozen ATS score
      4. Submit application (mark as submitted, set timestamps)
      5. Create ApplicationSubmitted event
      6. On status change: update tracking, trigger interview creation if SCREENING
    """

    REQUIRED_SUBMIT_STATUS = "ready"

    async def prepare_application(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        cover_letter: str | None = None,
    ) -> ServiceResult[Application]:
        resume_version = await self._uow.resume_versions.get(resume_version_id)
        if not resume_version:
            return ServiceResult.fail("Resume version not found")

        if not resume_version.is_approved:
            return ServiceResult.fail("Resume version is not approved")

        application = Application(
            user_id=user_id,
            job_id=job_id,
            resume_version_id=resume_version_id,
            status="ready",
            cover_letter=cover_letter,
            ats_score_at_apply=resume_version.ats_score,
        )
        await self._uow.applications.create(application)

        history = ApplicationStatusHistory(
            application_id=application.id,
            previous_status=None,
            new_status="ready",
            changed_by=user_id,
            reason="Application prepared for submission",
        )
        await self._uow.application_status_history.create(history)

        app_event = ApplicationEvent(
            application_id=application.id,
            event_type="application_prepared",
            to_status="ready",
            metadata_json={
                "resume_version_id": str(resume_version_id),
                "ats_score_at_apply": (
                    float(resume_version.ats_score) if resume_version.ats_score else None
                ),
            },
            created_by="user",
        )
        await self._uow.application_events.create(app_event)

        events = [
            DomainEvent(
                aggregate_id=str(application.id),
                event_type="ApplicationPrepared",
                payload={
                    "user_id": str(user_id),
                    "job_id": str(job_id),
                    "resume_version_id": str(resume_version_id),
                    "ats_score": (
                        float(resume_version.ats_score) if resume_version.ats_score else None
                    ),
                },
            ),
        ]
        return ServiceResult.ok(application, events=events)

    async def process_submission(
        self,
        application_id: uuid.UUID,
        applied_via: str = "agent",
        application_url: str | None = None,
    ) -> ServiceResult[Application]:
        application = await self._uow.applications.get(application_id)
        if not application:
            return ServiceResult.fail("Application not found")

        if application.status != self.REQUIRED_SUBMIT_STATUS:
            return ServiceResult.fail(
                f"Application must be in '{self.REQUIRED_SUBMIT_STATUS}' status to submit. "
                f"Current status: '{application.status}'"
            )

        if application.applied_at is not None:
            return ServiceResult.fail("Application has already been submitted")

        resume_version = await self._uow.resume_versions.get(application.resume_version_id)
        if resume_version and not resume_version.is_approved:
            return ServiceResult.fail(
                "Resume version is no longer approved. Re-approve before submitting."
            )

        previous_status = application.status
        application.status = "applied"
        application.applied_at = datetime.now(timezone.utc)
        application.applied_via = applied_via
        application.application_url = application_url

        if resume_version and resume_version.ats_score:
            application.ats_score_at_apply = resume_version.ats_score

        history = ApplicationStatusHistory(
            application_id=application_id,
            previous_status=previous_status,
            new_status="applied",
            changed_by=application.user_id,
            reason=f"Application submitted via {applied_via}",
        )
        await self._uow.application_status_history.create(history)

        app_event = ApplicationEvent(
            application_id=application_id,
            event_type="submitted",
            from_status=previous_status,
            to_status="applied",
            notes=f"Submitted via {applied_via}",
            metadata_json={
                "applied_via": applied_via,
                "application_url": application_url,
                "ats_score_at_apply": (
                    float(application.ats_score_at_apply) if application.ats_score_at_apply else None
                ),
            },
            created_by="system",
        )
        await self._uow.application_events.create(app_event)

        events = [
            DomainEvent(
                aggregate_id=str(application_id),
                event_type="ApplicationSubmitted",
                payload={
                    "user_id": str(application.user_id),
                    "job_id": str(application.job_id),
                    "applied_via": applied_via,
                    "ats_score": (
                        float(application.ats_score_at_apply)
                        if application.ats_score_at_apply else None
                    ),
                },
            ),
        ]
        return ServiceResult.ok(application, events=events)

    async def process_status_change(
        self,
        application_id: uuid.UUID,
        new_status: str,
        reason: str | None = None,
        metadata: dict | None = None,
    ) -> ServiceResult[Application]:
        application = await self._uow.applications.get(application_id)
        if not application:
            return ServiceResult.fail("Application not found")

        previous_status = application.status
        application.status = new_status

        history = ApplicationStatusHistory(
            application_id=application_id,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=application.user_id,
            reason=reason,
        )
        await self._uow.application_status_history.create(history)

        app_event = ApplicationEvent(
            application_id=application_id,
            event_type="status_change",
            from_status=previous_status,
            to_status=new_status,
            notes=reason,
            metadata_json=metadata or {},
            created_by="system",
        )
        await self._uow.application_events.create(app_event)

        events = [
            DomainEvent(
                aggregate_id=str(application_id),
                event_type="ApplicationStatusChanged",
                payload={
                    "previous_status": previous_status,
                    "new_status": new_status,
                    "reason": reason,
                },
            ),
        ]

        if new_status == "screening":
            interview = Interview(
                application_id=application_id,
                status="scheduled",
            )
            await self._uow.interviews.create(interview)
            events.append(
                DomainEvent(
                    aggregate_id=str(application_id),
                    event_type="InterviewScheduled",
                    payload={
                        "interview_id": str(interview.id),
                        "application_id": str(application_id),
                    },
                )
            )

        return ServiceResult.ok(application, events=events)

    async def process_follow_up(
        self,
        application_id: uuid.UUID,
        days_until_follow_up: int = 7,
        note: str | None = None,
    ) -> ServiceResult[Application]:
        application = await self._uow.applications.get(application_id)
        if not application:
            return ServiceResult.fail("Application not found")

        application.follow_up_date = date.today() + timedelta(days=days_until_follow_up)
        if note:
            timestamp = datetime.now(timezone.utc).isoformat()
            application.notes = (application.notes or "") + f"\n[{timestamp}] {note}"

        app_event = ApplicationEvent(
            application_id=application_id,
            event_type="follow_up_scheduled",
            notes=note or f"Follow-up in {days_until_follow_up} days",
            metadata_json={"days_until_follow_up": days_until_follow_up},
            created_by="system",
        )
        await self._uow.application_events.create(app_event)

        return ServiceResult.ok(application)

    async def process_withdraw(
        self,
        application_id: uuid.UUID,
        reason: str | None = None,
    ) -> ServiceResult[Application]:
        application = await self._uow.applications.get(application_id)
        if not application:
            return ServiceResult.fail("Application not found")

        previous_status = application.status
        application.status = "withdrawn"

        history = ApplicationStatusHistory(
            application_id=application_id,
            previous_status=previous_status,
            new_status="withdrawn",
            changed_by=application.user_id,
            reason=reason,
        )
        await self._uow.application_status_history.create(history)

        app_event = ApplicationEvent(
            application_id=application_id,
            event_type="withdrawn",
            from_status=previous_status,
            to_status="withdrawn",
            notes=reason,
            created_by="user",
        )
        await self._uow.application_events.create(app_event)

        events = [
            DomainEvent(
                aggregate_id=str(application_id),
                event_type="ApplicationWithdrawn",
                payload={
                    "previous_status": previous_status,
                    "reason": reason,
                },
            ),
        ]
        return ServiceResult.ok(application, events=events)
