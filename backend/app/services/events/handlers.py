from app.services.base.events import DomainEvent, InProcessEventBus


async def _handle_user_created(event: DomainEvent) -> None:
    pass


async def _handle_application_created(event: DomainEvent) -> None:
    pass


async def _handle_agent_run_completed(event: DomainEvent) -> None:
    pass


def register_all_handlers(bus: InProcessEventBus) -> None:
    """Register all domain event handlers with the event bus."""
    bus.subscribe("UserCreated", _handle_user_created)
    bus.subscribe("ApplicationCreated", _handle_application_created)
    bus.subscribe("AgentRunCompleted", _handle_agent_run_completed)
