from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.resume.models import MasterResume
from app.services.base.service import AbstractService, ServiceResult


class ResumeParsingService(AbstractService):
    """Coordinates the resume import and normalization pipeline."""

    async def parse_resume(
        self, resume_id: uuid.UUID, raw_text: str
    ) -> ServiceResult[MasterResume]:
        resume = await self._uow.master_resumes.get(resume_id)
        if not resume:
            return ServiceResult.fail("Master resume not found")

        resume.raw_text = raw_text
        resume.parsing_status = "processing"
        resume.parsed_at = datetime.now(timezone.utc)

        return ServiceResult.ok(resume)

    async def update_parsed_content(
        self,
        resume_id: uuid.UUID,
        content_markdown: str | None = None,
        content_json: dict | None = None,
    ) -> ServiceResult[MasterResume]:
        resume = await self._uow.master_resumes.get(resume_id)
        if not resume:
            return ServiceResult.fail("Master resume not found")

        if content_markdown:
            resume.content_markdown = content_markdown
        if content_json:
            resume.content_json = content_json
        resume.parsing_status = "completed"
        resume.parsed_at = datetime.now(timezone.utc)

        return ServiceResult.ok(resume)
