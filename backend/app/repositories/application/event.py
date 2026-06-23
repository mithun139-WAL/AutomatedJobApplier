import uuid

from sqlalchemy import select

from app.domains.applications.models import ApplicationEvent
from app.repositories.base.generic import GenericRepository


class ApplicationEventRepository(GenericRepository[ApplicationEvent]):
    """Manages events logged against an application."""

    model = ApplicationEvent

    async def list_by_application(
        self, application_id: uuid.UUID
    ) -> list[ApplicationEvent]:
        stmt = (
            select(ApplicationEvent)
            .where(ApplicationEvent.application_id == application_id)
            .order_by(ApplicationEvent.occurred_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
