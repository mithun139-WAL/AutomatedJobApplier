import uuid

from sqlalchemy import select

from app.domains.identity.models import UserProfile
from app.repositories.base.generic import GenericRepository


class UserProfileRepository(GenericRepository[UserProfile]):
    """Manages user professional profiles."""

    model = UserProfile

    async def get_by_user_id(self, user_id: uuid.UUID) -> UserProfile | None:
        stmt = select(UserProfile).where(UserProfile.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def upsert(self, user_id: uuid.UUID, updates: dict) -> UserProfile:
        existing = await self.get_by_user_id(user_id)
        if existing:
            for key, value in updates.items():
                setattr(existing, key, value)
            return existing
        profile = UserProfile(user_id=user_id, **updates)
        self.session.add(profile)
        return profile
