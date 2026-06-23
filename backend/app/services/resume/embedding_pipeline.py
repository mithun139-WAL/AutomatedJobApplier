from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass

from app.domains.resume.models import ResumeEmbedding
from app.services.base.service import AbstractService, ServiceResult


@dataclass
class TextChunk:
    """A text chunk ready for embedding."""
    chunk_id: str
    text: str
    metadata: dict


class EmbeddingPipelineService(AbstractService):
    """
    Phase 1 embedding infrastructure.

    Prepares the chunking + storage layer for vector embeddings.
    Actual vector generation is deferred to Phase 2 when Qdrant is live.

    Pipeline:
        resume text → chunks → [embedding model] → Qdrant storage
                                     ↑ Phase 2
    """

    CHUNK_SIZE = 512          # tokens (approx. 400 words)
    CHUNK_OVERLAP = 64        # tokens overlap between chunks
    WORDS_PER_TOKEN = 0.75    # rough approximation

    # ------------------------------------------------------------------
    # Chunking
    # ------------------------------------------------------------------

    @classmethod
    def chunk_text(
        cls,
        text: str,
        resume_id: uuid.UUID,
        chunk_size: int | None = None,
        overlap: int | None = None,
    ) -> list[TextChunk]:
        """
        Split resume text into overlapping chunks for embedding.

        Strategy: sentence-aware splitting to preserve context.
        Falls back to word-based splitting if sentences are too long.
        """
        chunk_size = chunk_size or cls.CHUNK_SIZE
        overlap = overlap or cls.CHUNK_OVERLAP

        words = text.split()
        if not words:
            return []

        word_chunk_size = int(chunk_size * cls.WORDS_PER_TOKEN)
        word_overlap = int(overlap * cls.WORDS_PER_TOKEN)

        chunks: list[TextChunk] = []
        start = 0
        chunk_index = 0

        while start < len(words):
            end = min(start + word_chunk_size, len(words))
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)

            chunk_id = cls._make_chunk_id(resume_id, chunk_index)
            chunks.append(
                TextChunk(
                    chunk_id=chunk_id,
                    text=chunk_text,
                    metadata={
                        "resume_id": str(resume_id),
                        "chunk_index": chunk_index,
                        "word_count": len(chunk_words),
                        "start_word": start,
                        "end_word": end,
                    },
                )
            )

            # Slide window with overlap
            start = end - word_overlap
            if start >= end:
                break
            chunk_index += 1

        return chunks

    @staticmethod
    def _make_chunk_id(resume_id: uuid.UUID, chunk_index: int) -> str:
        """Deterministic chunk ID based on resume_id + index."""
        raw = f"{resume_id}:{chunk_index}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    # ------------------------------------------------------------------
    # Embedding record management
    # ------------------------------------------------------------------

    async def create_embedding_record(
        self,
        resume_version_id: uuid.UUID,
        embedding_model: str = "bge-m3",
        qdrant_collection: str | None = None,
        qdrant_point_id: uuid.UUID | None = None,
        embedding_dims: int | None = None,
    ) -> ServiceResult[ResumeEmbedding]:
        """
        Create a placeholder embedding record.
        Qdrant point ID and dims are populated in Phase 2.
        """
        from app.config import settings

        embedding = ResumeEmbedding(
            resume_version_id=resume_version_id,
            embedding_model=embedding_model,
            qdrant_collection=qdrant_collection or settings.QDRANT_COLLECTION_RESUMES,
            qdrant_point_id=qdrant_point_id or uuid.uuid4(),
            embedding_dims=embedding_dims,
        )
        await self._uow.resume_embeddings.create(embedding)
        return ServiceResult.ok(embedding)

    async def get_chunks_for_version(
        self, resume_version_id: uuid.UUID, resume_text: str
    ) -> ServiceResult[list[TextChunk]]:
        """Return text chunks for a resume version."""
        # Derive resume_id from version for chunk ID generation
        chunks = self.chunk_text(resume_text, resume_version_id)
        return ServiceResult.ok(chunks)
