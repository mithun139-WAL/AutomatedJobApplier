from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.ai.responses import (
    ResumeEvaluationResponse,
    ResumeTailorResponse,
)
from app.services.resume_service import ResumeService


RESUME_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
JOB_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
VERSION_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")
USER_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")
EVAL_ID = uuid.UUID("55555555-5555-5555-5555-555555555555")


@pytest.fixture
def mock_uow():
    uow = MagicMock()

    mock_master = MagicMock()
    mock_master.id = RESUME_ID
    mock_master.user_id = USER_ID
    mock_master.content_markdown = "Test resume content"
    mock_master.raw_text = "Test resume raw"

    mock_job = MagicMock()
    mock_job.id = JOB_ID
    mock_job.description_md = "Test job description"
    mock_job.description_raw = "Test job raw"

    mock_version = MagicMock()
    mock_version.id = VERSION_ID
    mock_version.content_markdown = "Tailored content"
    mock_version.tailoring_notes = "Test notes"
    mock_version.status = "draft"
    mock_version.master_resume_id = RESUME_ID
    mock_version.job_id = JOB_ID

    uow.master_resumes.get_by_id = AsyncMock(return_value=mock_master)
    uow.jobs.get_by_id = AsyncMock(return_value=mock_job)
    uow.resume_versions.get_with_content = AsyncMock(return_value=mock_version)
    uow.resume_versions.create_version = AsyncMock(return_value=mock_version)
    uow.resume_versions.update_ats_score = AsyncMock()

    async def _mock_create_ats(evaluation):
        evaluation.id = EVAL_ID
        return evaluation

    uow.ats_evaluations = MagicMock()
    uow.ats_evaluations.create = AsyncMock(side_effect=_mock_create_ats)
    uow.resume_embeddings = MagicMock()
    uow.resume_embeddings.create = AsyncMock()

    return uow


class TestResumeService:
    @pytest.mark.asyncio
    async def test_evaluate_resume_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "ats_score": 85,
                "keyword_match_score": 80,
                "format_score": 90,
                "relevance_score": 82,
                "strengths": ["Clear formatting"],
                "weaknesses": ["Missing keywords"],
                "recommendations": [{"category": "keywords", "text": "Add more keywords", "priority": "high"}],
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 100,
            "tokens_input": 50,
            "tokens_output": 30,
            "finish_reason": "stop",
        }

        service = ResumeService(mock_uow)

        with patch(
            "app.services.resume_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.evaluate_resume(
                user_id=USER_ID,
                job_id=JOB_ID,
                resume_version_id=VERSION_ID,
            )

        assert result.success is True
        assert isinstance(result.data, ResumeEvaluationResponse)
        assert result.data.ats_score == 85
        assert result.data.passed_threshold is True
        assert result.data.execution.latency_ms == 100
        assert result.data.execution.model == "test-model"

    @pytest.mark.asyncio
    async def test_evaluate_resume_not_found(self, mock_uow):
        mock_uow.resume_versions.get_with_content = AsyncMock(return_value=None)
        service = ResumeService(mock_uow)

        result = await service.evaluate_resume(
            user_id=USER_ID,
            job_id=JOB_ID,
            resume_version_id=VERSION_ID,
        )

        assert result.success is False
        assert "not found" in (result.error or "").lower()

    @pytest.mark.asyncio
    async def test_tailor_resume_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "content_markdown": "Tailored resume content",
                "tailoring_notes": "Optimized for role",
                "changes_made": [
                    {"section": "experience", "change_type": "rephrased", "description": "Improved impact"}
                ],
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 200,
            "tokens_input": 100,
            "tokens_output": 50,
            "finish_reason": "stop",
        }

        service = ResumeService(mock_uow)

        with patch(
            "app.services.resume_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.tailor_resume(
                user_id=USER_ID,
                master_resume_id=RESUME_ID,
                job_id=JOB_ID,
            )

        assert result.success is True
        assert isinstance(result.data, ResumeTailorResponse)
        assert result.data.content_markdown == "Tailored resume content"
        assert result.data.status == "draft"
        assert len(result.data.changes_made) == 1

    @pytest.mark.asyncio
    async def test_tailor_resume_not_found(self, mock_uow):
        mock_uow.master_resumes.get_by_id = AsyncMock(return_value=None)
        service = ResumeService(mock_uow)

        result = await service.tailor_resume(
            user_id=USER_ID,
            master_resume_id=RESUME_ID,
            job_id=JOB_ID,
        )

        assert result.success is False
        assert "not found" in (result.error or "").lower()

    @pytest.mark.asyncio
    async def test_get_resume_list(self, mock_uow):
        from app.domains.resume.models import MasterResume

        mock_resumes = [MagicMock(spec=MasterResume) for _ in range(3)]
        mock_execute = AsyncMock()
        mock_result = MagicMock()
        mock_result.unique.return_value.scalars.return_value.all.return_value = mock_resumes
        mock_execute.return_value = mock_result
        mock_uow.session.execute = mock_execute

        service = ResumeService(mock_uow)
        result = await service.get_resume_list(USER_ID)

        assert result.success is True
        assert len(result.data) == 3
