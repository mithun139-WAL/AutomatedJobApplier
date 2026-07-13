from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.ai.responses import JobMatchResponse
from app.services.job_service import JobService


USER_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
JOB_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
VERSION_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")
MATCH_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")
COMPANY_ID = uuid.UUID("55555555-5555-5555-5555-555555555555")


@pytest.fixture
def mock_uow():
    uow = MagicMock()

    mock_version = MagicMock()
    mock_version.content_markdown = "Test resume content"

    mock_job = MagicMock()
    mock_job.id = JOB_ID
    mock_job.role_title = "Software Engineer"
    mock_job.company_name = "Test Corp"
    mock_job.description_md = "Test job description"
    mock_job.description_raw = "Test job raw"

    mock_match = MagicMock()
    mock_match.id = MATCH_ID

    uow.resume_versions.get_with_content = AsyncMock(return_value=mock_version)
    uow.jobs.get_by_id = AsyncMock(return_value=mock_job)
    uow.job_matches.upsert = AsyncMock(return_value=mock_match)
    uow.jobs.store_batch = AsyncMock(return_value=(["job-2"], None))
    uow.jobs.get_with_details = AsyncMock(return_value=mock_job)
    uow.companies.find_or_create = AsyncMock(return_value=MagicMock(id=COMPANY_ID))
    uow.resume_embeddings = MagicMock()
    uow.resume_embeddings.create = AsyncMock()

    return uow


class TestJobService:
    @pytest.mark.asyncio
    async def test_match_job_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "match_score": 78,
                "matched_skills": ["Python", "FastAPI"],
                "missing_skills": ["Kubernetes"],
                "reasoning": "Strong match for backend role",
                "score_breakdown": {"skills": 80, "experience": 75, "education": 70},
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 150,
            "tokens_input": 80,
            "tokens_output": 40,
            "finish_reason": "stop",
        }

        service = JobService(mock_uow)

        with patch(
            "app.services.job_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.match_job(
                user_id=USER_ID,
                job_id=JOB_ID,
                resume_version_id=VERSION_ID,
            )

        assert result.success is True
        assert isinstance(result.data, JobMatchResponse)
        assert result.data.match_score == 78
        assert len(result.data.matched_skills) == 2
        assert len(result.data.missing_skills) == 1
        assert result.data.reasoning == "Strong match for backend role"
        assert len(result.data.score_breakdown) == 3

    @pytest.mark.asyncio
    async def test_match_job_not_found(self, mock_uow):
        mock_uow.resume_versions.get_with_content = AsyncMock(return_value=None)
        service = JobService(mock_uow)

        result = await service.match_job(
            user_id=USER_ID,
            job_id=JOB_ID,
            resume_version_id=VERSION_ID,
        )

        assert result.success is False

    @pytest.mark.asyncio
    async def test_ingest_job_success(self, mock_uow):
        service = JobService(mock_uow)

        result = await service.ingest_job(
            user_id=USER_ID,
            title="Software Engineer",
            company_name="Test Corp",
            description="A great job",
        )

        assert result.success is True
        mock_uow.companies.find_or_create.assert_called_once_with("Test Corp")
        mock_uow.jobs.store_batch.assert_called_once()
