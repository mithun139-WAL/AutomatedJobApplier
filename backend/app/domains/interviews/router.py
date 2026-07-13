from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Depends

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.schemas.interview.interview import InterviewCreate, InterviewRead
from app.services.interview import InterviewService, InterviewPrepService
from app.core.auth import CurrentUser
from app.domains.identity.models import User
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/interviews")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.post("", response_model=InterviewRead, status_code=201)
async def create_interview(body: InterviewCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = InterviewService(uow)
    result = await service.create_for_application(
        application_id=body.application_id,
        user_id=current_user.id,
        scheduled_at=body.scheduled_at,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/{interview_id}", response_model=InterviewRead)
async def get_interview(interview_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = InterviewService(uow)
    result = await service.get_with_rounds(interview_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data
