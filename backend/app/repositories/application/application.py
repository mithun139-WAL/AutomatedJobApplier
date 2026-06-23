import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.domains.applications.models import Application
from app.repositories.base.generic import GenericRepository
from app.repositories.base.pagination import Page, PaginationParams


class ApplicationRepository(GenericRepository[Application]):
    """The central operational record — ties User + Job + ResumeVersion together."""

    model = Application

    async def get_full_application(self, id: uuid.UUID) -> Application | None:
        stmt = (
            select(Application)
            .options(
                selectinload(Application.job),
                selectinload(Application.events),
                selectinload(Application.status_history),
                selectinload(Application.documents),
                selectinload(Application.interview),
            )
            .where(Application.id == id, Application.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_pipeline(self, user_id: uuid.UUID) -> dict[str, list[Application]]:
        from collections import defaultdict

        stmt = (
            select(Application)
            .options(selectinload(Application.job))
            .where(Application.user_id == user_id, Application.deleted_at.is_(None))
            .order_by(Application.created_at.desc())
        )
        result = await self.session.execute(stmt)
        apps = list(result.unique().scalars().all())

        pipeline = defaultdict(list)
        for app in apps:
            pipeline[app.status].append(app)
        return dict(pipeline)

    async def list_by_status(
        self,
        user_id: uuid.UUID,
        status: str,
        pagination: PaginationParams | None = None,
    ) -> Page[Application]:
        pagination = pagination or PaginationParams()
        count_stmt = (
            select(func.count())
            .select_from(Application)
            .where(
                Application.user_id == user_id,
                Application.status == status,
                Application.deleted_at.is_(None),
            )
        )
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        data_stmt = (
            select(Application)
            .options(selectinload(Application.job))
            .where(
                Application.user_id == user_id,
                Application.status == status,
                Application.deleted_at.is_(None),
            )
            .order_by(Application.created_at.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.execute(data_stmt)
        items = list(result.unique().scalars().all())
        return Page.from_items(items, total, pagination)

    async def get_funnel_summary(self, user_id: uuid.UUID) -> dict[str, int]:
        stmt = (
            select(Application.status, func.count())
            .where(Application.user_id == user_id, Application.deleted_at.is_(None))
            .group_by(Application.status)
        )
        result = await self.session.execute(stmt)
        return dict(result.all())

    async def get_time_in_stage(self, application_id: uuid.UUID) -> list[dict]:
        from sqlalchemy import text

        stmt = text("""
            WITH stage_durations AS (
                SELECT
                    previous_status,
                    new_status,
                    occurred_at,
                    LEAD(occurred_at) OVER (ORDER BY occurred_at) AS next_occurred_at
                FROM application_status_history
                WHERE application_id = :app_id
                ORDER BY occurred_at
            )
            SELECT
                previous_status,
                new_status,
                EXTRACT(EPOCH FROM (COALESCE(next_occurred_at, NOW()) - occurred_at)) / 86400 AS days_in_stage
            FROM stage_durations
            WHERE previous_status IS NOT NULL
        """)
        result = await self.session.execute(stmt, {"app_id": application_id})
        rows = result.fetchall()
        return [
            {"from_status": r.previous_status, "to_status": r.new_status, "days": float(r.days_in_stage)}
            for r in rows
        ]

    async def list_by_date_range(
        self, user_id: uuid.UUID, start, end
    ) -> list[Application]:
        stmt = (
            select(Application)
            .where(
                Application.user_id == user_id,
                Application.deleted_at.is_(None),
                Application.created_at.between(start, end),
            )
            .order_by(Application.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
