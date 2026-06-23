import uuid

from sqlalchemy import select

from app.domains.identity.models import Tenant
from app.repositories.base.generic import GenericRepository


class TenantRepository(GenericRepository[Tenant]):
    """Manages tenant configuration and lifecycle."""

    model = Tenant

    async def get_by_slug(self, slug: str) -> Tenant | None:
        stmt = select(Tenant).where(Tenant.slug == slug, Tenant.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_active(self) -> list[Tenant]:
        stmt = select(Tenant).where(
            Tenant.is_active.is_(True), Tenant.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
