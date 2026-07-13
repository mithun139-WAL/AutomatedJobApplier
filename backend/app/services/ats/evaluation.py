from __future__ import annotations

import uuid

from app.domains.ats.models import ATSEvaluation, ATSIteration
from app.services.base.service import AbstractService, ServiceResult


class ATSEvaluationService(AbstractService):
    """Manages ATS evaluation lifecycle."""

    async def create_evaluation(
        self,
        user_id: uuid.UUID,
        resume_version_id: uuid.UUID,
        job_id: uuid.UUID,
        overall_score: float,
        scores: dict | None = None,
        iteration_number: int = 1,
    ) -> ServiceResult[ATSEvaluation]:
        evaluation = ATSEvaluation(
            user_id=user_id,
            resume_version_id=resume_version_id,
            job_id=job_id,
            ats_score=overall_score,
        )
        await self._uow.ats_evaluations.create(evaluation)

        iteration = ATSIteration(
            evaluation_id=evaluation.id,
            resume_version_id=resume_version_id,
            iteration_number=iteration_number,
            score_delta=overall_score,
        )
        await self._uow.ats_iterations.create(iteration)

        await self._uow.resume_versions.update_ats_score(
            resume_version_id, overall_score
        )

        return ServiceResult.ok(evaluation)

    async def get_history(
        self, resume_version_id: uuid.UUID
    ) -> ServiceResult:
        evaluations = await self._uow.ats_evaluations.get_history(
            resume_version_id
        )
        return ServiceResult.ok(evaluations)
