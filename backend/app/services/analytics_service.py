from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.utils.tracking import track_agent_execution
from app.core.uow import UnitOfWork
from app.schemas.ai.responses import (
    AnalyticsResponse,
    ExecutionMetadata,
)
from app.services.ai.errors import AgentExecutionError
from app.services.base.service import AbstractService, ServiceResult

logger = logging.getLogger("app.services.analytics_service")


class AnalyticsService(AbstractService):
    async def generate_analytics(
        self,
        user_id: uuid.UUID,
        period: str = "overall",
        model_override: str | None = None,
    ) -> ServiceResult[AnalyticsResponse]:
        application_metrics = await self._build_application_metrics(user_id, period)
        interview_metrics = await self._build_interview_metrics(user_id, period)
        ats_trends = await self._build_ats_trends(user_id, period)
        match_trends = await self._build_match_trends(user_id, period)

        metrics_text = (
            f"Applications: {application_metrics}\n"
            f"Interviews: {interview_metrics}\n"
            f"ATS Trends: {ats_trends}\n"
            f"Match Trends: {match_trends}"
        )

        try:
            agent_result = await track_agent_execution(
                self._uow,
                "analytics_agent",
                user_id,
                period=period,
                application_metrics=application_metrics,
                interview_metrics=interview_metrics,
                ats_trends=ats_trends,
                model_override=model_override,
            )
        except ValueError as e:
            return ServiceResult.fail(str(e))

        if not agent_result["success"]:
            raise AgentExecutionError("analytics_agent", "Analytics generation failed")

        data: dict[str, Any] = agent_result["data"] or {}

        return ServiceResult.ok(
            AnalyticsResponse(
                summary=data.get("summary", ""),
                key_insights=data.get("key_insights", []),
                recommendations=data.get("recommendations", []),
                areas_of_improvement=data.get("areas_of_improvement", []),
                execution=ExecutionMetadata(
                    provider="ai",
                    model=agent_result["model"],
                    latency_ms=agent_result["latency_ms"],
                    tokens_input=agent_result["tokens_input"],
                    tokens_output=agent_result["tokens_output"],
                    finish_reason=agent_result.get("finish_reason", ""),
                ),
            )
        )

    async def _build_application_metrics(self, user_id: uuid.UUID, period: str) -> str:
        try:
            applications = await self._uow.applications.list_by_user(user_id)
            total = len(applications)
            active = sum(1 for a in applications if a.status in ("applied", "screening", "interviewing"))
            return f"Total: {total}, Active: {active}"
        except Exception as e:
            logger.warning("Failed to build application metrics: %s", e)
            return "No application data available"

    async def _build_interview_metrics(self, user_id: uuid.UUID, period: str) -> str:
        try:
            interviews = await self._uow.interviews.list_by_user(user_id)
            total = len(interviews)
            return f"Total interviews: {total}"
        except Exception as e:
            logger.warning("Failed to build interview metrics: %s", e)
            return "No interview data available"

    async def _build_ats_trends(self, user_id: uuid.UUID, period: str) -> str:
        try:
            evaluations = await self._uow.ats_evaluations.list_by_user(user_id)
            if not evaluations:
                return "No ATS evaluations available"
            scores = [e.ats_score for e in evaluations if e.ats_score]
            avg_score = sum(scores) / len(scores) if scores else 0
            return f"Evaluations: {len(evaluations)}, Average score: {avg_score:.1f}"
        except Exception as e:
            logger.warning("Failed to build ATS trends: %s", e)
            return "No ATS data available"

    async def _build_match_trends(self, user_id: uuid.UUID, period: str) -> str:
        try:
            matches = await self._uow.job_matches.list_by_user(user_id)
            if not matches:
                return "No match data available"
            scores = [m.score for m in matches if m.score]
            avg_score = sum(scores) / len(scores) if scores else 0
            return f"Matches: {len(matches)}, Average score: {avg_score:.1f}"
        except Exception as e:
            logger.warning("Failed to build match trends: %s", e)
            return "No match data available"
