from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass
class DomainEvent:
    """Base class for all domain events."""

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    aggregate_id: str | None = None
    event_type: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


class EventHandler(ABC):
    """Abstract base for event handlers."""

    @abstractmethod
    async def handle(self, event: DomainEvent) -> None: ...


EventHandlerFn = Callable[[DomainEvent], None]


class EventBus(ABC):
    """Abstract event bus for publishing domain events."""

    @abstractmethod
    def subscribe(self, event_type: str, handler: EventHandlerFn | EventHandler) -> None: ...

    @abstractmethod
    async def publish(self, event: DomainEvent) -> None: ...

    @abstractmethod
    async def publish_many(self, events: list[DomainEvent]) -> None: ...


class InProcessEventBus(EventBus):
    """In-process event bus using synchronous handlers within the same process."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable]] = {}

    def subscribe(self, event_type: str, handler: EventHandlerFn | EventHandler) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        if isinstance(handler, EventHandler):
            self._handlers[event_type].append(handler.handle)
        else:
            self._handlers[event_type].append(handler)

    async def publish(self, event: DomainEvent) -> None:
        handlers = self._handlers.get(event.event_type, [])
        for handler in handlers:
            await handler(event)

    async def publish_many(self, events: list[DomainEvent]) -> None:
        for event in events:
            await self.publish(event)
