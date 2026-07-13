from __future__ import annotations

import asyncio
import random
from typing import Callable, Any


async def retry_async(func: Callable[..., Any], *args, retries: int = 3, base_delay: float = 0.5, **kwargs):
    """Simple exponential backoff retry for async callables."""
    attempt = 0
    while True:
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            attempt += 1
            if attempt > retries:
                raise
            delay = base_delay * (2 ** (attempt - 1)) * (1 + random.random() * 0.1)
            await asyncio.sleep(delay)
