import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.domains.ats.models import ATSOptimizationRun
from app.repositories.base.generic import GenericRepository


class ATSOptimizationRunRepository(GenericRepository[ATSOptimizationRun]):
    """Manages ATS optimization sessions."""

    model = ATSOptimizationRun

    async def create_run(
        self,
        user_id: uuid.UUID,
        master_resume_id: uuid.UUID,
        job_id: uuid.UUID,
        max_iterations: int = 3,
        target_score: int = 85,
    ) -> ATSOptimizationRun:
        run = ATSOptimizationRun(
            user_id=user_id,
            master_resume_id=master_resume_id,
            job_id=job_id,
            status="running",
            max_iterations=max_iterations,
            target_score=target_score,
            started_at=datetime.now(timezone.utc),
        )
        self.session.add(run)
        return run

    async def complete_run(
        self,
        id: uuid.UUID,
        status: str = "completed",
        final_score=None,
        final_resume_version_id: uuid.UUID | None = None,
    ) -> ATSOptimizationRun | None:
        stmt = select(ATSOptimizationRun).where(ATSOptimizationRun.id == id)
        result = await self.session.execute(stmt)
        run = result.unique().scalar_one_or_none()
        if run:
            run.status = status
            run.completed_at = datetime.now(timezone.utc)
            if final_score is not None:
                run.final_score = final_score
            if final_resume_version_id:
                run.final_resume_version_id = final_resume_version_id
        return run

    async def increment_iteration(self, id: uuid.UUID) -> ATSOptimizationRun | None:
        stmt = select(ATSOptimizationRun).where(ATSOptimizationRun.id == id)
        result = await self.session.execute(stmt)
        run = result.unique().scalar_one_or_none()
        if run:
            run.iterations_completed += 1
        return run
