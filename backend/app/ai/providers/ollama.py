from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx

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


class OllamaProvider(BaseProvider):
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def default_model(self) -> str:
        return settings.OLLAMA_DEFAULT_MODEL

    def _build_provider_response(
        self,
        model: str,
        start: float,
        data: dict[str, Any],
    ) -> ProviderResponse:
        return ProviderResponse(
            content=data.get("response", ""),
            model=model,
            provider=self.provider_name,
            latency_ms=int((time.monotonic() - start) * 1000),
            token_usage=TokenUsage(
                input_tokens=data.get("prompt_eval_count", 0),
                output_tokens=data.get("eval_count", 0),
                total_tokens=(
                    data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
                ),
            ),
            raw_response=data,
            finish_reason=data.get("done_reason", "stop"),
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
        payload: dict[str, Any] = {
            "model": model,
            "prompt": request.user_prompt,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens or 4096,
            },
        }
        if request.system_prompt:
            payload["system"] = request.system_prompt

        try:
            async def _call() -> dict[str, Any]:
                async with httpx.AsyncClient(
                    timeout=settings.OLLAMA_TIMEOUT
                ) as client:
                    resp = await client.post(
                        f"{self._base_url}/api/generate", json=payload
                    )
                    resp.raise_for_status()
                    return resp.json()

            data = await retry_async(_call, retries=2, base_delay=0.5)
        except httpx.TimeoutException:
            return self._build_error_response(model, start, "ollama_request_timed_out")
        except httpx.HTTPStatusError as e:
            return self._build_error_response(
                model, start, f"ollama_http_{e.response.status_code}"
            )
        except Exception as e:
            return self._build_error_response(
                model, start, f"ollama_request_failed: {type(e).__name__}"
            )

        return self._build_provider_response(model, start, data)

    @log_provider_call
    async def generate_structured(
        self, request: AIRequest, schema: dict[str, Any]
    ) -> ProviderResponse:
        start = time.monotonic()
        model = request.model or self.default_model

        schema_json = json.dumps(schema, indent=2)
        format_instruction = (
            f"\n\nRespond with a valid JSON object matching this schema:\n{schema_json}"
        )

        modified = AIRequest(
            task_type=request.task_type,
            system_prompt=(
                f"{request.system_prompt}\nYou must respond with valid JSON only."
                if request.system_prompt
                else "You must respond with valid JSON only."
            ),
            user_prompt=request.user_prompt + format_instruction,
            model=model,
            temperature=min(request.temperature, 0.3),
            max_tokens=request.max_tokens,
        )

        result = await self.generate(modified)
        if result.content:
            try:
                parsed = json.loads(result.content)
            except json.JSONDecodeError:
                match = re.search(r"\{.*\}", result.content, re.DOTALL)
                if match:
                    try:
                        parsed = json.loads(match.group())
                    except json.JSONDecodeError:
                        return self._build_error_response(
                            model, start, "response_contained_no_valid_json"
                        )
                else:
                    return self._build_error_response(
                        model, start, "response_contained_no_valid_json"
                    )

            raw = result.raw_response or {}
            return ProviderResponse(
                content=json.dumps(parsed),
                model=model,
                provider=self.provider_name,
                latency_ms=result.latency_ms,
                token_usage=result.token_usage,
                raw_response=raw,
                finish_reason=result.finish_reason,
            )

        return result

    @log_provider_call
    async def embed(self, text: str | list[str]) -> list[EmbeddingResponse]:
        texts = [text] if isinstance(text, str) else text
        results: list[EmbeddingResponse] = []

        async with httpx.AsyncClient(timeout=30) as client:
            for t in texts:
                async def _emb_call() -> dict[str, Any]:
                    resp = await client.post(
                        f"{self._base_url}/api/embeddings",
                        json={"model": "nomic-embed-text", "prompt": t},
                    )
                    resp.raise_for_status()
                    return resp.json()

                try:
                    data = await retry_async(_emb_call, retries=2, base_delay=0.5)
                    vector = data.get("embedding", [])
                    results.append(
                        EmbeddingResponse(
                            vector=vector,
                            dimensions=len(vector),
                            provider=self.provider_name,
                            model="nomic-embed-text",
                        )
                    )
                except Exception:
                    results.append(
                        EmbeddingResponse(
                            vector=[],
                            dimensions=0,
                            provider=self.provider_name,
                            model="nomic-embed-text",
                        )
                    )

        return results

    @log_provider_call
    async def health(self) -> HealthStatus:
        start = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                latency = int((time.monotonic() - start) * 1000)
                if resp.status_code == 200:
                    data = resp.json()
                    models = data.get("models", [])
                    return HealthStatus(
                        healthy=True,
                        provider=self.provider_name,
                        latency_ms=latency,
                        model=models[0]["name"] if models else self.default_model,
                        version=models[0].get("details", {}).get("format") if models else None,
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
