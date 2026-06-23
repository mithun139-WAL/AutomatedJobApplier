from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.resume.models import ResumeVersion, ResumeVersionHistory
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class ResumeVersionService(AbstractService):
    """Manages AI-generated tailored resume versions."""

    async def create_version(
        self,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        content_markdown: str | None = None,
        content_json: dict | None = None,
        tailoring_notes: str | None = None,
    ) -> ServiceResult[ResumeVersion]:
        master = await self._uow.master_resumes.get(master_resume_id)
        if not master:
            return ServiceResult.fail("Master resume not found")

        version = await self._uow.resume_versions.create_version(
            master_resume_id, job_id
        )
        version.content_markdown = content_markdown
        version.content_json = content_json
        version.tailoring_notes = tailoring_notes
        version.status = "draft"

        history = ResumeVersionHistory(
            resume_version_id=version.id,
            previous_status=None,
            new_status="draft",
            change_reason="Version created",
        )
        await self._uow.resume_version_history.create(history)

        event = DomainEvent(
            aggregate_id=str(version.id),
            event_type="ResumeVersionCreated",
            payload={
                "master_resume_id": str(master_resume_id),
                "job_id": str(job_id),
                "version_number": version.version_number,
            },
        )
        return ServiceResult.ok(version, events=[event])

    async def approve_version(
        self, version_id: uuid.UUID, user_id: uuid.UUID
    ) -> ServiceResult[ResumeVersion]:
        version = await self._uow.resume_versions.approve_version(version_id, user_id)
        if not version:
            return ServiceResult.fail("Resume version not found")

        previous = version.status
        version.status = "approved"
        history = ResumeVersionHistory(
            resume_version_id=version.id,
            previous_status=previous,
            new_status="approved",
            change_reason="Approved by user",
            created_by="user",
        )
        await self._uow.resume_version_history.create(history)

        event = DomainEvent(
            aggregate_id=str(version_id),
            event_type="ResumeVersionApproved",
            payload={"user_id": str(user_id)},
        )
        return ServiceResult.ok(version, events=[event])

    async def update_status(
        self,
        version_id: uuid.UUID,
        new_status: str,
        reason: str | None = None,
        ats_score=None,
    ) -> ServiceResult[ResumeVersion]:
        version = await self._uow.resume_versions.get(version_id)
        if not version:
            return ServiceResult.fail("Resume version not found")

        previous = version.status
        version.status = new_status
        if ats_score is not None:
            version.ats_score = ats_score

        history = ResumeVersionHistory(
            resume_version_id=version.id,
            previous_status=previous,
            new_status=new_status,
            change_reason=reason,
            ats_score=ats_score,
        )
        await self._uow.resume_version_history.create(history)

        return ServiceResult.ok(version)

    async def get_latest(
        self, master_resume_id: uuid.UUID, job_id: uuid.UUID
    ) -> ServiceResult[ResumeVersion]:
        version = await self._uow.resume_versions.get_latest(
            master_resume_id, job_id
        )
        if not version:
            return ServiceResult.fail("No version found")
        return ServiceResult.ok(version)
