from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class ResumeTailorAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "resume_tailor"

    @property
    def task_type(self) -> TaskType:
        return TaskType.RESUME_TAILORING

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": ["content_markdown", "tailoring_notes", "changes_made"],
            "properties": {
                "content_markdown": {"type": "string"},
                "tailoring_notes": {"type": "string"},
                "changes_made": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "section": {"type": "string"},
                            "change_type": {
                                "type": "string",
                                "enum": [
                                    "rephrased", "reordered", "emphasized", "added", "removed"
                                ],
                            },
                            "description": {"type": "string"},
                        },
                    },
                },
            },
        }

    def _build_variables(
        self,
        job_description: str = "",
        master_resume: str = "",
        previous_score: int = 0,
        tailoring_notes: str = "",
        **kwargs,
    ) -> dict:
        return {
            "job_description": job_description,
            "master_resume": master_resume,
            "previous_score": str(previous_score),
            "tailoring_notes": tailoring_notes,
        }
