import uuid

from sqlalchemy import select

from app.domains.identity.models import UserSkill
from app.repositories.base.generic import GenericRepository


class UserSkillRepository(GenericRepository[UserSkill]):
    """Manages normalized user skill entries."""

    model = UserSkill

    async def list_by_user(self, user_id: uuid.UUID) -> list[UserSkill]:
        stmt = select(UserSkill).where(UserSkill.user_id == user_id)
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_by_user_and_skill(
        self, user_id: uuid.UUID, skill_name: str
    ) -> UserSkill | None:
        stmt = select(UserSkill).where(
            UserSkill.user_id == user_id, UserSkill.skill_name == skill_name
        )
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_skill_name(self, skill_name: str) -> list[UserSkill]:
        stmt = select(UserSkill).where(UserSkill.skill_name == skill_name)
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def delete_by_user_and_skill(
        self, user_id: uuid.UUID, skill_name: str
    ) -> bool:
        from sqlalchemy import delete

        stmt = delete(UserSkill).where(
            UserSkill.user_id == user_id, UserSkill.skill_name == skill_name
        )
        result = await self.session.execute(stmt)
        return result.rowcount > 0
