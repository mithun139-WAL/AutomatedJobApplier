from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.ats.models import ATSOptimizationRun, ATSIteration
from app.services.ats.orchestrator import ATSOrchestratorService
from app.services.base.service import AbstractService, ServiceResult


class OptimizationLoopService(AbstractService):
    """
    Orchestrates the iterative ATS optimization loop:

    1. Create a new ResumeVersion (tailored for the job)
    2. Evaluate it with the ATSEvaluatorAgent
    3. If score >= target_score OR iterations_exhausted → complete
    4. Otherwise → generate suggestions and loop back to step 1
    """

    async def create_run(
        self,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        max_iterations: int = 3,
        target_score: int = 85,
    ) -> ServiceResult[ATSOptimizationRun]:
        run = await self._uow.ats_optimization_runs.create_run(
            user_id=user_id,
            master_resume_id=master_resume_id,
            job_id=job_id,
            max_iterations=max_iterations,
            target_score=target_score,
        )
        return ServiceResult.ok(run)

    async def run_optimization(
        self,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        max_iterations: int = 3,
        target_score: int = 85,
        model_override: str | None = None,
    ) -> ServiceResult[ATSOptimizationRun]:
        """Run the full optimization loop synchronously."""
        run = await self._uow.ats_optimization_runs.create_run(
            user_id=user_id,
            master_resume_id=master_resume_id,
            job_id=job_id,
            max_iterations=max_iterations,
            target_score=target_score,
        )

        from app.services.resume.tailoring import ResumeTailorOrchestratorService

        tailor_svc = ResumeTailorOrchestratorService(self._uow)
        ats_svc = ATSOrchestratorService(self._uow)

        final_score = 0.0
        final_version_id = None

        for iteration in range(1, max_iterations + 1):
            tailoring_notes = ""
            if iteration == 1:
                tailoring_notes = f"Initial tailoring for job {job_id}"
            else:
                tailoring_notes = f"Iteration {iteration}: improve based on previous ATS score {final_score}"

            tailor_result = await tailor_svc.tailor(
                user_id=user_id,
                master_resume_id=master_resume_id,
                job_id=job_id,
                previous_score=int(final_score),
                tailoring_notes=tailoring_notes,
                model_override=model_override,
            )
            if not tailor_result.success:
                await self._uow.ats_optimization_runs.complete_run(
                    run.id, status="failed", final_score=final_score,
                    final_resume_version_id=final_version_id,
                )
                return ServiceResult.fail(tailor_result.error or "Tailoring failed")

            version = tailor_result.data
            final_version_id = version.id

            eval_result = await ats_svc.evaluate(
                user_id=user_id,
                job_id=job_id,
                resume_version_id=version.id,
                iteration_number=iteration,
                model_override=model_override,
            )
            if not eval_result.success:
                await self._uow.ats_optimization_runs.complete_run(
                    run.id, status="failed", final_score=final_score,
                    final_resume_version_id=final_version_id,
                )
                return ServiceResult.fail(eval_result.error or "Evaluation failed")

            evaluation = eval_result.data
            final_score = float(evaluation.ats_score)

            await self._uow.ats_optimization_runs.increment_iteration(run.id)

            if final_score >= target_score:
                await self._uow.ats_optimization_runs.complete_run(
                    run.id, status="completed", final_score=final_score,
                    final_resume_version_id=final_version_id,
                )
                return ServiceResult.ok(run)

        maxed = "max_iterations_reached"
        await self._uow.ats_optimization_runs.complete_run(
            run.id, status=maxed, final_score=final_score,
            final_resume_version_id=final_version_id,
        )
        return ServiceResult.ok(run)

    async def run_iteration(
        self,
        run_id: uuid.UUID,
        model_override: str | None = None,
    ) -> ServiceResult:
        """Run a single iteration of an existing optimization run."""
        run = await self._uow.ats_optimization_runs.get_by_id(run_id)
        if not run:
            return ServiceResult.fail("Optimization run not found")
        if run.status != "running":
            return ServiceResult.fail("Optimization run is not in 'running' status")

        from app.services.resume.tailoring import ResumeTailorOrchestratorService

        tailor_svc = ResumeTailorOrchestratorService(self._uow)
        ats_svc = ATSOrchestratorService(self._uow)

        iteration_number = run.iterations_completed + 1
        tailoring_notes = f"Iteration {iteration_number}: improve based on previous score {run.final_score}"

        tailor_result = await tailor_svc.tailor(
            user_id=run.user_id,
            master_resume_id=run.master_resume_id,
            job_id=run.job_id,
            previous_score=int(run.final_score or 0),
            tailoring_notes=tailoring_notes,
            model_override=model_override,
        )
        if not tailor_result.success:
            await self._uow.ats_optimization_runs.complete_run(
                run.id, status="failed", final_score=run.final_score,
                final_resume_version_id=run.final_resume_version_id,
            )
            return ServiceResult.fail(tailor_result.error or "Tailoring failed")

        version = tailor_result.data
        eval_result = await ats_svc.evaluate(
            user_id=run.user_id,
            job_id=run.job_id,
            resume_version_id=version.id,
            iteration_number=iteration_number,
            model_override=model_override,
        )
        if not eval_result.success:
            return ServiceResult.fail(eval_result.error or "Evaluation failed")

        evaluation = eval_result.data
        score = float(evaluation.ats_score)
        await self._uow.ats_optimization_runs.increment_iteration(run.id)

        target = run.target_score
        if score >= target:
            await self._uow.ats_optimization_runs.complete_run(
                run.id, status="completed", final_score=score,
                final_resume_version_id=version.id,
            )
        elif iteration_number >= run.max_iterations:
            await self._uow.ats_optimization_runs.complete_run(
                run.id, status="max_iterations_reached", final_score=score,
                final_resume_version_id=version.id,
            )
        else:
            run.final_score = score
            run.final_resume_version_id = version.id

        return ServiceResult.ok(run)

    async def complete_run(
        self,
        run_id: uuid.UUID,
        status: str = "completed",
        final_score=None,
        final_resume_version_id: uuid.UUID | None = None,
    ) -> ServiceResult:
        run = await self._uow.ats_optimization_runs.complete_run(
            run_id, status, final_score, final_resume_version_id
        )
        if not run:
            return ServiceResult.fail("Optimization run not found")
        return ServiceResult.ok(run)
