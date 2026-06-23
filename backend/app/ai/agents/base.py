from __future__ import annotations

import uuid
from abc import ABC, abstractmethod

from app.ai.core.types import AIResponse, TaskType
from app.ai.executors.pipeline import AIExecutionPipeline
from app.ai.providers.base import AbstractProvider
from app.ai.providers.factory import ProviderFactory
from app.services.ai.agent import AgentService
from app.services.ai.llm import LLMService
from app.services.base.service import AbstractService


class BaseAgent(ABC):
    def __init__(
        self,
        agent_svc: AgentService,
        llm_svc: LLMService,
        provider: AbstractProvider | None = None,
    ) -> None:
        self._agent_svc = agent_svc
        self._llm_svc = llm_svc
        self._pipeline = AIExecutionPipeline(
            agent_svc, llm_svc, provider or ProviderFactory.get_default()
        )

    @property
    @abstractmethod
    def agent_name(self) -> str: ...

    @property
    @abstractmethod
    def task_type(self) -> TaskType: ...

    @abstractmethod
    def _build_variables(self, **kwargs) -> dict: ...

    @property
    def response_schema(self) -> dict | None:
        return None

    async def execute(
        self, user_id: uuid.UUID, **kwargs
    ) -> AIResponse:
        variables = self._build_variables(**kwargs)
        template = await self._get_template()

        return await self._pipeline.execute(
            task_type=self.task_type,
            user_id=user_id,
            agent_name=self.agent_name,
            prompt_template=template,
            variables=variables,
            response_schema=self.response_schema,
            model_override=kwargs.get("model_override"),
        )

    async def _get_template(self) -> dict:
        from app.ai.prompts.manager import PROMPT_TEMPLATES
        template = PROMPT_TEMPLATES.get(self.task_type)
        if not template:
            raise ValueError(f"No template found for task type: {self.task_type}")
        return template
