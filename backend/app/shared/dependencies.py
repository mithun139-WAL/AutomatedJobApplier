from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.base.events import InProcessEventBus

# Re-export the DB dependency
DBSession = Annotated[AsyncSession, Depends(get_db)]


async def get_event_bus() -> AsyncGenerator[InProcessEventBus, None]:
    bus = InProcessEventBus()
    yield bus


EventBusDep = Annotated[InProcessEventBus, Depends(get_event_bus)]
