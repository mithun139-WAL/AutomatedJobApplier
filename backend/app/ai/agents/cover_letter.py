from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class CoverLetterAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "cover_letter_generator"

    @property
    def task_type(self) -> TaskType:
        return TaskType.COVER_LETTER

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": ["cover_letter", "subject_line"],
            "properties": {
                "cover_letter": {"type": "string"},
                "subject_line": {"type": "string"},
            },
        }

    def _build_variables(
        self,
        job_title: str = "",
        company_name: str = "",
        job_description: str = "",
        candidate_name: str = "",
        resume_summary: str = "",
        **kwargs,
    ) -> dict:
        return {
            "job_title": job_title,
            "company_name": company_name,
            "job_description": job_description,
            "candidate_name": candidate_name,
            "resume_summary": resume_summary,
        }
