from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.services.research import ResearchService
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/research")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.get("/companies/{company_id}")
async def get_company_research(company_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ResearchService(uow)
    result = await service.get_company_research(company_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.get("/market/{industry}")
async def get_market_intelligence(industry: str, db: DBSession):
    uow = await _get_uow(db)
    service = ResearchService(uow)
    result = await service.get_market_intelligence(industry)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data
