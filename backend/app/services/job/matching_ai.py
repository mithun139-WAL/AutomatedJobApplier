from __future__ import annotations

import uuid

from app.ai.agents.registry import AgentRegistry
from app.domains.jobs.models import JobMatch
from app.services.ai import AgentService, LLMService
from app.services.base.service import AbstractService, ServiceResult


class JobMatchOrchestratorService(AbstractService):
    """
    Orchestrates job matching by reading resume/job from DB,
    calling the JobMatcherAgent, and persisting the match result.
    """

    async def match(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        model_override: str | None = None,
    ) -> ServiceResult[JobMatch]:
        resume_version = await self._uow.resume_versions.get_with_content(resume_version_id)
        if not resume_version:
            return ServiceResult.fail("Resume version not found")

        job = await self._uow.jobs.get_by_id(job_id)
        if not job:
            return ServiceResult.fail("Job not found")

        resume_content = resume_version.content_markdown or "No content"
        job_description = job.description_md or job.description_raw or "No job description"

        agent_svc = AgentService(self._uow)
        llm_svc = LLMService(self._uow)
        agent = AgentRegistry.get("job_matcher", agent_svc, llm_svc)
        if not agent:
            return ServiceResult.fail("Job matcher agent not found")

        result = await agent.execute(
            user_id=user_id,
            job_description=job_description,
            resume_content=resume_content,
            model_override=model_override,
        )
        if not result.success:
            return ServiceResult.fail(result.error or "Job matching failed")

        data = result.data or {}
        score = float(data.get("match_score", 0))
        matched = data.get("matched_skills", [])
        missing = data.get("missing_skills", [])
        breakdown = data.get("score_breakdown", {})

        match = await self._uow.job_matches.upsert(
            user_id=user_id,
            job_id=job_id,
            resume_id=resume_version_id,
            score=score,
        )

        matched_skills_json = {"skills": matched, "missing": missing, "breakdown": breakdown, "reasoning": data.get("reasoning", "")}
        match.matched_skills = matched_skills_json

        return ServiceResult.ok(match)

    async def get_match(
        self, user_id: uuid.UUID, job_id: uuid.UUID
    ) -> ServiceResult[JobMatch]:
        match = await self._uow.job_matches.get_by_user_and_job(user_id, job_id)
        if not match:
            return ServiceResult.fail("Match not found")
        return ServiceResult.ok(match)
