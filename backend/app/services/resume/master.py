from __future__ import annotations

import uuid

from app.domains.resume.models import MasterResume
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class MasterResumeService(AbstractService):
    """Manages the canonical, human-authored master resume lifecycle."""

    async def create_master(
        self,
        user_id: uuid.UUID,
        name: str,
        title: str | None = None,
        summary: str | None = None,
    ) -> ServiceResult[MasterResume]:
        resume = MasterResume(
            user_id=user_id, name=name, is_default=False
        )
        await self._uow.master_resumes.create(resume)
        await self._uow.flush()
        event = DomainEvent(
            aggregate_id=str(resume.id),
            event_type="MasterResumeCreated",
            payload={"user_id": str(user_id), "name": name},
        )
        return ServiceResult.ok(resume, events=[event])

    async def update_master(
        self, resume_id: uuid.UUID, updates: dict
    ) -> ServiceResult[MasterResume]:
        resume = await self._uow.master_resumes.get(resume_id)
        if not resume:
            return ServiceResult.fail("Master resume not found")
        for key, value in updates.items():
            setattr(resume, key, value)
        return ServiceResult.ok(resume)

    async def archive(self, resume_id: uuid.UUID) -> ServiceResult[MasterResume]:
        deleted = await self._uow.master_resumes.soft_delete(resume_id)
        if not deleted:
            return ServiceResult.fail("Master resume not found")
        resume = await self._uow.master_resumes.get(resume_id, include_deleted=True)
        event = DomainEvent(
            aggregate_id=str(resume_id),
            event_type="MasterResumeArchived",
            payload={},
        )
        return ServiceResult.ok(resume, events=[event])

    async def get_with_versions(
        self, resume_id: uuid.UUID
    ) -> ServiceResult[MasterResume]:
        resume = await self._uow.master_resumes.get_with_files(resume_id)
        if not resume:
            return ServiceResult.fail("Master resume not found")
        return ServiceResult.ok(resume)

    async def set_default(self, resume_id: uuid.UUID) -> ServiceResult[MasterResume]:
        resume = await self._uow.master_resumes.get(resume_id)
        if not resume:
            return ServiceResult.fail("Master resume not found")
        result = await self._uow.master_resumes.set_default(resume_id, resume.user_id)
        return ServiceResult.ok(result)
