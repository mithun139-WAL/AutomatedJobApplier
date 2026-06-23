from app.services.base.events import InProcessEventBus as _InProcessEventBus

# Re-export with application-specific configuration
InProcessEventBus = _InProcessEventBus
