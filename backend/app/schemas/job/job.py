from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobCreate(BaseModel):
    external_id: str | None = None
    source: str
    source_url: str
    company_name: str
    role_title: str
    role_level: str | None = None
    department: str | None = None
    location: str | None = None
    work_mode: str | None = None
    employment_type: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str = "USD"
    description_raw: str | None = None
    description_md: str | None = None
    requirements: list[str] | None = None
    responsibilities: list[str] | None = None
    tech_stack: list[str] | None = None
    benefits: list[str] | None = None
    posted_at: datetime | None = None
    expires_at: datetime | None = None


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    external_id: str | None = None
    source: str
    source_url: str
    company_name: str
    company_website: str | None = None
    company_logo_url: str | None = None
    company_size: str | None = None
    company_industry: str | None = None
    role_title: str
    role_level: str | None = None
    department: str | None = None
    location: str | None = None
    work_mode: str | None = None
    employment_type: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str
    description_md: str | None = None
    tech_stack: list[str] | None = None
    posted_at: datetime | None = None
    expires_at: datetime | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class JobSearchResult(BaseModel):
    items: list[JobRead]
    total: int
    page: int
    page_size: int
    pages: int


class JobMatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    resume_version_id: uuid.UUID | None = None
    match_score: float | None = None
    created_at: datetime


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    website: str | None = None
    logo_url: str | None = None
    description: str | None = None
    industry: str | None = None
    headquarters: str | None = None
    size_range: str | None = None


class JobImportRequest(BaseModel):
    job_url: str | None = None
    role_title: str | None = None
    company_name: str | None = None
    description_md: str | None = None
    location: str | None = None
    work_mode: str | None = None
    employment_type: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None


class JobMatchRequest(BaseModel):
    resume_version_id: uuid.UUID
    model_override: str | None = None


class JobMatchReadDetail(JobMatchRead):
    """Detailed job match with AI analysis."""
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    breakdown: dict = {}
    reasoning: str = ""


class ResumeTailorRequest(BaseModel):
    master_resume_id: uuid.UUID
    previous_score: int = 0
    tailoring_notes: str = ""
    model_override: str | None = None


class ResumeVersionListResponse(BaseModel):
    items: list
    total: int


class ResumeVersionDiffResponse(BaseModel):
    version_id_old: uuid.UUID
    version_id_new: uuid.UUID
    old_content: str | None = None
    new_content: str | None = None
    changes: list[dict] = []


class FinalizeDraftJobRequest(BaseModel):
    company_name: str
    role_title: str

