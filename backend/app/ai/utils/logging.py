from __future__ import annotations

import logging
import time
import uuid
from functools import wraps
from typing import Any, Callable

logger = logging.getLogger("app.ai.providers")


def log_provider_call(func: Callable) -> Callable:
    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        request_id = str(uuid.uuid4())[:8]
        start = time.monotonic()
        provider_name = "unknown"

        if args:
            self_ref = args[0]
            provider_name = getattr(self_ref, "provider_name", "unknown")

        logger.info(
            "provider_call_start",
            extra={
                "request_id": request_id,
                "provider": provider_name,
                "method": func.__name__,
            },
        )

        try:
            result = await func(*args, **kwargs)
            elapsed = int((time.monotonic() - start) * 1000)
            logger.info(
                "provider_call_success",
                extra={
                    "request_id": request_id,
                    "provider": provider_name,
                    "method": func.__name__,
                    "latency_ms": elapsed,
                    "model": getattr(result, "model", ""),
                    "token_usage": str(getattr(result, "token_usage", "")),
                },
            )
            return result
        except Exception as e:
            elapsed = int((time.monotonic() - start) * 1000)
            logger.error(
                "provider_call_error",
                extra={
                    "request_id": request_id,
                    "provider": provider_name,
                    "method": func.__name__,
                    "latency_ms": elapsed,
                    "error": str(e),
                    "error_type": type(e).__name__,
                },
            )
            raise

    return wrapper


def build_provider_metadata(
    provider: str,
    model: str,
    latency_ms: int,
    token_usage: dict[str, int] | None = None,
    error: str | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "provider": provider,
        "model": model,
        "latency_ms": latency_ms,
    }
    if token_usage:
        metadata["token_usage"] = token_usage
    if error:
        metadata["error"] = error
    if request_id:
        metadata["request_id"] = request_id
    return metadata


def create_provider_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"app.ai.providers.{name}")
