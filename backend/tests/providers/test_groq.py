from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.core.response import HealthStatus, ProviderResponse, TokenUsage
from app.ai.core.types import AIRequest, TaskType
from app.ai.providers.groq import GroqProvider


@pytest.fixture
def groq_provider() -> GroqProvider:
    return GroqProvider(api_key="test-key", base_url="https://groq.test")


@pytest.fixture
def sample_request() -> AIRequest:
    return AIRequest(
        task_type=TaskType.ANALYTICS,
        system_prompt="You are a helpful assistant.",
        user_prompt="Tell me about AI.",
        temperature=0.7,
        max_tokens=100,
    )


class TestGroqGenerate:
    @pytest.mark.asyncio
    async def test_generate_success(self, groq_provider, sample_request):
        mock_choice = MagicMock()
        mock_choice.message.content = "AI is transforming the world."
        mock_choice.finish_reason = "stop"

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 20
        mock_usage.completion_tokens = 10
        mock_usage.total_tokens = 30

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model_dump.return_value = {"id": "test"}

        with patch.object(groq_provider._client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            result = await groq_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == "AI is transforming the world."
        assert result.provider == "groq"
        assert result.token_usage.input_tokens == 20
        assert result.token_usage.output_tokens == 10
        assert result.token_usage.total_tokens == 30
        assert result.finish_reason == "stop"
        assert result.latency_ms >= 0

    @pytest.mark.asyncio
    async def test_generate_rate_limit(self, groq_provider, sample_request):
        from openai import RateLimitError

        with patch.object(
            groq_provider._client.chat.completions,
            "create",
            new=AsyncMock(side_effect=RateLimitError("rate limited", response=MagicMock(), body=None)),
        ):
            result = await groq_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"

    @pytest.mark.asyncio
    async def test_generate_api_error(self, groq_provider, sample_request):
        from openai import APIError

        with patch.object(
            groq_provider._client.chat.completions,
            "create",
            new=AsyncMock(
                side_effect=APIError("bad request", request=MagicMock(), body=None)
            ),
        ):
            result = await groq_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"

    @pytest.mark.asyncio
    async def test_generate_timeout(self, groq_provider, sample_request):
        import httpx

        with patch.object(
            groq_provider._client.chat.completions,
            "create",
            new=AsyncMock(side_effect=httpx.TimeoutException("timed out")),
        ):
            result = await groq_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"


class TestGroqGenerateStructured:
    @pytest.mark.asyncio
    async def test_structured_success(self, groq_provider, sample_request):
        mock_choice = MagicMock()
        mock_choice.message.content = '{"answer": 42}'
        mock_choice.finish_reason = "stop"

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 30
        mock_usage.completion_tokens = 5
        mock_usage.total_tokens = 35

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model_dump.return_value = {"id": "test"}

        schema = {
            "type": "object",
            "properties": {"answer": {"type": "number"}},
        }

        with patch.object(groq_provider._client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            result = await groq_provider.generate_structured(sample_request, schema)

        assert isinstance(result, ProviderResponse)
        assert result.content
        assert result.provider == "groq"
        assert result.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_structured_failure(self, groq_provider, sample_request):
        schema = {"type": "object", "properties": {}}

        with patch.object(
            groq_provider._client.chat.completions,
            "create",
            new=AsyncMock(side_effect=Exception("connection failed")),
        ):
            result = await groq_provider.generate_structured(sample_request, schema)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"


class TestGroqHealth:
    @pytest.mark.asyncio
    async def test_health_success(self, groq_provider):
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_resp)):
            result = await groq_provider.health()

        assert isinstance(result, HealthStatus)
        assert result.healthy is True
        assert result.provider == "groq"

    @pytest.mark.asyncio
    async def test_health_failure(self, groq_provider):
        with patch(
            "httpx.AsyncClient.get",
            new=AsyncMock(side_effect=Exception("connection refused")),
        ):
            result = await groq_provider.health()

        assert isinstance(result, HealthStatus)
        assert result.healthy is False
        assert result.provider == "groq"


class TestGroqDefaults:
    def test_provider_name(self, groq_provider):
        assert groq_provider.provider_name == "groq"

    def test_default_model(self, groq_provider):
        from app.config import settings

        assert groq_provider.default_model == settings.GROQ_DEFAULT_MODEL
