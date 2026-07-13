from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Depends

from app.core.uow import UnitOfWork
from app.schemas.cover_letter.cover_letter import (
    CoverLetterCreate,
    CoverLetterGenerate,
    CoverLetterRead,
    CoverLetterUpdate,
)
from app.services.cover_letter import CoverLetterService
from app.shared.dependencies import DBSession
from app.core.auth import CurrentUser
from app.domains.identity.models import User

router = APIRouter(prefix="/cover-letters")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.post("/generate", response_model=CoverLetterRead, status_code=201)
async def generate_cover_letter(body: CoverLetterGenerate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = CoverLetterService(uow)
    result = await service.generate(
        user_id=current_user.id,
        job_id=body.job_id,
        master_resume_id=body.master_resume_id,
        title=body.title,
        model_override=body.model_override,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.post("", response_model=CoverLetterRead, status_code=201)
async def create_cover_letter(body: CoverLetterCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = CoverLetterService(uow)
    if body.content:
        result = await service.create(
            user_id=current_user.id,
            job_id=body.job_id,
            title=body.title,
            content=body.content,
            master_resume_id=body.master_resume_id,
        )
    else:
        return await service.generate(
            user_id=current_user.id,
            job_id=body.job_id,
            master_resume_id=body.master_resume_id or uuid.uuid4(),
            title=body.title,
        )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/{cover_letter_id}", response_model=CoverLetterRead)
async def get_cover_letter(cover_letter_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    cl = await uow.cover_letters.get_by_id(cover_letter_id)
    if not cl:
        raise HTTPException(status_code=404, detail="Cover letter not found")
    return cl


@router.put("/{cover_letter_id}", response_model=CoverLetterRead)
async def update_cover_letter(cover_letter_id: uuid.UUID, body: CoverLetterUpdate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = CoverLetterService(uow)
    result = await service.update(
        cover_letter_id, current_user.id, body.model_dump(exclude_unset=True)
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.delete("/{cover_letter_id}", status_code=204)
async def delete_cover_letter(cover_letter_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = CoverLetterService(uow)
    result = await service.delete(cover_letter_id, current_user.id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)


@router.post("/{cover_letter_id}/duplicate", response_model=CoverLetterRead, status_code=201)
async def duplicate_cover_letter(cover_letter_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = CoverLetterService(uow)
    result = await service.duplicate(cover_letter_id, current_user.id)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/by-job/{job_id}")
async def list_cover_letters_for_job(job_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = CoverLetterService(uow)
    result = await service.get_for_job(current_user.id, job_id)
    return result.data
