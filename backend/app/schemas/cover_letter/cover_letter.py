from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CoverLetterCreate(BaseModel):
    job_id: uuid.UUID
    master_resume_id: uuid.UUID | None = None
    title: str = "Cover Letter"
    content: str | None = None


class CoverLetterGenerate(BaseModel):
    job_id: uuid.UUID
    master_resume_id: uuid.UUID
    title: str = "AI-Generated Cover Letter"
    model_override: str | None = None


class CoverLetterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    title: str
    content: str
    version_number: int
    is_active: bool
    s3_key: str | None = None
    created_at: datetime
    updated_at: datetime


class CoverLetterUpdate(BaseModel):
    title: str | None = None
    content: str | None = None


class CoverLetterVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    content: str
    version_number: int
    created_at: datetime
