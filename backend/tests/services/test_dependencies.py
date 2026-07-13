from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.services.ai.dependencies import safe_service_call, service_error_to_http
from app.services.ai.errors import (
    AIProviderError,
    AgentExecutionError,
    EmbeddingError,
    PersistenceError,
    ServiceValidationError,
)


class TestServiceErrorToHttp:
    def test_ai_provider_error(self):
        exc = AIProviderError("groq", "Rate limited")
        response = service_error_to_http(exc)
        assert response.status_code == 502
        assert "groq" in response.detail

    def test_agent_execution_error(self):
        exc = AgentExecutionError("ats_evaluator", "Agent crashed")
        response = service_error_to_http(exc)
        assert response.status_code == 500
        assert "ats_evaluator" in response.detail

    def test_persistence_error(self):
        exc = PersistenceError("ResumeVersion", "DB write failed")
        response = service_error_to_http(exc)
        assert response.status_code == 500

    def test_embedding_error(self):
        exc = EmbeddingError("openai", "API failure")
        response = service_error_to_http(exc)
        assert response.status_code == 502

    def test_service_validation_error(self):
        exc = ServiceValidationError("resume_id", "Invalid UUID")
        response = service_error_to_http(exc)
        assert response.status_code == 400

    def test_unknown_error_defaults_to_500(self):
        exc = RuntimeError("Something went wrong")
        response = service_error_to_http(exc)
        assert response.status_code == 500


class TestSafeServiceCall:
    @pytest.mark.asyncio
    async def test_successful_call(self):
        async def success_func():
            return "ok"

        wrapped = safe_service_call(success_func)
        result = await wrapped()
        assert result == "ok"

    @pytest.mark.asyncio
    async def test_ai_provider_error(self):
        async def failing_func():
            raise AIProviderError("groq", "Rate limited")

        wrapped = safe_service_call(failing_func)
        with pytest.raises(HTTPException) as exc:
            await wrapped()
        assert exc.value.status_code == 502

    @pytest.mark.asyncio
    async def test_agent_execution_error(self):
        async def failing_func():
            raise AgentExecutionError("test_agent", "crashed")

        wrapped = safe_service_call(failing_func)
        with pytest.raises(HTTPException) as exc:
            await wrapped()
        assert exc.value.status_code == 500

    @pytest.mark.asyncio
    async def test_runtime_error_not_caught(self):
        async def failing_func():
            raise RuntimeError("unexpected")

        wrapped = safe_service_call(failing_func)
        with pytest.raises(RuntimeError):
            await wrapped()
