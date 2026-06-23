from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.ai.agents.registry import AgentRegistry
from app.domains.ats.models import ATSEvaluation, ATSIteration, KeywordAnalysis
from app.services.ai import AgentService, LLMService
from app.services.base.service import AbstractService, ServiceResult


class ATSOrchestratorService(AbstractService):
    """
    Orchestrates ATS evaluation by reading resume/job content from DB,
    calling the ATSEvaluatorAgent, and persisting results.
    """

    async def evaluate(
        self,
        user_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        iteration_number: int = 1,
        model_override: str | None = None,
    ) -> ServiceResult[ATSEvaluation]:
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
        agent = AgentRegistry.get("ats_evaluator", agent_svc, llm_svc)
        if not agent:
            return ServiceResult.fail("ATS evaluator agent not found")

        result = await agent.execute(
            user_id=user_id,
            job_description=job_description,
            resume_content=resume_content,
            model_override=model_override,
        )
        if not result.success:
            return ServiceResult.fail(result.error or "ATS evaluation failed")

        data = result.data or {}

        threshold_score = 85
        ats_score_val = float(data.get("ats_score", 0))
        passed = ats_score_val >= threshold_score

        evaluation = ATSEvaluation(
            user_id=user_id,
            job_id=job_id,
            resume_version_id=resume_version_id,
            iteration_number=iteration_number,
            ats_score=ats_score_val,
            keyword_match_score=float(data.get("keyword_match_score") or 0),
            format_score=float(data.get("format_score") or 0),
            relevance_score=float(data.get("relevance_score") or 0),
            matched_keywords=[],
            missing_keywords=[],
            strengths=data.get("strengths"),
            weaknesses=data.get("weaknesses"),
            recommendations=data.get("recommendations"),
            raw_llm_response=result.text,
            model_used=result.model,
            passed_threshold=passed,
            threshold_score=threshold_score,
        )
        await self._uow.ats_evaluations.create(evaluation)

        await self._uow.resume_versions.update_ats_score(resume_version_id, ats_score_val)

        return ServiceResult.ok(evaluation)

    async def get_evaluation(self, evaluation_id: uuid.UUID) -> ServiceResult[ATSEvaluation]:
        evaluation = await self._uow.ats_evaluations.get_by_id(evaluation_id)
        if not evaluation:
            return ServiceResult.fail("Evaluation not found")
        return ServiceResult.ok(evaluation)

    async def get_history(
        self, resume_version_id: uuid.UUID
    ) -> ServiceResult:
        evaluations = await self._uow.ats_evaluations.get_history(resume_version_id)
        return ServiceResult.ok(evaluations)

    async def get_best_for_job(self, job_id: uuid.UUID) -> ServiceResult:
        best = await self._uow.ats_evaluations.get_best_score(job_id)
        return ServiceResult.ok({"best_score": best})
