from __future__ import annotations

import uuid

from app.domains.resume.models import ResumeEmbedding
from app.services.base.service import AbstractService, ServiceResult


class ResumeEmbeddingService(AbstractService):
    """Manages resume vector embeddings for semantic search."""

    async def create_embedding(
        self,
        resume_version_id: uuid.UUID,
        embedding_model: str,
        qdrant_collection: str,
        qdrant_point_id: uuid.UUID,
        embedding_dims: int,
    ) -> ServiceResult[ResumeEmbedding]:
        embedding = ResumeEmbedding(
            resume_version_id=resume_version_id,
            embedding_model=embedding_model,
            qdrant_collection=qdrant_collection,
            qdrant_point_id=qdrant_point_id,
            embedding_dims=embedding_dims,
        )
        await self._uow.resume_embeddings.create(embedding)
        return ServiceResult.ok(embedding)

    async def find_by_qdrant_points(
        self, point_ids: list[uuid.UUID]
    ) -> ServiceResult[list[ResumeEmbedding]]:
        embeddings = await self._uow.resume_embeddings.find_by_qdrant_point_ids(
            point_ids
        )
        return ServiceResult.ok(embeddings)
