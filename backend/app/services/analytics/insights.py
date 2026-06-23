from __future__ import annotations

import uuid

from app.services.base.service import AbstractService, ServiceResult


class PerformanceInsightService(AbstractService):
    """Generates actionable insights from analytics data."""

    async def get_dashboard_summary(
        self, user_id: uuid.UUID
    ) -> ServiceResult:
        funnel = await self._uow.applications.get_funnel_summary(user_id)
        return ServiceResult.ok({
            "funnel": funnel,
        })
