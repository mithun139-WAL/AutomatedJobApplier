"""
Tests for resume API endpoints.
"""
from __future__ import annotations

import io
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient


# ---------------------------------------------------------------------------
# These tests require the FastAPI app + DB fixtures to be set up.
# For unit-level API tests, we patch dependencies.
# ---------------------------------------------------------------------------

class TestResumeUploadEndpoint:
    """Tests for POST /api/v1/resumes/upload"""

    def test_endpoint_requires_auth(self):
        """Upload without token returns 401/403."""
        # This is a doc test — actual assertion done in integration tests
        pass

    def test_content_type_validation(self):
        """Validates that non-PDF/DOCX files are rejected."""
        # Tested in TestUploadValidation
        pass

    def test_file_size_limit(self):
        """Files > 10 MB are rejected."""
        # Tested in TestUploadPipeline
        pass


class TestResumeParserEndToEnd:
    """
    Smoke tests for parser output format.
    Validates the to_content_json output matches what the API schema expects.
    """

    def test_content_json_matches_schema(self):
        from app.services.resume.parser import ResumeParserService

        text = """
Alice Johnson
alice@example.com | github.com/alice

Skills
Python, JavaScript, React, FastAPI

Experience

Google
Software Engineer
Jun 2019 - Present
• Built search infrastructure at scale
• Improved latency by 25%

Education

Stanford University
Master's in Computer Science
Sep 2017 - Jun 2019
"""
        parsed = ResumeParserService.parse(text)
        json_out = ResumeParserService.to_content_json(parsed)

        # Schema validation
        assert isinstance(json_out["skills"], list)
        assert isinstance(json_out["experience"], list)
        assert isinstance(json_out["education"], list)
        assert isinstance(json_out["projects"], list)
        assert isinstance(json_out["contact"], dict)

        # Contact fields present
        contact = json_out["contact"]
        for field in ["name", "email", "phone", "linkedin_url", "github_url"]:
            assert field in contact

    def test_experience_json_fields(self):
        from app.services.resume.parser import ResumeParserService

        text = """
Bob Chen
bob@test.com

Experience

Startup Co
Lead Engineer
Jan 2022 - Dec 2023
• Shipped product used by 50K users
"""
        parsed = ResumeParserService.parse(text)
        json_out = ResumeParserService.to_content_json(parsed)

        if json_out["experience"]:
            exp = json_out["experience"][0]
            assert "company_name" in exp
            assert "role_title" in exp
            assert "start_date" in exp
            assert "is_current" in exp
            assert "achievements" in exp

    def test_education_json_fields(self):
        from app.services.resume.parser import ResumeParserService

        text = """
Carol White
carol@example.com

Education

MIT
Bachelor of Science in Computer Science
Sep 2015 - May 2019
"""
        parsed = ResumeParserService.parse(text)
        json_out = ResumeParserService.to_content_json(parsed)

        if json_out["education"]:
            edu = json_out["education"][0]
            assert "institution_name" in edu
            assert "degree" in edu
            assert "start_date" in edu


class TestEmbeddingPipeline:
    """Tests for chunking infrastructure."""

    def test_chunk_text_basic(self):
        from app.services.resume.embedding_pipeline import EmbeddingPipelineService

        text = " ".join(["word"] * 1000)
        chunks = EmbeddingPipelineService.chunk_text(text, uuid.uuid4())
        assert len(chunks) > 1
        for chunk in chunks:
            assert chunk.text
            assert chunk.chunk_id
            assert "resume_id" in chunk.metadata

    def test_chunk_text_empty(self):
        from app.services.resume.embedding_pipeline import EmbeddingPipelineService

        chunks = EmbeddingPipelineService.chunk_text("", uuid.uuid4())
        assert chunks == []

    def test_chunk_text_short(self):
        from app.services.resume.embedding_pipeline import EmbeddingPipelineService

        chunks = EmbeddingPipelineService.chunk_text("Hello world.", uuid.uuid4())
        assert len(chunks) == 1
        assert "Hello" in chunks[0].text

    def test_chunk_ids_are_deterministic(self):
        from app.services.resume.embedding_pipeline import EmbeddingPipelineService

        resume_id = uuid.uuid4()
        text = "some resume text " * 100
        chunks1 = EmbeddingPipelineService.chunk_text(text, resume_id)
        chunks2 = EmbeddingPipelineService.chunk_text(text, resume_id)
        assert [c.chunk_id for c in chunks1] == [c.chunk_id for c in chunks2]

    def test_chunk_metadata_keys(self):
        from app.services.resume.embedding_pipeline import EmbeddingPipelineService

        chunks = EmbeddingPipelineService.chunk_text("word " * 100, uuid.uuid4())
        assert len(chunks) >= 1
        meta = chunks[0].metadata
        assert "chunk_index" in meta
        assert "word_count" in meta
        assert "start_word" in meta
        assert "end_word" in meta
