from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class TaskType(str, Enum):
    RESUME_TAILORING = "resume_tailoring"
    ATS_EVALUATION = "ats_evaluation"
    ATS_EVALUATION_ENHANCED = "ats_evaluation_enhanced"
    JOB_MATCHING = "job_matching"
    JOB_SCRAPING = "job_scraping"
    COVER_LETTER = "cover_letter"
    INTERVIEW_PREP = "interview_prep"
    COMPANY_RESEARCH = "company_research"
    ANALYTICS = "analytics"


@dataclass
class AIRequest:
    task_type: TaskType
    system_prompt: str = ""
    user_prompt: str = ""
    model: str | None = None
    temperature: float = 0.7
    max_tokens: int = 4096
    response_schema: dict | None = None
    domain_ids: dict[str, uuid.UUID] = field(default_factory=dict)
    capabilities: list[str] = field(default_factory=list)


@dataclass
class AIResponse:
    success: bool
    text: str = ""
    data: dict | None = None
    confidence: float = 0.0
    error: str | None = None

    tokens_input: int = 0
    tokens_output: int = 0
    latency_ms: int = 0
    model: str = ""
    finish_reason: str = ""
    cost: float | None = None
    provider: str = ""
    request_id: str = ""


@dataclass
class AIContext:
    user_profile: dict | None = None
    job_description: str | None = None
    resume_content: str | None = None
    application_data: dict | None = None
    company_research: dict | None = None
    interview_data: dict | None = None
    extra: dict[str, Any] = field(default_factory=dict)
