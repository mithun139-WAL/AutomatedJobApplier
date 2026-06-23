from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.domains.ai.models import LLMResponse
from app.services.base.service import AbstractService, ServiceResult


class LLMService(AbstractService):
    """Manages LLM API call recording and tracking."""

    async def record_response(
        self,
        agent_run_id: uuid.UUID,
        provider: str,
        model: str,
        prompt_template: str,
        prompt_text: str,
        response_text: str,
        tokens_in: int = 0,
        tokens_out: int = 0,
        duration_ms: int = 0,
        cost: float = 0.0,
    ) -> ServiceResult[LLMResponse]:
        response = LLMResponse(
            agent_run_id=agent_run_id,
            provider=provider,
            model=model,
            prompt_template=prompt_template,
            prompt_text=prompt_text,
            response_text=response_text,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            duration_ms=duration_ms,
            cost=cost,
        )
        await self._uow.llm_responses.create(response)
        return ServiceResult.ok(response)

    async def get_run_responses(
        self, agent_run_id: uuid.UUID
    ) -> ServiceResult:
        responses = await self._uow.llm_responses.list_by_run(agent_run_id)
        return ServiceResult.ok(responses)
