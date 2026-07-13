from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.schemas.ats.ats import (
    ATSEvaluationAIResponse,
    ATSEvaluationCreate,
    ATSEvaluationRead,
    ATSOptimizationRunCreate,
    ATSOptimizationRunRead,
    ATSOptimizationRunStart,
    InstantEvaluationRequest,
)
from app.services.ats import ATSEvaluationService, OptimizationLoopService, HiringAgentService
from app.services.ats.orchestrator import ATSOrchestratorService
from app.shared.dependencies import DBSession
from app.core.auth import CurrentUser
from app.domains.identity.models import User


class EnhancedEvaluationRequest(BaseModel):
    """Request body for the enhanced hiring-agent ATS evaluation."""
    job_id: uuid.UUID
    resume_version_id: uuid.UUID
    github_username: str | None = None
    model_override: str | None = None

router = APIRouter(prefix="/ats")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.post("/evaluations", response_model=ATSEvaluationRead, status_code=201)
async def create_evaluation(body: ATSEvaluationCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = ATSEvaluationService(uow)
    result = await service.create_evaluation(
        user_id=current_user.id,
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
    current_user: CurrentUser,
    user_id: uuid.UUID | None = None,
    iteration_number: int = 1,
    model_override: str | None = None,
):
    """Run AI-powered ATS evaluation and store the result."""
    uow = await _get_uow(db)
    service = ATSOrchestratorService(uow)
    result = await service.evaluate(
        user_id=user_id or current_user.id,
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
async def create_optimization_run(body: ATSOptimizationRunCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = OptimizationLoopService(uow)
    result = await service.create_run(
        user_id=current_user.id,
        master_resume_id=body.master_resume_id,
        job_id=body.job_id,
        max_iterations=body.max_iterations,
        target_score=body.target_score,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.post("/optimization-runs/start", response_model=ATSOptimizationRunRead, status_code=201)
async def start_optimization_loop(body: ATSOptimizationRunStart, db: DBSession, current_user: CurrentUser):
    """Start a full optimization loop: tailor → evaluate → iterate."""
    uow = await _get_uow(db)
    service = OptimizationLoopService(uow)
    result = await service.run_optimization(
        user_id=current_user.id,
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


# ---------------------------------------------------------------------------
# Hiring-Agent Enhanced Evaluation Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/evaluate-enhanced",
    status_code=201,
    summary="Run hiring-agent enhanced ATS evaluation",
    description=(
        "Runs the full interviewstreet/hiring-agent pipeline: "
        "category-based scoring (open_source, self_projects, production, technical_skills) "
        "+ optional GitHub enrichment. Uses Groq or NVIDIA NIM — no Ollama required."
    ),
)
async def evaluate_enhanced(
    body: EnhancedEvaluationRequest,
    db: DBSession,
    current_user: CurrentUser,
):
    """
    Full hiring-agent evaluation with:
    - 4-category scoring rubric (max 100 pts)
    - Bonus points and deductions
    - Hire recommendation (strong_yes / yes / maybe / no)
    - Optional GitHub signal enrichment
    """
    from app.domains.ats.models import ATSEvaluation
    from sqlalchemy import select

    uow = await _get_uow(db)
    service = HiringAgentService(uow)
    result = await service.evaluate(
        user_id=current_user.id,
        job_id=body.job_id,
        resume_version_id=body.resume_version_id,
        github_username=body.github_username,
        model_override=body.model_override,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)

    # Ensure transaction is committed
    await uow.commit()

    # Try to fetch from DB to return the full formatted report (with evaluation_id, job_id, etc.)
    try:
        stmt = (
            select(ATSEvaluation)
            .where(
                ATSEvaluation.job_id == body.job_id,
                ATSEvaluation.resume_version_id == body.resume_version_id,
            )
            .order_by(ATSEvaluation.created_at.desc())
            .limit(1)
        )
        res = await uow.session.execute(stmt)
        evaluation = res.scalar_one_or_none()
        if evaluation:
            report_result = await service.get_report(evaluation.id)
            if report_result.success:
                job = await uow.jobs.get_by_id(body.job_id)
                company_name = job.company_name if job else None
                role_title = job.role_title if job else None
                return {
                    "job_id": str(body.job_id),
                    "company_name": company_name,
                    "role_title": role_title,
                    **report_result.data,
                }
    except Exception:
        # Fall back to returning the raw schema dict if DB fetch fails
        pass

    if result.data is None:
        raise HTTPException(
            status_code=500,
            detail="Evaluation succeeded but returned no data.",
        )

    return result.data.to_db_dict()


@router.get(
    "/evaluations/{evaluation_id}/hiring-agent-report",
    summary="Get hiring-agent evaluation report",
    description="Retrieve the full hiring-agent category-based report for a stored evaluation.",
)
async def get_hiring_agent_report(evaluation_id: uuid.UUID, db: DBSession):
    """
    Returns the stored hiring-agent evaluation report including:
    - Category scores with evidence
    - Bonus points and deductions
    - Hire recommendation
    - GitHub enrichment status
    """
    uow = await _get_uow(db)
    service = HiringAgentService(uow)
    result = await service.get_report(evaluation_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.post(
    "/evaluate-instant",
    status_code=201,
    summary="Run instant hiring-agent evaluation",
    description="Evaluate a resume version against a raw job description text or job URL, creating a temporary draft job.",
)
async def evaluate_instant(
    body: InstantEvaluationRequest,
    db: DBSession,
    current_user: CurrentUser,
):
    from app.services.job.import_service import JobImportService
    from app.domains.jobs.models import Job
    from app.domains.ats.models import ATSEvaluation
    from sqlalchemy import select

    uow = await _get_uow(db)

    # 1. Scrape URL or use provided description
    if body.job_url:
        import_service = JobImportService(uow)
        import_result = await import_service.import_from_url(
            user_id=current_user.id,
            job_url=body.job_url,
        )
        if not import_result.success:
            raise HTTPException(status_code=400, detail=import_result.error)
        job = import_result.data
        job.status = "draft"
        await uow.commit()
    else:
        if not body.job_description:
            raise HTTPException(status_code=400, detail="Either job_description or job_url must be provided")

        job = Job(
            user_id=current_user.id,
            source="manual",
            source_url=f"https://manual/{uuid.uuid4().hex[:12]}",
            company_name="Draft Company",
            role_title="Draft Position",
            description_raw=body.job_description,
            description_md=body.job_description,
            status="draft",
        )
        await uow.jobs.create(job)
        await uow.commit()

    # 2. Run hiring-agent evaluation
    hiring_agent_service = HiringAgentService(uow)
    eval_result = await hiring_agent_service.evaluate(
        user_id=current_user.id,
        job_id=job.id,
        resume_version_id=body.resume_version_id,
        github_username=body.github_username,
    )
    if not eval_result.success:
        raise HTTPException(status_code=400, detail=eval_result.error)

    # Fetch the newly created ATSEvaluation to get its ID and details
    stmt = (
        select(ATSEvaluation)
        .where(
            ATSEvaluation.job_id == job.id,
            ATSEvaluation.resume_version_id == body.resume_version_id,
        )
        .order_by(ATSEvaluation.created_at.desc())
        .limit(1)
    )
    res = await uow.session.execute(stmt)
    evaluation = res.scalar_one_or_none()

    if not evaluation:
        raise HTTPException(status_code=500, detail="Evaluation was run but not stored in database")

    # Fetch full report formatting
    report_result = await hiring_agent_service.get_report(evaluation.id)
    if not report_result.success:
        raise HTTPException(status_code=400, detail=report_result.error)

    await uow.commit()

    return {
        "job_id": str(job.id),
        "company_name": job.company_name,
        "role_title": job.role_title,
        **report_result.data,
    }

