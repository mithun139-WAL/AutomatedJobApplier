from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.core.health import (
    FullHealthReport,
    ProviderHealthReport,
    ProviderHealthService,
)


@pytest.fixture
def health_service() -> ProviderHealthService:
    return ProviderHealthService()


class TestProviderHealthService:
    @pytest.mark.asyncio
    async def test_check_provider_success(self, health_service):
        from app.ai.providers.factory import ProviderFactory
        ProviderFactory.clear()

        mock_provider = MagicMock()
        mock_provider.provider_name = "groq"
        mock_provider.health = AsyncMock(
            return_value=MagicMock(
                healthy=True,
                latency_ms=42,
                error=None,
                model="llama-3.1-70b-versatile",
                version=None,
            )
        )

        with patch.object(ProviderFactory, "get", return_value=mock_provider):
            report = await health_service.check_provider("groq")

        assert isinstance(report, ProviderHealthReport)
        assert report.healthy is True
        assert report.provider == "groq"
        assert report.latency_ms == 42

    @pytest.mark.asyncio
    async def test_check_provider_unhealthy(self, health_service):
        from app.ai.providers.factory import ProviderFactory
        ProviderFactory.clear()

        mock_provider = MagicMock()
        mock_provider.provider_name = "groq"
        mock_provider.health = AsyncMock(
            return_value=MagicMock(
                healthy=False,
                latency_ms=100,
                error="timeout",
                model=None,
                version=None,
            )
        )

        with patch.object(ProviderFactory, "get", return_value=mock_provider):
            report = await health_service.check_provider("groq")

        assert isinstance(report, ProviderHealthReport)
        assert report.healthy is False
        assert report.error == "timeout"

    @pytest.mark.asyncio
    async def test_check_provider_not_configured(self, health_service):
        from app.ai.providers.factory import ProviderFactory
        ProviderFactory.clear()

        with patch.object(ProviderFactory, "get", side_effect=ValueError("unknown")):
            report = await health_service.check_provider("nonexistent")

        assert isinstance(report, ProviderHealthReport)
        assert report.healthy is False

    @pytest.mark.asyncio
    async def test_check_all_providers(self, health_service):
        from app.ai.providers.factory import ProviderFactory
        ProviderFactory.clear()

        mock_healthy = MagicMock()
        mock_healthy.provider_name = "healthy"
        mock_healthy.health = AsyncMock(
            return_value=MagicMock(healthy=True, latency_ms=10, error=None)
        )

        with patch.object(ProviderFactory, "get", return_value=mock_healthy):
            report = await health_service.check_all()

        assert isinstance(report, FullHealthReport)
        assert len(report.reports) == 3

    @pytest.mark.asyncio
    async def test_check_all_mixed_status(self, health_service):
        from app.ai.providers.factory import ProviderFactory
        ProviderFactory.clear()

        call_count = [0]

        class MockProvider:
            @property
            def provider_name(self):
                names = ["groq", "nvidia_nim", "ollama"]
                return names[call_count[0] % 3]

            async def health(self):
                idx = call_count[0]
                call_count[0] += 1
                if idx == 0:
                    return MagicMock(healthy=True, latency_ms=10, error=None)
                return MagicMock(healthy=False, latency_ms=50, error="down")

        with patch.object(ProviderFactory, "get", return_value=MockProvider()):
            report = await health_service.check_all()

        assert isinstance(report, FullHealthReport)
        assert report.overall is False
        assert len(report.reports) == 3

    @pytest.mark.asyncio
    async def test_check_markdown_output(self, health_service):
        from app.ai.providers.factory import ProviderFactory
        ProviderFactory.clear()

        mock_provider = MagicMock()
        mock_provider.provider_name = "groq"
        mock_provider.health = AsyncMock(
            return_value=MagicMock(healthy=True, latency_ms=10, error=None)
        )

        with patch.object(ProviderFactory, "get", return_value=mock_provider):
            markdown = await health_service.check_markdown()

        assert "# Provider Health Report" in markdown
        assert "Overall Status" in markdown
        assert "groq" in markdown
