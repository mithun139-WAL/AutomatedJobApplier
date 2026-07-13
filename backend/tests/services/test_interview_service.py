from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.ai.responses import (
    CompanyResearchResponse,
    InterviewPrepResponse,
)
from app.services.interview_service import InterviewService


USER_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
COMPANY_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
INTERVIEW_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")


@pytest.fixture
def mock_uow():
    uow = MagicMock()
    uow.interviews.add_preparation_content = AsyncMock()
    uow.companies.find_or_create = AsyncMock(return_value=MagicMock(id=COMPANY_ID))
    uow.company_research = MagicMock()
    uow.company_research.get_by_company = AsyncMock(return_value=None)
    uow.company_research.create = AsyncMock()

    return uow


class TestInterviewService:
    @pytest.mark.asyncio
    async def test_prepare_interview_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "likely_questions": ["Tell me about yourself"],
                "preparation_tips": "Focus on system design",
                "topics_to_review": ["Python", "Distributed Systems"],
                "suggested_stories": [{"title": "Led migration", "situation": "...", "task": "...", "action": "...", "result": "..."}],
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 400,
            "tokens_input": 200,
            "tokens_output": 100,
            "finish_reason": "stop",
        }

        service = InterviewService(mock_uow)

        with patch(
            "app.services.interview_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.prepare_interview(
                user_id=USER_ID,
                job_title="Software Engineer",
                company_name="Test Corp",
                round_type="technical",
                job_description="Test description",
            )

        assert result.success is True
        assert isinstance(result.data, InterviewPrepResponse)
        assert len(result.data.likely_questions) == 1
        assert "system design" in result.data.preparation_tips

    @pytest.mark.asyncio
    async def test_prepare_interview_with_persistence(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {"likely_questions": ["Q1"], "preparation_tips": "Tips", "topics_to_review": ["T1"], "suggested_stories": []},
            "model": "test",
            "provider": "test",
            "latency_ms": 100,
            "tokens_input": 50,
            "tokens_output": 25,
            "finish_reason": "stop",
        }

        service = InterviewService(mock_uow)

        with patch(
            "app.services.interview_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.prepare_interview(
                user_id=USER_ID,
                job_title="Engineer",
                company_name="Corp",
                round_type="behavioral",
                job_description="desc",
                interview_id=INTERVIEW_ID,
            )

        assert result.success is True
        mock_uow.interviews.add_preparation_content.assert_called_once()

    @pytest.mark.asyncio
    async def test_research_company_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "company_profile": "A tech company",
                "tech_stack": ["Python", "AWS"],
                "culture_notes": "Remote-first",
                "recent_news": "Raised Series B",
                "interview_tips": "Focus on backend",
                "preparation_questions": ["Why us?"],
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 500,
            "tokens_input": 250,
            "tokens_output": 120,
            "finish_reason": "stop",
        }

        service = InterviewService(mock_uow)

        with patch(
            "app.services.interview_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.research_company(
                user_id=USER_ID,
                company_name="Test Corp",
                job_description="Test description",
            )

        assert result.success is True
        assert isinstance(result.data, CompanyResearchResponse)
        assert result.data.company_profile == "A tech company"
        assert len(result.data.tech_stack) == 2
