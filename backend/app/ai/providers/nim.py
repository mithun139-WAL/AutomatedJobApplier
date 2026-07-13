from __future__ import annotations

import time
from typing import Any

import httpx
from openai import APIError, AsyncOpenAI, RateLimitError

from app.ai.core.response import (
    EmbeddingResponse,
    HealthStatus,
    ProviderResponse,
    TokenUsage,
)
from app.ai.core.types import AIRequest
from app.ai.providers.base import BaseProvider
from app.ai.utils.logging import log_provider_call
from app.ai.utils.retry import retry_async
from app.config import settings


class NvidiaNIMProvider(BaseProvider):
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: int | None = None,
    ) -> None:
        self._api_key = api_key or settings.NVIDIA_NIM_API_KEY
        self._base_url = (base_url or settings.NVIDIA_NIM_BASE_URL).rstrip("/")
        self._timeout = timeout or settings.NVIDIA_NIM_TIMEOUT

        self._client = AsyncOpenAI(
            api_key=self._api_key,
            base_url=self._base_url,
            timeout=self._timeout,
            max_retries=2,
        )

    @property
    def provider_name(self) -> str:
        return "nvidia_nim"

    @property
    def default_model(self) -> str:
        return settings.NVIDIA_NIM_DEFAULT_MODEL

    def _build_messages(
        self, request: AIRequest
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.user_prompt})
        return messages

    def _build_provider_response(
        self,
        model: str,
        start: float,
        response: Any,
    ) -> ProviderResponse:
        latency = int((time.monotonic() - start) * 1000)
        choice = response.choices[0]
        usage = response.usage

        return ProviderResponse(
            content=choice.message.content or "",
            model=model,
            provider=self.provider_name,
            latency_ms=latency,
            token_usage=TokenUsage(
                input_tokens=usage.prompt_tokens if usage else 0,
                output_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
            ),
            raw_response=response.model_dump() if hasattr(response, "model_dump") else None,
            finish_reason=choice.finish_reason or "",
        )

    def _build_error_response(
        self,
        model: str,
        start: float,
        error: str,
    ) -> ProviderResponse:
        return ProviderResponse(
            content="",
            model=model,
            provider=self.provider_name,
            latency_ms=int((time.monotonic() - start) * 1000),
            token_usage=TokenUsage(),
            raw_response=None,
            finish_reason="error",
        )

    @log_provider_call
    async def generate(self, request: AIRequest) -> ProviderResponse:
        start = time.monotonic()
        model = request.model or self.default_model
        messages = self._build_messages(request)

        try:
            response = await retry_async(
                self._client.chat.completions.create,
                retries=2,
                base_delay=0.5,
                model=model,
                messages=messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens or 4096,
            )
        except RateLimitError:
            return self._build_error_response(
                model, start, "nvidia_nim_rate_limit_exceeded"
            )
        except APIError as e:
            return self._build_error_response(
                model, start, f"nvidia_nim_api_error: {e.message}"
            )
        except httpx.TimeoutException:
            return self._build_error_response(
                model, start, "nvidia_nim_request_timed_out"
            )
        except Exception as e:
            return self._build_error_response(
                model, start, f"nvidia_nim_request_failed: {type(e).__name__}"
            )

        return self._build_provider_response(model, start, response)

    @log_provider_call
    async def generate_structured(
        self, request: AIRequest, schema: dict[str, Any]
    ) -> ProviderResponse:
        start = time.monotonic()
        model = request.model or self.default_model
        messages = self._build_messages(request)

        system_msg = (
            "You must respond with valid JSON only. "
            "Do not include markdown code blocks or any text outside the JSON."
        )
        if request.system_prompt:
            messages[0]["content"] = f"{request.system_prompt}\n\n{system_msg}"
        else:
            messages.insert(0, {"role": "system", "content": system_msg})

        try:
            response = await retry_async(
                self._client.chat.completions.create,
                retries=2,
                base_delay=0.5,
                model=model,
                messages=messages,
                temperature=min(request.temperature, 0.3),
                max_tokens=request.max_tokens or 4096,
                response_format={"type": "json_object"},
            )
        except RateLimitError:
            return self._build_error_response(
                model, start, "nvidia_nim_rate_limit_exceeded"
            )
        except APIError as e:
            return self._build_error_response(
                model, start, f"nvidia_nim_api_error: {e.message}"
            )
        except httpx.TimeoutException:
            return self._build_error_response(
                model, start, "nvidia_nim_request_timed_out"
            )
        except Exception as e:
            return self._build_error_response(
                model, start, f"nvidia_nim_request_failed: {type(e).__name__}"
            )

        return self._build_provider_response(model, start, response)

    @log_provider_call
    async def embed(self, text: str | list[str]) -> list[EmbeddingResponse]:
        texts = [text] if isinstance(text, str) else text
        model = settings.NVIDIA_NIM_EMBED_MODEL
        results: list[EmbeddingResponse] = []

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                for t in texts:
                    payload = {
                        "input": t,
                        "model": model,
                        "encoding_format": "float",
                    }
                    resp = await retry_async(
                        lambda: client.post(
                            f"{self._base_url}/embeddings",
                            json=payload,
                            headers={
                                "Authorization": f"Bearer {self._api_key}",
                            },
                        ),
                        retries=2,
                        base_delay=0.5,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    vector = data.get("data", [{}])[0].get("embedding", [])
                    results.append(
                        EmbeddingResponse(
                            vector=vector,
                            dimensions=len(vector),
                            provider=self.provider_name,
                            model=model,
                        )
                    )
        except httpx.TimeoutException:
            pass
        except Exception:
            pass

        return results

    @log_provider_call
    async def health(self) -> HealthStatus:
        start = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{self._base_url}/models",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
                latency = int((time.monotonic() - start) * 1000)
                if resp.status_code == 200:
                    return HealthStatus(
                        healthy=True,
                        provider=self.provider_name,
                        latency_ms=latency,
                        model=self.default_model,
                    )
                return HealthStatus(
                    healthy=False,
                    provider=self.provider_name,
                    latency_ms=latency,
                    error=f"HTTP {resp.status_code}",
                )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return HealthStatus(
                healthy=False,
                provider=self.provider_name,
                latency_ms=latency,
                error=str(e),
            )
