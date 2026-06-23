from __future__ import annotations

import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import selectinload
from sqlalchemy import select

from app.core.auth import CurrentUser
from app.core.uow import UnitOfWork
from app.domains.resume.models import MasterResume, ResumeVersion
from app.schemas.resume.resume import (
    MasterResumeCreate,
    MasterResumeDetailRead,
    MasterResumeRead,
    MasterResumeUpdate,
    ResumeUploadResponse,
    ResumeVersionCreate,
    ResumeVersionRead,
    ResumeSkillRead,
    ResumeExperienceRead,
    ResumeEducationRead,
    ResumeProjectRead,
    ResumeFileRead,
)
from app.services.resume import MasterResumeService, ResumeVersionService
from app.services.resume.tailoring import ResumeTailorOrchestratorService
from app.services.resume.upload import ResumeUploadService
from app.shared.dependencies import DBSession

router = APIRouter(prefix="/resumes")


async def _get_uow(db: DBSession) -> UnitOfWork:
    return UnitOfWork.from_session(db)


# ---------------------------------------------------------------------------
# Upload endpoint
# ---------------------------------------------------------------------------

@router.post("/upload", response_model=ResumeUploadResponse, status_code=201)
async def upload_resume(
    db: DBSession,
    current_user: CurrentUser,
    file: UploadFile = File(..., description="PDF or DOCX resume file (max 10 MB)"),
    name: str | None = Form(default=None, description="Optional resume name"),
):
    """
    Upload a PDF or DOCX resume.

    Pipeline:
    1. Backend validation (MIME, size, extension)
    2. Store in MinIO
    3. Extract text (PyMuPDF → pdfminer fallback for PDF; python-docx for DOCX)
    4. Create MasterResume + ResumeFile records
    5. Parse structured data (deterministic regex)
    6. Populate skills / experience / education / projects
    7. Return UploadResult
    """
    uow = await _get_uow(db)
    service = ResumeUploadService(uow)
    result = await service.upload(
        user_id=current_user.id,
        file=file,
        resume_name=name,
    )
    if not result.success:
        raise HTTPException(status_code=422, detail=result.error)

    data = result.data
    return ResumeUploadResponse(
        resume_id=data.resume_id,
        file_id=data.file_id,
        version_id=data.version_id,
        status=data.status,
        message=data.message,
    )


# ---------------------------------------------------------------------------
# List resumes
# ---------------------------------------------------------------------------

@router.get("", response_model=list[MasterResumeRead])
async def list_resumes(db: DBSession, current_user: CurrentUser):
    """Return all active master resumes for the current user (with file metadata)."""
    uow = await _get_uow(db)
    stmt = (
        select(MasterResume)
        .options(selectinload(MasterResume.files))
        .where(
            MasterResume.user_id == current_user.id,
            MasterResume.deleted_at.is_(None),
        )
        .order_by(MasterResume.created_at.desc())
    )
    result = await db.execute(stmt)
    resumes = list(result.unique().scalars().all())
    return resumes


# ---------------------------------------------------------------------------
# Get resume detail (with structured data)
# ---------------------------------------------------------------------------

@router.get("/{resume_id}", response_model=MasterResumeDetailRead)
async def get_resume(
    resume_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
):
    """
    Return full resume detail including:
    - File metadata
    - Parsed contact info
    - Skills, Experience, Education, Projects from base version
    """
    uow = await _get_uow(db)

    # Load master resume with files
    stmt = (
        select(MasterResume)
        .options(selectinload(MasterResume.files))
        .where(MasterResume.id == resume_id, MasterResume.deleted_at.is_(None))
    )
    result = await db.execute(stmt)
    master = result.unique().scalar_one_or_none()

    if not master:
        raise HTTPException(status_code=404, detail="Resume not found")
    if master.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this resume")

    # Find base version (job_id=None, version_number=1 or latest with job_id IS NULL)
    version_stmt = (
        select(ResumeVersion)
        .options(
            selectinload(ResumeVersion.skill_entries),
            selectinload(ResumeVersion.experience_entries),
            selectinload(ResumeVersion.education_entries),
            selectinload(ResumeVersion.projects),
        )
        .where(
            ResumeVersion.master_resume_id == resume_id,
            ResumeVersion.job_id.is_(None),
            ResumeVersion.deleted_at.is_(None),
        )
        .order_by(ResumeVersion.version_number.asc())
        .limit(1)
    )
    v_result = await db.execute(version_stmt)
    base_version = v_result.unique().scalar_one_or_none()

    # Extract contact info from content_json
    contact = {}
    if master.content_json and isinstance(master.content_json, dict):
        contact = master.content_json.get("contact", {})

    skills = []
    experience = []
    education = []
    projects = []
    base_version_id = None

    if base_version:
        base_version_id = base_version.id
        skills = sorted(base_version.skill_entries, key=lambda s: s.sort_order)
        experience = sorted(base_version.experience_entries, key=lambda e: e.sort_order)
        education = sorted(base_version.education_entries, key=lambda e: e.sort_order)
        projects = sorted(base_version.projects, key=lambda p: p.sort_order)

    return MasterResumeDetailRead(
        id=master.id,
        user_id=master.user_id,
        name=master.name,
        is_default=master.is_default,
        parsing_status=master.parsing_status,
        parsed_at=master.parsed_at,
        created_at=master.created_at,
        updated_at=master.updated_at,
        files=[ResumeFileRead.model_validate(f) for f in master.files],
        base_version_id=base_version_id,
        skills=[ResumeSkillRead.model_validate(s) for s in skills],
        experience=[ResumeExperienceRead.model_validate(e) for e in experience],
        education=[ResumeEducationRead.model_validate(e) for e in education],
        projects=[ResumeProjectRead.model_validate(p) for p in projects],
        contact_name=contact.get("name"),
        contact_email=contact.get("email"),
        contact_phone=contact.get("phone"),
        contact_linkedin=contact.get("linkedin_url"),
        contact_github=contact.get("github_url"),
    )


# ---------------------------------------------------------------------------
# Create resume (manual markdown entry — legacy flow)
# ---------------------------------------------------------------------------

@router.post("", response_model=MasterResumeRead, status_code=201)
async def create_resume(
    body: MasterResumeCreate,
    db: DBSession,
    current_user: CurrentUser,
):
    uow = await _get_uow(db)
    service = MasterResumeService(uow)
    result = await service.create_master(
        user_id=current_user.id,
        name=body.name,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


# ---------------------------------------------------------------------------
# Update resume
# ---------------------------------------------------------------------------

@router.put("/{resume_id}", response_model=MasterResumeRead)
async def update_resume(
    resume_id: uuid.UUID,
    body: MasterResumeUpdate,
    db: DBSession,
    current_user: CurrentUser,
):
    uow = await _get_uow(db)
    service = MasterResumeService(uow)

    # Ownership check first
    master = await uow.master_resumes.get(resume_id)
    if not master:
        raise HTTPException(status_code=404, detail="Resume not found")
    if master.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this resume")

    updates = body.model_dump(exclude_unset=True)
    result = await service.update_master(resume_id, updates)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


# ---------------------------------------------------------------------------
# Delete (soft delete)
# ---------------------------------------------------------------------------

@router.delete("/{resume_id}", status_code=204)
async def archive_resume(
    resume_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
):
    """Soft delete a resume. Data is retained but hidden from all queries."""
    uow = await _get_uow(db)

    # Ownership check
    master = await uow.master_resumes.get(resume_id)
    if not master:
        raise HTTPException(status_code=404, detail="Resume not found")
    if master.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this resume")

    service = MasterResumeService(uow)
    result = await service.archive(resume_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)


# ---------------------------------------------------------------------------
# Resume versions (AI tailoring flow)
# ---------------------------------------------------------------------------

@router.post("/{resume_id}/versions", response_model=ResumeVersionRead, status_code=201)
async def create_version(
    resume_id: uuid.UUID,
    body: ResumeVersionCreate,
    db: DBSession,
    current_user: CurrentUser,
):
    uow = await _get_uow(db)
    service = MasterResumeService(uow)

    master_result = await service.get_with_versions(resume_id)
    if not master_result.success:
        raise HTTPException(status_code=404, detail="Master resume not found")
    if master_result.data.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Not authorized to create version for this resume"
        )

    version_service = ResumeVersionService(uow)
    result = await version_service.create_version(
        master_resume_id=resume_id,
        job_id=body.job_id,
        content_markdown=body.content_markdown,
        content_json=body.content_json,
        tailoring_notes=body.tailoring_notes,
    )
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/versions/{version_id}", response_model=ResumeVersionRead)
async def get_version(
    version_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
):
    uow = await _get_uow(db)
    version = await uow.resume_versions.get(version_id)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")

    master = await uow.master_resumes.get(version.master_resume_id)
    if not master or master.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Not authorized to access this version"
        )
    return version


@router.get("/{resume_id}/versions")
async def list_versions(resume_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    """List all AI-tailored versions for a master resume."""
    uow = await _get_uow(db)
    from app.repositories.base.pagination import PaginationParams
    pagination = PaginationParams(limit=100)
    result = await uow.resume_versions.list_by_master(resume_id, pagination)
    return result


@router.get("/versions/{version_id}/detail")
async def get_version_detail(version_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    """Get a resume version with full content (markdown + structured data)."""
    uow = await _get_uow(db)
    service = ResumeTailorOrchestratorService(uow)
    result = await service.get_version(version_id)
    if not result.success:
        raise HTTPException(status_code=404, detail=result.error)
    return result.data


@router.post("/versions/{version_id}/approve", status_code=200)
async def approve_version(version_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    """Approve a resume version for application use."""
    uow = await _get_uow(db)
    service = ResumeTailorOrchestratorService(uow)
    result = await service.approve_version(version_id, current_user.id)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/versions/{old_id}/diff/{new_id}")
async def diff_versions(old_id: uuid.UUID, new_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    """Compare two resume versions side by side."""
    uow = await _get_uow(db)
    old = await uow.resume_versions.get_with_content(old_id)
    new_v = await uow.resume_versions.get_with_content(new_id)
    if not old or not new_v:
        raise HTTPException(status_code=404, detail="Version not found")
    return {
        "version_id_old": old_id,
        "version_id_new": new_id,
        "old_content": old.content_markdown,
        "new_content": new_v.content_markdown,
        "changes": [],
    }
