from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# MasterResume Schemas
# ---------------------------------------------------------------------------

class MasterResumeCreate(BaseModel):
    name: str
    is_default: bool = False


class MasterResumeUpdate(BaseModel):
    name: str | None = None
    is_default: bool | None = None
    content_markdown: str | None = None
    content_json: dict | None = None


class ResumeFileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID
    file_type: str
    s3_key: str
    s3_bucket: str
    file_size: int | None = None
    mime_type: str | None = None
    is_primary: bool
    created_at: datetime


class MasterResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    is_default: bool
    content_markdown: str | None = None
    content_json: dict | None = None
    raw_text: str | None = None
    parsing_status: str
    parsed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    files: list[ResumeFileRead] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Structured Resume Section Schemas
# ---------------------------------------------------------------------------

class ResumeSkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skill_name: str
    proficiency: str | None = None
    years_used: Decimal | None = None
    is_highlighted: bool
    sort_order: int
    created_at: datetime


class ResumeExperienceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_name: str
    company_url: str | None = None
    company_location: str | None = None
    role_title: str
    start_date: date
    end_date: date | None = None
    is_current: bool
    description: str | None = None
    achievements: list[str] | None = None
    technologies: list[str] | None = None
    sort_order: int


class ResumeEducationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    institution_name: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    gpa: Decimal | None = None
    achievements: list[str] | None = None
    sort_order: int


class ResumeProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_name: str
    project_url: str | None = None
    description: str
    technologies: list[str] | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool
    highlights: list[str] | None = None
    sort_order: int


# ---------------------------------------------------------------------------
# ResumeVersion Schemas
# ---------------------------------------------------------------------------

class ResumeVersionCreate(BaseModel):
    master_resume_id: uuid.UUID
    job_id: uuid.UUID
    content_markdown: str | None = None
    content_json: dict | None = None
    tailoring_notes: str | None = None


class ResumeVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    master_resume_id: uuid.UUID
    job_id: uuid.UUID | None = None
    version_number: int
    status: str
    content_markdown: str | None = None
    content_json: dict | None = None
    tailoring_notes: str | None = None
    is_approved: bool
    approved_at: datetime | None = None
    ats_score: float | None = None
    created_at: datetime
    updated_at: datetime


class ResumeVersionDetailRead(ResumeVersionRead):
    """Full version with all structured data populated."""
    skills: list[ResumeSkillRead] = Field(default_factory=list)
    experience: list[ResumeExperienceRead] = Field(default_factory=list)
    education: list[ResumeEducationRead] = Field(default_factory=list)
    projects: list[ResumeProjectRead] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Upload Schemas
# ---------------------------------------------------------------------------

class ResumeUploadResponse(BaseModel):
    """Returned immediately after a successful upload + parse cycle."""
    resume_id: uuid.UUID
    file_id: uuid.UUID
    version_id: uuid.UUID
    status: str
    message: str


# ---------------------------------------------------------------------------
# Detail Read (master + structured data from base version)
# ---------------------------------------------------------------------------

class MasterResumeDetailRead(BaseModel):
    """
    Full resume detail: master metadata + file info + parsed structured data
    from the base (job_id=None) version.
    """
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    is_default: bool
    parsing_status: str
    parsed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    # File metadata
    files: list[ResumeFileRead] = Field(default_factory=list)

    # Structured data from base version
    base_version_id: uuid.UUID | None = None
    skills: list[ResumeSkillRead] = Field(default_factory=list)
    experience: list[ResumeExperienceRead] = Field(default_factory=list)
    education: list[ResumeEducationRead] = Field(default_factory=list)
    projects: list[ResumeProjectRead] = Field(default_factory=list)

    # Parsed contact info (from content_json)
    contact_name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    contact_linkedin: str | None = None
    contact_github: str | None = None
