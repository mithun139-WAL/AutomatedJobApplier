from __future__ import annotations

import json
import time
from typing import Any

import httpx

from app.ai.core.types import AIRequest, AIResponse
from app.ai.providers.base import AbstractProvider
from app.config import settings


class OllamaProvider(AbstractProvider):
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")

    @property
    def provider_name(self) -> str:
        return "ollama"

    async def generate(self, request: AIRequest) -> AIResponse:
        start = time.monotonic()
        model = request.model or settings.OLLAMA_DEFAULT_MODEL
        payload: dict[str, Any] = {
            "model": model,
            "prompt": request.user_prompt,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens,
            },
        }
        if request.system_prompt:
            payload["system"] = request.system_prompt

        try:
            async with httpx.AsyncClient(timeout=settings.OLLAMA_TIMEOUT) as client:
                resp = await client.post(f"{self._base_url}/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.TimeoutException:
            return AIResponse(
                success=False,
                error="Ollama request timed out",
                latency_ms=int((time.monotonic() - start) * 1000),
                model=model,
            )
        except httpx.HTTPStatusError as e:
            return AIResponse(
                success=False,
                error=f"Ollama HTTP {e.response.status_code}: {e.response.text}",
                latency_ms=int((time.monotonic() - start) * 1000),
                model=model,
            )
        except Exception as e:
            return AIResponse(
                success=False,
                error=f"Ollama request failed: {e}",
                latency_ms=int((time.monotonic() - start) * 1000),
                model=model,
            )

        text = data.get("response", "")
        return AIResponse(
            success=True,
            text=text,
            tokens_input=data.get("prompt_eval_count", 0),
            tokens_output=data.get("eval_count", 0),
            latency_ms=int((time.monotonic() - start) * 1000),
            model=model,
            finish_reason=data.get("done_reason", "stop"),
        )

    async def generate_structured(
        self, request: AIRequest, schema: dict
    ) -> AIResponse:
        start = time.monotonic()
        model = request.model or settings.OLLAMA_DEFAULT_MODEL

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
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        result = await self.generate(modified)
        if not result.success:
            return result

        try:
            parsed = json.loads(result.text)
            result.data = parsed
            result.confidence = 0.8
        except json.JSONDecodeError:
            import re

            match = re.search(r"\{.*\}", result.text, re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group())
                    result.data = parsed
                    result.confidence = 0.7
                except json.JSONDecodeError:
                    result.success = False
                    result.error = "Response was not valid JSON after extraction attempt"
            else:
                result.success = False
                result.error = "Response contained no JSON object"

        return result

    async def embed(self, text: str | list[str]) -> list[list[float]]:
        texts = [text] if isinstance(text, str) else text
        async with httpx.AsyncClient(timeout=30) as client:
            results = []
            for t in texts:
                resp = await client.post(
                    f"{self._base_url}/api/embeddings",
                    json={"model": "nomic-embed-text", "prompt": t},
                )
                resp.raise_for_status()
                data = resp.json()
                results.append(data.get("embedding", []))
            return results

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False
