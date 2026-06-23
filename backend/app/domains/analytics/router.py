from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.services.analytics import MetricsAggregationService, PerformanceInsightService
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/analytics")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.get("/dashboard")
async def get_dashboard(db: DBSession):
    uow = await _get_uow(db)
    service = PerformanceInsightService(uow)
    result = await service.get_dashboard_summary(user_id=uuid.uuid4())
    return result.data


@router.get("/metrics/applications/trend")
async def get_application_trend(
    period_type: str = "weekly",
    limit: int = 12,
    db: DBSession = None,
):
    uow = await _get_uow(db)
    service = MetricsAggregationService(uow)
    result = await service.get_application_trend(
        user_id=uuid.uuid4(), period_type=period_type, limit=limit
    )
    return result.data
