from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, Depends

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.schemas.application.application import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationStatusUpdate,
)
from app.services.application import ApplicationService, ApplicationStatusService
from app.shared.dependencies import DBSession
from app.core.auth import CurrentUser
from app.domains.identity.models import User

router = APIRouter(prefix="/applications")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.get("", response_model=list[ApplicationRead])
async def list_applications(db: DBSession):
    uow = await _get_uow(db)
    applications = await uow.applications.list()
    return applications.items


@router.post("", response_model=ApplicationRead, status_code=201)
async def create_application(body: ApplicationCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.create_application(
        user_id=current_user.id,
        job_id=body.job_id,
        resume_version_id=body.resume_version_id,
        status=body.status,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/{application_id}")
async def get_application(application_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.get_application(application_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.put("/{application_id}/status", response_model=ApplicationRead)
async def update_application_status(
    application_id: uuid.UUID, body: ApplicationStatusUpdate, db: DBSession, current_user: CurrentUser
):
    uow = await _get_uow(db)
    service = ApplicationStatusService(uow)
    result = await service.update_status(
        application_id=application_id,
        new_status=body.status,
        reason=body.reason,
        changed_by=current_user.id,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/pipeline")
async def get_pipeline(db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.get_pipeline(user_id=current_user.id)
    return result.data


@router.get("/stats/funnel")
async def get_funnel_summary(db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.get_funnel_summary(user_id=current_user.id)
    return result.data


@router.get("/{application_id}/events")
async def get_application_events(application_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.get_events(application_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.get("/{application_id}/status-history")
async def get_status_history(application_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.get_status_history(application_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.patch("/{application_id}")
async def update_application(application_id: uuid.UUID, body: dict, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.update_application(application_id, current_user.id, body)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.delete("/{application_id}", status_code=204)
async def delete_application(db: DBSession, current_user: CurrentUser, application_id: uuid.UUID, reason: str | None = None):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.delete_application(application_id, current_user.id, reason)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)


@router.post("/{application_id}/notes", status_code=201)
async def add_note(db: DBSession, current_user: CurrentUser, application_id: uuid.UUID, note: str):
    uow = await _get_uow(db)
    service = ApplicationService(uow)
    result = await service.add_note(application_id, current_user.id, note)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.get("/by-status")
async def list_by_status(
    db: DBSession,
    current_user: CurrentUser,
    status: str = Query(...),
    page: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    uow = await _get_uow(db)
    from app.repositories.base.pagination import PaginationParams
    pagination = PaginationParams(offset=page * limit, limit=limit)
    result = await uow.applications.list_by_status(current_user.id, status, pagination)
    return result


@router.get("/stats/time-in-stage/{application_id}")
async def get_time_in_stage(application_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    result = await uow.applications.get_time_in_stage(application_id)
    return result
