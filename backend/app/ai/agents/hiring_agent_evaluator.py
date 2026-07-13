"""
app/ai/agents/hiring_agent_evaluator.py

A specialized agent that runs the hiring-agent's category-based
resume evaluation pipeline using the existing AI provider infrastructure
(Groq / NVIDIA NIM — no Ollama dependency).
"""

from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class HiringAgentEvaluatorAgent(BaseAgent):
    """
    Evaluates a resume against a job description using the hiring-agent's
    4-category scoring rubric:
    - Open Source Contributions (max 35)
    - Self-Directed Projects (max 30)
    - Production Experience (max 25)
    - Technical Skills Match (max 10)
    Plus bonus points and deductions.
    """

    @property
    def agent_name(self) -> str:
        return "hiring_agent_evaluator"

    @property
    def task_type(self) -> TaskType:
        return TaskType.ATS_EVALUATION_ENHANCED

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": [
                "scores",
                "bonus_points",
                "deductions",
                "total_score",
                "hire_recommendation",
                "summary",
                "ats_score",
                "keyword_match_score",
                "format_score",
            ],
            "properties": {
                "scores": {
                    "type": "object",
                    "required": ["open_source", "self_projects", "production", "technical_skills"],
                    "properties": {
                        "open_source": {
                            "type": "object",
                            "properties": {
                                "score": {"type": "number", "minimum": 0, "maximum": 35},
                                "max": {"type": "number"},
                                "evidence": {"type": "string"},
                            },
                        },
                        "self_projects": {
                            "type": "object",
                            "properties": {
                                "score": {"type": "number", "minimum": 0, "maximum": 30},
                                "max": {"type": "number"},
                                "evidence": {"type": "string"},
                            },
                        },
                        "production": {
                            "type": "object",
                            "properties": {
                                "score": {"type": "number", "minimum": 0, "maximum": 25},
                                "max": {"type": "number"},
                                "evidence": {"type": "string"},
                            },
                        },
                        "technical_skills": {
                            "type": "object",
                            "properties": {
                                "score": {"type": "number", "minimum": 0, "maximum": 10},
                                "max": {"type": "number"},
                                "evidence": {"type": "string"},
                            },
                        },
                    },
                },
                "bonus_points": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "reason": {"type": "string"},
                                    "points": {"type": "number"},
                                },
                            },
                        },
                        "total": {"type": "number", "minimum": 0, "maximum": 20},
                    },
                },
                "deductions": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "reason": {"type": "string"},
                                    "points": {"type": "number"},
                                },
                            },
                        },
                        "total": {"type": "number", "minimum": 0, "maximum": 20},
                    },
                },
                "total_score": {"type": "number", "minimum": 0, "maximum": 100},
                "hire_recommendation": {
                    "type": "string",
                    "enum": ["strong_yes", "yes", "maybe", "no"],
                },
                "summary": {"type": "string"},
                "top_strengths": {"type": "array", "items": {"type": "string"}},
                "key_gaps": {"type": "array", "items": {"type": "string"}},
                "ats_score": {"type": "number", "minimum": 0, "maximum": 100},
                "keyword_match_score": {"type": "number", "minimum": 0, "maximum": 100},
                "format_score": {"type": "number", "minimum": 0, "maximum": 100},
            },
        }

    def _build_variables(
        self,
        job_description: str = "",
        resume_content: str = "",
        github_section: str = "",
        **kwargs,
    ) -> dict:
        return {
            "job_description": job_description,
            "resume_content": resume_content,
            # If GitHub data was enriched, this will be a populated section.
            # Otherwise it's an empty string (the prompt handles this gracefully).
            "github_section": github_section,
        }
