from __future__ import annotations

from app.ai.agents.base import BaseAgent
from app.ai.core.types import TaskType


class AnalyticsAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "analytics_agent"

    @property
    def task_type(self) -> TaskType:
        return TaskType.ANALYTICS

    @property
    def response_schema(self) -> dict:
        return {
            "type": "object",
            "required": ["summary", "key_insights", "recommendations"],
            "properties": {
                "summary": {"type": "string"},
                "key_insights": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "insight": {"type": "string"},
                            "impact": {"type": "string"},
                            "confidence": {"type": "number"},
                        },
                    },
                },
                "recommendations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "action": {"type": "string"},
                            "priority": {
                                "type": "string",
                                "enum": ["critical", "high", "medium", "low"],
                            },
                            "expected_impact": {"type": "string"},
                        },
                    },
                },
                "areas_of_improvement": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
        }

    def _build_variables(
        self,
        period: str = "",
        application_metrics: str = "",
        interview_metrics: str = "",
        ats_trends: str = "",
        **kwargs,
    ) -> dict:
        return {
            "period": period,
            "application_metrics": application_metrics,
            "interview_metrics": interview_metrics,
            "ats_trends": ats_trends,
        }
