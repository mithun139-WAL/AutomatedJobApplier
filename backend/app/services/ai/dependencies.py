from __future__ import annotations

from fastapi import HTTPException
from starlette import status

from app.services.ai.errors import (
    AIProviderError,
    AgentExecutionError,
    EmbeddingError,
    ERROR_STATUS_MAP,
    PersistenceError,
    ServiceValidationError,
)


def service_error_to_http(e: Exception) -> HTTPException:
    status_code = ERROR_STATUS_MAP.get(type(e), status.HTTP_500_INTERNAL_SERVER_ERROR)
    return HTTPException(status_code=status_code, detail=str(e))


def safe_service_call(func):
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except (
            AIProviderError,
            AgentExecutionError,
            PersistenceError,
            EmbeddingError,
            ServiceValidationError,
        ) as e:
            raise service_error_to_http(e)
    return wrapper
