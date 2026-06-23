from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.schemas.ats.ats import (
    ATSEvaluationAIResponse,
    ATSEvaluationCreate,
    ATSEvaluationRead,
    ATSOptimizationRunCreate,
    ATSOptimizationRunRead,
    ATSOptimizationRunStart,
)
from app.services.ats import ATSEvaluationService, OptimizationLoopService
from app.services.ats.orchestrator import ATSOrchestratorService
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/ats")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.post("/evaluations", response_model=ATSEvaluationRead, status_code=201)
async def create_evaluation(body: ATSEvaluationCreate, db: DBSession):
    uow = await _get_uow(db)
    service = ATSEvaluationService(uow)
    result = await service.create_evaluation(
        resume_version_id=body.resume_version_id,
        job_id=body.job_id,
        overall_score=body.overall_score,
        iteration_number=body.iteration_number,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/evaluations/{version_id}/history")
async def get_evaluation_history(version_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ATSEvaluationService(uow)
    result = await service.get_history(version_id)
    return result.data


@router.post("/evaluate-ai", response_model=ATSEvaluationAIResponse, status_code=201)
async def evaluate_with_ai(
    job_id: uuid.UUID,
    resume_version_id: uuid.UUID,
    db: DBSession,
    user_id: uuid.UUID | None = None,
    iteration_number: int = 1,
    model_override: str | None = None,
):
    """Run AI-powered ATS evaluation and store the result."""
    uow = await _get_uow(db)
    service = ATSOrchestratorService(uow)
    result = await service.evaluate(
        user_id=user_id or uuid.uuid4(),
        job_id=job_id,
        resume_version_id=resume_version_id,
        iteration_number=iteration_number,
        model_override=model_override,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/evaluations/{evaluation_id}/detail", response_model=ATSEvaluationAIResponse)
async def get_evaluation_detail(evaluation_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ATSOrchestratorService(uow)
    result = await service.get_evaluation(evaluation_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.post("/optimization-runs", response_model=ATSOptimizationRunRead, status_code=201)
async def create_optimization_run(body: ATSOptimizationRunCreate, db: DBSession):
    uow = await _get_uow(db)
    service = OptimizationLoopService(uow)
    result = await service.create_run(
        user_id=uuid.uuid4(),
        master_resume_id=body.master_resume_id,
        job_id=body.job_id,
        max_iterations=body.max_iterations,
        target_score=body.target_score,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.post("/optimization-runs/start", response_model=ATSOptimizationRunRead, status_code=201)
async def start_optimization_loop(body: ATSOptimizationRunStart, db: DBSession):
    """Start a full optimization loop: tailor → evaluate → iterate."""
    uow = await _get_uow(db)
    service = OptimizationLoopService(uow)
    result = await service.run_optimization(
        user_id=uuid.uuid4(),
        master_resume_id=body.master_resume_id,
        job_id=body.job_id,
        max_iterations=body.max_iterations,
        target_score=body.target_score,
        model_override=body.model_override,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.post("/optimization-runs/{run_id}/iterate", response_model=ATSOptimizationRunRead)
async def run_single_iteration(run_id: uuid.UUID, db: DBSession, model_override: str | None = None):
    uow = await _get_uow(db)
    service = OptimizationLoopService(uow)
    result = await service.run_iteration(run_id, model_override)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data
