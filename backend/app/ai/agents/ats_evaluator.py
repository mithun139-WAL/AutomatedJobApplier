from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class ATSEvaluatorAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "ats_evaluator"

    @property
    def task_type(self) -> TaskType:
        return TaskType.ATS_EVALUATION

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": [
                "ats_score", "keyword_match_score", "format_score",
                "relevance_score", "strengths", "weaknesses", "recommendations",
            ],
            "properties": {
                "ats_score": {"type": "number", "minimum": 0, "maximum": 100},
                "keyword_match_score": {"type": "number", "minimum": 0, "maximum": 100},
                "format_score": {"type": "number", "minimum": 0, "maximum": 100},
                "relevance_score": {"type": "number", "minimum": 0, "maximum": 100},
                "strengths": {"type": "array", "items": {"type": "string"}},
                "weaknesses": {"type": "array", "items": {"type": "string"}},
                "recommendations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "category": {
                                "type": "string",
                                "enum": ["keyword", "format", "experience", "skills"],
                            },
                            "text": {"type": "string"},
                            "priority": {
                                "type": "string",
                                "enum": ["critical", "high", "medium", "low"],
                            },
                        },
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
