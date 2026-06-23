from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class JobMatcherAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "job_matcher"

    @property
    def task_type(self) -> TaskType:
        return TaskType.JOB_MATCHING

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": ["match_score", "matched_skills", "missing_skills", "reasoning"],
            "properties": {
                "match_score": {"type": "number", "minimum": 0, "maximum": 100},
                "matched_skills": {"type": "array", "items": {"type": "string"}},
                "missing_skills": {"type": "array", "items": {"type": "string"}},
                "reasoning": {"type": "string"},
                "score_breakdown": {
                    "type": "object",
                    "properties": {
                        "skills": {"type": "number"},
                        "experience": {"type": "number"},
                        "education": {"type": "number"},
                    },
                },
            },
        }

    def _build_variables(
        self,
        job_description: str = "",
        resume_content: str = "",
        **kwargs,
    ) -> dict:
        return {
            "job_description": job_description,
            "resume_content": resume_content,
        }
