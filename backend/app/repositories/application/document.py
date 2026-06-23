import uuid

from sqlalchemy import select

from app.domains.applications.models import ApplicationDocument
from app.repositories.base.generic import GenericRepository


class ApplicationDocumentRepository(GenericRepository[ApplicationDocument]):
    """Manages documents attached to an application."""

    model = ApplicationDocument

    async def list_by_application(
        self, application_id: uuid.UUID
    ) -> list[ApplicationDocument]:
        stmt = select(ApplicationDocument).where(
            ApplicationDocument.application_id == application_id
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
