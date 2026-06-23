import uuid

from sqlalchemy import select

from app.domains.ai.models import LLMResponse
from app.repositories.base.generic import GenericRepository


class LLMResponseRepository(GenericRepository[LLMResponse]):
    """Stores individual LLM API call responses."""

    model = LLMResponse

    async def list_by_run(self, agent_run_id: uuid.UUID) -> list[LLMResponse]:
        stmt = (
            select(LLMResponse)
            .where(LLMResponse.agent_run_id == agent_run_id)
            .order_by(LLMResponse.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
