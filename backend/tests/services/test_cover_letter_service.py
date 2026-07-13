from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.ai.responses import CoverLetterResponse
from app.services.cover_letter_service import CoverLetterService


USER_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
JOB_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
RESUME_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")
COVER_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")


@pytest.fixture
def mock_uow():
    uow = MagicMock()

    mock_job = MagicMock()
    mock_job.id = JOB_ID
    mock_job.role_title = "Software Engineer"
    mock_job.company_name = "Test Corp"
    mock_job.description_md = "Test description"
    mock_job.description_raw = "Test raw"

    mock_master = MagicMock()
    mock_master.content_markdown = "Test resume content"
    mock_master.raw_text = "Test resume raw"

    mock_cover = MagicMock()
    mock_cover.id = COVER_ID
    mock_cover.version_number = 1

    async def _mock_create_cover(cover_letter):
        cover_letter.id = COVER_ID
        return cover_letter

    uow.jobs.get_by_id = AsyncMock(return_value=mock_job)
    uow.master_resumes.get_by_id = AsyncMock(return_value=mock_master)
    uow.cover_letters.get_max_version = AsyncMock(return_value=0)
    uow.cover_letters.create = AsyncMock(side_effect=_mock_create_cover)
    uow.cover_letters.deactivate_others = AsyncMock()

    return uow


class TestCoverLetterService:
    @pytest.mark.asyncio
    async def test_generate_cover_letter_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "cover_letter": "Dear Hiring Manager...",
                "subject_line": "Application for Software Engineer",
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 300,
            "tokens_input": 150,
            "tokens_output": 80,
            "finish_reason": "stop",
        }

        service = CoverLetterService(mock_uow)

        with patch(
            "app.services.cover_letter_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.generate_cover_letter(
                user_id=USER_ID,
                job_id=JOB_ID,
                master_resume_id=RESUME_ID,
            )

        assert result.success is True
        assert isinstance(result.data, CoverLetterResponse)
        assert result.data.content == "Dear Hiring Manager..."
        assert result.data.execution.latency_ms == 300

    @pytest.mark.asyncio
    async def test_generate_cover_letter_job_not_found(self, mock_uow):
        mock_uow.jobs.get_by_id = AsyncMock(return_value=None)
        service = CoverLetterService(mock_uow)

        result = await service.generate_cover_letter(
            user_id=USER_ID,
            job_id=JOB_ID,
            master_resume_id=RESUME_ID,
        )

        assert result.success is False
        assert "not found" in (result.error or "").lower()
