from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ExecutionMetadata(BaseModel):
    provider: str
    model: str
    latency_ms: int
    tokens_input: int
    tokens_output: int
    agent_run_id: str | None = None
    finish_reason: str = ""


class ResumeEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    evaluation_id: uuid.UUID
    ats_score: float
    keyword_match_score: float
    format_score: float
    relevance_score: float
    strengths: list[str] = []
    weaknesses: list[str] = []
    recommendations: list[dict] = []
    passed_threshold: bool
    execution: ExecutionMetadata


class ResumeTailorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_id: uuid.UUID
    master_resume_id: uuid.UUID
    job_id: uuid.UUID
    content_markdown: str
    tailoring_notes: str
    changes_made: list[dict] = []
    status: str = "draft"
    execution: ExecutionMetadata


class JobMatchComponent(BaseModel):
    name: str
    score: float


class JobMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    match_id: uuid.UUID
    job_id: uuid.UUID
    match_score: float
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    reasoning: str = ""
    score_breakdown: list[JobMatchComponent] = []
    execution: ExecutionMetadata


class CoverLetterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cover_letter_id: uuid.UUID
    job_id: uuid.UUID
    title: str
    content: str
    version_number: int
    execution: ExecutionMetadata


class InterviewPrepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    interview_prep_id: uuid.UUID | None = None
    likely_questions: list[str] = []
    preparation_tips: str = ""
    topics_to_review: list[str] = []
    suggested_stories: list[dict] = []
    execution: ExecutionMetadata


class CompanyResearchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    research_id: uuid.UUID | None = None
    company_name: str = ""
    company_profile: str = ""
    tech_stack: list[str] = []
    culture_notes: str = ""
    recent_news: str = ""
    interview_tips: str = ""
    preparation_questions: list[str] = []
    execution: ExecutionMetadata


class AnalyticsResponse(BaseModel):
    summary: str = ""
    key_insights: list[dict] = []
    recommendations: list[dict] = []
    areas_of_improvement: list[str] = []
    execution: ExecutionMetadata
