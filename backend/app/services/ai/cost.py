from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class CostTrackingService(AbstractService):
    """Tracks and aggregates LLM usage costs."""

    async def get_run_cost(self, agent_run_id: uuid.UUID) -> ServiceResult:
        from app.domains.ai.models import LLMResponse
        from sqlalchemy import func, select

        stmt = select(
            func.sum(LLMResponse.cost),
            func.sum(LLMResponse.tokens_in),
            func.sum(LLMResponse.tokens_out),
        ).where(LLMResponse.agent_run_id == agent_run_id)
        result = await self._uow._session.execute(stmt)
        row = result.one()

        return ServiceResult.ok({
            "total_cost": float(row[0]) if row[0] else 0.0,
            "total_tokens_in": row[1] or 0,
            "total_tokens_out": row[2] or 0,
        })

    async def get_user_costs(
        self, user_id: uuid.UUID, limit: int = 30
    ) -> ServiceResult:
        run = await self._uow.agent_runs.list_by_user(
            user_id,
        )
        return ServiceResult.ok(run)
