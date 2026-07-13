from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.agents.registry import AgentRegistry
from app.core.uow import UnitOfWork
from app.services.ai import AgentService, LLMService

logger = logging.getLogger("app.ai.tracking")


async def track_agent_execution(
    uow: UnitOfWork,
    agent_name: str,
    user_id: uuid.UUID,
    **kwargs: Any,
) -> dict[str, Any]:
    agent_svc = AgentService(uow)
    llm_svc = LLMService(uow)

    agent = AgentRegistry.get(agent_name, agent_svc, llm_svc)
    if not agent:
        raise ValueError(f"Agent '{agent_name}' not found")

    result = await agent.execute(user_id=user_id, **kwargs)

    return {
        "success": result.success,
        "data": result.data or {"text": result.text},
        "confidence": result.confidence,
        "model": result.model,
        "provider": result.provider,
        "tokens_input": result.tokens_input,
        "tokens_output": result.tokens_output,
        "latency_ms": result.latency_ms,
        "finish_reason": result.finish_reason,
    }
