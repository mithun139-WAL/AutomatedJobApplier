from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ApplicationCreate(BaseModel):
    job_id: uuid.UUID
    resume_version_id: uuid.UUID
    status: str = "saved"


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    resume_version_id: uuid.UUID | None = None
    status: str
    applied_at: datetime | None = None
    ats_score_at_apply: float | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class ApplicationFullRead(ApplicationRead):
    events: list = []
    interview: dict | None = None


class ApplicationStatusUpdate(BaseModel):
    status: str
    reason: str | None = None


class PipelineView(BaseModel):
    saved: list[ApplicationRead] = []
    ready: list[ApplicationRead] = []
    applied: list[ApplicationRead] = []
    screening: list[ApplicationRead] = []
    interview: list[ApplicationRead] = []
    offer: list[ApplicationRead] = []
    rejected: list[ApplicationRead] = []
