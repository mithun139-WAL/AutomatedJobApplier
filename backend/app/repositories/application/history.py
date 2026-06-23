import uuid

from sqlalchemy import select

from app.domains.applications.models import ApplicationStatusHistory
from app.repositories.base.generic import GenericRepository


class ApplicationStatusHistoryRepository(GenericRepository[ApplicationStatusHistory]):
    """Manages immutable status transition logs for applications."""

    model = ApplicationStatusHistory

    async def list_by_application(
        self, application_id: uuid.UUID
    ) -> list[ApplicationStatusHistory]:
        stmt = (
            select(ApplicationStatusHistory)
            .where(ApplicationStatusHistory.application_id == application_id)
            .order_by(ApplicationStatusHistory.occurred_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
