from sqlalchemy import select

from app.domains.ai.models import Agent
from app.repositories.base.generic import GenericRepository


class AgentRepository(GenericRepository[Agent]):
    """Reference data for agent definitions."""

    model = Agent

    async def get_by_name(self, name: str) -> Agent | None:
        stmt = select(Agent).where(Agent.name == name)
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_active_by_category(self, category: str) -> list[Agent]:
        stmt = select(Agent).where(
            Agent.category == category, Agent.is_active.is_(True)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
