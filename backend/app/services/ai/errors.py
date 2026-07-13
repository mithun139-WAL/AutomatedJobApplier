from __future__ import annotations


class AIProviderError(Exception):
    def __init__(self, provider: str, message: str) -> None:
        self.provider = provider
        super().__init__(f"[{provider}] {message}")


class AgentExecutionError(Exception):
    def __init__(self, agent_name: str, message: str) -> None:
        self.agent_name = agent_name
        super().__init__(f"[{agent_name}] {message}")


class PersistenceError(Exception):
    def __init__(self, entity: str, message: str) -> None:
        self.entity = entity
        super().__init__(f"[{entity}] {message}")


class EmbeddingError(Exception):
    def __init__(self, provider: str, message: str) -> None:
        self.provider = provider
        super().__init__(f"[{provider}] {message}")


class ServiceValidationError(Exception):
    def __init__(self, field: str, message: str) -> None:
        self.field = field
        super().__init__(f"[{field}] {message}")


ERROR_STATUS_MAP: dict[type[Exception], int] = {
    AIProviderError: 502,
    AgentExecutionError: 500,
    PersistenceError: 500,
    EmbeddingError: 502,
    ServiceValidationError: 400,
}

