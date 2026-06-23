from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.ai.agents.registry import AgentRegistry
from app.domains.resume.models import ResumeVersion
from app.services.ai import AgentService, LLMService
from app.services.base.service import AbstractService, ServiceResult


class ResumeTailorOrchestratorService(AbstractService):
    """
    Orchestrates resume tailoring by reading master resume + job from DB,
    calling the ResumeTailorAgent, and creating a new ResumeVersion.
    """

    async def tailor(
        self,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        previous_score: int = 0,
        tailoring_notes: str = "",
        model_override: str | None = None,
    ) -> ServiceResult[ResumeVersion]:
        master_resume = await self._uow.master_resumes.get_by_id(master_resume_id)
        if not master_resume:
            return ServiceResult.fail("Master resume not found")

        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        master_content = master_resume.content_markdown or master_resume.raw_text or "No content"
        job_description = job.description_md or job.description_raw or "No job description"

        agent_svc = AgentService(self._uow)
        llm_svc = LLMService(self._uow)
        agent = AgentRegistry.get("resume_tailor", agent_svc, llm_svc)
        if not agent:
            return ServiceResult.fail("Resume tailor agent not found")

        result = await agent.execute(
            user_id=user_id,
            job_description=job_description,
            master_resume=master_content,
            previous_score=previous_score,
            tailoring_notes=tailoring_notes,
            model_override=model_override,
        )
        if not result.success:
            return ServiceResult.fail(result.error or "Resume tailoring failed")

        data = result.data or {}

        version = await self._uow.resume_versions.create_version(master_resume_id, job_id)
        version.content_markdown = data.get("content_markdown", "")
        version.tailoring_notes = data.get("tailoring_notes", "")
        version.status = "draft"

        return ServiceResult.ok(version)

    async def approve_version(
        self, version_id: uuid.UUID, user_id: uuid.UUID
    ) -> ServiceResult[ResumeVersion]:
        version = await self._uow.resume_versions.approve_version(version_id, user_id)
        if not version:
            return ServiceResult.fail("Resume version not found")
        return ServiceResult.ok(version)

    async def get_versions_for_job(
        self, job_id: uuid.UUID
    ) -> ServiceResult:
        versions = await self._uow.resume_versions.list_by_job(job_id)
        return ServiceResult.ok(versions)

    async def get_version(
        self, version_id: uuid.UUID
    ) -> ServiceResult[ResumeVersion]:
        version = await self._uow.resume_versions.get_with_content(version_id)
        if not version:
            return ServiceResult.fail("Resume version not found")
        return ServiceResult.ok(version)
