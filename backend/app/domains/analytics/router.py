from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Depends

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.services.analytics import MetricsAggregationService, PerformanceInsightService
from app.core.auth import CurrentUser
from app.domains.identity.models import User
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/analytics")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.get("/dashboard")
async def get_dashboard(db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = PerformanceInsightService(uow)
    result = await service.get_dashboard_summary(user_id=current_user.id)
    return result.data


@router.get("/metrics/applications/trend")
async def get_application_trend(
    current_user: CurrentUser,
    db: DBSession,
    period_type: str = "weekly",
    limit: int = 12,
):
    uow = await _get_uow(db)
    service = MetricsAggregationService(uow)
    result = await service.get_application_trend(
        user_id=current_user.id, period_type=period_type, limit=limit
    )
    return result.data
