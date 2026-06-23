import uuid

from sqlalchemy import select

from app.domains.identity.models import UserPreferences
from app.repositories.base.generic import GenericRepository


class UserPreferencesRepository(GenericRepository[UserPreferences]):
    """Manages user behavior and automation preferences."""

    model = UserPreferences

    async def get_by_user_id(self, user_id: uuid.UUID) -> UserPreferences | None:
        stmt = select(UserPreferences).where(UserPreferences.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def upsert(self, user_id: uuid.UUID, updates: dict) -> UserPreferences:
        existing = await self.get_by_user_id(user_id)
        if existing:
            for key, value in updates.items():
                setattr(existing, key, value)
            return existing
        prefs = UserPreferences(user_id=user_id, **updates)
        self.session.add(prefs)
        return prefs
