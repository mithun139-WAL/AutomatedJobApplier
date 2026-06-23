import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domains.ai.models import AgentRun
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class AgentRunRepository(GenericRepository[AgentRun]):
    """Records every agent execution for observability."""

    model = AgentRun

    async def create_run(
        self, agent_id: uuid.UUID, agent_name: str, user_id: uuid.UUID, input_data: dict | None = None
    ) -> AgentRun:
        run = AgentRun(
            agent_id=agent_id,
            agent_name=agent_name,
            user_id=user_id,
            input_data=input_data or {},
            status="pending",
        )
        self.session.add(run)
        return run

    async def start_run(self, id: uuid.UUID) -> AgentRun | None:
        stmt = select(AgentRun).where(AgentRun.id == id)
        result = await self.session.execute(stmt)
        run = result.unique().scalar_one_or_none()
        if run:
            run.status = "running"
            run.started_at = datetime.now(timezone.utc)
        return run

    async def complete_run(
        self, id: uuid.UUID, output_data: dict | None = None, cost_data: dict | None = None
    ) -> AgentRun | None:
        stmt = select(AgentRun).where(AgentRun.id == id)
        result = await self.session.execute(stmt)
        run = result.unique().scalar_one_or_none()
        if run:
            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            if output_data:
                run.output_data = output_data
            if cost_data:
                run.total_cost = cost_data.get("total_cost")
                run.total_tokens = cost_data.get("total_tokens")
        return run

    async def fail_run(
        self, id: uuid.UUID, error_message: str, error_trace: str | None = None
    ) -> AgentRun | None:
        stmt = select(AgentRun).where(AgentRun.id == id)
        result = await self.session.execute(stmt)
        run = result.unique().scalar_one_or_none()
        if run:
            run.status = "failed"
            run.completed_at = datetime.now(timezone.utc)
            run.error_message = error_message
            run.error_trace = error_trace
        return run

    async def get_with_logs(self, id: uuid.UUID) -> AgentRun | None:
        stmt = (
            select(AgentRun)
            .options(
                selectinload(AgentRun.llm_responses),
                selectinload(AgentRun.execution_logs),
            )
            .where(AgentRun.id == id)
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_user(
        self, user_id: uuid.UUID, pagination: PaginationParams | None = None
    ) -> Page[AgentRun]:
        from sqlalchemy import func

        pagination = pagination or PaginationParams()
        count_stmt = (
            select(func.count())
            .select_from(AgentRun)
            .where(AgentRun.user_id == user_id)
        )
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        data_stmt = (
            select(AgentRun)
            .where(AgentRun.user_id == user_id)
            .order_by(AgentRun.created_at.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.execute(data_stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)
