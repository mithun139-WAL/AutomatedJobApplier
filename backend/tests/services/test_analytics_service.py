from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.ai.responses import AnalyticsResponse
from app.services.analytics_service import AnalyticsService


@pytest.fixture
def mock_uow():
    uow = MagicMock()

    mock_apps = [MagicMock(status="applied"), MagicMock(status="screening"), MagicMock(status="rejected")]
    mock_interviews = [MagicMock(), MagicMock()]
    mock_evaluations = [
        MagicMock(ats_score=85),
        MagicMock(ats_score=90),
        MagicMock(ats_score=78),
    ]
    mock_matches = [
        MagicMock(score=80),
        MagicMock(score=75),
    ]

    uow.applications.list_by_user = AsyncMock(return_value=mock_apps)
    uow.interviews.list_by_user = AsyncMock(return_value=mock_interviews)
    uow.ats_evaluations.list_by_user = AsyncMock(return_value=mock_evaluations)
    uow.job_matches.list_by_user = AsyncMock(return_value=mock_matches)

    return uow


class TestAnalyticsService:
    @pytest.mark.asyncio
    async def test_generate_analytics_success(self, mock_uow):
        agent_result = {
            "success": True,
            "data": {
                "summary": "Job search is progressing well",
                "key_insights": [
                    {"insight": "ATS scores improving", "impact": "high", "confidence": 0.85}
                ],
                "recommendations": [
                    {"action": "Apply to more jobs", "priority": "high", "expected_impact": "More interviews"}
                ],
                "areas_of_improvement": ["Interview skills", "Resume keywords"],
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 600,
            "tokens_input": 300,
            "tokens_output": 150,
            "finish_reason": "stop",
        }

        service = AnalyticsService(mock_uow)

        with patch(
            "app.services.analytics_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.generate_analytics(
                user_id="user-1",
                period="overall",
            )

        assert result.success is True
        assert isinstance(result.data, AnalyticsResponse)
        assert "progressing well" in result.data.summary
        assert len(result.data.key_insights) == 1
        assert len(result.data.recommendations) == 1
        assert len(result.data.areas_of_improvement) == 2
        assert result.data.execution.latency_ms == 600

    @pytest.mark.asyncio
    async def test_generate_analytics_without_data(self, mock_uow):
        mock_uow.applications.list_by_user = AsyncMock(return_value=[])
        mock_uow.interviews.list_by_user = AsyncMock(return_value=[])
        mock_uow.ats_evaluations.list_by_user = AsyncMock(return_value=[])
        mock_uow.job_matches.list_by_user = AsyncMock(return_value=[])

        agent_result = {
            "success": True,
            "data": {
                "summary": "No data available",
                "key_insights": [],
                "recommendations": [{"action": "Upload resume", "priority": "high", "expected_impact": "Get started"}],
                "areas_of_improvement": [],
            },
            "model": "test-model",
            "provider": "test",
            "latency_ms": 200,
            "tokens_input": 50,
            "tokens_output": 25,
            "finish_reason": "stop",
        }

        service = AnalyticsService(mock_uow)

        with patch(
            "app.services.analytics_service.track_agent_execution",
            new=AsyncMock(return_value=agent_result),
        ):
            result = await service.generate_analytics(
                user_id="user-1",
                period="overall",
            )

        assert result.success is True
        assert result.data.summary == "No data available"

    @pytest.mark.asyncio
    async def test_build_metrics_on_empty_data(self, mock_uow):
        mock_uow.applications.list_by_user = AsyncMock(return_value=[])
        service = AnalyticsService(mock_uow)
        metrics = await service._build_application_metrics("user-1", "overall")
        assert "Total: 0" in metrics
