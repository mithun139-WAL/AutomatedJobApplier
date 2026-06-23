from __future__ import annotations

import re
import time
from typing import Annotated, Protocol

from fastapi import Depends, HTTPException, Request, status

from app.config import settings


class RateLimitBackend(Protocol):
    async def check_rate_limit(
        self, key: str, max_requests: int, window_seconds: int
    ) -> tuple[bool, int, int]: ...


class RedisRateLimitBackend:
    def __init__(self, redis_client):
        self._redis = redis_client

    async def check_rate_limit(
        self, key: str, max_requests: int, window_seconds: int
    ) -> tuple[bool, int, int]:
        now = int(time.time())
        window_start = now - window_seconds

        pipe = self._redis.client.pipeline(transaction=True)
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zadd(key, {str(now): now})
        pipe.zcount(key, window_start, now)
        pipe.expire(key, window_seconds)
        results = await pipe.execute()

        current_count = results[2]
        remaining = max(0, max_requests - current_count)

        if current_count > max_requests:
            ttl = await self._redis.ttl(key)
            return False, remaining, ttl

        return True, remaining, window_seconds


class InMemoryRateLimitBackend:
    def __init__(self):
        self._store: dict[str, list[float]] = {}

    async def check_rate_limit(
        self, key: str, max_requests: int, window_seconds: int
    ) -> tuple[bool, int, int]:
        now = time.time()
        cutoff = now - window_seconds

        timestamps = self._store.get(key, [])
        timestamps = [t for t in timestamps if t > cutoff]
        timestamps.append(now)
        self._store[key] = timestamps

        current_count = len(timestamps)
        remaining = max(0, max_requests - current_count)

        if current_count > max_requests:
            oldest = timestamps[0] if timestamps else now
            retry_after = int(window_seconds - (now - oldest))
            return False, remaining, retry_after

        return True, remaining, window_seconds


_parse_pattern = re.compile(r"(\d+)/(\w+)")


def parse_rate_limit(limit_str: str) -> tuple[int, int]:
    match = _parse_pattern.match(limit_str)
    if not match:
        return 100, 3600
    count = int(match.group(1))
    period = match.group(2).lower()
    window_map = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
    window = window_map.get(period, 3600)
    return count, window


class RateLimiter:
    def __init__(self, backend: RateLimitBackend | None = None):
        from app.core.redis import redis_client

        try:
            import asyncio

            asyncio.get_event_loop().run_until_complete(redis_client.connect())
            self._backend = RedisRateLimitBackend(redis_client)
        except Exception:
            self._backend = InMemoryRateLimitBackend()
        if backend:
            self._backend = backend

    async def check(
        self,
        key: str,
        max_requests: int,
        window_seconds: int,
        raise_on_limit: bool = True,
    ) -> tuple[bool, int, int]:
        allowed, remaining, retry_after = await self._backend.check_rate_limit(
            key, max_requests, window_seconds
        )
        if not allowed and raise_on_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": f"Rate limit exceeded. Try again in {retry_after} seconds.",
                    "retry_after_seconds": retry_after,
                    "remaining": remaining,
                },
                headers={
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(retry_after),
                    "Retry-After": str(retry_after),
                },
            )
        return allowed, remaining, retry_after


rate_limiter = RateLimiter()


async def get_rate_limiter() -> RateLimiter:
    return rate_limiter


RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]


def user_rate_limit_key(request: Request) -> str:
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"ratelimit:user:{user_id}"
    ip = request.client.host if request.client else "unknown"
    return f"ratelimit:ip:{ip}"


def ip_rate_limit_key(request: Request) -> str:
    ip = request.client.host if request.client else "unknown"
    return f"ratelimit:ip:{ip}"
