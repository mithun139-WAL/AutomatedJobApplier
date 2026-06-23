import uuid

from sqlalchemy import select

from app.domains.ai.models import ExecutionLog
from app.repositories.base.generic import GenericRepository


class ExecutionLogRepository(GenericRepository[ExecutionLog]):
    """Manages execution logs for agent runs."""

    model = ExecutionLog

    async def list_by_run(self, agent_run_id: uuid.UUID) -> list[ExecutionLog]:
        stmt = (
            select(ExecutionLog)
            .where(ExecutionLog.agent_run_id == agent_run_id)
            .order_by(ExecutionLog.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
