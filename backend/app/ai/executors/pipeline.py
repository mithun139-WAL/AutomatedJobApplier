from __future__ import annotations

import uuid
from typing import Any

from app.ai.core.types import AIRequest, AIResponse, TaskType
from app.ai.providers.base import AbstractProvider
from app.ai.providers.factory import ProviderFactory
from app.ai.prompts.manager import PromptRenderer
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService


class AIExecutionPipeline:
    def __init__(
        self,
        agent_svc: AgentService,
        llm_svc: LLMService,
        provider: AbstractProvider | None = None,
    ) -> None:
        self._agent_svc = agent_svc
        self._llm_svc = llm_svc
        self._provider = provider or ProviderFactory.get_default()
        self._renderer = PromptRenderer()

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
                success=False, error=f"Failed to create run: {run_result.error}"
            )
        run = run_result.data

        await self._agent_svc.start_run(run.id)

        request = AIRequest(
            task_type=task_type,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model_override,
        )

        if response_schema:
            ai_response = await self._provider.generate_structured(
                request, response_schema
            )
        else:
            ai_response = await self._provider.generate(request)

        await self._llm_svc.record_response(
            agent_run_id=run.id,
            provider=self._provider.provider_name,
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
                run.id, error_message=ai_response.error or "Unknown error"
            )

        ai_response.confidence = (
            ai_response.confidence
            if ai_response.confidence > 0
            else (0.8 if ai_response.success else 0.0)
        )
        return ai_response
