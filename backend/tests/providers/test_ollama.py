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
from app.ai.providers.ollama import OllamaProvider


@pytest.fixture
def ollama_provider() -> OllamaProvider:
    return OllamaProvider(base_url="http://ollama.test:11434")


@pytest.fixture
def sample_request() -> AIRequest:
    return AIRequest(
        task_type=TaskType.RESUME_TAILORING,
        system_prompt="You are a resume expert.",
        user_prompt="Tailor this resume for a software engineer role.",
        temperature=0.7,
        max_tokens=500,
    )


class TestOllamaGenerate:
    @pytest.mark.asyncio
    async def test_generate_success(self, ollama_provider, sample_request):
        mock_data = {
            "response": "Here is the tailored resume content.",
            "prompt_eval_count": 50,
            "eval_count": 30,
            "done_reason": "stop",
        }

        with patch("httpx.AsyncClient.post", new=AsyncMock()) as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_data
            mock_post.return_value = mock_resp

            result = await ollama_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == "Here is the tailored resume content."
        assert result.provider == "ollama"
        assert result.token_usage.input_tokens == 50
        assert result.token_usage.output_tokens == 30
        assert result.token_usage.total_tokens == 80
        assert result.finish_reason == "stop"
        assert result.latency_ms >= 0

    @pytest.mark.asyncio
    async def test_generate_timeout(self, ollama_provider, sample_request):
        import httpx

        with patch(
            "httpx.AsyncClient.post",
            new=AsyncMock(side_effect=httpx.TimeoutException("timed out")),
        ):
            result = await ollama_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"

    @pytest.mark.asyncio
    async def test_generate_http_error(self, ollama_provider, sample_request):
        import httpx

        with patch(
            "httpx.AsyncClient.post",
            new=AsyncMock(
                side_effect=httpx.HTTPStatusError(
                    "error",
                    request=MagicMock(),
                    response=MagicMock(status_code=500),
                )
            ),
        ):
            result = await ollama_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"

    @pytest.mark.asyncio
    async def test_generate_exception(self, ollama_provider, sample_request):
        with patch(
            "httpx.AsyncClient.post",
            new=AsyncMock(side_effect=Exception("unexpected error")),
        ):
            result = await ollama_provider.generate(sample_request)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"


class TestOllamaGenerateStructured:
    @pytest.mark.asyncio
    async def test_structured_success(self, ollama_provider, sample_request):
        mock_data = {
            "response": '{"skills": ["Python", "FastAPI"], "score": 90}',
            "prompt_eval_count": 60,
            "eval_count": 10,
            "done_reason": "stop",
        }

        with patch.object(ollama_provider, "generate", new=AsyncMock()) as mock_gen:
            mock_gen.return_value = ProviderResponse(
                content='{"skills": ["Python", "FastAPI"], "score": 90}',
                model="llama3.1:8b",
                provider="ollama",
                latency_ms=100,
                token_usage=TokenUsage(input_tokens=60, output_tokens=10, total_tokens=70),
                raw_response=mock_data,
                finish_reason="stop",
            )

            schema = {
                "type": "object",
                "properties": {
                    "skills": {"type": "array", "items": {"type": "string"}},
                    "score": {"type": "number"},
                },
            }
            result = await ollama_provider.generate_structured(sample_request, schema)

        assert isinstance(result, ProviderResponse)
        assert result.provider == "ollama"
        assert result.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_structured_invalid_json(self, ollama_provider, sample_request):
        with patch.object(ollama_provider, "generate", new=AsyncMock()) as mock_gen:
            mock_gen.return_value = ProviderResponse(
                content="not json at all",
                model="llama3.1:8b",
                provider="ollama",
                latency_ms=50,
                token_usage=TokenUsage(),
                raw_response={"response": "not json at all"},
                finish_reason="stop",
            )

            schema = {
                "type": "object",
                "properties": {"key": {"type": "string"}},
            }
            result = await ollama_provider.generate_structured(sample_request, schema)

        assert isinstance(result, ProviderResponse)
        assert result.content == ""
        assert result.finish_reason == "error"


class TestOllamaEmbed:
    @pytest.mark.asyncio
    async def test_embed_single_text(self, ollama_provider):
        mock_data = {"embedding": [0.5, 0.6, 0.7]}

        with patch("httpx.AsyncClient.post", new=AsyncMock()) as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_data
            mock_post.return_value = mock_resp

            results = await ollama_provider.embed("hello")

        assert len(results) == 1
        assert isinstance(results[0], EmbeddingResponse)
        assert results[0].vector == [0.5, 0.6, 0.7]
        assert results[0].dimensions == 3
        assert results[0].provider == "ollama"

    @pytest.mark.asyncio
    async def test_embed_multiple_texts(self, ollama_provider):
        mock_data = {"embedding": [0.1, 0.2]}

        with patch("httpx.AsyncClient.post", new=AsyncMock()) as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_data
            mock_post.return_value = mock_resp

            results = await ollama_provider.embed(["a", "b", "c"])

        assert len(results) == 3
        for r in results:
            assert isinstance(r, EmbeddingResponse)
            assert r.provider == "ollama"


class TestOllamaHealth:
    @pytest.mark.asyncio
    async def test_health_success(self, ollama_provider):
        mock_data = {
            "models": [
                {
                    "name": "llama3.1:8b",
                    "details": {"format": "gguf"},
                }
            ]
        }
        with patch("httpx.AsyncClient.get", new=AsyncMock()) as mock_get:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_data
            mock_get.return_value = mock_resp

            result = await ollama_provider.health()

        assert isinstance(result, HealthStatus)
        assert result.healthy is True
        assert result.provider == "ollama"
        assert result.model == "llama3.1:8b"

    @pytest.mark.asyncio
    async def test_health_failure(self, ollama_provider):
        with patch(
            "httpx.AsyncClient.get",
            new=AsyncMock(side_effect=Exception("connection refused")),
        ):
            result = await ollama_provider.health()

        assert isinstance(result, HealthStatus)
        assert result.healthy is False
        assert result.provider == "ollama"


class TestOllamaDefaults:
    def test_provider_name(self, ollama_provider):
        assert ollama_provider.provider_name == "ollama"

    def test_default_model(self, ollama_provider):
        from app.config import settings

        assert ollama_provider.default_model == settings.OLLAMA_DEFAULT_MODEL
