from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class InterviewResearcherAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "interview_researcher"

    @property
    def task_type(self) -> TaskType:
        return TaskType.COMPANY_RESEARCH

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": [
                "company_profile", "tech_stack", "culture_notes",
                "recent_news", "interview_tips", "preparation_questions",
            ],
            "properties": {
                "company_profile": {"type": "string"},
                "tech_stack": {"type": "array", "items": {"type": "string"}},
                "culture_notes": {"type": "string"},
                "recent_news": {"type": "string"},
                "interview_tips": {"type": "string"},
                "preparation_questions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 5,
                },
            },
        }

    def _build_variables(
        self,
        company_name: str = "",
        company_info: str = "",
        job_description: str = "",
        **kwargs,
    ) -> dict:
        return {
            "company_name": company_name,
            "company_info": company_info,
            "job_description": job_description,
        }


class InterviewPrepAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "interview_prep"

    @property
    def task_type(self) -> TaskType:
        return TaskType.INTERVIEW_PREP

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": [
                "likely_questions", "preparation_tips",
                "topics_to_review", "suggested_stories",
            ],
            "properties": {
                "likely_questions": {
                    "type": "array", "items": {"type": "string"}, "maxItems": 8,
                },
                "preparation_tips": {"type": "string"},
                "topics_to_review": {
                    "type": "array", "items": {"type": "string"},
                },
                "suggested_stories": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "situation": {"type": "string"},
                            "task": {"type": "string"},
                            "action": {"type": "string"},
                            "result": {"type": "string"},
                        },
                    },
                },
            },
        }

    def _build_variables(
        self,
        job_title: str = "",
        company_name: str = "",
        round_type: str = "",
        job_description: str = "",
        company_research: str = "",
        resume_content: str = "",
        **kwargs,
    ) -> dict:
        return {
            "job_title": job_title,
            "company_name": company_name,
            "round_type": round_type,
            "job_description": job_description,
            "company_research": company_research,
            "resume_content": resume_content,
        }
