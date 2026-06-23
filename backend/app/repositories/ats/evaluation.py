import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.domains.ats.models import ATSEvaluation
from app.repositories.base.generic import GenericRepository


class ATSEvaluationRepository(GenericRepository[ATSEvaluation]):
    """Records ATS evaluation results — one per (resume_version, job) evaluation."""

    model = ATSEvaluation

    async def get_history(self, resume_version_id: uuid.UUID) -> list[ATSEvaluation]:
        stmt = (
            select(ATSEvaluation)
            .where(ATSEvaluation.resume_version_id == resume_version_id)
            .order_by(ATSEvaluation.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_best_score(self, job_id: uuid.UUID):
        stmt = select(func.max(ATSEvaluation.ats_score)).where(
            ATSEvaluation.job_id == job_id
        )
        result = await self.session.execute(stmt)
        return result.scalar()

    async def get_score_trend(self, user_id: uuid.UUID, days: int = 30):
        from datetime import datetime, timedelta, timezone

        since = datetime.now(timezone.utc) - timedelta(days=days)
        from sqlalchemy import Date, cast, func as sa_func

        stmt = (
            select(
                cast(ATSEvaluation.created_at, Date).label("day"),
                sa_func.avg(ATSEvaluation.ats_score).label("avg_score"),
            )
            .where(
                ATSEvaluation.user_id == user_id,
                ATSEvaluation.created_at >= since,
            )
            .group_by(cast(ATSEvaluation.created_at, Date))
            .order_by(cast(ATSEvaluation.created_at, Date))
        )
        result = await self.session.execute(stmt)
        return [{"day": row.day, "avg_score": float(row.avg_score)} for row in result]
