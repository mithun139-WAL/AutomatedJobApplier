from __future__ import annotations

import uuid

from sqlalchemy import select

from app.domains.analytics.models import (
    AgentMetrics,
    ApplicationMetrics,
    ATSMetrics,
    InterviewMetrics,
    ResumeMetrics,
)
from app.repositories.base.generic import GenericRepository


class ApplicationMetricsRepository(GenericRepository[ApplicationMetrics]):
    """Read-only access to pre-aggregated application metrics."""

    model = ApplicationMetrics

    async def get_by_user_and_period(
        self, user_id: uuid.UUID, period_type: str, period_start
    ) -> ApplicationMetrics | None:
        stmt = select(ApplicationMetrics).where(
            ApplicationMetrics.user_id == user_id,
            ApplicationMetrics.period_type == period_type,
            ApplicationMetrics.period_start == period_start,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_trend(
        self, user_id: uuid.UUID, period_type: str, limit: int = 12
    ) -> list[ApplicationMetrics]:
        stmt = (
            select(ApplicationMetrics)
            .where(
                ApplicationMetrics.user_id == user_id,
                ApplicationMetrics.period_type == period_type,
            )
            .order_by(ApplicationMetrics.period_start.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())


class ResumeMetricsRepository(GenericRepository[ResumeMetrics]):
    """Read-only access to pre-aggregated resume metrics."""

    model = ResumeMetrics

    async def get_by_user_and_period(
        self, user_id: uuid.UUID, period_type: str, period_start
    ) -> ResumeMetrics | None:
        stmt = select(ResumeMetrics).where(
            ResumeMetrics.user_id == user_id,
            ResumeMetrics.period_type == period_type,
            ResumeMetrics.period_start == period_start,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_trend(
        self, user_id: uuid.UUID, period_type: str, limit: int = 12
    ) -> list[ResumeMetrics]:
        stmt = (
            select(ResumeMetrics)
            .where(
                ResumeMetrics.user_id == user_id,
                ResumeMetrics.period_type == period_type,
            )
            .order_by(ResumeMetrics.period_start.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())


class ATSMetricsRepository(GenericRepository[ATSMetrics]):
    """Read-only access to pre-aggregated ATS metrics."""

    model = ATSMetrics

    async def get_by_user_and_period(
        self, user_id: uuid.UUID, period_type: str, period_start
    ) -> ATSMetrics | None:
        stmt = select(ATSMetrics).where(
            ATSMetrics.user_id == user_id,
            ATSMetrics.period_type == period_type,
            ATSMetrics.period_start == period_start,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_trend(
        self, user_id: uuid.UUID, period_type: str, limit: int = 12
    ) -> list[ATSMetrics]:
        stmt = (
            select(ATSMetrics)
            .where(
                ATSMetrics.user_id == user_id,
                ATSMetrics.period_type == period_type,
            )
            .order_by(ATSMetrics.period_start.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())


class InterviewMetricsRepository(GenericRepository[InterviewMetrics]):
    """Read-only access to pre-aggregated interview metrics."""

    model = InterviewMetrics

    async def get_by_user_and_period(
        self, user_id: uuid.UUID, period_type: str, period_start
    ) -> InterviewMetrics | None:
        stmt = select(InterviewMetrics).where(
            InterviewMetrics.user_id == user_id,
            InterviewMetrics.period_type == period_type,
            InterviewMetrics.period_start == period_start,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_trend(
        self, user_id: uuid.UUID, period_type: str, limit: int = 12
    ) -> list[InterviewMetrics]:
        stmt = (
            select(InterviewMetrics)
            .where(
                InterviewMetrics.user_id == user_id,
                InterviewMetrics.period_type == period_type,
            )
            .order_by(InterviewMetrics.period_start.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())


class AgentMetricsRepository(GenericRepository[AgentMetrics]):
    """Read-only access to pre-aggregated agent metrics."""

    model = AgentMetrics

    async def get_by_user_and_period(
        self, user_id: uuid.UUID, period_type: str, period_start
    ) -> AgentMetrics | None:
        stmt = select(AgentMetrics).where(
            AgentMetrics.user_id == user_id,
            AgentMetrics.period_type == period_type,
            AgentMetrics.period_start == period_start,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_trend(
        self, user_id: uuid.UUID, period_type: str, limit: int = 12
    ) -> list[AgentMetrics]:
        stmt = (
            select(AgentMetrics)
            .where(
                AgentMetrics.user_id == user_id,
                AgentMetrics.period_type == period_type,
            )
            .order_by(AgentMetrics.period_start.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
