from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query

from app.core.auth import CurrentUser
from app.core.uow import UnitOfWork
from app.services.observability import ObservabilityService
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/observability")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.get("/dashboard")
async def get_dashboard(
    days: int = Query(7, ge=1, le=90),
    current_user: CurrentUser = None,
    db: DBSession = None,
):
    uow = await _get_uow(db)
    service = ObservabilityService(uow)
    result = await service.get_dashboard_stats(
        user_id=current_user.id if current_user else None,
        days=days,
    )
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result.data


@router.get("/agents")
async def get_agent_performance(
    days: int = Query(30, ge=1, le=365),
    db: DBSession = None,
):
    uow = await _get_uow(db)
    service = ObservabilityService(uow)
    result = await service.get_agent_performance(days=days)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result.data


@router.get("/runs")
async def get_recent_runs(
    limit: int = Query(50, ge=1, le=200),
    status: str | None = Query(None),
    agent_name: str | None = Query(None),
    current_user: CurrentUser = None,
    db: DBSession = None,
):
    uow = await _get_uow(db)
    service = ObservabilityService(uow)
    result = await service.get_recent_agent_runs(
        user_id=current_user.id if current_user else None,
        limit=limit,
        status=status,
        agent_name=agent_name,
    )
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result.data


@router.get("/runs/{run_id}")
async def get_run_detail(
    run_id: uuid.UUID,
    db: DBSession = None,
):
    uow = await _get_uow(db)
    service = ObservabilityService(uow)
    result = await service.get_run_detail(run_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.get("/jobs")
async def get_background_jobs(
    queue: str = Query("default"),
    db: DBSession = None,
):
    try:
        from app.core.jobs import job_queue

        jobs = job_queue.get_all_jobs(queue=queue)
        return jobs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
