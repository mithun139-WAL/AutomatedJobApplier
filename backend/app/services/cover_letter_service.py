from __future__ import annotations

import logging
import uuid

from app.ai.utils.tracking import track_agent_execution
from app.core.uow import UnitOfWork
from app.domains.cover_letter.models import CoverLetter
from app.schemas.ai.responses import (
    CoverLetterResponse,
    ExecutionMetadata,
)
from app.services.ai.errors import AgentExecutionError, PersistenceError
from app.services.base.service import AbstractService, ServiceResult

logger = logging.getLogger("app.services.cover_letter_service")


class CoverLetterService(AbstractService):
    async def generate_cover_letter(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        title: str = "AI-Generated Cover Letter",
        model_override: str | None = None,
    ) -> ServiceResult[CoverLetterResponse]:
        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        master = await self._uow.master_resumes.get_by_id(master_resume_id)
        if not master:
            return ServiceResult.fail("Master resume not found")

        resume_content = master.content_markdown or master.raw_text or ""
        job_description = job.description_md or job.description_raw or ""

        try:
            agent_result = await track_agent_execution(
                self._uow,
                "cover_letter_generator",
                user_id,
                job_title=job.role_title,
                company_name=job.company_name,
                job_description=job_description,
                candidate_name="",
                resume_summary=resume_content[:2000],
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError(
                "cover_letter_generator", "Cover letter generation failed"
            )

        data = agent_result["data"] or {}
        content = data.get("content", agent_result["data"].get("text", "")) if data else ""
        if not content:
            content = data.get("cover_letter", "")

        try:
            max_v = await self._uow.cover_letters.get_max_version(user_id, job_id)
            cover_letter = CoverLetter(
                user_id=user_id,
                job_id=job_id,
                master_resume_id=master_resume_id,
                title=title,
                content=content,
                version_number=max_v + 1,
                is_active=True,
            )
            await self._uow.cover_letters.create(cover_letter)
            await self._uow.cover_letters.deactivate_others(
                user_id, job_id, cover_letter.id
            )
        except Exception as e:
            raise PersistenceError("CoverLetter", str(e))

        return ServiceResult.ok(
            CoverLetterResponse(
                cover_letter_id=cover_letter.id,
                job_id=job_id,
                title=title,
                content=content,
                version_number=cover_letter.version_number,
                execution=ExecutionMetadata(
                    provider="ai",
                    model=agent_result["model"],
                    latency_ms=agent_result["latency_ms"],
                    tokens_input=agent_result["tokens_input"],
                    tokens_output=agent_result["tokens_output"],
                    finish_reason=agent_result.get("finish_reason", ""),
                ),
            )
        )
