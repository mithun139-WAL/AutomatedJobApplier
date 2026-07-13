from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.core.response import ProviderResponse, TokenUsage
from app.ai.core.types import AIRequest, TaskType
from app.ai.executors.pipeline import AIExecutionPipeline
from app.ai.providers.factory import ProviderFactory
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService


@pytest.fixture
def clean_factory():
    ProviderFactory.clear()
    yield
    ProviderFactory.clear()


@pytest.fixture
def mock_services():
    """Create mock services that do minimal work."""
    agent_svc = MagicMock(spec=AgentService)

    mock_run = MagicMock()
    mock_run.id = "00000000-0000-0000-0000-000000000001"

    agent_svc.create_run = AsyncMock(return_value=MagicMock(success=True, data=mock_run, error=None))
    agent_svc.start_run = AsyncMock()
    agent_svc.complete_run = AsyncMock()
    agent_svc.fail_run = AsyncMock()

    llm_svc = MagicMock(spec=LLMService)
    llm_svc.record_response = AsyncMock()

    return agent_svc, llm_svc


class TestFallbackSystem:
    @pytest.mark.asyncio
    async def test_primary_provider_succeeds(self, clean_factory, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        ProviderFactory.get_groq()
        success_response = ProviderResponse(
            content="success",
            model="test-model",
            provider="groq",
            latency_ms=10,
            token_usage=TokenUsage(input_tokens=5, output_tokens=5, total_tokens=10),
            finish_reason="stop",
        )

        with patch.object(
            pipeline,
            "_resolve_provider",
            return_value=ProviderFactory.get_groq(),
        ):
            with patch.object(
                pipeline,
                "_call_provider",
                new=AsyncMock(return_value=success_response),
            ):
                request = AIRequest(
                    task_type=TaskType.ANALYTICS,
                    user_prompt="test",
                )
                result, provider_name = await pipeline._execute_with_fallback(
                    "analytics_agent", request, None
                )

        assert result.content == "success"
        assert provider_name == "groq"

    @pytest.mark.asyncio
    async def test_primary_fails_fallback_succeeds(self, clean_factory, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        ProviderFactory.get_groq()
        ProviderFactory.get_nim()
        ProviderFactory.get_ollama()

        error_response = ProviderResponse(
            content="error",
            model="test",
            provider="groq",
            latency_ms=5,
            token_usage=TokenUsage(),
            finish_reason="error",
        )

        success_response = ProviderResponse(
            content="fallback success",
            model="nim-model",
            provider="nvidia_nim",
            latency_ms=20,
            token_usage=TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15),
            finish_reason="stop",
        )

        call_counts = {"calls": 0}

        async def mock_call(provider, request, schema):
            call_counts["calls"] += 1
            if provider.provider_name == "groq":
                return error_response
            if provider.provider_name == "nvidia_nim":
                return success_response
            return error_response

        with patch.object(
            pipeline,
            "_resolve_provider",
            return_value=ProviderFactory.get_groq(),
        ):
            with patch.object(pipeline, "_call_provider", mock_call):
                request = AIRequest(
                    task_type=TaskType.ANALYTICS,
                    user_prompt="test",
                )
                result, provider_name = await pipeline._execute_with_fallback(
                    "analytics_agent", request, None
                )

        assert result.content == "fallback success"
        assert provider_name == "nvidia_nim"
        assert call_counts["calls"] == 2

    @pytest.mark.asyncio
    async def test_all_providers_fail(self, clean_factory, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        ProviderFactory.get_groq()
        ProviderFactory.get_nim()
        ProviderFactory.get_ollama()

        error_response = ProviderResponse(
            content="error",
            model="test",
            provider="groq",
            latency_ms=5,
            token_usage=TokenUsage(),
            finish_reason="error",
        )

        with patch.object(
            pipeline,
            "_resolve_provider",
            return_value=ProviderFactory.get_groq(),
        ):
            with patch.object(
                pipeline,
                "_call_provider",
                new=AsyncMock(return_value=error_response),
            ):
                request = AIRequest(
                    task_type=TaskType.ANALYTICS,
                    user_prompt="test",
                )
                result, provider_name = await pipeline._execute_with_fallback(
                    "analytics_agent", request, None
                )

        assert result.finish_reason == "error"
        assert provider_name == "none"

    @pytest.mark.asyncio
    async def test_provider_raises_exception(self, clean_factory, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        ProviderFactory.get_groq()
        ProviderFactory.get_nim()

        success_response = ProviderResponse(
            content="nim works",
            model="nim-model",
            provider="nvidia_nim",
            latency_ms=15,
            token_usage=TokenUsage(input_tokens=5, output_tokens=3, total_tokens=8),
            finish_reason="stop",
        )

        call_counts = {"calls": 0}

        async def mock_call(provider, request, schema):
            call_counts["calls"] += 1
            if provider.provider_name == "groq":
                raise Exception("groq is down")
            if provider.provider_name == "nvidia_nim":
                return success_response
            return success_response

        with patch.object(
            pipeline,
            "_resolve_provider",
            return_value=ProviderFactory.get_groq(),
        ):
            with patch.object(pipeline, "_call_provider", mock_call):
                request = AIRequest(
                    task_type=TaskType.ANALYTICS,
                    user_prompt="test",
                )
                result, provider_name = await pipeline._execute_with_fallback(
                    "analytics_agent", request, None
                )

        assert result.content == "nim works"
        assert provider_name == "nvidia_nim"
        assert call_counts["calls"] == 2
