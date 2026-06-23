from sqlalchemy import select

from app.domains.ai.models import PromptTemplate
from app.repositories.base.generic import GenericRepository


class PromptTemplateRepository(GenericRepository[PromptTemplate]):
    """Manages prompt template definitions."""

    model = PromptTemplate

    async def get_by_name(self, name: str) -> PromptTemplate | None:
        stmt = select(PromptTemplate).where(PromptTemplate.name == name)
        result = await self.session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def list_by_category(self, category: str) -> list[PromptTemplate]:
        stmt = select(PromptTemplate).where(
            PromptTemplate.category == category,
            PromptTemplate.is_active.is_(True),
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
