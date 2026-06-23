import uuid

from sqlalchemy import delete, select

from app.domains.identity.models import UserBlacklistedCompany
from app.repositories.base.generic import GenericRepository


class UserBlacklistedCompanyRepository(GenericRepository[UserBlacklistedCompany]):
    """Manages user company blacklist entries."""

    model = UserBlacklistedCompany

    async def list_by_user(self, user_id: uuid.UUID) -> list[UserBlacklistedCompany]:
        stmt = select(UserBlacklistedCompany).where(
            UserBlacklistedCompany.user_id == user_id
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def is_blacklisted(
        self, user_id: uuid.UUID, company_id: uuid.UUID
    ) -> bool:
        stmt = select(UserBlacklistedCompany).where(
            UserBlacklistedCompany.user_id == user_id,
            UserBlacklistedCompany.company_id == company_id,
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none() is not None

    async def remove(
        self, user_id: uuid.UUID, company_id: uuid.UUID
    ) -> bool:
        stmt = delete(UserBlacklistedCompany).where(
            UserBlacklistedCompany.user_id == user_id,
            UserBlacklistedCompany.company_id == company_id,
        )
        result = await self.session.execute(stmt)
        return result.rowcount > 0
