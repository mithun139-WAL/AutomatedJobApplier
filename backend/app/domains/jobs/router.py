from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, Depends

from app.core.uow import UnitOfWork
from app.database import AsyncSessionLocal
from app.schemas.job.job import (
    JobCreate,
    JobImportRequest,
    JobMatchRead,
    JobRead,
    CompanyRead,
    ResumeTailorRequest,
    ResumeVersionListResponse,
    FinalizeDraftJobRequest,
)
from app.services.job import JobService, CompanyService, SavedJobService, RejectedJobService
from app.services.job.import_service import JobImportService
from app.services.job.scraper_service import ScraperService
from app.services.job.match import JobMatchService
from app.services.job.matching_ai import JobMatchOrchestratorService
from app.services.resume.tailoring import ResumeTailorOrchestratorService
from app.shared.dependencies import DBSession
from app.core.auth import CurrentUser
from app.domains.identity.models import User

router = APIRouter(prefix="/jobs")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


@router.post("", response_model=JobRead, status_code=201)
async def create_job(body: JobCreate, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    job_data = body.model_dump()
    job_data["user_id"] = current_user.id
    created, _ = await uow.jobs.store_batch([job_data])
    return await uow.jobs.get_with_details(created)


@router.post("/import", response_model=JobRead, status_code=201)
async def import_job(body: JobImportRequest, db: DBSession, current_user: CurrentUser):
    """Import a job from a URL or manual data."""
    uow = await _get_uow(db)
    service = JobImportService(uow)
    user_id = current_user.id

    if body.job_url:
        result = await service.import_from_url(
            user_id=user_id,
            job_url=body.job_url,
            role_title=body.role_title,
            company_name=body.company_name,
        )
    else:
        if not body.role_title or not body.company_name:
            raise HTTPException(status_code=400, detail="role_title and company_name required for manual import")
        result = await service.import_from_data(
            user_id=user_id,
            role_title=body.role_title,
            company_name=body.company_name,
            description_md=body.description_md,
            location=body.location,
            work_mode=body.work_mode,
            employment_type=body.employment_type,
            salary_min=body.salary_min,
            salary_max=body.salary_max,
        )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.post("/scrape")
async def trigger_scrape(db: DBSession, current_user: CurrentUser):
    """Trigger the scraper service to fetch jobs."""
    uow = await _get_uow(db)
    service = ScraperService(uow)
    
    result = await service.scrape_jobs(current_user.id)
    await uow.commit()
    
    return result


@router.get("/search")
async def search_jobs(
    db: DBSession,
    current_user: CurrentUser,
    q: str = Query(""),
    page: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    uow = await _get_uow(db)
    service = JobService(uow)
    result = await service.search_jobs(q, filters={"user_id": current_user.id}, page=page, limit=limit)
    return result.data


@router.get("/companies/search")
async def search_companies(db: DBSession, q: str = Query(""), limit: int = Query(10, ge=1, le=50)):
    uow = await _get_uow(db)
    companies = await uow.companies.search(q, limit)
    return companies


@router.post("/companies", response_model=CompanyRead, status_code=201)
async def find_or_create_company(name: str, db: DBSession):
    uow = await _get_uow(db)
    company = await uow.companies.find_or_create(name)
    return company


@router.get("/saved")
async def list_saved_jobs(db: DBSession, current_user: CurrentUser, page: int = 0, limit: int = 50):
    uow = await _get_uow(db)
    service = SavedJobService(uow)
    result = await service.list_saved(current_user.id, page, limit)
    return result.data


@router.get("/rejected")
async def list_rejected_jobs(db: DBSession, current_user: CurrentUser, page: int = 0, limit: int = 50):
    uow = await _get_uow(db)
    service = RejectedJobService(uow)
    result = await service.list_rejected(current_user.id, page, limit)
    return result.data


@router.get("/{job_id}", response_model=JobRead)
async def get_job(job_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    job = await uow.jobs.get_with_details(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/{job_id}/match", response_model=JobMatchRead, status_code=201)
async def match_job_with_ai(
    job_id: uuid.UUID,
    resume_version_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
    model_override: str | None = None,
):
    """Run AI job matching and store the result."""
    uow = await _get_uow(db)
    service = JobMatchOrchestratorService(uow)
    result = await service.match(
        user_id=current_user.id,
        job_id=job_id,
        resume_version_id=resume_version_id,
        model_override=model_override,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/{job_id}/match")
async def get_job_match(job_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = JobMatchService(uow)
    result = await service.get_matches(current_user.id, page=0, limit=1)
    return result.data


@router.post("/{job_id}/tailor", status_code=201)
async def tailor_resume_for_job(
    job_id: uuid.UUID,
    body: ResumeTailorRequest,
    db: DBSession,
    current_user: CurrentUser,
):
    """Run AI resume tailoring and create a new ResumeVersion."""
    uow = await _get_uow(db)
    service = ResumeTailorOrchestratorService(uow)
    result = await service.tailor(
        user_id=current_user.id,
        master_resume_id=body.master_resume_id,
        job_id=job_id,
        previous_score=body.previous_score,
        tailoring_notes=body.tailoring_notes,
        model_override=body.model_override,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/{job_id}/versions")
async def get_versions_for_job(job_id: uuid.UUID, db: DBSession):
    uow = await _get_uow(db)
    service = ResumeTailorOrchestratorService(uow)
    result = await service.get_versions_for_job(job_id)
    return result.data


@router.post("/{job_id}/save", status_code=201)
async def save_job(db: DBSession, job_id: uuid.UUID, current_user: CurrentUser, note: str | None = None):
    uow = await _get_uow(db)
    service = SavedJobService(uow)
    result = await service.save_job(current_user.id, job_id, note)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.delete("/{job_id}/save", status_code=204)
async def unsave_job(db: DBSession, job_id: uuid.UUID, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = SavedJobService(uow)
    result = await service.unsave_job(current_user.id, job_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)



@router.post("/{job_id}/reject", status_code=201)
async def reject_job(db: DBSession, job_id: uuid.UUID, current_user: CurrentUser, reason: str | None = None, note: str | None = None):
    uow = await _get_uow(db)
    service = RejectedJobService(uow)
    result = await service.reject_job(current_user.id, job_id, reason, note)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.delete("/{job_id}/reject", status_code=204)
async def unreject_job(db: DBSession, job_id: uuid.UUID, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = RejectedJobService(uow)
    result = await service.unreject_job(current_user.id, job_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)



@router.get("/{job_id}/is-rejected")
async def is_job_rejected(db: DBSession, job_id: uuid.UUID, current_user: CurrentUser):
    uow = await _get_uow(db)
    service = RejectedJobService(uow)
    result = await service.is_rejected(current_user.id, job_id)
    return result.data


@router.post("/{job_id}/finalize-draft", response_model=JobRead)
async def finalize_draft_job(
    job_id: uuid.UUID,
    body: FinalizeDraftJobRequest,
    db: DBSession,
    current_user: CurrentUser,
):
    uow = await _get_uow(db)
    job = await uow.jobs.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to edit this job")

    # Find or create company
    company = await uow.companies.find_or_create(body.company_name)

    # Update job fields and change status to active
    job.company_name = company.name
    job.role_title = body.role_title
    job.status = "active"

    await uow.commit()
    return await uow.jobs.get_with_details(job.id)

