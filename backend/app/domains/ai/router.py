from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, Depends

from app.ai.utils.tracking import track_agent_execution
from app.core.uow import UnitOfWork
from app.domains.identity.models import User
from app.schemas.ai.ai import (
    AgentRead,
    AgentRunCreate,
    AgentRunRead,
    AgentRunDetailRead,
    AgentRunListResponse,
    AnalyticsRequest,
    AtsEvaluationRequest,
    CompanyResearchRequest,
    CoverLetterRequest,
    InterviewPrepRequest,
    JobMatchRequest,
    JobScrapeRequest,
    ResumeTailorRequest,
)
from app.services.ai import AgentService, LLMService
from app.core.auth import get_current_user, CurrentUser
from app.shared.dependencies import DBSession
from app.services.ai.dependencies import safe_service_call

router = APIRouter(prefix="/ai")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


# ---------------------------------------------------------------------------
# Agent run lifecycle
# ---------------------------------------------------------------------------


@router.post("/agent-runs", response_model=AgentRunRead, status_code=201)
async def create_agent_run(body: AgentRunCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = AgentService(uow)
    result = await service.create_run(
        agent_name=body.agent_name,
        user_id=current_user.id,
        input_data=body.input_payload,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/agent-runs", response_model=AgentRunListResponse)
async def list_agent_runs(
    db: DBSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: str | None = Query(None),
    agent_name: str | None = Query(None),
    current_user: User | None = Depends(get_current_user),
):
    uow = await _get_uow(db)
    result = await AgentService(uow).list_runs(
        user_id=current_user.id if current_user else None,
        status=status,
        agent_name=agent_name,
        page=page,
        limit=limit,
    )
    return result


@router.get("/agent-runs/{run_id}", response_model=AgentRunDetailRead)
async def get_agent_run(run_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    run = await uow.agent_runs.get_with_logs(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")
    return run


@router.get("/agents", response_model=list[AgentRead])
async def list_agents(db: DBSession):
    uow = await _get_uow(db)
    agents = await uow.agents.list()
    return agents.items


# ---------------------------------------------------------------------------
# Agent execution endpoints (delegated through tracking service)
# ---------------------------------------------------------------------------


@router.post("/agents/resume-tailor")
@safe_service_call
async def run_resume_tailor(body: ResumeTailorRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "resume_tailor", body.user_id or current_user.id,
        job_description=body.job_description,
        master_resume=body.master_resume,
        previous_score=body.previous_score or 0,
        tailoring_notes=body.tailoring_notes or "",
        model_override=body.model_override,
    )


@router.post("/agents/ats-evaluate")
@safe_service_call
async def run_ats_evaluation(body: AtsEvaluationRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "ats_evaluator", body.user_id or current_user.id,
        job_description=body.job_description,
        resume_content=body.resume_content,
        model_override=body.model_override,
    )


@router.post("/agents/job-match")
@safe_service_call
async def run_job_match(body: JobMatchRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "job_matcher", body.user_id or current_user.id,
        job_description=body.job_description,
        resume_content=body.resume_content,
        model_override=body.model_override,
    )


@router.post("/agents/cover-letter")
@safe_service_call
async def run_cover_letter(body: CoverLetterRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "cover_letter_generator", body.user_id or current_user.id,
        job_title=body.job_title,
        company_name=body.company_name,
        job_description=body.job_description,
        candidate_name=body.candidate_name,
        resume_summary=body.resume_summary,
        model_override=body.model_override,
    )


@router.post("/agents/company-research")
@safe_service_call
async def run_company_research(body: CompanyResearchRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "interview_researcher", body.user_id or current_user.id,
        company_name=body.company_name,
        company_info=body.company_info or "",
        job_description=body.job_description,
        model_override=body.model_override,
    )


@router.post("/agents/interview-prep")
@safe_service_call
async def run_interview_prep(body: InterviewPrepRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "interview_prep", body.user_id or current_user.id,
        job_title=body.job_title,
        company_name=body.company_name,
        round_type=body.round_type,
        job_description=body.job_description,
        company_research=body.company_research or "",
        resume_content=body.resume_content,
        model_override=body.model_override,
    )


@router.post("/agents/job-scrape")
@safe_service_call
async def run_job_scrape(body: JobScrapeRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "job_scraper", body.user_id or current_user.id,
        raw_text=body.raw_text,
        model_override=body.model_override,
    )


@router.post("/agents/analytics")
@safe_service_call
async def run_analytics(body: AnalyticsRequest, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    return await track_agent_execution(
        uow, "analytics_agent", body.user_id or current_user.id,
        period=body.period,
        application_metrics=body.application_metrics,
        interview_metrics=body.interview_metrics or "",
        ats_trends=body.ats_trends or "",
        model_override=body.model_override,
    )
