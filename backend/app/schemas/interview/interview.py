from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class InterviewCreate(BaseModel):
    application_id: uuid.UUID
    scheduled_at: datetime | None = None


class InterviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    application_id: uuid.UUID
    status: str
    current_round: int
    scheduled_at: datetime | None = None
    preparation_notes: dict | None = None
    created_at: datetime
    updated_at: datetime


class InterviewRoundRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    interview_id: uuid.UUID
    round_number: int
    round_type: str
    status: str
    scheduled_at: datetime | None = None
    outcome: str | None = None
    notes: str | None = None


class InterviewPrepContent(BaseModel):
    company_research: dict | None = None
    questions: list[str] = []
    preparation_tips: list[str] = []
