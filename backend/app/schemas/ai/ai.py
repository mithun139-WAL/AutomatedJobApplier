from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AgentRunCreate(BaseModel):
    agent_name: str
    input_payload: dict | None = None


class AgentRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None = None
    agent_name: str
    status: str
    input_payload: dict | None = None
    output_payload: dict | None = None
    error_message: str | None = None
    cost_usd: float | None = None
    tokens_input: int | None = None
    tokens_output: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class LLMResponseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_run_id: uuid.UUID | None = None
    model_name: str | None = None
    tokens_input: int | None = None
    tokens_output: int | None = None
    cost_usd: float | None = None
    latency_ms: int | None = None
    created_at: datetime


class LLMResponseDetailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_run_id: uuid.UUID | None = None
    model_provider: str | None = None
    model_name: str | None = None
    system_prompt: str | None = None
    user_prompt: str | None = None
    response_text: str | None = None
    response_json: dict | None = None
    tokens_input: int | None = None
    tokens_output: int | None = None
    cost_usd: float | None = None
    latency_ms: int | None = None
    finish_reason: str | None = None
    created_at: datetime


class ExecutionLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_run_id: uuid.UUID
    step_number: int
    step_name: str
    step_type: str
    status: str
    input_data: dict | None = None
    output_data: dict | None = None
    error_message: str | None = None
    duration_ms: int | None = None
    tokens_used: int | None = None
    created_at: datetime


class AgentRunDetailRead(AgentRunRead):
    llm_responses: list[LLMResponseDetailRead] = []
    execution_logs: list[ExecutionLogRead] = []


class AgentRunListResponse(BaseModel):
    items: list[AgentRunRead]
    total: int
    page: int
    pages: int
    size: int



class AgentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    display_name: str
    description: str | None = None
    category: str
    version: str
    is_active: bool


class PromptTemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None = None
    category: str | None = None
    template_text: str
    version: int
    is_active: bool


# ---------------------------------------------------------------------------
# Agent execution request schemas
# ---------------------------------------------------------------------------


class _AgentBase(BaseModel):
    user_id: uuid.UUID | None = None
    model_override: str | None = None


class ResumeTailorRequest(_AgentBase):
    job_description: str
    master_resume: str
    previous_score: int | None = None
    tailoring_notes: str | None = None


class AtsEvaluationRequest(_AgentBase):
    job_description: str
    resume_content: str


class JobMatchRequest(_AgentBase):
    job_description: str
    resume_content: str


class CoverLetterRequest(_AgentBase):
    job_title: str
    company_name: str
    job_description: str
    candidate_name: str
    resume_summary: str


class CompanyResearchRequest(_AgentBase):
    company_name: str
    company_info: str | None = None
    job_description: str


class InterviewPrepRequest(_AgentBase):
    job_title: str
    company_name: str
    round_type: str
    job_description: str
    company_research: str | None = None
    resume_content: str


class JobScrapeRequest(_AgentBase):
    raw_text: str


class AnalyticsRequest(_AgentBase):
    period: str
    application_metrics: str
    interview_metrics: str | None = None
    ats_trends: str | None = None
