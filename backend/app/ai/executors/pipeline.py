from __future__ import annotations

import json
import logging
import uuid
from typing import Any

from jsonschema import ValidationError, validate

from app.ai.core.response import ProviderResponse
from app.ai.core.routing import ModelRouter
from app.ai.core.types import AIRequest, AIResponse, TaskType
from app.ai.providers.base import BaseProvider
from app.ai.providers.factory import ProviderFactory
from app.ai.prompts.manager import PromptRenderer
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService

logger = logging.getLogger("app.ai.executors.pipeline")


class AIExecutionPipeline:
    def __init__(
        self,
        agent_svc: AgentService,
        llm_svc: LLMService,
        provider: BaseProvider | None = None,
    ) -> None:
        self._agent_svc = agent_svc
        self._llm_svc = llm_svc
        self._provider = provider
        self._renderer = PromptRenderer()

    def _resolve_provider(self, agent_name: str) -> BaseProvider:
        if self._provider is not None:
            return self._provider
        return ProviderFactory.resolve_for_agent(agent_name)

    def _provider_response_to_ai_response(
        self,
        pr: ProviderResponse,
        provider_name: str = "",
    ) -> AIResponse:
        parsed_data = None
        if pr.content:
            try:
                parsed_data = json.loads(pr.content)
            except (json.JSONDecodeError, ValueError):
                parsed_data = None

        return AIResponse(
            success=pr.content != "" and pr.finish_reason != "error",
            text=pr.content,
            data=parsed_data,
            error=None if pr.finish_reason != "error" else pr.content,
            tokens_input=pr.token_usage.input_tokens,
            tokens_output=pr.token_usage.output_tokens,
            latency_ms=pr.latency_ms,
            model=pr.model,
            finish_reason=pr.finish_reason,
            provider=provider_name or pr.provider,
        )

    async def _call_provider(
        self,
        provider: BaseProvider,
        request: AIRequest,
        response_schema: dict | None,
    ) -> ProviderResponse:
        if response_schema:
            return await provider.generate_structured(request, response_schema)
        return await provider.generate(request)

    async def _execute_with_fallback(
        self,
        agent_name: str,
        request: AIRequest,
        response_schema: dict | None,
    ) -> tuple[ProviderResponse, str]:
        primary_provider = self._resolve_provider(agent_name)
        provider_name = primary_provider.provider_name

        try:
            result = await self._call_provider(
                primary_provider, request, response_schema
            )
            if result.finish_reason != "error":
                return result, provider_name
            logger.warning(
                "Provider %s returned error: %s",
                provider_name,
                result.content,
            )
        except Exception as e:
            logger.error(
                "Provider %s raised exception: %s",
                provider_name,
                str(e),
            )

        fallback_providers = ProviderFactory.fallback_chain(provider_name)
        for fallback in fallback_providers:
            fb_name = fallback.provider_name
            logger.info("Falling back to provider: %s", fb_name)
            try:
                result = await self._call_provider(
                    fallback, request, response_schema
                )
                if result.finish_reason != "error":
                    return result, fb_name
            except Exception as e:
                logger.error(
                    "Fallback provider %s raised exception: %s",
                    fb_name,
                    str(e),
                )
                continue

        return ProviderResponse(
            content="all_providers_failed",
            model="",
            provider="none",
            latency_ms=0,
            finish_reason="error",
        ), "none"

    async def execute(
        self,
        task_type: TaskType,
        user_id: uuid.UUID,
        agent_name: str,
        prompt_template: dict,
        variables: dict[str, Any],
        response_schema: dict | None = None,
        model_override: str | None = None,
    ) -> AIResponse:
        system_prompt, user_prompt = self._renderer.render(
            prompt_template, variables
        )

        run_result = await self._agent_svc.create_run(
            agent_name=agent_name,
            user_id=user_id,
            input_data={"task_type": task_type, "variables": variables},
        )
        if not run_result.success:
            return AIResponse(
                success=False,
                error=f"Failed to create run: {run_result.error}",
            )
        run = run_result.data

        await self._agent_svc.start_run(run.id)

        request = AIRequest(
            task_type=task_type,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model_override,
        )

        provider_response, provider_name = await self._execute_with_fallback(
            agent_name, request, response_schema
        )

        ai_response = self._provider_response_to_ai_response(
            provider_response, provider_name
        )

        if response_schema and ai_response.success:
            if not isinstance(ai_response.data, dict):
                await self._agent_svc.fail_run(
                    run.id, "structured_response_invalid"
                )
                ai_response.success = False
                ai_response.error = (
                    "Structured response did not produce JSON object"
                )
            else:
                try:
                    validate(
                        instance=ai_response.data, schema=response_schema
                    )
                except ValidationError as ve:
                    await self._agent_svc.fail_run(
                        run.id, "structured_response_schema_invalid"
                    )
                    ai_response.success = False
                    ai_response.error = f"Schema validation failed: {ve.message}"

        await self._llm_svc.record_response(
            agent_run_id=run.id,
            provider=provider_name,
            model=ai_response.model,
            prompt_template=task_type.value,
            prompt_text=user_prompt,
            response_text=ai_response.text,
            tokens_in=ai_response.tokens_input,
            tokens_out=ai_response.tokens_output,
            duration_ms=ai_response.latency_ms,
            cost=0.0,
        )

        if ai_response.success:
            await self._agent_svc.complete_run(
                run.id,
                output_data=ai_response.data or {"text": ai_response.text},
                cost_data={
                    "tokens_input": ai_response.tokens_input,
                    "tokens_output": ai_response.tokens_output,
                    "cost_usd": 0.0,
                },
            )
        else:
            await self._agent_svc.fail_run(
                run.id,
                error_message=ai_response.error or "Unknown error",
            )

        ai_response.confidence = (
            ai_response.confidence
            if ai_response.confidence > 0
            else (0.8 if ai_response.success else 0.0)
        )

        return ai_response
