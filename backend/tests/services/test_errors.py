from __future__ import annotations

import pytest

from app.services.ai.errors import (
    AIProviderError,
    AgentExecutionError,
    EmbeddingError,
    ERROR_STATUS_MAP,
    PersistenceError,
    ServiceValidationError,
)


class TestAIProviderError:
    def test_error_message(self):
        err = AIProviderError(provider="groq", message="Rate limited")
        assert err.provider == "groq"
        assert "[groq] Rate limited" in str(err)

    def test_status_code(self):
        err = AIProviderError("groq", "timeout")
        assert ERROR_STATUS_MAP[type(err)] == 502


class TestAgentExecutionError:
    def test_error_message(self):
        err = AgentExecutionError(agent_name="ats_evaluator", message="Agent crashed")
        assert err.agent_name == "ats_evaluator"
        assert "[ats_evaluator] Agent crashed" in str(err)

    def test_status_code(self):
        err = AgentExecutionError("test_agent", "fail")
        assert ERROR_STATUS_MAP[type(err)] == 500


class TestPersistenceError:
    def test_error_message(self):
        err = PersistenceError(entity="ResumeVersion", message="DB write failed")
        assert err.entity == "ResumeVersion"
        assert "[ResumeVersion] DB write failed" in str(err)

    def test_status_code(self):
        err = PersistenceError("Job", "fail")
        assert ERROR_STATUS_MAP[type(err)] == 500


class TestEmbeddingError:
    def test_error_message(self):
        err = EmbeddingError(provider="openai", message="Embedding API failure")
        assert err.provider == "openai"
        assert "[openai] Embedding API failure" in str(err)

    def test_status_code(self):
        err = EmbeddingError("openai", "fail")
        assert ERROR_STATUS_MAP[type(err)] == 502


class TestServiceValidationError:
    def test_error_message(self):
        err = ServiceValidationError(field="resume_id", message="Invalid UUID")
        assert err.field == "resume_id"
        assert "[resume_id] Invalid UUID" in str(err)

    def test_status_code(self):
        err = ServiceValidationError("field", "invalid")
        assert ERROR_STATUS_MAP[type(err)] == 400


class TestErrorStatusMap:
    def test_all_error_types_mapped(self):
        error_types = {AIProviderError, AgentExecutionError, PersistenceError, EmbeddingError, ServiceValidationError}
        mapped_types = set(ERROR_STATUS_MAP.keys())
        assert error_types == mapped_types, f"Missing mappings: {error_types - mapped_types}"

    def test_unknown_error_defaults_to_500(self):
        class UnknownError(Exception):
            pass

        unknown = UnknownError()
        from app.services.ai.dependencies import service_error_to_http

        response = service_error_to_http(unknown)
        assert response.status_code == 500
