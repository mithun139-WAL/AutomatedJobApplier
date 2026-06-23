import uuid

from sqlalchemy import select

from app.domains.ai.models import EvaluationResult
from app.repositories.base.generic import GenericRepository


class EvaluationResultRepository(GenericRepository[EvaluationResult]):
    """Stores AI evaluation results."""

    model = EvaluationResult

    async def list_by_run(self, agent_run_id: uuid.UUID) -> list[EvaluationResult]:
        stmt = select(EvaluationResult).where(
            EvaluationResult.agent_run_id == agent_run_id
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
