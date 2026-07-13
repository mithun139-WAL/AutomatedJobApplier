from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ATSEvaluationCreate(BaseModel):
    resume_version_id: uuid.UUID
    job_id: uuid.UUID
    overall_score: float
    iteration_number: int = 1


class ATSEvaluationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_version_id: uuid.UUID
    job_id: uuid.UUID
    iteration_number: int
    ats_score: float
    keyword_match_score: float | None = None
    format_score: float | None = None
    relevance_score: float | None = None
    matched_keywords: list[str] | None = None
    missing_keywords: list[str] | None = None
    passed_threshold: bool | None = None
    created_at: datetime


class ATSEvaluationHistory(BaseModel):
    evaluations: list[ATSEvaluationRead]
    score_trend: list[dict] | None = None


class ATSEvaluationAIResponse(BaseModel):
    """Full ATS evaluation detail including the AI analysis."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    resume_version_id: uuid.UUID
    iteration_number: int
    ats_score: float
    keyword_match_score: float | None = None
    format_score: float | None = None
    relevance_score: float | None = None
    matched_keywords: list[str] | None = None
    missing_keywords: list[str] | None = None
    strengths: dict | None = None
    weaknesses: dict | None = None
    recommendations: dict | None = None
    model_used: str | None = None
    passed_threshold: bool | None = None
    created_at: datetime


class ATSOptimizationRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    job_id: uuid.UUID
    master_resume_id: uuid.UUID
    status: str
    iterations_completed: int
    max_iterations: int
    target_score: int
    final_score: float | None = None
    final_resume_version_id: uuid.UUID | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class ATSOptimizationRunCreate(BaseModel):
    master_resume_id: uuid.UUID
    job_id: uuid.UUID
    max_iterations: int = 3
    target_score: int = 85


class ATSOptimizationRunStart(BaseModel):
    master_resume_id: uuid.UUID
    job_id: uuid.UUID
    max_iterations: int = 3
    target_score: int = 85
    model_override: str | None = None


class InstantEvaluationRequest(BaseModel):
    resume_version_id: uuid.UUID
    job_description: str | None = None
    job_url: str | None = None
    github_username: str | None = None

