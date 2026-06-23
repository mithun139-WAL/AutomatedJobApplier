import pytest
from app.core.rate_limiter import (
    InMemoryRateLimitBackend,
    RateLimiter,
    parse_rate_limit,
)


@pytest.fixture
def limiter():
    backend = InMemoryRateLimitBackend()
    return RateLimiter(backend=backend)


@pytest.mark.asyncio
async def test_rate_limit_allows_within_limit(limiter):
    allowed, remaining, retry_after = await limiter.check(
        "test_key", max_requests=10, window_seconds=60, raise_on_limit=False
    )
    assert allowed is True
    assert remaining >= 0


@pytest.mark.asyncio
async def test_rate_limit_blocks_excess(limiter):
    for i in range(5):
        allowed, remaining, retry_after = await limiter.check(
            "test_block", max_requests=5, window_seconds=60, raise_on_limit=False
        )

    allowed, remaining, retry_after = await limiter.check(
        "test_block", max_requests=5, window_seconds=60, raise_on_limit=False
    )
    assert allowed is False
    assert remaining <= 0


@pytest.mark.asyncio
async def test_rate_limit_raises_on_excess(limiter):
    for i in range(3):
        await limiter.check(
            "test_raise", max_requests=3, window_seconds=60, raise_on_limit=False
        )

    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        await limiter.check(
            "test_raise", max_requests=3, window_seconds=60, raise_on_limit=True
        )
    assert exc.value.status_code == 429


def test_parse_rate_limit():
    count, window = parse_rate_limit("100/hour")
    assert count == 100
    assert window == 3600

    count, window = parse_rate_limit("20/minute")
    assert count == 20
    assert window == 60

    count, window = parse_rate_limit("5/second")
    assert count == 5
    assert window == 1

    count, window = parse_rate_limit("1000/day")
    assert count == 1000
    assert window == 86400
