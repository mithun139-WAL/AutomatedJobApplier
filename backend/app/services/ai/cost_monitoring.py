"""
AI Cost Monitoring Service.

Tracks and aggregates LLM usage costs per user, per job, per agent, per provider.
Provides budget thresholds, alerting, and cost breakdown dashboards.

Usage:
    service = CostMonitoringService(uow)
    daily_cost = await service.get_daily_cost(user_id)
    monthly_report = await service.get_monthly_report(user_id)
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select, text

from app.domains.ai.models import AgentRun, LLMResponse
from app.services.base.service import AbstractService, ServiceResult


class CostMonitoringService(AbstractService):
    BUDGET_ALERT_THRESHOLDS = {
        "daily_warning": Decimal("5.00"),
        "daily_critical": Decimal("10.00"),
        "monthly_warning": Decimal("50.00"),
        "monthly_critical": Decimal("100.00"),
    }

    async def get_user_costs(
        self,
        user_id: uuid.UUID,
        days: int = 30,
    ) -> ServiceResult:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        stmt = select(
            LLMResponse.cost_usd,
            LLMResponse.tokens_input,
            LLMResponse.tokens_output,
            LLMResponse.model_provider,
            LLMResponse.model_name,
            LLMResponse.created_at,
            AgentRun.agent_name,
        ).join(
            AgentRun, LLMResponse.agent_run_id == AgentRun.id
        ).where(
            AgentRun.user_id == user_id,
            LLMResponse.created_at >= cutoff,
        )

        result = await self._uow._session.execute(stmt)
        rows = result.all()

        total_cost = Decimal("0.00")
        total_tokens_in = 0
        total_tokens_out = 0
        by_provider: dict[str, dict] = {}
        by_agent: dict[str, dict] = {}
        by_day: dict[str, dict] = {}
        by_model: dict[str, dict] = {}

        for row in rows:
            cost = row.cost_usd or Decimal("0.00")
            tokens_in = row.tokens_input or 0
            tokens_out = row.tokens_output or 0
            provider = row.model_provider or "unknown"
            model = row.model_name or "unknown"
            agent = row.agent_name or "unknown"
            day = row.created_at.strftime("%Y-%m-%d") if row.created_at else "unknown"

            total_cost += cost
            total_tokens_in += tokens_in
            total_tokens_out += tokens_out

            for category, key, cost_key, tokens_in_key, tokens_out_key, count_key in [
                (by_provider, provider, "cost", "tokens_in", "tokens_out", "calls"),
                (by_agent, agent, "cost", "tokens_in", "tokens_out", "calls"),
                (by_model, model, "cost", "tokens_in", "tokens_out", "calls"),
                (by_day, day, "cost", "tokens_in", "tokens_out", "calls"),
            ]:
                if key not in category:
                    category[key] = {"cost": Decimal("0.00"), "tokens_in": 0, "tokens_out": 0, "calls": 0}
                category[key]["cost"] += cost
                category[key]["tokens_in"] += tokens_in
                category[key]["tokens_out"] += tokens_out
                category[key]["calls"] += 1

        def _serialize(d: dict) -> dict:
            return {
                k: {
                    "cost": float(v["cost"]),
                    "tokens_in": v["tokens_in"],
                    "tokens_out": v["tokens_out"],
                    "calls": v["calls"],
                }
                for k, v in d.items()
            }

        return ServiceResult.ok({
            "total_cost": float(total_cost),
            "total_tokens_in": total_tokens_in,
            "total_tokens_out": total_tokens_out,
            "total_calls": len(rows),
            "period_days": days,
            "by_provider": _serialize(by_provider),
            "by_agent": _serialize(by_agent),
            "by_model": _serialize(by_model),
            "by_day": _serialize(by_day),
        })

    async def get_daily_cost(self, user_id: uuid.UUID) -> ServiceResult:
        return await self.get_user_costs(user_id, days=1)

    async def get_weekly_cost(self, user_id: uuid.UUID) -> ServiceResult:
        return await self.get_user_costs(user_id, days=7)

    async def get_monthly_cost(self, user_id: uuid.UUID) -> ServiceResult:
        return await self.get_user_costs(user_id, days=30)

    async def get_monthly_report(self, user_id: uuid.UUID) -> ServiceResult:
        result = await self.get_user_costs(user_id, days=30)
        if not result.success:
            return result

        data = result.data
        total = Decimal(str(data["total_cost"]))
        alerts = []

        daily_warning = self.BUDGET_ALERT_THRESHOLDS["daily_warning"]
        daily_critical = self.BUDGET_ALERT_THRESHOLDS["daily_critical"]
        monthly_warning = self.BUDGET_ALERT_THRESHOLDS["monthly_warning"]
        monthly_critical = self.BUDGET_ALERT_THRESHOLDS["monthly_critical"]

        for day_key, day_data in data["by_day"].items():
            day_cost = Decimal(str(day_data["cost"]))
            if day_cost >= daily_critical:
                alerts.append({"level": "critical", "type": "daily_budget", "day": day_key, "cost": float(day_cost), "threshold": float(daily_critical)})
            elif day_cost >= daily_warning:
                alerts.append({"level": "warning", "type": "daily_budget", "day": day_key, "cost": float(day_cost), "threshold": float(daily_warning)})

        if total >= monthly_critical:
            alerts.append({"level": "critical", "type": "monthly_budget", "cost": float(total), "threshold": float(monthly_critical)})
        elif total >= monthly_warning:
            alerts.append({"level": "warning", "type": "monthly_budget", "cost": float(total), "threshold": float(monthly_warning)})

        data["alerts"] = alerts
        data["budget_thresholds"] = {
            "daily_warning": float(daily_warning),
            "daily_critical": float(daily_critical),
            "monthly_warning": float(monthly_warning),
            "monthly_critical": float(monthly_critical),
        }

        return ServiceResult.ok(data)

    async def get_provider_costs(
        self, days: int = 30
    ) -> ServiceResult:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        stmt = select(
            LLMResponse.model_provider,
            func.sum(LLMResponse.cost_usd),
            func.sum(LLMResponse.tokens_input),
            func.sum(LLMResponse.tokens_output),
            func.count(LLMResponse.id),
            func.avg(LLMResponse.latency_ms),
        ).where(
            LLMResponse.created_at >= cutoff
        ).group_by(LLMResponse.model_provider)

        result = await self._uow._session.execute(stmt)
        rows = result.all()

        providers = []
        for row in rows:
            providers.append({
                "provider": row[0] or "unknown",
                "total_cost": float(row[1] or 0),
                "total_tokens_in": row[2] or 0,
                "total_tokens_out": row[3] or 0,
                "total_calls": row[4] or 0,
                "avg_latency_ms": float(row[5] or 0),
            })

        return ServiceResult.ok({
            "providers": providers,
            "period_days": days,
        })

    async def get_run_cost_detail(self, run_id: uuid.UUID) -> ServiceResult:
        stmt = select(
            LLMResponse.model_provider,
            LLMResponse.model_name,
            LLMResponse.tokens_input,
            LLMResponse.tokens_output,
            LLMResponse.cost_usd,
            LLMResponse.latency_ms,
            LLMResponse.finish_reason,
            LLMResponse.created_at,
        ).where(
            LLMResponse.agent_run_id == run_id
        ).order_by(LLMResponse.created_at)

        result = await self._uow._session.execute(stmt)
        rows = result.all()

        calls = []
        total_cost = Decimal("0.00")
        total_tokens = 0

        for row in rows:
            cost = row.cost_usd or Decimal("0.00")
            tokens = (row.tokens_input or 0) + (row.tokens_output or 0)
            total_cost += cost
            total_tokens += tokens
            calls.append({
                "provider": row.model_provider or "unknown",
                "model": row.model_name or "unknown",
                "tokens_input": row.tokens_input or 0,
                "tokens_output": row.tokens_output or 0,
                "cost_usd": float(cost),
                "latency_ms": row.latency_ms or 0,
                "finish_reason": row.finish_reason,
                "timestamp": row.created_at.isoformat() if row.created_at else None,
            })

        return ServiceResult.ok({
            "total_cost": float(total_cost),
            "total_tokens": total_tokens,
            "total_calls": len(calls),
            "calls": calls,
        })
