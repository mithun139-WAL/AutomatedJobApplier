import uuid

from sqlalchemy import select

from app.domains.resume.models import ResumeEmbedding
from app.repositories.base.generic import GenericRepository


class ResumeEmbeddingRepository(GenericRepository[ResumeEmbedding]):
    """Manages Qdrant vector pointers for resume versions."""

    model = ResumeEmbedding

    async def list_by_version(self, resume_version_id: uuid.UUID) -> list[ResumeEmbedding]:
        stmt = select(ResumeEmbedding).where(
            ResumeEmbedding.resume_version_id == resume_version_id
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def find_by_qdrant_point_ids(
        self, point_ids: list[uuid.UUID]
    ) -> list[ResumeEmbedding]:
        stmt = select(ResumeEmbedding).where(
            ResumeEmbedding.qdrant_point_id.in_(point_ids)
        )
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())
