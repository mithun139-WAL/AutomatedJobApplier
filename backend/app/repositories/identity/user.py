import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.domains.identity.models import User
from app.repositories.base.generic import GenericRepository


class UserRepository(GenericRepository[User]):
    """Manages the User aggregate root."""

    model = User

    async def get_by_email(self, email: str, include_deleted: bool = False) -> User | None:
        stmt = select(User).where(User.email == email)
        if not include_deleted:
            stmt = stmt.where(User.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_with_profile(self, id: uuid.UUID) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.profile))
            .where(User.id == id, User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_with_preferences(self, id: uuid.UUID) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.preferences))
            .where(User.id == id, User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_with_skills(self, id: uuid.UUID) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.skills))
            .where(User.id == id, User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_inactive_since(self, since) -> list[User]:
        stmt = (
            select(User)
            .where(
                or_(User.last_login_at.is_(None), User.last_login_at < since),
                User.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
