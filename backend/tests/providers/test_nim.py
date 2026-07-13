from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.core.response import (
    EmbeddingResponse,
    HealthStatus,
    ProviderResponse,
    TokenUsage,
)
from app.ai.core.types import AIRequest, TaskType
from app.ai.providers.nim import NvidiaNIMProvider


@pytest.fixture
def nim_provider() -> NvidiaNIMProvider:
    return NvidiaNIMProvider(api_key="test-key", base_url="https://nim.test")


@pytest.fixture
def sample_request() -> AIRequest:
    return AIRequest(
        task_type=TaskType.COMPANY_RESEARCH,
        system_prompt="You are a research assistant.",
        user_prompt="Research company Acme Corp.",
        temperature=0.5,
        max_tokens=200,
    )


class TestNIMGenerate:
    @pytest.mark.asyncio
    async def test_generate_success(self, nim_provider, sample_request):
        mock_choice = MagicMock()
        mock_choice.message.content = "Acme Corp is a technology company."
        mock_choice.finish_reason = "stop"

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 25
        mock_usage.completion_tokens = 15
        mock_usage.total_tokens = 40

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model_dump.return_value = {"id": "test"}

        with patch.object(nim_provider._client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            result = await nim_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == "Acme Corp is a technology company."
        assert result.provider == "nvidia_nim"
        assert result.token_usage.input_tokens == 25
        assert result.token_usage.output_tokens == 15
        assert result.token_usage.total_tokens == 40
        assert result.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_generate_rate_limit(self, nim_provider, sample_request):
        from openai import RateLimitError

        with patch.object(
            nim_provider._client.chat.completions,
            "create",
            new=AsyncMock(side_effect=RateLimitError("rate limited", response=MagicMock(), body=None)),
        ):
            result = await nim_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"

    @pytest.mark.asyncio
    async def test_generate_api_error(self, nim_provider, sample_request):
        from openai import APIError

        with patch.object(
            nim_provider._client.chat.completions,
            "create",
            new=AsyncMock(
                side_effect=APIError("bad request", request=MagicMock(), body=None)
            ),
        ):
            result = await nim_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"

    @pytest.mark.asyncio
    async def test_generate_timeout(self, nim_provider, sample_request):
        import httpx

        with patch.object(
            nim_provider._client.chat.completions,
            "create",
            new=AsyncMock(side_effect=httpx.TimeoutException("timed out")),
        ):
            result = await nim_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"


class TestNIMGenerateStructured:
    @pytest.mark.asyncio
    async def test_structured_success(self, nim_provider, sample_request):
        mock_choice = MagicMock()
        mock_choice.message.content = '{"company": "Acme Corp", "score": 85}'
        mock_choice.finish_reason = "stop"

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 30
        mock_usage.completion_tokens = 8
        mock_usage.total_tokens = 38

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model_dump.return_value = {"id": "test"}

        schema = {
            "type": "object",
            "properties": {
                "company": {"type": "string"},
                "score": {"type": "number"},
            },
        }

        with patch.object(nim_provider._client.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
            result = await nim_provider.generate_structured(sample_request, schema)

        assert isinstance(result, ProviderResponse)
        assert result.content
        assert result.provider == "nvidia_nim"
        assert result.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_structured_failure(self, nim_provider, sample_request):
        schema = {"type": "object", "properties": {}}

        with patch.object(
            nim_provider._client.chat.completions,
            "create",
            new=AsyncMock(side_effect=Exception("connection failed")),
        ):
            result = await nim_provider.generate_structured(sample_request, schema)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"


class TestNIMEmbed:
    @pytest.mark.asyncio
    async def test_embed_single_text(self, nim_provider):
        mock_data = {
            "data": [{"embedding": [0.1, 0.2, 0.3, 0.4]}],
        }
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_data

        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_resp)):
            results = await nim_provider.embed("hello world")

        assert len(results) == 1
        assert isinstance(results[0], EmbeddingResponse)
        assert results[0].vector == [0.1, 0.2, 0.3, 0.4]
        assert results[0].dimensions == 4
        assert results[0].provider == "nvidia_nim"

    @pytest.mark.asyncio
    async def test_embed_multiple_texts(self, nim_provider):
        mock_data = {
            "data": [{"embedding": [0.1, 0.2]}],
        }
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_data

        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_resp)):
            results = await nim_provider.embed(["text1", "text2"])

        assert len(results) == 2
        for r in results:
            assert isinstance(r, EmbeddingResponse)
            assert r.provider == "nvidia_nim"


class TestNIMHealth:
    @pytest.mark.asyncio
    async def test_health_success(self, nim_provider):
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_resp)):
            result = await nim_provider.health()

        assert isinstance(result, HealthStatus)
        assert result.healthy is True
        assert result.provider == "nvidia_nim"

    @pytest.mark.asyncio
    async def test_health_failure(self, nim_provider):
        with patch(
            "httpx.AsyncClient.get",
            new=AsyncMock(side_effect=Exception("connection refused")),
        ):
            result = await nim_provider.health()

        assert isinstance(result, HealthStatus)
        assert result.healthy is False
        assert result.provider == "nvidia_nim"


class TestNIMDefaults:
    def test_provider_name(self, nim_provider):
        assert nim_provider.provider_name == "nvidia_nim"

    def test_default_model(self, nim_provider):
        from app.config import settings

        assert nim_provider.default_model == settings.NVIDIA_NIM_DEFAULT_MODEL
