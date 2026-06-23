from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Depends, Query

from app.ai.agents.registry import AgentRegistry
from app.ai.core.types import TaskType
from app.core.uow import UnitOfWork
from app.domains.ai.models import Agent
from app.core.auth import get_current_user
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
from app.services.base.service import ServiceResult
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/ai")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


async def _execute_agent(
    db: DBSession,
    agent_name: str,
    user_id: uuid.UUID,
    **kwargs,
) -> dict:
    uow = await _get_uow(db)
    agent_svc = AgentService(uow)
    llm_svc = LLMService(uow)

    agent = AgentRegistry.get(agent_name, agent_svc, llm_svc)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    result = await agent.execute(user_id=user_id, **kwargs)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)

    return {
        "success": True,
        "data": result.data or {"text": result.text},
        "confidence": result.confidence,
        "model": result.model,
        "tokens_input": result.tokens_input,
        "tokens_output": result.tokens_output,
        "latency_ms": result.latency_ms,
    }


# ---------------------------------------------------------------------------
# Agent run lifecycle
# ---------------------------------------------------------------------------


@router.post("/agent-runs", response_model=AgentRunRead, status_code=201)
async def create_agent_run(body: AgentRunCreate, db: DBSession):
    uow = await _get_uow(db)
    service = AgentService(uow)
    result = await service.create_run(
        agent_name=body.agent_name,
        user_id=uuid.uuid4(),
        input_data=body.input_payload,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/agent-runs", response_model=AgentRunListResponse)
async def list_agent_runs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: str | None = Query(None),
    agent_name: str | None = Query(None),
    current_user: User | None = Depends(get_current_user),
    db: DBSession = None,
):
    from sqlalchemy import select, func
    from app.domains.ai.models import AgentRun
    
    stmt = select(AgentRun)
    count_stmt = select(func.count()).select_from(AgentRun)
    
    if current_user:
        stmt = stmt.where((AgentRun.user_id == current_user.id) | (AgentRun.user_id == None))
        count_stmt = count_stmt.where((AgentRun.user_id == current_user.id) | (AgentRun.user_id == None))
        
    if status:
        stmt = stmt.where(AgentRun.status == status)
        count_stmt = count_stmt.where(AgentRun.status == status)
    if agent_name:
        stmt = stmt.where(AgentRun.agent_name == agent_name)
        count_stmt = count_stmt.where(AgentRun.agent_name == agent_name)
        
    offset = (page - 1) * limit
    stmt = stmt.order_by(AgentRun.created_at.desc()).offset(offset).limit(limit)
    
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0
    
    items_result = await db.execute(stmt)
    items = list(items_result.unique().scalars().all())
    
    pages = max(1, (total + limit - 1) // limit)
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "pages": pages,
        "size": len(items)
    }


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
# Agent execution endpoints
# ---------------------------------------------------------------------------


@router.post("/agents/resume-tailor")
async def run_resume_tailor(body: ResumeTailorRequest, db: DBSession):
    return await _execute_agent(
        db, "resume_tailor", body.user_id or uuid.uuid4(),
        job_description=body.job_description,
        master_resume=body.master_resume,
        previous_score=body.previous_score or 0,
        tailoring_notes=body.tailoring_notes or "",
        model_override=body.model_override,
    )


@router.post("/agents/ats-evaluate")
async def run_ats_evaluation(body: AtsEvaluationRequest, db: DBSession):
    return await _execute_agent(
        db, "ats_evaluator", body.user_id or uuid.uuid4(),
        job_description=body.job_description,
        resume_content=body.resume_content,
        model_override=body.model_override,
    )


@router.post("/agents/job-match")
async def run_job_match(body: JobMatchRequest, db: DBSession):
    return await _execute_agent(
        db, "job_matcher", body.user_id or uuid.uuid4(),
        job_description=body.job_description,
        resume_content=body.resume_content,
        model_override=body.model_override,
    )


@router.post("/agents/cover-letter")
async def run_cover_letter(body: CoverLetterRequest, db: DBSession):
    return await _execute_agent(
        db, "cover_letter_generator", body.user_id or uuid.uuid4(),
        job_title=body.job_title,
        company_name=body.company_name,
        job_description=body.job_description,
        candidate_name=body.candidate_name,
        resume_summary=body.resume_summary,
        model_override=body.model_override,
    )


@router.post("/agents/company-research")
async def run_company_research(body: CompanyResearchRequest, db: DBSession):
    return await _execute_agent(
        db, "interview_researcher", body.user_id or uuid.uuid4(),
        company_name=body.company_name,
        company_info=body.company_info or "",
        job_description=body.job_description,
        model_override=body.model_override,
    )


@router.post("/agents/interview-prep")
async def run_interview_prep(body: InterviewPrepRequest, db: DBSession):
    return await _execute_agent(
        db, "interview_prep", body.user_id or uuid.uuid4(),
        job_title=body.job_title,
        company_name=body.company_name,
        round_type=body.round_type,
        job_description=body.job_description,
        company_research=body.company_research or "",
        resume_content=body.resume_content,
        model_override=body.model_override,
    )


@router.post("/agents/job-scrape")
async def run_job_scrape(body: JobScrapeRequest, db: DBSession):
    return await _execute_agent(
        db, "job_scraper", body.user_id or uuid.uuid4(),
        raw_text=body.raw_text,
        model_override=body.model_override,
    )


@router.post("/agents/analytics")
async def run_analytics(body: AnalyticsRequest, db: DBSession):
    return await _execute_agent(
        db, "analytics_agent", body.user_id or uuid.uuid4(),
        period=body.period,
        application_metrics=body.application_metrics,
        interview_metrics=body.interview_metrics,
        ats_trends=body.ats_trends,
        model_override=body.model_override,
    )
