from __future__ import annotations

import uuid

from app.ai.agents.registry import AgentRegistry
from app.domains.cover_letter.models import CoverLetter
from app.services.ai import AgentService, LLMService
from app.services.base.service import AbstractService, ServiceResult


class CoverLetterService(AbstractService):
    """Manages cover letter generation, versioning, and lifecycle."""

    async def generate(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        title: str = "AI-Generated Cover Letter",
        model_override: str | None = None,
    ) -> ServiceResult[CoverLetter]:
        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        master = await self._uow.master_resumes.get_by_id(master_resume_id)
        if not master:
            return ServiceResult.fail("Master resume not found")

        resume_content = master.content_markdown or master.raw_text or ""
        job_description = job.description_md or job.description_raw or ""

        agent_svc = AgentService(self._uow)
        llm_svc = LLMService(self._uow)
        agent = AgentRegistry.get("cover_letter_generator", agent_svc, llm_svc)
        if not agent:
            return ServiceResult.fail("Cover letter agent not found")

        result = await agent.execute(
            user_id=user_id,
            job_title=job.role_title,
            company_name=job.company_name,
            job_description=job_description,
            candidate_name="",
            resume_summary=resume_content[:2000],
            model_override=model_override,
        )

        if not result.success:
            return ServiceResult.fail(result.error or "Cover letter generation failed")

        content = result.data.get("content", result.text) if result.data else result.text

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
        await self._uow.cover_letters.deactivate_others(user_id, job_id, cover_letter.id)

        return ServiceResult.ok(cover_letter)

    async def create(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        title: str,
        content: str,
        master_resume_id: uuid.UUID | None = None,
    ) -> ServiceResult[CoverLetter]:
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
        await self._uow.cover_letters.deactivate_others(user_id, job_id, cover_letter.id)
        return ServiceResult.ok(cover_letter)

    async def update(
        self, cover_letter_id: uuid.UUID, user_id: uuid.UUID, updates: dict
    ) -> ServiceResult[CoverLetter]:
        cl = await self._uow.cover_letters.get_by_id(cover_letter_id)
        if not cl:
            return ServiceResult.fail("Cover letter not found")
        if str(cl.user_id) != str(user_id):
            return ServiceResult.fail("Not authorized")

        allowed = {"title", "content"}
        clean = {k: v for k, v in updates.items() if k in allowed}
        if not clean:
            return ServiceResult.ok(cl)

        updated = await self._uow.cover_letters.update_fields(cover_letter_id, clean)
        return ServiceResult.ok(updated)

    async def delete(self, cover_letter_id: uuid.UUID, user_id: uuid.UUID) -> ServiceResult:
        cl = await self._uow.cover_letters.get_by_id(cover_letter_id)
        if not cl:
            return ServiceResult.fail("Cover letter not found")
        if str(cl.user_id) != str(user_id):
            return ServiceResult.fail("Not authorized")

        await self._uow.cover_letters.soft_delete(cover_letter_id)
        return ServiceResult.ok({"deleted": True})

    async def duplicate(
        self, cover_letter_id: uuid.UUID, user_id: uuid.UUID
    ) -> ServiceResult[CoverLetter]:
        cl = await self._uow.cover_letters.get_by_id(cover_letter_id)
        if not cl:
            return ServiceResult.fail("Cover letter not found")

        max_v = await self._uow.cover_letters.get_max_version(user_id, cl.job_id)
        dup = CoverLetter(
            user_id=user_id,
            job_id=cl.job_id,
            master_resume_id=cl.master_resume_id,
            title=f"{cl.title} (copy)",
            content=cl.content,
            version_number=max_v + 1,
            is_active=True,
        )
        await self._uow.cover_letters.create(dup)
        return ServiceResult.ok(dup)

    async def get_for_job(self, user_id: uuid.UUID, job_id: uuid.UUID) -> ServiceResult:
        covers = await self._uow.cover_letters.list_by_job(job_id)
        return ServiceResult.ok(covers)
