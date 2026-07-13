from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.core.response import ProviderResponse, TokenUsage
from app.ai.core.types import AIRequest, TaskType
from app.ai.executors.pipeline import AIExecutionPipeline
from app.ai.providers.groq import GroqProvider
from app.ai.providers.ollama import OllamaProvider
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService


SAMPLE_SCHEMA = {
    "type": "object",
    "required": ["name", "age"],
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "number"},
    },
}


@pytest.fixture
def mock_services():
    agent_svc = MagicMock(spec=AgentService)
    mock_run = MagicMock()
    mock_run.id = "00000000-0000-0000-0000-000000000001"
    agent_svc.create_run = AsyncMock(
        return_value=MagicMock(success=True, data=mock_run, error=None)
    )
    agent_svc.start_run = AsyncMock()
    agent_svc.complete_run = AsyncMock()
    agent_svc.fail_run = AsyncMock()

    llm_svc = MagicMock(spec=LLMService)
    llm_svc.record_response = AsyncMock()

    return agent_svc, llm_svc


class TestStructuredOutputs:
    @pytest.mark.asyncio
    async def test_structured_output_valid(self, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        valid_json = '{"name": "Alice", "age": 30}'
        provider_response = ProviderResponse(
            content=valid_json,
            model="groq-model",
            provider="groq",
            latency_ms=50,
            token_usage=TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15),
            raw_response={"id": "test"},
            finish_reason="stop",
        )

        with patch.object(
            pipeline,
            "_execute_with_fallback",
            new=AsyncMock(return_value=(provider_response, "groq")),
        ):
            with patch.object(
                pipeline._agent_svc, "create_run", new=AsyncMock(
                    return_value=MagicMock(success=True, data=MagicMock(
                        id="00000000-0000-0000-0000-000000000001"
                    ))
                )
            ):
                result = await pipeline.execute(
                    task_type=TaskType.ANALYTICS,
                    user_id="00000000-0000-0000-0000-000000000001",
                    agent_name="test_agent",
                    prompt_template={"system": "test", "template": "hello"},
                    variables={},
                    response_schema=SAMPLE_SCHEMA,
                )

        assert result.success is True
        assert result.data is not None
        assert result.data["name"] == "Alice"
        assert result.data["age"] == 30

    @pytest.mark.asyncio
    async def test_structured_output_invalid_json(self, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        provider_response = ProviderResponse(
            content="not valid json",
            model="groq-model",
            provider="groq",
            latency_ms=50,
            token_usage=TokenUsage(),
            raw_response={"id": "test"},
            finish_reason="stop",
        )

        with patch.object(
            pipeline,
            "_execute_with_fallback",
            new=AsyncMock(return_value=(provider_response, "groq")),
        ):
            with patch.object(
                pipeline._agent_svc, "create_run", new=AsyncMock(
                    return_value=MagicMock(success=True, data=MagicMock(
                        id="00000000-0000-0000-0000-000000000001"
                    ))
                )
            ):
                result = await pipeline.execute(
                    task_type=TaskType.ANALYTICS,
                    user_id="00000000-0000-0000-0000-000000000001",
                    agent_name="test_agent",
                    prompt_template={"system": "test", "template": "hello"},
                    variables={},
                    response_schema=SAMPLE_SCHEMA,
                )

        assert result.success is False
        assert result.data is None

    @pytest.mark.asyncio
    async def test_structured_output_schema_mismatch(self, mock_services):
        agent_svc, llm_svc = mock_services
        pipeline = AIExecutionPipeline(agent_svc, llm_svc)

        invalid_schema_data = '{"name": "Alice"}'
        provider_response = ProviderResponse(
            content=invalid_schema_data,
            model="groq-model",
            provider="groq",
            latency_ms=50,
            token_usage=TokenUsage(input_tokens=10, output_tokens=3, total_tokens=13),
            raw_response={"id": "test"},
            finish_reason="stop",
        )

        with patch.object(
            pipeline,
            "_execute_with_fallback",
            new=AsyncMock(return_value=(provider_response, "groq")),
        ):
            with patch.object(
                pipeline._agent_svc, "create_run", new=AsyncMock(
                    return_value=MagicMock(success=True, data=MagicMock(
                        id="00000000-0000-0000-0000-000000000001"
                    ))
                )
            ):
                result = await pipeline.execute(
                    task_type=TaskType.ANALYTICS,
                    user_id="00000000-0000-0000-0000-000000000001",
                    agent_name="test_agent",
                    prompt_template={"system": "test", "template": "hello"},
                    variables={},
                    response_schema=SAMPLE_SCHEMA,
                )

        assert result.success is False
        assert "Schema validation failed" in (result.error or "")

    @pytest.mark.asyncio
    async def test_groq_structured_json_mode(self):
        provider = GroqProvider(api_key="test-key", base_url="https://groq.test")
        request = AIRequest(
            task_type=TaskType.ANALYTICS,
            system_prompt="You are a helper.",
            user_prompt="Extract data.",
        )

        mock_choice = MagicMock()
        mock_choice.message.content = '{"result": "ok"}'
        mock_choice.finish_reason = "stop"

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 5
        mock_usage.completion_tokens = 3
        mock_usage.total_tokens = 8

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_response.model_dump.return_value = {"id": "test"}

        schema = {"type": "object", "properties": {"result": {"type": "string"}}}

        with patch.object(
            provider._client.chat.completions,
            "create",
            new=AsyncMock(return_value=mock_response),
        ):
            result = await provider.generate_structured(request, schema)

        assert result.content
        assert result.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_ollama_structured_json_extraction(self):
        provider = OllamaProvider(base_url="http://ollama.test:11434")

        request = AIRequest(
            task_type=TaskType.ANALYTICS,
            user_prompt="Generate user data.",
        )

        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
        }

        mock_data = {
            "response": '{"name": "Bob"}',
            "prompt_eval_count": 10,
            "eval_count": 5,
            "done_reason": "stop",
        }

        with patch("httpx.AsyncClient.post", new=AsyncMock()) as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_data
            mock_post.return_value = mock_resp

            result = await provider.generate_structured(request, schema)

        assert result.content
        assert result.provider == "ollama"
        assert result.finish_reason == "stop"
