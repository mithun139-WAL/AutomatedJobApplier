from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class MetricsAggregationService(AbstractService):
    """Aggregates metrics across domains for analytics."""

    async def get_application_trend(
        self, user_id: uuid.UUID, period_type: str = "weekly", limit: int = 12
    ) -> ServiceResult:
        trend = await self._uow.application_metrics.get_trend(
            user_id, period_type, limit
        )
        return ServiceResult.ok(trend)

    async def get_ats_trend(
        self, user_id: uuid.UUID, period_type: str = "weekly", limit: int = 12
    ) -> ServiceResult:
        trend = await self._uow.ats_metrics.get_trend(
            user_id, period_type, limit
        )
        return ServiceResult.ok(trend)

    async def get_interview_trend(
        self, user_id: uuid.UUID, period_type: str = "weekly", limit: int = 12
    ) -> ServiceResult:
        trend = await self._uow.interview_metrics.get_trend(
            user_id, period_type, limit
        )
        return ServiceResult.ok(trend)
