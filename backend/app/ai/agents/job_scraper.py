from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class JobScraperAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "job_scraper"

    @property
    def task_type(self) -> TaskType:
        return TaskType.JOB_SCRAPING

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": ["title", "company", "description"],
            "properties": {
                "title": {"type": "string"},
                "company": {"type": "string"},
                "location": {"type": "string"},
                "description": {"type": "string"},
                "requirements": {"type": "array", "items": {"type": "string"}},
                "salary_range": {"type": "string"},
                "employment_type": {"type": "string"},
                "source_url": {"type": "string"},
            },
        }

    def _build_variables(
        self,
        raw_text: str = "",
        **kwargs,
    ) -> dict:
        return {"raw_text": raw_text}
