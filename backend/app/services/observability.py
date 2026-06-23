"""
Observability Service: Dashboard data for background job execution,
agent runs, LLM responses, and system metrics.

Provides aggregated data for the Job Execution Dashboard.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import case, func, select, text

from app.domains.ai.models import AgentRun, ExecutionLog, LLMResponse
from app.services.base.service import AbstractService, ServiceResult


class ObservabilityService(AbstractService):
    async def get_dashboard_stats(
        self, user_id: uuid.UUID | None = None, days: int = 7
    ) -> ServiceResult:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        base_filters = [AgentRun.created_at >= cutoff]
        if user_id:
            base_filters.append(AgentRun.user_id == user_id)

        status_counts_query = select(
            AgentRun.status,
            func.count(AgentRun.id).label("count"),
        ).where(*base_filters).group_by(AgentRun.status)

        result = await self._uow._session.execute(status_counts_query)
        status_rows = result.all()

        status_counts = {"pending": 0, "running": 0, "completed": 0, "failed": 0}
        for row in status_rows:
            status_counts[row.status] = row.count

        total = sum(status_counts.values())
        completed = status_counts.get("completed", 0)
        failed = status_counts.get("failed", 0)

        success_rate = (completed / total * 100) if total > 0 else 0.0

        cost_query = select(
            func.sum(AgentRun.cost_usd),
            func.sum(AgentRun.tokens_input),
            func.sum(AgentRun.tokens_output),
        ).where(*base_filters)

        cost_result = await self._uow._session.execute(cost_query)
        cost_row = cost_result.one()

        avg_duration_query = select(
            func.avg(AgentRun.duration_ms),
        ).where(
            *base_filters,
            AgentRun.status == "completed",
            AgentRun.duration_ms.isnot(None),
        )

        avg_result = await self._uow._session.execute(avg_duration_query)
        avg_duration = avg_result.scalar() or 0

        recent_query = select(AgentRun).where(*base_filters).order_by(
            AgentRun.created_at.desc()
        ).limit(20)

        recent_result = await self._uow._session.execute(recent_query)
        recent_runs = list(recent_result.unique().scalars().all())

        return ServiceResult.ok({
            "period_days": days,
            "total_runs": total,
            "status_counts": status_counts,
            "success_rate": round(success_rate, 2),
            "total_cost": float(cost_row[0] or 0),
            "total_tokens_in": cost_row[1] or 0,
            "total_tokens_out": cost_row[2] or 0,
            "avg_duration_ms": round(float(avg_duration), 0),
            "recent_runs": [
                {
                    "id": str(run.id),
                    "agent_name": run.agent_name,
                    "status": run.status,
                    "duration_ms": run.duration_ms,
                    "cost_usd": float(run.cost_usd) if run.cost_usd else 0,
                    "tokens": (run.tokens_input or 0) + (run.tokens_output or 0),
                    "error_message": run.error_message,
                    "retries": run.retries,
                    "created_at": run.created_at.isoformat() if run.created_at else None,
                    "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                }
                for run in recent_runs
            ],
        })

    async def get_agent_performance(
        self, days: int = 30
    ) -> ServiceResult:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        query = select(
            AgentRun.agent_name,
            func.count(AgentRun.id).label("total_runs"),
            func.sum(case((AgentRun.status == "completed", 1), else_=0)).label("completed_runs"),
            func.sum(case((AgentRun.status == "failed", 1), else_=0)).label("failed_runs"),
            func.avg(AgentRun.duration_ms).label("avg_duration_ms"),
            func.avg(AgentRun.cost_usd).label("avg_cost"),
            func.sum(AgentRun.tokens_input).label("total_tokens_in"),
            func.sum(AgentRun.tokens_output).label("total_tokens_out"),
        ).where(
            AgentRun.created_at >= cutoff
        ).group_by(AgentRun.agent_name).order_by(func.count(AgentRun.id).desc())

        result = await self._uow._session.execute(query)
        rows = result.all()

        agents = []
        for row in rows:
            total = row.total_runs or 0
            completed = row.completed_runs or 0
            agents.append({
                "agent_name": row.agent_name,
                "total_runs": total,
                "completed_runs": completed,
                "failed_runs": row.failed_runs or 0,
                "success_rate": round((completed / total * 100) if total > 0 else 0, 2),
                "avg_duration_ms": round(float(row.avg_duration_ms or 0), 0),
                "avg_cost": round(float(row.avg_cost or 0), 6),
                "total_tokens_in": row.total_tokens_in or 0,
                "total_tokens_out": row.total_tokens_out or 0,
            })

        return ServiceResult.ok({
            "agents": agents,
            "period_days": days,
        })

    async def get_recent_agent_runs(
        self,
        user_id: uuid.UUID | None = None,
        limit: int = 50,
        status: str | None = None,
        agent_name: str | None = None,
    ) -> ServiceResult:
        query = select(AgentRun)

        filters = []
        if user_id:
            filters.append(AgentRun.user_id == user_id)
        if status:
            filters.append(AgentRun.status == status)
        if agent_name:
            filters.append(AgentRun.agent_name == agent_name)

        if filters:
            query = query.where(*filters)

        query = query.order_by(AgentRun.created_at.desc()).limit(limit)

        result = await self._uow._session.execute(query)
        runs = list(result.unique().scalars().all())

        return ServiceResult.ok({
            "runs": [
                {
                    "id": str(run.id),
                    "agent_name": run.agent_name,
                    "user_id": str(run.user_id) if run.user_id else None,
                    "status": run.status,
                    "trigger_type": run.trigger_type,
                    "trigger_source": run.trigger_source,
                    "duration_ms": run.duration_ms,
                    "tokens_input": run.tokens_input,
                    "tokens_output": run.tokens_output,
                    "cost_usd": float(run.cost_usd) if run.cost_usd else 0,
                    "retries": run.retries,
                    "error_message": run.error_message,
                    "created_at": run.created_at.isoformat() if run.created_at else None,
                    "started_at": run.started_at.isoformat() if run.started_at else None,
                    "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                }
                for run in runs
            ],
            "total": len(runs),
        })

    async def get_run_detail(self, run_id: uuid.UUID) -> ServiceResult:
        run = await self._uow.agent_runs.get(run_id)
        if not run:
            return ServiceResult.fail("Agent run not found")

        execution_logs_query = select(ExecutionLog).where(
            ExecutionLog.agent_run_id == run_id
        ).order_by(ExecutionLog.step_number)

        llm_responses_query = select(LLMResponse).where(
            LLMResponse.agent_run_id == run_id
        ).order_by(LLMResponse.created_at)

        logs_result = await self._uow._session.execute(execution_logs_query)
        logs = list(logs_result.unique().scalars().all())

        llm_result = await self._uow._session.execute(llm_responses_query)
        llms = list(llm_result.unique().scalars().all())

        return ServiceResult.ok({
            "run": {
                "id": str(run.id),
                "agent_name": run.agent_name,
                "user_id": str(run.user_id) if run.user_id else None,
                "status": run.status,
                "trigger_type": run.trigger_type,
                "trigger_source": run.trigger_source,
                "input_payload": run.input_payload,
                "output_payload": run.output_payload,
                "duration_ms": run.duration_ms,
                "tokens_input": run.tokens_input,
                "tokens_output": run.tokens_output,
                "cost_usd": float(run.cost_usd) if run.cost_usd else 0,
                "retries": run.retries,
                "error_message": run.error_message,
                "error_trace": run.error_trace,
                "created_at": run.created_at.isoformat() if run.created_at else None,
                "started_at": run.started_at.isoformat() if run.started_at else None,
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            },
            "execution_logs": [
                {
                    "id": str(log.id),
                    "step_number": log.step_number,
                    "step_name": log.step_name,
                    "step_type": log.step_type,
                    "status": log.status,
                    "input_data": log.input_data,
                    "output_data": log.output_data,
                    "error_message": log.error_message,
                    "duration_ms": log.duration_ms,
                    "tokens_used": log.tokens_used,
                    "created_at": log.created_at.isoformat() if log.created_at else None,
                }
                for log in logs
            ],
            "llm_responses": [
                {
                    "id": str(llm.id),
                    "model_provider": llm.model_provider,
                    "model_name": llm.model_name,
                    "tokens_input": llm.tokens_input,
                    "tokens_output": llm.tokens_output,
                    "cost_usd": float(llm.cost_usd) if llm.cost_usd else 0,
                    "latency_ms": llm.latency_ms,
                    "finish_reason": llm.finish_reason,
                    "created_at": llm.created_at.isoformat() if llm.created_at else None,
                }
                for llm in llms
            ],
        })
