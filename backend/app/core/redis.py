from __future__ import annotations

import json
import pickle
import uuid
from datetime import timedelta
from typing import Any, Callable

import redis.asyncio as aioredis

from app.config import settings


class RedisClient:
    _instance: RedisClient | None = None
    _pool: aioredis.Redis | None = None

    def __new__(cls) -> RedisClient:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def connect(self) -> None:
        if self._pool is None:
            self._pool = await aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT,
                retry_on_timeout=True,
                health_check_interval=30,
            )

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None

    @property
    def client(self) -> aioredis.Redis:
        if self._pool is None:
            raise RuntimeError("Redis not connected. Call connect() first.")
        return self._pool

    async def ping(self) -> bool:
        try:
            return await self.client.ping()
        except Exception:
            return False

    async def get(self, key: str) -> str | None:
        return await self.client.get(key)

    async def set(
        self, key: str, value: str, ex: int | None = None
    ) -> bool:
        return await self.client.set(key, value, ex=ex)

    async def delete(self, key: str) -> bool:
        return await self.client.delete(key) > 0

    async def exists(self, key: str) -> bool:
        return await self.client.exists(key) > 0

    async def expire(self, key: str, seconds: int) -> bool:
        return await self.client.expire(key, seconds)

    async def ttl(self, key: str) -> int:
        return await self.client.ttl(key)

    async def incr(self, key: str) -> int:
        return await self.client.incr(key)

    async def incrby(self, key: str, amount: int = 1) -> int:
        return await self.client.incrby(key, amount)

    async def setex(self, key: str, seconds: int, value: str) -> bool:
        return await self.client.setex(key, seconds, value)

    async def getset(self, key: str, value: str) -> str | None:
        return await self.client.getset(key, value)

    async def hget(self, key: str, field: str) -> str | None:
        return await self.client.hget(key, field)

    async def hset(self, key: str, field: str, value: str) -> int:
        return await self.client.hset(key, field, value)

    async def hgetall(self, key: str) -> dict[str, str]:
        return await self.client.hgetall(key)

    async def hdel(self, key: str, field: str) -> bool:
        return await self.client.hdel(key, field) > 0

    async def lpush(self, key: str, value: str) -> int:
        return await self.client.lpush(key, value)

    async def rpush(self, key: str, value: str) -> int:
        return await self.client.rpush(key, value)

    async def lpop(self, key: str) -> str | None:
        return await self.client.lpop(key)

    async def brpop(self, key: str, timeout: int = 0) -> tuple[str, str] | None:
        return await self.client.brpop(key, timeout=timeout)

    async def lrange(self, key: str, start: int, stop: int) -> list[str]:
        return await self.client.lrange(key, start, stop)

    async def llen(self, key: str) -> int:
        return await self.client.llen(key)

    async def sadd(self, key: str, *members: str) -> int:
        return await self.client.sadd(key, *members)

    async def srem(self, key: str, *members: str) -> int:
        return await self.client.srem(key, *members)

    async def smembers(self, key: str) -> set[str]:
        return await self.client.smembers(key)

    async def sismember(self, key: str, member: str) -> bool:
        return await self.client.sismember(key, member)

    async def zadd(self, key: str, mapping: dict[str, float]) -> int:
        return await self.client.zadd(key, mapping)

    async def zrangebyscore(
        self, key: str, min: float, max: float, withscores: bool = False
    ) -> list:
        return await self.client.zrangebyscore(key, min, max, withscores=withscores)

    async def zremrangebyscore(
        self, key: str, min: float, max: float
    ) -> int:
        return await self.client.zremrangebyscore(key, min, max)

    async def publish(self, channel: str, message: str) -> int:
        return await self.client.publish(channel, message)

    async def subscribe(self, channel: str) -> aioredis.Redis:
        pubsub = self.client.pubsub()
        await pubsub.subscribe(channel)
        return pubsub

    async def acquire_lock(
        self, lock_key: str, timeout: int = 10, block: bool = True
    ) -> bool:
        lock_key = f"lock:{lock_key}"
        if block:
            while True:
                if await self.client.setnx(lock_key, "1"):
                    await self.client.expire(lock_key, timeout)
                    return True
                await asyncio.sleep(0.05)
        else:
            if await self.client.setnx(lock_key, "1"):
                await self.client.expire(lock_key, timeout)
                return True
            return False

    async def release_lock(self, lock_key: str) -> bool:
        return await self.delete(f"lock:{lock_key}")

    def cache_key(self, prefix: str, *parts: str) -> str:
        return f"{prefix}:{':'.join(str(p) for p in parts)}"

    async def cache_get(self, prefix: str, *parts: str) -> str | None:
        return await self.get(self.cache_key(prefix, *parts))

    async def cache_set(
        self, prefix: str, value: str, ttl: int = 300, *parts: str
    ) -> bool:
        return await self.setex(self.cache_key(prefix, *parts), ttl, value)

    async def cache_delete(self, prefix: str, *parts: str) -> bool:
        return await self.delete(self.cache_key(prefix, *parts))

    async def cache_invalidate_pattern(self, pattern: str) -> int:
        keys = await self.client.keys(pattern)
        if keys:
            return await self.client.delete(*keys)
        return 0


import asyncio

redis_client = RedisClient()


async def get_redis() -> RedisClient:
    await redis_client.connect()
    return redis_client
