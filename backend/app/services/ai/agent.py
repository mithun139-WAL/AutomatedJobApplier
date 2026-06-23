from __future__ import annotations

import uuid

from app.domains.ai.models import Agent, AgentRun, ExecutionLog
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class AgentService(AbstractService):
    """Manages agent definitions and execution lifecycle."""

    async def get_agent(self, name: str) -> ServiceResult[Agent]:
        agent = await self._uow.agents.get_by_name(name)
        if not agent:
            return ServiceResult.fail(f"Agent '{name}' not found")
        return ServiceResult.ok(agent)

    async def create_run(
        self,
        agent_name: str,
        user_id: uuid.UUID,
        input_data: dict | None = None,
    ) -> ServiceResult[AgentRun]:
        agent = await self._uow.agents.get_by_name(agent_name)
        if not agent:
            return ServiceResult.fail(f"Agent '{agent_name}' not found")

        run = await self._uow.agent_runs.create_run(
            agent_id=agent.id,
            agent_name=agent_name,
            user_id=user_id,
            input_data=input_data,
        )

        event = DomainEvent(
            aggregate_id=str(run.id),
            event_type="AgentRunCreated",
            payload={"agent_name": agent_name, "user_id": str(user_id)},
        )
        return ServiceResult.ok(run, events=[event])

    async def start_run(self, run_id: uuid.UUID) -> ServiceResult[AgentRun]:
        run = await self._uow.agent_runs.start_run(run_id)
        if not run:
            return ServiceResult.fail("Agent run not found")

        log = ExecutionLog(
            agent_run_id=run_id,
            step_type="decision",
            status="running",
            output="Agent run started",
        )
        await self._uow.execution_logs.create(log)
        return ServiceResult.ok(run)

    async def complete_run(
        self,
        run_id: uuid.UUID,
        output_data: dict | None = None,
        cost_data: dict | None = None,
    ) -> ServiceResult[AgentRun]:
        run = await self._uow.agent_runs.complete_run(
            run_id, output_data, cost_data
        )
        if not run:
            return ServiceResult.fail("Agent run not found")

        log = ExecutionLog(
            agent_run_id=run_id,
            step_type="decision",
            status="completed",
            output="Agent run completed",
        )
        await self._uow.execution_logs.create(log)

        event = DomainEvent(
            aggregate_id=str(run_id),
            event_type="AgentRunCompleted",
            payload={"agent_name": run.agent_name},
        )
        return ServiceResult.ok(run, events=[event])

    async def fail_run(
        self,
        run_id: uuid.UUID,
        error_message: str,
        error_trace: str | None = None,
    ) -> ServiceResult[AgentRun]:
        run = await self._uow.agent_runs.fail_run(
            run_id, error_message, error_trace
        )
        if not run:
            return ServiceResult.fail("Agent run not found")

        log = ExecutionLog(
            agent_run_id=run_id,
            step_type="decision",
            status="failed",
            output=error_message,
        )
        await self._uow.execution_logs.create(log)
        return ServiceResult.ok(run)
